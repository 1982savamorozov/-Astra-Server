import base64
import unittest
from fixture_authorization import initial, revoke

PREFIX = b'\x00\x00\x00\x0bssh-ed25519\x00\x00\x00\x20'

def public(value):
    return b'ssh-ed25519 ' + base64.b64encode(PREFIX + bytes([value]) * 32) + b'\n'

class AuthorizationTests(unittest.TestCase):
    def test_exact_lifecycle(self):
        a, b = public(1), public(2)
        state = initial(a, b)
        self.assertEqual(len(state.splitlines()), 2)
        remaining = revoke(state, a, b)
        self.assertEqual(remaining, state.splitlines(keepends=True)[1])
        self.assertIn(b'restrict,command="/usr/local/bin/astra-fixture good" ', remaining)
        self.assertNotIn(a.strip(), remaining)
    def test_bad_public_keys(self):
        for value in (b'', public(1)[:-1], public(1).replace(b'ssh-ed25519 ', b'ssh-rsa '), public(1)+public(2), public(1).replace(b'\n', b' comment\n'), b'ssh-ed25519 '+base64.b64encode(b'x'*51)+b'\n', public(1)+b'x'*256):
            with self.subTest(value_length=len(value)):
                with self.assertRaises(ValueError): initial(value, public(2))
    def test_duplicate_identity(self):
        with self.assertRaises(ValueError): initial(public(1), public(1))
    def test_wrong_state(self):
        a, b = public(1), public(2)
        state = initial(a,b)
        for current in (b'', state+state, initial(b,a), state.replace(b'restrict,',b''), state.splitlines(keepends=True)[1]):
            with self.subTest(length=len(current)):
                with self.assertRaises(ValueError): revoke(current,a,b)

if __name__ == '__main__': unittest.main()
