import hashlib
import io
from pathlib import Path
import tarfile
import tempfile
import unittest
from guest import clock_decision, stage_restore


class GuestTests(unittest.TestCase):
    def test_clock_policy(self):
        now = 1800000000
        for epoch, expected in [('1800000005', 'CLOCK_OK'),
                                ('1799999994', 'CLOCK_ADJUST'),
                                ('1800000300', 'CLOCK_ADJUST'),
                                ('1800000301', 'CLOCK_MANUAL_REQUIRED')]:
            self.assertEqual(clock_decision('10.0.0.1', '10.0.0.1', '', epoch, now), expected)

    def test_clock_denied(self):
        for peer, gateway, command in [('10.0.0.2', '10.0.0.1', ''),
                                       ('bad', 'bad', ''),
                                       ('10.0.0.1', '10.0.0.1', 'date')]:
            self.assertEqual(clock_decision(peer, gateway, command, '1800000000', 1800000000), 'CLOCK_ACCESS_DENIED')
        for epoch in ['1800000000\n', '١٨٠٠٠٠٠٠٠٠', '0000000000', '4102444801', '1577836799']:
            self.assertEqual(clock_decision('10.0.0.1', '10.0.0.1', '', epoch, 1800000000), 'CLOCK_INPUT_REJECTED')

    def fixture(self, base, names=('etc/hostname',), link=False):
        snapshot = base / 'snapshot'
        snapshot.mkdir()
        parent = base / 'staging'
        parent.mkdir()
        with tarfile.open(snapshot / 'config.tar.gz', 'w:gz') as archive:
            for name in names:
                info = tarfile.TarInfo(name)
                if link:
                    info.type = tarfile.SYMTYPE
                    info.linkname = '/etc/shadow'
                    archive.addfile(info)
                else:
                    info.size = 4
                    archive.addfile(info, io.BytesIO(b'test'))
        for name in ['packages.txt', 'services.txt']:
            (snapshot / name).write_text('fixture\n')
        manifest = ''.join(hashlib.sha256((snapshot / name).read_bytes()).hexdigest() + '  ' + name + '\n'
                           for name in ['config.tar.gz', 'packages.txt', 'services.txt'])
        (snapshot / 'SHA256SUMS').write_text(manifest)
        return snapshot, parent

    def test_roundtrip(self):
        with tempfile.TemporaryDirectory() as d:
            s, p = self.fixture(Path(d))
            dest = stage_restore(s, p, ['etc/hostname'])
            self.assertEqual((dest / 'etc/hostname').read_bytes(), b'test')
            self.assertEqual((dest / 'etc/hostname').stat().st_mode & 0o777, 0o600)

    def test_corruption(self):
        with tempfile.TemporaryDirectory() as d:
            s, p = self.fixture(Path(d))
            (s / 'packages.txt').write_text('tampered')
            with self.assertRaises(ValueError):
                stage_restore(s, p, ['etc/hostname'])
            self.assertEqual(list(p.iterdir()), [])

    def test_reject_unsafe_members(self):
        for names, link in [(('../escape',), False), (('/etc/hostname',), False),
                            (('etc/hostname',), True), (('etc/hostname', 'etc/hostname'), False),
                            (('etc/other',), False)]:
            with self.subTest(names=names, link=link), tempfile.TemporaryDirectory() as d:
                s, p = self.fixture(Path(d), names, link)
                with self.assertRaises(ValueError):
                    stage_restore(s, p, ['etc/hostname'])
                self.assertEqual(list(p.iterdir()), [])

    def test_missing_and_size_limit(self):
        with tempfile.TemporaryDirectory() as d:
            s, p = self.fixture(Path(d))
            for allowed, limit in [(['etc/hostname', 'etc/hosts'], 1024), (['etc/hostname'], 3)]:
                with self.assertRaises(ValueError):
                    stage_restore(s, p, allowed, max_bytes=limit)
                self.assertEqual(list(p.iterdir()), [])

    def test_reject_manifest_extra_and_symlink(self):
        with tempfile.TemporaryDirectory() as d:
            s, p = self.fixture(Path(d))
            manifest = s / 'SHA256SUMS'
            original = manifest.read_text()
            manifest.write_text(original + original.splitlines()[0] + '\n')
            with self.assertRaises(ValueError):
                stage_restore(s, p, ['etc/hostname'])
            manifest.write_text(original)
            (s / 'packages.txt').rename(s / 'other')
            (s / 'packages.txt').symlink_to('other')
            with self.assertRaises((ValueError, OSError)):
                stage_restore(s, p, ['etc/hostname'])
            self.assertEqual(list(p.iterdir()), [])
