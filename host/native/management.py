"""Restricted management endpoint. Install only with a separately authorized key.

The SSH forced command supplies one trusted private config path. Remote input
selects a fixed operation, never a path, executable, shell fragment or argument.
Restore is staging only; existing live data is never overwritten.
"""
import contextlib
import fcntl
import json
import os
from pathlib import Path
import re
import stat
import subprocess
import sys
import tempfile

import backup
import guest
import service
import worker

ROLES = ('watchdog', 'backup')
OPERATIONS = frozenset(('services', 'backup-run', 'restore-stage') +
                       tuple(f'{action}-{role}' for action in ('start', 'stop', 'restart', 'logs') for role in ROLES))
COMMAND = re.compile(r'astra-manage-v1 (termux|debian) ([a-z-]{1,32})')
MAX_REPLY = 16384
DEADLINE = 190
ENTRY = str(Path(__file__).resolve())
STATUS_CODES = {r: set(service.CODES[r].values()) |
                {'OPERATION_TIMEOUT', 'WATCHDOG_FAILED', 'BACKUP_FAILED'} for r in ROLES}


def parse_command(raw):
    match = COMMAND.fullmatch(raw) if isinstance(raw, str) and len(raw) <= 80 else None
    if not match or match[2] not in OPERATIONS:
        raise ValueError('DENIED_COMMAND')
    return match[1], match[2]


def canonical(value, kind):
    if not isinstance(value, str) or not value.startswith('/') or any(ord(c) < 32 or ord(c) == 127 for c in value):
        raise ValueError('INVALID_PATH')
    p = Path(value)
    if str(p) != value or p.resolve(strict=True) != p or not kind(p.lstat().st_mode):
        raise ValueError('INVALID_PATH')
    return p


def private_dir(value):
    p = canonical(value, stat.S_ISDIR)
    backup._private(p.lstat(), stat.S_ISDIR)
    return p


def load_policy(path):
    c = service.load_config(path)
    if set(c) != {'scope', 'sv', 'services', 'logs', 'worker_config', 'restore_parent'} or c['scope'] not in ('termux', 'debian'):
        raise ValueError('INVALID_MANAGEMENT_POLICY')
    for key in ('services', 'logs'):
        if not isinstance(c[key], dict) or set(c[key]) != set(ROLES):
            raise ValueError('INVALID_MANAGEMENT_POLICY')
    return c


def service_path(c, role):
    p = canonical(c['services'][role], stat.S_ISDIR)
    # Only the existing Astra workers, never a caller-selected unit.
    if p.name != 'astra-' + role or p.stat().st_uid != os.getuid() or p.stat().st_mode & 0o022:
        raise ValueError('INVALID_SERVICE_DIRECTORY')
    return p


def sv(c, role, action):
    executable = canonical(c['sv'], stat.S_ISREG)
    if executable.name != 'sv' or not os.access(executable, os.X_OK) or executable.stat().st_mode & 0o022:
        raise ValueError('INVALID_SUPERVISOR')
    target = service_path(c, role)
    # Parent service.run_bounded owns the process group and kills descendants on expiry.
    # No shell; read at most 1025 bytes from the known supervisor.
    argv = [str(executable), '-w', '5', action, str(target)]
    with subprocess.Popen(argv, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                          stderr=subprocess.DEVNULL) as child:
        data = child.stdout.read(1025)
        if len(data) > 1024:
            child.kill()
            child.wait()
            raise ValueError('SUPERVISOR_OUTPUT_LIMIT')
        code = child.wait()
    return code, data


def service_state(c, role):
    try:
        code, data = sv(c, role, 'status')
        if code == 0 and data.startswith(b'run: '):
            return 'RUNNING'
        if code in (0, 1) and data.startswith(b'down: '):
            return 'STOPPED'
    except (OSError, ValueError):
        pass
    return 'UNKNOWN'


