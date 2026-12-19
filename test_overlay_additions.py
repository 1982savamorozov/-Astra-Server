import hashlib
import json
import shutil
import subprocess
import sys
from pathlib import Path
import tempfile
import unittest
from overlay_additions import prepare


class AdditionTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.base = Path(self.tmp.name).resolve()
        self.root = self.base / 'upstream'
        self.root.mkdir()
        self.source = self.base / 'source'
        self.source.write_bytes(b'fixture\n')
        self.spec = {'new/file': {'source': 'source', 'blob': hashlib.sha1(b'blob 8\0fixture\n').hexdigest()}}

    def test_prepared_without_writes(self):
        self.assertEqual(prepare(self.root, self.base, self.spec), {self.root / 'new/file': b'fixture\n'})
        self.assertFalse((self.root / 'new').exists())

    def test_wrong_blob(self):
        self.source.write_bytes(b'changed')
        with self.assertRaises(ValueError):
            prepare(self.root, self.base, self.spec)

    def test_existing_destination(self):
        (self.root / 'new').mkdir()
        (self.root / 'new/file').write_text('existing')
        with self.assertRaises(ValueError):
            prepare(self.root, self.base, self.spec)
        self.assertEqual((self.root / 'new/file').read_text(), 'existing')

    def test_symlink_parent(self):
        (self.root / 'new').symlink_to(self.base, target_is_directory=True)
        with self.assertRaises(ValueError):
            prepare(self.root, self.base, self.spec)

    def test_traversal(self):
        with self.assertRaises(ValueError):
            prepare(self.root, self.base, {'../escape': self.spec['new/file']})

    def test_full_overlay(self):
        for name in ('apply_personal.py', 'overlay_additions.py'):
            shutil.copyfile(Path(__file__).with_name(name), self.base / name)
        def git(*args):
            return subprocess.check_output(['git', '-C', str(self.root), *args], text=True)
        git('init', '-q')
        tracked = self.root / 'tracked'
        tracked.write_text('old\n')
        git('add', 'tracked')
        git('-c', 'user.name=Fixture', '-c', 'user.email=fixture@example.invalid', 'commit', '-qm', 'fixture')
        spec = dict(upstream=git('rev-parse', 'HEAD').strip(), files={'tracked': {
            'blob': git('hash-object', 'tracked').strip(), 'operations': [{'old': 'old', 'new': 'new'}]}}, additions=self.spec)
        def apply():
            (self.base / 'patches.json').write_text(json.dumps(spec))
            return subprocess.run([sys.executable, str(self.base / 'apply_personal.py'), str(self.root)], capture_output=True, text=True)
        self.source.write_bytes(b'wrong')
        self.assertNotEqual(apply().returncode, 0)
        self.assertEqual(tracked.read_text(), 'old\n')
        self.assertFalse((self.root / 'new').exists())
        self.source.write_bytes(b'fixture\n')
        self.assertEqual(apply().returncode, 0)
        self.assertEqual(tracked.read_text(), 'new\n')
        self.assertEqual((self.root / 'new/file').read_bytes(), b'fixture\n')
        git('add', '-N', '--', 'new/file')
        git('diff', '--check')
        self.assertIn('diff --git a/new/file b/new/file', git('diff'))


if __name__ == '__main__':
    unittest.main()
