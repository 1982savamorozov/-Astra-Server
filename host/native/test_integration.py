import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time
import unittest
from backup import MARKER
from guest import stage_restore
from service import run_bounded
from worker import Schedule


class IntegrationTests(unittest.TestCase):
    def test_descendant_does_not_survive_normal_exit(self):
        with tempfile.TemporaryDirectory() as d:
            marker = Path(d) / 'survived'
            ready = Path(d) / 'ready'
            payload = ('import time,pathlib; pathlib.Path(%r).touch(); '
                       'time.sleep(3); pathlib.Path(%r).touch()') % (str(ready), str(marker))
            launcher = ('import subprocess,sys,time,pathlib; subprocess.Popen([sys.executable,"-c",%r]);\n'
                        'while not pathlib.Path(%r).exists(): time.sleep(.02)') % (payload, str(ready))
            self.assertEqual(run_bounded([sys.executable, '-c', launcher], 10), 0)
            self.assertTrue(ready.exists())
            time.sleep(4)
            self.assertFalse(marker.exists(), 'descendant survived successful leader exit')

    def test_real_backup_cli_and_restore(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d).resolve()
            source, copies, state = (root / n for n in ('source', 'copies', 'state'))
            for path in (source, copies, state):
                path.mkdir(mode=0o700)
            (source / 'config').write_bytes(b'isolated fixture\n')
            marker = copies / '.astra-backup-root'
            marker.write_bytes(MARKER)
            marker.chmod(0o600)
            inventory = root / 'inventory'
            inventory.write_bytes(b'fixture inventory\n')
            inventory.chmod(0o600)
            Schedule(state).initialize()
            mount = copies
            while not os.path.ismount(mount):
                mount = mount.parent
            cfg = root / 'config.json'
            cfg.write_text(json.dumps({'backup': dict(state=str(state), source=str(source), root=str(copies), mount=str(mount), device=copies.stat().st_dev, allowed=['config'], packages=str(inventory), services=str(inventory))}))
            cfg.chmod(0o600)
            def run():
                result = subprocess.run([sys.executable, 'service.py', 'once', 'backup', str(cfg)], capture_output=True, text=True, timeout=30)
                self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
                return json.loads(result.stdout)['status']
            self.assertEqual(run(), 'BACKUP_OK')
            self.assertEqual(run(), 'NOT_DUE')
            archives = list(copies.glob('astra-*'))
            self.assertEqual(len(archives), 1)
            restored = stage_restore(archives[0], root, ['config'])
            self.assertEqual((restored / 'config').read_bytes(), b'isolated fixture\n')


if __name__ == '__main__':
    unittest.main()
