import pathlib
import shlex
import subprocess
import tempfile
import unittest
from supervisor import render


class SupervisorTests(unittest.TestCase):
    def plan(self, prefix='/opt/termux', state='/tmp/astra state', argv=None):
        return render(prefix, state, argv or ('/opt/bin/worker', 'a; echo BAD'),
                      ('/opt/bin/backup-loop',))

    def test_only_owned_services_and_disabled(self):
        files = self.plan()
        self.assertEqual(len(files), 8)
        for name in ('astra-watchdog', 'astra-backup'):
            self.assertEqual(files[f'service/{name}/down'], (0o600, ''))
            self.assertEqual(files[f'logs/{name}/config'], (0o600, 's1048576\nn5\n'))
            for path in ('run', 'log/run'):
                self.assertEqual(files[f'service/{name}/{path}'][0], 0o700)
        self.assertFalse(any('sshd' in name for name in files))

    def test_script_syntax(self):
        for mode, text in self.plan().values():
            if mode == 0o700:
                subprocess.run(['/bin/sh', '-n'], input=text, text=True, check=True)

    def test_worker_argument_literal_and_exit(self):
        with tempfile.TemporaryDirectory() as d:
            worker = pathlib.Path(d) / 'worker with space'
            worker.write_text('#!/bin/sh\nprintf "%s\\n" "$1"\nexit 23\n')
            worker.chmod(0o700)
            value = 'a; echo BAD $(echo BAD)'
            script = self.plan(argv=(str(worker), value))['service/astra-watchdog/run'][1]
            result = subprocess.run(['/bin/sh', '-c', script], capture_output=True, text=True)
            self.assertEqual(result.returncode, 23)
            self.assertEqual(result.stdout.strip(), value)

    def test_logger_requires_staged_config(self):
        with tempfile.TemporaryDirectory() as d:
            script = self.plan(prefix=d, state=d)['service/astra-watchdog/log/run'][1]
            result = subprocess.run(['/bin/sh', '-c', script], capture_output=True, text=True)
            self.assertNotEqual(result.returncode, 0)
            self.assertFalse((pathlib.Path(d) / 'logs').exists())

    def test_log_destination_quoted(self):
        script = self.plan()['service/astra-watchdog/log/run'][1]
        self.assertIn(shlex.quote('/tmp/astra state/logs/astra-watchdog'), script)

    def test_reject_unsafe_paths(self):
        for prefix, state in [('relative', '/tmp/state'), ('/opt/bad path', '/tmp/state'),
                              ('/opt/../bad', '/tmp/state'), ('/opt/bin', '/tmp/../state'),
                              ('/opt/bin', '/tmp/state\nBAD'), ('/opt/bin', '/')]:
            with self.subTest(prefix=prefix, state=state), self.assertRaises(ValueError):
                self.plan(prefix=prefix, state=state)

    def test_reject_invalid_worker(self):
        for argv in [(), ('relative',), ('/opt/../worker',), ('/opt/worker', 'bad\nline')]:
            with self.subTest(argv=argv), self.assertRaises(ValueError):
                render('/opt/termux', '/tmp/state', argv, ('/opt/backup-loop',))


if __name__ == '__main__':
    unittest.main()
