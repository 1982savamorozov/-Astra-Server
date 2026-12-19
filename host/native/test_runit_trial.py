import json
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch
from runit_trial import select_interface, stage, statuses, wait_for


class TrialTests(unittest.TestCase):
    def test_select_unique(self):
        with patch('runit_trial.discover', side_effect=['10.1.2.3', '10.4.5.3']):
            self.assertEqual(select_interface('10.1.2.3', ['a', 'b']), ('a', 3))
        with patch('runit_trial.discover', return_value='10.1.2.3'):
            with self.assertRaises(ValueError):
                select_interface('10.1.2.3', ['a', 'b'])
        with patch('runit_trial.discover', side_effect=OSError):
            with self.assertRaises(ValueError):
                select_interface('10.1.2.3', ['a'])

    def test_isolated_stage(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d) / 'trial'
            svc = stage(root, '/usr', Path('/fixture/service.py'), {'fixture': True})
            self.assertTrue((svc / 'down').is_file())
            self.assertFalse((root / 'service/astra-backup').exists())
            self.assertEqual(json.loads((root / 'config.json').read_text()), {'watchdog': {'fixture': True}})
            self.assertEqual((root / 'config.json').stat().st_mode & 0o777, 0o600)
            for path in (svc / 'run', svc / 'log/run'):
                subprocess.run(['/bin/sh', '-n', str(path)], check=True)
            with self.assertRaises(FileExistsError):
                stage(root, '/usr', Path('/fixture/service.py'), {})

    def test_log(self):
        with tempfile.TemporaryDirectory() as d:
            log = Path(d) / 'current'
            self.assertEqual(statuses(log), [])
            log.write_text('timestamp {"worker":"watchdog","status":"SSH_AUTHENTICATED"}\ninvalid\n')
            self.assertEqual(statuses(log), ['SSH_AUTHENTICATED'])

    def test_deadline(self):
        wait_for(lambda: True, 1)
        with self.assertRaises(TimeoutError):
            wait_for(lambda: False, 0.01)


if __name__ == '__main__':
    unittest.main()
