import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from types import SimpleNamespace

from status_snapshot import collect, decode, encode, MAX_BYTES, MAX_VALUE


class StatusTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.proc = Path(self.tmp.name)
        (self.proc / 'uptime').write_text('123.90 456.00\n')
        (self.proc / 'meminfo').write_text('MemTotal: 100 kB\nMemAvailable: 25 kB\n')
        self.stat = lambda _: SimpleNamespace(f_blocks=100, f_bavail=20, f_frsize=4096)

    def sample(self):
        return collect('debian', self.proc, self.stat)

    def test_valid(self):
        value = self.sample()
        self.assertEqual(value, dict(version=1, scope='debian', uptime_s=123,
                                    memory_total_bytes=102400, memory_available_bytes=25600,
                                    root_total_bytes=409600, root_available_bytes=81920))
        self.assertEqual(decode(encode(value), 'debian'), value)

    def test_missing_and_failed_independent(self):
        (self.proc / 'uptime').unlink()
        def denied(_):
            raise PermissionError('private path')
        value = collect('termux', self.proc, denied)
        self.assertIsNone(value['uptime_s'])
        self.assertIsNone(value['root_total_bytes'])
        self.assertIsNone(value['root_available_bytes'])
        self.assertEqual(value['memory_available_bytes'], 25600)
        self.assertNotIn(b'private', encode(value))

    def test_memory_invalid(self):
        for raw in ('MemTotal: 1 kB\nMemAvailable: 2 kB\n',
                    'MemTotal: 100 kB\nMemAvailable: 1 kB\nMemAvailable: 2 kB\n',
                    'MemTotal: 100 kB\nMemAvailable: -1 kB\n',
                    'MemTotal: 100 kB\n',
                    'MemTotal: 100 MB\nMemAvailable: 10 kB\n',
                    f'MemTotal: {MAX_VALUE} kB\nMemAvailable: 1 kB\n'):
            with self.subTest(raw=raw):
                (self.proc / 'meminfo').write_text(raw)
                value = self.sample()
                self.assertIsNone(value['memory_total_bytes'])
                self.assertIsNone(value['memory_available_bytes'])

    def test_uptime_invalid(self):
        for raw in ('-1.0 0.0', 'NaN 0.0', '1e9 0.0', '1', '1.0 bad',
                    f'{MAX_VALUE + 1}.0 0.0', '9' * 257):
            with self.subTest(raw=raw):
                (self.proc / 'uptime').write_text(raw)
                self.assertIsNone(self.sample()['uptime_s'])

    def test_disk_invalid(self):
        for blocks, avail, size in ((0, 0, 1), (10, 11, 1), (10, -1, 1),
                                    (10, 1, 0), (MAX_VALUE, 1, 2)):
            value = collect('debian', self.proc,
                            lambda _: SimpleNamespace(f_blocks=blocks, f_bavail=avail, f_frsize=size))
            self.assertIsNone(value['root_total_bytes'])
            self.assertIsNone(value['root_available_bytes'])

    def test_oversize_input(self):
        (self.proc / 'meminfo').write_bytes(b'x' * 65537)
        self.assertIsNone(self.sample()['memory_total_bytes'])

    def test_decoder_fail_closed(self):
        good = self.sample()
        bad = [dict(good, version=True), dict(good, version=2), dict(good, scope='termux'),
               dict(good, uptime_s=True), dict(good, uptime_s=1.0), dict(good, uptime_s=-1),
               dict(good, uptime_s=MAX_VALUE + 1), dict(good, memory_total_bytes=None),
               dict(good, root_available_bytes=good['root_total_bytes'] + 1),
               dict(good, root_total_bytes=0), dict(good, health='healthy'),
               {k: v for k, v in good.items() if k != 'uptime_s'}]
        for value in bad:
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    decode(json.dumps(value).encode(), 'debian')
        for raw in (b'{"version":1,"version":1}', b'{}{}', b'\xff', b'x' * (MAX_BYTES + 1),
                    b'[' * 500 + b']' * 500):
            with self.assertRaises(ValueError):
                decode(raw, 'debian')

    def test_zero_and_unknown(self):
        value = self.sample()
        value.update(uptime_s=0, memory_total_bytes=None, memory_available_bytes=None,
                     root_available_bytes=0)
        self.assertEqual(decode(encode(value), 'debian'), value)

    def test_no_scope_inference(self):
        with self.assertRaises(ValueError):
            collect('unknown', self.proc, self.stat)
        with self.assertRaises(ValueError):
            decode(encode(self.sample()), 'termux')

    def test_cli_no_arbitrary_args_and_live_read(self):
        script = Path(__file__).with_name('status_snapshot.py')
        result = subprocess.run([sys.executable, '-I', str(script), 'debian'],
                                capture_output=True, timeout=5, check=True)
        value = decode(result.stdout, 'debian')
        self.assertIsNotNone(value['uptime_s'])
        self.assertEqual(result.stderr, b'')
        rejected = subprocess.run([sys.executable, '-I', str(script), 'debian', '/etc/passwd'],
                                  capture_output=True, timeout=5)
        self.assertNotEqual(rejected.returncode, 0)
        self.assertEqual(rejected.stdout, b'')


if __name__ == '__main__':
    unittest.main()
