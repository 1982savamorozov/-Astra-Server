import base64
from concurrent.futures import ThreadPoolExecutor
import errno
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch
from policy import Observation as O
from recovery import Budget, ssh_argv, observe_ssh, _validate_credentials


class BudgetTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.path = Path(self.tmp.name) / 'budget.db'
        self.b = Budget(self.path)
        self.b.initialize('boot-a')

    def step(self, t, obs=O.UNREACHABLE, boot='boot-a', addr='10.1.2.3'):
        return Budget(self.path).observe(obs, t, boot, addr).recover

    def test_persistent_limit(self):
        self.assertFalse(self.step(0))
        self.assertFalse(self.step(1))
        self.assertTrue(self.step(2))
        for start in (302, 604):
            self.assertFalse(self.step(start))
            self.assertFalse(self.step(start+1))
            self.assertTrue(self.step(start+2))
        for t in (1000, 1001, 1002, 2000):
            self.assertFalse(self.step(t))
        self.assertFalse(self.step(2001, O.AUTHENTICATED))
        self.assertFalse(self.step(2002))
        self.assertFalse(self.step(2003))
        self.assertTrue(self.step(2004))

    def test_boot_change_requires_auth(self):
        self.step(100)
        for t in range(10):
            self.assertFalse(self.step(t, boot='boot-b'))
        self.assertFalse(self.step(10, O.AUTHENTICATED, 'boot-b'))
        self.assertFalse(self.step(11, boot='boot-b'))
        self.assertFalse(self.step(12, boot='boot-b'))
        self.assertTrue(self.step(13, boot='boot-b'))

    def test_auth_failure_and_address_change(self):
        self.step(0)
        self.step(1)
        self.assertFalse(self.step(2, O.AUTH_FAILED))
        self.assertFalse(self.step(3))
        self.assertFalse(self.step(4, addr='10.1.2.4'))
        self.assertFalse(self.step(5, addr='10.1.2.4'))
        self.assertTrue(self.step(6, addr='10.1.2.4'))

    def test_missing_corrupt_rollback(self):
        self.step(5)
        with self.assertRaises(ValueError):
            self.step(4)
        self.path.unlink()
        with self.assertRaises((ValueError, OSError)):
            self.step(6)
        self.path.write_bytes(b'corrupt')
        self.path.chmod(0o600)
        with self.assertRaises(ValueError):
            self.step(7)

    def test_concurrent_reservations(self):
        self.step(0)
        self.step(1)
        with ThreadPoolExecutor(max_workers=8) as pool:
            results = list(pool.map(lambda _: self.step(2), range(8)))
        self.assertEqual(sum(results), 1)

    def test_no_reinitialize(self):
        with self.assertRaises(FileExistsError):
            self.b.initialize('boot-b')


class SSHTests(unittest.TestCase):
    args = ('/usr/bin/ssh', '10.1.2.3', 'guest', 'astra-guest', '/private/key', '/private/pins')

    def test_strict_options(self):
        argv = ssh_argv(*self.args)
        for option in ('StrictHostKeyChecking=yes', 'IdentitiesOnly=yes', 'IdentityAgent=none',
                       'ProxyCommand=none', 'BatchMode=yes', 'GlobalKnownHostsFile=/dev/null',
                       'HostKeyAlias=astra-guest', 'UserKnownHostsFile=/private/pins'):
            self.assertIn(option, argv)
        self.assertEqual(argv[-2:], ['guest@10.1.2.3', '/usr/bin/true'])
        self.assertIn('/dev/null', argv)

    def test_invalid_args(self):
        for i, bad in [(0, 'ssh'), (1, '8.8.8.8'), (2, '-oX'), (3, '*'), (4, '/x/%h'), (5, '/dev/null')]:
            args = list(self.args)
            args[i] = bad
            with self.assertRaises(ValueError):
                ssh_argv(*args)

    def test_pin_validation(self):
        with tempfile.TemporaryDirectory() as d:
            key, pins = Path(d) / 'key', Path(d) / 'pins'
            key.write_text('fixture only')
            key.chmod(0o600)
            raw = b'\x00\x00\x00\x0bssh-ed25519\x00\x00\x00\x20' + bytes(32)
            pin = 'astra-guest ssh-ed25519 ' + base64.b64encode(raw).decode()
            pins.write_text(pin + '\n')
            pins.chmod(0o600)
            _validate_credentials(key, pins, 'astra-guest')
            for invalid in [pin.replace('astra-guest', '*'), pin + '\n' + pin, 'astra-guest ssh-ed25519 AA==']:
                pins.write_text(invalid)
                with self.assertRaises(ValueError):
                    _validate_credentials(key, pins, 'astra-guest')
            pins.write_text(pin)
            pins.chmod(0o644)
            with self.assertRaises(ValueError):
                _validate_credentials(key, pins, 'astra-guest')

    @patch('recovery.os.access', return_value=True)
    @patch('recovery._validate_credentials')
    @patch('recovery.subprocess.run')
    @patch('recovery.socket.create_connection')
    def test_observations(self, connect, run, validate, access):
        for code, expected in [(0, O.AUTHENTICATED), (255, O.AUTH_FAILED), (1, O.AUTH_FAILED)]:
            run.return_value = subprocess.CompletedProcess([], code)
            self.assertIs(observe_ssh(*self.args), expected)
        run.side_effect = subprocess.TimeoutExpired('ssh', 10)
        self.assertIs(observe_ssh(*self.args), O.AUTH_FAILED)
        connect.side_effect = OSError(errno.ECONNREFUSED, 'fixture')
        self.assertIs(observe_ssh(*self.args), O.UNREACHABLE)
        connect.side_effect = TimeoutError()
        self.assertIs(observe_ssh(*self.args), O.AUTH_FAILED)
