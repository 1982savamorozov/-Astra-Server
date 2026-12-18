import os
from pathlib import Path
import tempfile
import threading
from concurrent.futures import ThreadPoolExecutor
import unittest
from unittest.mock import patch
from guest import stage_restore
from backup import snapshot, run_scheduler, MARKER


class BackupTests(unittest.TestCase):
    def setUp(self):
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.base = Path(t.name)
        self.source = self.base / 'source'
        self.root = self.base / 'copies'
        self.source.mkdir(mode=0o700)
        self.root.mkdir(mode=0o700)
        (self.root / '.astra-backup-root').write_bytes(MARKER)
        (self.root / '.astra-backup-root').chmod(0o600)
        (self.source / 'etc').mkdir()
        self.file = self.source / 'etc' / 'config'
        self.file.write_bytes(b'one')
        self.allowed = ['etc/config']

    def take(self, **kw):
        return snapshot(self.source, self.root, self.allowed, b'packages\n', b'units\n', **kw)

    def managed(self):
        return sorted(self.root.glob('astra-*'))

    def test_roundtrip(self):
        result = self.take()
        self.assertFalse(result.rotation_deferred)
        out = stage_restore(result.path, self.base, self.allowed)
        self.assertEqual((out / 'etc/config').read_bytes(), b'one')
        self.assertEqual(result.path.stat().st_mode & 0o777, 0o700)
        self.assertTrue(all(f.stat().st_mode & 0o777 == 0o600 for f in result.path.iterdir()))

    def test_rotation(self):
        unmanaged = self.root / 'keep-me'
        unmanaged.mkdir()
        first = self.take(retain=2).path
        self.file.write_bytes(b'two')
        second = self.take(retain=2).path
        self.file.write_bytes(b'three')
        third = self.take(retain=2).path
        self.assertEqual(self.managed(), [second, third])
        self.assertFalse(first.exists())
        self.assertTrue(unmanaged.exists())

    def test_corrupt_old_preserved(self):
        old = self.take().path
        (old / 'packages.txt').write_bytes(b'bad')
        new = self.take(retain=1)
        self.assertTrue(new.rotation_deferred)
        self.assertTrue(old.exists())
        self.assertTrue(new.path.exists())

    def test_failure_does_not_rotate(self):
        old = self.take().path
        self.file.unlink()
        with self.assertRaises(OSError):
            self.take(retain=1)
        self.assertEqual(self.managed(), [old])
        self.assertFalse(list(self.root.glob('.pending-*')))

    def test_reject_links_and_budget(self):
        with self.assertRaises(ValueError):
            self.take(max_bytes=2)
        self.file.unlink()
        self.file.symlink_to('/etc/passwd')
        with self.assertRaises((ValueError, OSError)):
            self.take()
        self.assertFalse(self.managed())

    def test_private_root_and_marker(self):
        self.root.chmod(0o755)
        with self.assertRaises(ValueError):
            self.take()
        self.root.chmod(0o700)
        (self.root / '.astra-backup-root').unlink()
        with self.assertRaises((ValueError, OSError)):
            self.take()
        self.assertFalse(self.managed())

    def test_concurrent(self):
        with ThreadPoolExecutor(max_workers=4) as pool:
            results = list(pool.map(lambda _: self.take(retain=4), range(4)))
        self.assertEqual(len({r.path for r in results}), 4)
        self.assertEqual(len(self.managed()), 4)

    def test_parent_link_and_traversal(self):
        (self.source / 'link').symlink_to(self.source / 'etc', target_is_directory=True)
        for bad in ['link/config', '../outside', '/etc/passwd']:
            with self.subTest(bad=bad), self.assertRaises((ValueError, OSError)):
                snapshot(self.source, self.root, [bad], b'', b'')
        self.assertFalse(self.managed())

    def test_scheduler(self):
        stop = threading.Event()
        statuses, waits = [], []
        outcomes = iter([OSError('private'), self.take(), None])
        def job():
            result = next(outcomes)
            if isinstance(result, OSError):
                raise result
            return result
        def wait(seconds):
            waits.append(seconds)
            if len(waits) == 2:
                stop.set()
            return stop.is_set()
        with patch.object(stop, 'wait', side_effect=wait):
            run_scheduler(job, stop, statuses.append, interval=86400, retry=3600)
        self.assertEqual(statuses, ['BACKUP_FAILED', 'BACKUP_OK'])
        self.assertEqual(waits, [3600, 86400])


if __name__ == '__main__':
    unittest.main()
