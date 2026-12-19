import base64
import unittest
from ssh_auth_receipt import fingerprint, verify

PREFIX = b'\x00\x00\x00\x0bssh-ed25519\x00\x00\x00\x20'

def public(value):
    return b'ssh-ed25519 ' + base64.b64encode(PREFIX + bytes([value]) * 32) + b'\n'


def record(status, key):
    return status + b' publickey for astra from 127.0.0.1 port 12345 ssh2: ED25519 ' + fingerprint(key) + b'\n'


class AuthReceiptTests(unittest.TestCase):
    def setUp(self):
        self.a, self.b = public(1), public(2)
        self.before = b'Server listening on 0.0.0.0 port 2222.\n'
        self.connected = self.before + record(b'Accepted', self.a) + record(b'Accepted', self.b)
        self.failed = record(b'Failed', self.a)
        self.control = record(b'Accepted', self.b)

    def check(self, final, connected=None, before=None):
        return verify(self.before if before is None else before,
                      self.connected if connected is None else connected,
                      final, self.a, self.b)

    def test_exact_receipt(self):
        self.assertTrue(self.check(self.connected + self.failed + self.control))
        self.assertTrue(self.check(self.connected + self.failed + self.failed + self.control))
        self.assertTrue(self.check(self.connected + self.failed.rstrip(b'\n') + b' [preauth]\n' + self.control))

    def test_network_failure_is_not_revocation(self):
        self.assertFalse(self.check(self.connected + b'Connection closed [preauth]\n' + self.control))

    def test_wrong_identity_or_order(self):
        for suffix in (record(b'Failed', self.b) + self.control,
                       self.failed + record(b'Accepted', self.a) + self.control,
                       self.control + self.failed,
                       self.failed,
                       self.failed + self.control + self.control):
            with self.subTest(length=len(suffix)):
                self.assertFalse(self.check(self.connected + suffix))

    def test_old_log_and_missing_initial_auth(self):
        self.assertFalse(self.check(self.connected + self.control))
        self.assertFalse(self.check(self.before + self.failed + self.control, connected=self.before))
        self.assertFalse(self.check(self.connected + self.failed + self.control, before=b'other\n'))

    def test_oversize(self):
        self.assertFalse(self.check(self.connected + self.failed + self.control + b'x' * 131073))