def log_tail(c, role):
    # Only sanitized structured worker receipts, not arbitrary application logs.
    p = canonical(c['logs'][role], stat.S_ISREG)
    fd = os.open(p, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    with os.fdopen(fd, 'rb') as stream:
        info = os.fstat(stream.fileno())
        backup._private(info, stat.S_ISREG)
        start = max(0, info.st_size - 8192)
        stream.seek(start)
        raw = stream.read(8192)
    rows = raw.split(b'\n')
    if start:
        rows = rows[1:]
    # A concurrently written incomplete final line is not a receipt.
    rows = rows[:-1]
    result = []
    for row in rows:
        try:
            brace = row.index(b'{')
            value = json.loads(row[brace:].decode('ascii'), object_pairs_hook=service._unique)
            if (not isinstance(value, dict) or set(value) != {'time', 'worker', 'status'} or
                    type(value['time']) is not int or not 0 <= value['time'] <= 9999999999 or
                    value['worker'] != role or not isinstance(value['status'], str) or
                    value['status'] not in STATUS_CODES[role]):
                continue
            result.append(f"{value['time']} {value['status']}")
        except (ValueError, UnicodeError, TypeError):
            continue
    return result[-50:] or ['NO_RECEIPTS']


def stage_latest(c):
    settings = service.load_config(c['worker_config'])
    b = service._section(settings, 'backup', ('state', 'source', 'root', 'mount', 'device', 'allowed', 'packages', 'services'))
    root = private_dir(b['root'])
    parent = private_dir(c['restore_parent'])
    source = canonical(b['source'], stat.S_ISDIR)
    if any(parent.is_relative_to(p) or p.is_relative_to(parent) for p in (root, source)):
        raise ValueError('RESTORE_PARENT_NOT_SEPARATE')
    worker.preflight(root, b['mount'], b['device'], backup.LIMIT)
    if not isinstance(b['allowed'], list):
        raise ValueError('INVALID_ALLOWLIST')
    with backup._directory(root) as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        marker = root / '.astra-backup-root'
        if service._read_private(marker, len(backup.MARKER)) != backup.MARKER:
            raise ValueError('UNPROVISIONED_BACKUP_ROOT')
        candidates = sorted(p for p in root.iterdir() if backup.NAME.fullmatch(p.name))
        if not candidates or len(candidates) > 365:
            raise ValueError('NO_BOUNDED_SNAPSHOT_SET')
        snapshot = candidates[-1]
        backup._private(snapshot.lstat(), stat.S_ISDIR)
        if {p.name for p in snapshot.iterdir()} != set(guest.PAYLOADS) | {'SHA256SUMS'}:
            raise ValueError('UNRECOGNIZED_SNAPSHOT')
        for child in snapshot.iterdir():
            backup._private(child.lstat(), stat.S_ISREG)
        staged = guest.stage_restore(snapshot, parent, b['allowed'])
        return f'RESTORE_STAGED {snapshot.name} {staged.name}'


def execute(c, operation):
    if operation == 'services':
        return [f'{role} {service_state(c, role)}' for role in ROLES]
    if operation == 'backup-run':
        # Reuse the actual persistent schedule/mount/space preflight and snapshot writer.
        code = service._child('backup', service.load_config(c['worker_config']))
        return [service.CODES['backup'].get(code, 'BACKUP_FAILED')]
    if operation == 'restore-stage':
        return [stage_latest(c)]
    action, role = operation.split('-', 1)
    if role not in ROLES:
        raise ValueError('DENIED_COMMAND')
    if action == 'logs':
        return log_tail(c, role)
    verb = {'start': 'up', 'stop': 'down', 'restart': 'restart'}[action]
    code, _ = sv(c, role, verb)
    return [('REQUEST_COMPLETED ' if code == 0 else 'REQUEST_FAILED ') + service_state(c, role)]


def response(scope, operation, lines):
    if not lines or any(not isinstance(line, str) or not line or
                        any(ord(ch) < 32 or ord(ch) > 126 for ch in line) for line in lines):
        raise ValueError('INVALID_REPLY')
    raw = ('astra-manage-v1 ' + scope + ' ' + operation + '\n' + '\n'.join(lines) + '\n').encode('ascii')
    if len(raw) > MAX_REPLY:
        raise ValueError('REPLY_LIMIT')
    return raw


def child(config, scope, operation, output):
    policy = load_policy(config)
    if policy['scope'] != scope or operation not in OPERATIONS:
        raise ValueError('SCOPE_MISMATCH')
    raw = response(scope, operation, execute(policy, operation))
    with open(output, 'xb') as stream:
        stream.write(raw)
    return 0


def main():
    os.umask(0o077)
    if len(sys.argv) == 6 and sys.argv[1] == '--child':
        return child(*sys.argv[2:])
    if len(sys.argv) != 2:
        return 2
    config = sys.argv[1]
    scope, operation = parse_command(os.environ.get('SSH_ORIGINAL_COMMAND', ''))
    if load_policy(config)['scope'] != scope:
        return 2
    with tempfile.TemporaryDirectory(prefix='astra-management-') as tmp:
        output = str(Path(tmp) / 'receipt')
        timeout = DEADLINE if operation in ('backup-run', 'restore-stage') else 20
        code = service.run_bounded([sys.executable, '-E', '-s', ENTRY, '--child',
                                    config, scope, operation, output], timeout)
        if code != 0:
            # Unknown outcome, not a successful receipt. Caller must not auto-retry a mutation.
            return 1
        with open(output, 'rb') as stream:
            raw = stream.read(MAX_REPLY + 1)
        if not raw or len(raw) > MAX_REPLY:
            return 1
        sys.stdout.buffer.write(raw)
    return 0


if __name__ == '__main__':
    try:
        raise SystemExit(main())
    except Exception:
        # Never disclose paths, configuration or raw exception messages over SSH.
        raise SystemExit(1)
