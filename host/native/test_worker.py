import os
import subprocess
import sys
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from worker import Schedule, preflight, backup_tick


class WorkerTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.s = Schedule(self.root)
        self.s.initialize()

    def test_persistent_success_and_retry(self):
        calls = []
        job = lambda: calls.append(1) or 'BACKUP_OK'
        self.assertEqual(self.s.tick(100, job), 'BACKUP_OK')
        self.assertEqual(Schedule(self.root).tick(86499, job), 'NOT_DUE')
        self.assertEqual(Schedule(self.root).tick(86500, job), 'BACKUP_OK')
        self.assertEqual(len(calls), 2)
        self.assertEqual(self.s.tick(172900, lambda: 'BACKUP_FAILED'), 'BACKUP_FAILED')
        self.assertEqual(self.s.tick(176499, job), 'NOT_DUE')
        self.assertEqual(self.s.tick(176500, job), 'BACKUP_OK')

    def test_reservation_survives_aborted_job(self):
        def crash():
            raise KeyboardInterrupt
        with self.assertRaises(KeyboardInterrupt):
            self.s.tick(100, crash)
        self.assertEqual(Schedule(self.root).tick(101, lambda: self.fail()), 'NOT_DUE')
        self.assertEqual(self.s.tick(3700, lambda: 'BACKUP_OK'), 'BACKUP_OK')

    def test_lock(self):
        def job():
            self.assertEqual(Schedule(self.root).tick(100, lambda: self.fail()), 'BUSY')
            return 'BACKUP_OK'
        self.assertEqual(self.s.tick(100, job), 'BACKUP_OK')

    def test_rollback_and_missing_state(self):
        self.s.tick(100, lambda: 'BACKUP_OK')
        with self.assertRaises(ValueError):
            self.s.tick(99, lambda: self.fail())
        (self.root / 'schedule.db').unlink()
        with self.assertRaises(OSError):
            self.s.tick(101, lambda: self.fail())

    def test_explicit_init_and_private_state(self):
        with self.assertRaises(FileExistsError):
            self.s.initialize()
        (self.root / 'schedule.db').chmod(0o644)
        with self.assertRaises(ValueError):
            self.s.tick(100, lambda: self.fail())

    def test_unknown_status(self):
        self.assertEqual(self.s.tick(100, lambda: 'unexpected'), 'BACKUP_FAILED')
        self.assertEqual(self.s.tick(101, lambda: self.fail()), 'NOT_DUE')

    def test_space_preflight(self):
        dev = self.root.stat().st_dev
        # mount predicate mocked: no actual mounted device in fixture.
        with patch('worker.os.path.ismount', return_value=True):
            preflight(self.root, self.root, dev, 1024, 0)
            with self.assertRaises(ValueError):
                preflight(self.root, self.root, dev + 1, 1024, 0)
            with self.assertRaises(ValueError):
                preflight(self.root, self.root, dev, 1024, 10**30)
        with patch('worker.os.path.ismount', return_value=False), self.assertRaises(ValueError):
            preflight(self.root, self.root, dev, 1024, 0)

    def test_process_exit_reservation(self):
        code = "import os,sys; from worker import Schedule; Schedule(sys.argv[1]).tick(100, lambda: os._exit(17))"
        result = subprocess.run([sys.executable, '-c', code, str(self.root)], timeout=5)
        self.assertEqual(result.returncode, 17)
        self.assertEqual(self.s.tick(101, lambda: self.fail()), 'NOT_DUE')

    def test_backup_integration(self):
        from backup import MARKER
        from guest import stage_restore
        source, copies = self.root / 'source', self.root / 'copies'
        source.mkdir(mode=0o700)
        copies.mkdir(mode=0o700)
        (source / 'config').write_bytes(b'fixture')
        marker = copies / '.astra-backup-root'
        marker.write_bytes(MARKER)
        marker.chmod(0o600)
        def tick(t, device):
            return backup_tick(self.s, t, source, copies, copies, device,
                               ['config'], b'', b'', max_bytes=1024, reserve=0)
        with patch('worker.os.path.ismount', return_value=True):
            dev = copies.stat().st_dev
            self.assertEqual(tick(100, dev + 1), 'BACKUP_FAILED')
            self.assertEqual(tick(101, dev), 'NOT_DUE')
            self.assertEqual(tick(3700, dev), 'BACKUP_OK')
            self.assertEqual(tick(3701, dev), 'NOT_DUE')
        archives = list(copies.glob('astra-*'))
        self.assertEqual(len(archives), 1)
        restored = stage_restore(archives[0], self.root, ['config'])
        self.assertEqual((restored / 'config').read_bytes(), b'fixture')

    def test_separate_state(self):
        with self.assertRaises(ValueError):
            backup_tick(self.s, 100, self.root, self.root, self.root,
                        self.root.stat().st_dev, ['config'], b'', b'')

    def test_outside_mount(self):
        child = self.root / 'mount'
        child.mkdir()
        with patch('worker.os.path.ismount', return_value=True), self.assertRaises(ValueError):
            preflight(self.root, child, child.stat().st_dev, 1024, 0)


if __name__ == '__main__':
    unittest.main()
