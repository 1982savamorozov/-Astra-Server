import json
import os
from pathlib import Path
import signal
import subprocess
import sys
import tempfile
import time
import types
from enum import Enum
import unittest
from unittest.mock import patch
from service import run_bounded, load_config, plan, cycle, emit, _child


class ServiceTests(unittest.TestCase):
    def setUp(self):
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.root = Path(t.name)
        self.cfg = self.root / 'config.json'
        self.cfg.write_text('{}')
        self.cfg.chmod(0o600)

    def test_child_exit_status(self):
        self.assertEqual(run_bounded([sys.executable, '-c', 'raise SystemExit(10)'], 2), 10)
        self.assertEqual(run_bounded([sys.executable, '-c', 'raise SystemExit(0)'], 2), 0)

    def test_timeout(self):
        start = time.monotonic()
        self.assertIsNone(run_bounded([sys.executable, '-c', 'import time; time.sleep(20)'], 0.1))
        self.assertLess(time.monotonic() - start, 3)

    def test_child_output_not_leaked(self):
        code = 'from service import run_bounded; import sys; print(run_bounded([sys.executable,"-c","print(12345678)"],2))'
        result = subprocess.run([sys.executable, '-c', code], capture_output=True, text=True, timeout=4)
        self.assertEqual(result.stdout.strip(), '0')
        self.assertEqual(result.stderr, '')

    def test_config_private_and_duplicate(self):
        self.assertEqual(load_config(self.cfg), {})
        self.cfg.write_text('{"a":1,"a":2}')
        with self.assertRaises(ValueError):
            load_config(self.cfg)
        self.cfg.write_text('{}')
        self.cfg.chmod(0o644)
        with self.assertRaises(ValueError):
            load_config(self.cfg)

    def test_config_symlink(self):
        link = self.root / 'link'
        link.symlink_to(self.cfg)
        with self.assertRaises(OSError):
            load_config(link)

    def test_staged_services_disabled(self):
        files = plan('/opt/termux', str(self.root), str(self.cfg))
        for name in ('astra-watchdog', 'astra-backup'):
            self.assertEqual(files[f'service/{name}/down'], (0o600, ''))
            script = files[f'service/{name}/run'][1]
            self.assertIn('service.py', script)
            subprocess.run(['/bin/sh', '-n'], input=script, text=True, check=True)
        self.assertEqual(len(files), 8)

    def test_cycle_status_allowlist(self):
        with patch('service.run_bounded', return_value=10) as runner:
            self.assertEqual(cycle('watchdog', self.cfg), 'SSH_AUTHENTICATED')
            self.assertEqual(runner.call_args.args[1], 25)
            self.assertEqual(cycle('backup', self.cfg), 'BACKUP_FAILED')
        with patch('service.run_bounded', return_value=None):
            self.assertEqual(cycle('backup', self.cfg), 'OPERATION_TIMEOUT')

    def test_watchdog_adapter(self):
        class Observation(Enum):
            AUTHENTICATED = 1
            UNREACHABLE = 2
        config = {'watchdog': dict(interface='fixture', suffix=3, ssh='/test/ssh',
                                   user='guest', alias='pin', identity='/test/key', pins='/test/pins')}
        discover = unittest.mock.Mock(return_value='10.1.2.3')
        observe = unittest.mock.Mock(return_value=Observation.AUTHENTICATED)
        modules = {'avf': types.SimpleNamespace(discover=discover),
                   'recovery': types.SimpleNamespace(observe_ssh=observe),
                   'policy': types.SimpleNamespace(Observation=Observation)}
        with patch.dict(sys.modules, modules):
            self.assertEqual(_child('watchdog', config), 10)
            observe.assert_called_once_with('/test/ssh', '10.1.2.3', 'guest', 'pin', '/test/key', '/test/pins')
            discover.side_effect = OSError('fixture')
            self.assertEqual(_child('watchdog', config), 11)
            self.assertEqual(observe.call_count, 1)

    def test_backup_adapter(self):
        factory = unittest.mock.Mock(return_value='schedule')
        tick = unittest.mock.Mock(return_value='NOT_DUE')
        config = {'backup': dict(state='/fixture/state', source='/fixture/source', root='/fixture/root',
                                 mount='/fixture/mount', device=7, allowed=['config'],
                                 packages=str(self.cfg), services=str(self.cfg))}
        with patch.dict(sys.modules, {'worker': types.SimpleNamespace(Schedule=factory, backup_tick=tick)}):
            self.assertEqual(_child('backup', config), 22)
        factory.assert_called_once_with('/fixture/state')
        self.assertEqual(tick.call_args.args[2:], ('/fixture/source', '/fixture/root', '/fixture/mount', 7, ['config'], b'{}', b'{}'))

    def test_cli_fail_closed(self):
        self.cfg.write_text('[]')
        result = subprocess.run([sys.executable, 'service.py', 'once', 'backup', str(self.cfg)],
                                capture_output=True, text=True, timeout=5)
        self.assertEqual(result.returncode, 1)
        self.assertEqual(json.loads(result.stdout)['status'], 'BACKUP_FAILED')
        self.assertEqual(result.stderr, '')

    def test_log_allowlist(self):
        with patch('builtins.print') as printer:
            emit('backup', 'BACKUP_OK')
            value = json.loads(printer.call_args.args[0])
            self.assertEqual(set(value), {'time', 'worker', 'status'})
            self.assertEqual(value['status'], 'BACKUP_OK')
        with self.assertRaises(ValueError):
            emit('backup', 'secret')


if __name__ == '__main__':
    unittest.main()
