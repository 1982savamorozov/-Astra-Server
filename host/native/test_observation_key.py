import base64
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from observation_key import authorization, PERSISTENT_EDITOR, admin_argv, private, write_new


class KeyTests(unittest.TestCase):
    def setUp(self):
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.home = Path(t.name).resolve()
        self.ssh = self.home / '.ssh'
        self.ssh.mkdir(mode=0o700)
        self.auth = self.ssh / 'authorized_keys'
        self.original = b'# unchanged fixture\n'
        write_new(self.auth, self.original.decode())
        self.public = 'ssh-ed25519 ' + base64.b64encode(b'\x00\x00\x00\x0bssh-ed25519\x00\x00\x00\x20' + bytes(range(32))).decode() + ' astra-observation'
        self.line = authorization(self.public)

    def edit(self, action, line=None):
        return subprocess.run([sys.executable, '-c', PERSISTENT_EDITOR], input=json.dumps({'action': action, 'line': self.line if line is None else line}), text=True, capture_output=True, env={**os.environ, 'HOME': str(self.home)}, timeout=5)

    def test_exact_add_remove(self):
        self.assertEqual(self.edit('add').returncode, 0)
        self.assertEqual(self.auth.read_bytes(), self.original + self.line.encode() + b'\n')
        self.assertNotEqual(self.edit('add').returncode, 0)
        self.assertEqual(self.edit('remove').returncode, 0)
        self.assertEqual(self.edit('remove').returncode, 0)
        self.assertEqual(self.auth.read_bytes(), self.original)
        private(self.auth)

    def test_restrictions_required(self):
        self.assertNotEqual(self.edit('add', self.line.replace('restrict,', '')).returncode, 0)
        self.assertNotEqual(self.edit('add', self.line.replace('exit 126', 'exit 0')).returncode, 0)
        self.assertEqual(self.auth.read_bytes(), self.original)

    def test_altered_entry_not_reported_revoked(self):
        altered = self.line.replace('restrict,', '')
        self.auth.write_bytes(self.original + altered.encode() + b'\n')
        before = self.auth.read_bytes()
        self.assertNotEqual(self.edit('remove').returncode, 0)
        self.assertEqual(self.auth.read_bytes(), before)

    def test_record_no_overwrite(self):
        with self.assertRaises(FileExistsError):
            write_new(self.auth, 'new')
        self.assertEqual(self.auth.read_bytes(), self.original)
        self.auth.chmod(0o644)
        with self.assertRaises(ValueError):
            private(self.auth)

    def test_admin_transport(self):
        argv = admin_argv('/usr/bin/ssh', '10.1.2.3', 'fixture', 'pin', '/fixture/admin', '/fixture/pins')
        self.assertIn('BatchMode=no', argv)
        self.assertIn('StrictHostKeyChecking=yes', argv)
        self.assertIn('IdentityAgent=none', argv)
        self.assertNotIn('-n', argv)
        self.assertTrue(argv[-1].startswith('python3 -c '))


if __name__ == '__main__':
    unittest.main()
