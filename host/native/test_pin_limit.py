import base64
from pathlib import Path
import tempfile
import unittest
from recovery import _validate_credentials


class PinLimitTests(unittest.TestCase):
    def setUp(self):
        work = tempfile.TemporaryDirectory()
        self.addCleanup(work.cleanup)
        self.key = Path(work.name) / 'key'
        self.pins = Path(work.name) / 'pins'
        for path in (self.key, self.pins):
            path.touch(mode=0o600)
        self.pin = b'astra-guest ssh-ed25519 ' + base64.b64encode(
            b'\x00\x00\x00\x0bssh-ed25519\x00\x00\x00\x20' + bytes(32))

    def validate(self, data):
        self.pins.write_bytes(data)
        _validate_credentials(self.key, self.pins, 'astra-guest')

    def test_single_pin(self):
        self.validate(self.pin + b'\n')

    def test_size_boundary(self):
        self.validate(self.pin.ljust(4095, b' ') + b'\n')
        for data in (self.pin.ljust(4096, b' ') + b'\n',
                     self.pin.ljust(4097, b' ') + b'\n' + self.pin + b'\n',
                     self.pin + b'\r\n' * 2100):
            with self.subTest(length=len(data)):
                with self.assertRaises(ValueError):
                    self.validate(data)

    def test_extra_record(self):
        with self.assertRaises(ValueError):
            self.validate(self.pin + b'\n' + self.pin + b'\n')

    def test_malformed(self):
        for data in (b'astra-guest ssh-ed25519 AA==', self.pin + b'\xff', self.pin.replace(b'astra-guest', b'*')):
            with self.assertRaises(ValueError):
                self.validate(data)
