import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import management
import backup
import service


class ManagementTest(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.root.chmod(0o700)

    def test_exact_commands(self):
        for scope in ('termux', 'debian'):
            for op in management.OPERATIONS:
                self.assertEqual((scope, op), management.parse_command(f'astra-manage-v1 {scope} {op}'))
        for command in ('', 'astra-status-v1', 'astra-manage-v1 debian stop-sshd',
                        'astra-manage-v1 debian services;id', 'astra-manage-v1 debian logs-backup /etc/passwd',
                        'astra-manage-v1 debian backup-run\n', 'astra-manage-v1 other services'):
            with self.assertRaises(ValueError):
                management.parse_command(command)

    def test_real_supervisor_subprocess_and_fixed_roles(self):
        # Disposable fake sv executable checks exact arguments; the subprocess is real.
        sv = self.root / 'sv'
        sv.write_text('#!/bin/sh\n[ "$1" = -w ] && [ "$2" = 5 ] || exit 9\n'
                      'case "$3" in status) printf "run: fixture: (pid 1) 1s\\n";; up|down|restart) exit 0;; *) exit 9;; esac\n')
        sv.chmod(0o700)
        services = {}
        for role in management.ROLES:
            p = self.root / ('astra-' + role)
            p.mkdir(mode=0o700)
            services[role] = str(p)
        c = {'sv': str(sv), 'services': services}
        self.assertEqual(['watchdog RUNNING', 'backup RUNNING'], management.execute(c, 'services'))
        self.assertEqual(['REQUEST_COMPLETED RUNNING'], management.execute(c, 'restart-backup'))
        with self.assertRaises(ValueError):
            management.execute(c, 'restart-ssh')

    def test_log_receipts_only_and_bounded_tail(self):
        log = self.root / 'current'
        good = json.dumps({'time': 100, 'worker': 'backup', 'status': 'BACKUP_OK'})
        wrong = json.dumps({'time': 101, 'worker': 'watchdog', 'status': 'SSH_AUTHENTICATED'})
        secret = json.dumps({'time': 102, 'worker': 'backup', 'status': 'secret'})
        log.write_text('secret=never-return\n' + wrong + '\n' + secret + '\n' +
                       ('timestamp ' + good + '\n') * 60 + good)
        log.chmod(0o600)
        result = management.log_tail({'logs': {'backup': str(log)}}, 'backup')
        self.assertEqual(['100 BACKUP_OK'] * 50, result)
        log.chmod(0o644)
        with self.assertRaises(ValueError):
            management.log_tail({'logs': {'backup': str(log)}}, 'backup')

    def test_actual_backup_and_staged_restore(self):
        # Existing writer and restore code run on disposable files. Only mount identity
        # preflight is stubbed here; real mount validation was accepted previously.
        source, root, parent = (self.root / x for x in ('source', 'backup', 'restore'))
        for p in (source, root, parent):
            p.mkdir(mode=0o700)
        (source / 'config').write_bytes(b'original')
        marker = root / '.astra-backup-root'
        marker.write_bytes(backup.MARKER)
        marker.chmod(0o600)
        receipt = backup.snapshot(source, root, ['config'], b'packages', b'services')
        (source / 'config').write_bytes(b'live changed')
        config = self.root / 'workers.json'
        config.write_text(json.dumps({'backup': {'state': str(self.root / 'state'), 'source': str(source),
            'root': str(root), 'mount': str(self.root), 'device': root.stat().st_dev, 'allowed': ['config'],
            'packages': '', 'services': ''}}))
        config.chmod(0o600)
        with patch.object(management.worker, 'preflight') as preflight:
            result = management.stage_latest({'worker_config': str(config), 'restore_parent': str(parent)})
            preflight.assert_called_once()
        token, name, stage = result.split()
        self.assertEqual('RESTORE_STAGED', token)
        self.assertEqual(receipt.path.name, name)
        self.assertEqual(b'original', (parent / stage / 'config').read_bytes())
        self.assertEqual(b'live changed', (source / 'config').read_bytes())

    def test_response_bound_and_controls(self):
        self.assertEqual(b'astra-manage-v1 termux services\nwatchdog UNKNOWN\nbackup UNKNOWN\n',
                         management.response('termux', 'services', ['watchdog UNKNOWN', 'backup UNKNOWN']))
        for lines in ([], ['x\ninjected'], ['x' * management.MAX_REPLY], ['\x1b']):
            with self.assertRaises(ValueError):
                management.response('termux', 'services', lines)

    def test_scope_and_backup_outcomes(self):
        config = self.root / 'management.json'
        config.write_text(json.dumps({'scope': 'termux', 'sv': '/unused/sv',
            'services': {'watchdog': '/unused/a', 'backup': '/unused/b'},
            'logs': {'watchdog': '/unused/c', 'backup': '/unused/d'},
            'worker_config': '/unused/worker', 'restore_parent': '/unused/restore'}))
        config.chmod(0o600)
        with self.assertRaises(ValueError):
            management.child(str(config), 'debian', 'services', str(self.root / 'reply'))
        with patch.object(service, 'load_config', return_value={}), patch.object(service, '_child', return_value=22) as backup_call:
            self.assertEqual(['NOT_DUE'], management.execute({'worker_config': 'fixture'}, 'backup-run'))
            backup_call.assert_called_once_with('backup', {})


if __name__ == '__main__':
    unittest.main()
