import base64
import unittest
from ssh_trial import pin_from_lookup


class PinTests(unittest.TestCase):
    alias = 'fixture'
    key = base64.b64encode(b'\x00\x00\x00\x0bssh-ed25519\x00\x00\x00\x20' + bytes(range(32))).decode()

    def setUp(self):
        self.ed = f'{self.alias} ssh-ed25519 {self.key}\n'
        self.other = f'{self.alias} ssh-rsa fixture\n{self.alias} ecdsa-sha2-nistp256 fixture\n'

    def test_mixed_algorithms(self):
        self.assertEqual(pin_from_lookup('# Host found\n' + self.other + self.ed, self.alias), self.ed)

    def test_single(self):
        self.assertEqual(pin_from_lookup(self.ed, self.alias), self.ed)

    def test_duplicate(self):
        with self.assertRaises(ValueError):
            pin_from_lookup(self.ed * 2, self.alias)

    def test_missing(self):
        with self.assertRaises(ValueError):
            pin_from_lookup(self.other, self.alias)

    def test_revoked(self):
        with self.assertRaises(ValueError):
            pin_from_lookup(self.ed + '@revoked ' + self.ed, self.alias)

    def test_malformed(self):
        for output in (self.ed + 'malformed\n', f'{self.alias} ssh-ed25519 AAAA\n'):
            with self.subTest(output=output), self.assertRaises(ValueError):
                pin_from_lookup(output, self.alias)


if __name__ == '__main__':
    unittest.main()
