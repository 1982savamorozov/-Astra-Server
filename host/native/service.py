"""Opt-in foreground workers and an inert supervisor plan; no recovery dispatch."""
import argparse
import json
import math
import os
from pathlib import Path
import signal
import stat
import subprocess
import sys
import time


CODES = {
    'watchdog': {10: 'SSH_AUTHENTICATED', 11: 'DISCOVERY_FAILED',
                 12: 'SSH_UNREACHABLE', 13: 'SSH_AUTH_FAILED'},
    'backup': {20: 'BACKUP_OK', 21: 'BACKUP_ROTATION_DEFERRED',
               22: 'NOT_DUE', 23: 'BUSY', 24: 'BACKUP_FAILED'},
}
DEADLINES = {'watchdog': 25, 'backup': 180}
POLL = {'watchdog': 60, 'backup': 300}
ENTRY = str(Path(__file__).resolve())


def _read_private(path, limit):
    path = Path(path).absolute()
    if path.resolve(strict=True) != path:
        raise OSError('NON_CANONICAL_PATH')
    parent = path.parent.stat()
    if parent.st_uid != os.getuid() or parent.st_mode & 0o077:
        raise ValueError('PRIVATE_PARENT_REQUIRED')
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    with os.fdopen(fd, 'rb') as stream:
        info = os.fstat(stream.fileno())
        if not stat.S_ISREG(info.st_mode) or info.st_uid != os.getuid() or info.st_mode & 0o077:
            raise ValueError('PRIVATE_FILE_REQUIRED')
        data = stream.read(limit + 1)
    if len(data) > limit:
        raise ValueError('FILE_TOO_LARGE')
    return data


def _unique(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError('DUPLICATE_KEY')
        result[key] = value
    return result


def load_config(path):
    data = json.loads(_read_private(path, 65536), object_pairs_hook=_unique)
    if not isinstance(data, dict):
        raise ValueError('INVALID_CONFIG')
    return data


def run_bounded(argv, timeout):
    if not math.isfinite(timeout) or timeout <= 0:
        raise ValueError('INVALID_TIMEOUT')
    # Keep the leader unreaped until group cleanup; its PID cannot be reused.
    if not all(hasattr(os, name) for name in ('waitid', 'P_PID', 'WEXITED', 'WNOHANG', 'WNOWAIT')):
        raise OSError('WAITID_REQUIRED')
    child = subprocess.Popen(argv, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                             stderr=subprocess.DEVNULL, start_new_session=True)
    completed = False
    try:
        deadline = time.monotonic() + timeout
        while True:
            if os.waitid(os.P_PID, child.pid, os.WEXITED | os.WNOHANG | os.WNOWAIT) is not None:
                completed = True
                break
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                break
            time.sleep(min(0.05, remaining))
    finally:
        # Also clean up descendants when the leader exited successfully.
        try:
            os.killpg(child.pid, signal.SIGKILL)
        except ProcessLookupError:
            pass
        child.wait(timeout=5)
    return child.returncode if completed else None


def plan(prefix, state, config):
    from supervisor import render
    config = str(Path(config).absolute())
    return render(prefix, state, [sys.executable, '-E', '-s', ENTRY, 'run', 'watchdog', config],
                  [sys.executable, '-E', '-s', ENTRY, 'run', 'backup', config])


def _section(config, role, keys):
    value = config.get(role)
    if not isinstance(value, dict) or set(value) != set(keys):
        raise ValueError('INVALID_WORKER_CONFIG')
    return value


def _child(role, config):
    if role == 'watchdog':
        from avf import discover
        from recovery import observe_ssh
        from policy import Observation
        c = _section(config, role, ('interface', 'suffix', 'ssh', 'user', 'alias', 'identity', 'pins'))
        try:
            address = discover(c['interface'], c['suffix'])
        except (OSError, ValueError):
            return 11
        status = observe_ssh(c['ssh'], address, c['user'], c['alias'], c['identity'], c['pins'])
        return {Observation.AUTHENTICATED: 10, Observation.UNREACHABLE: 12}.get(status, 13)
    from worker import Schedule, backup_tick
    c = _section(config, role, ('state', 'source', 'root', 'mount', 'device', 'allowed', 'packages', 'services'))
    if not isinstance(c['allowed'], list):
        raise ValueError('INVALID_ALLOWLIST')
    status = backup_tick(Schedule(c['state']), int(time.time()), c['source'], c['root'],
                         c['mount'], c['device'], c['allowed'],
                         _read_private(c['packages'], 1024 * 1024),
                         _read_private(c['services'], 1024 * 1024))
    return {value: key for key, value in CODES[role].items()}.get(status, 24)


def cycle(role, config):
    fallback = 'WATCHDOG_FAILED' if role == 'watchdog' else 'BACKUP_FAILED'
    try:
        code = run_bounded([sys.executable, '-E', '-s', ENTRY, 'child', role,
                            str(Path(config).absolute())], DEADLINES[role])
    except (OSError, ValueError):
        return fallback
    return 'OPERATION_TIMEOUT' if code is None else CODES[role].get(code, fallback)


def emit(role, status):
    if status not in set(CODES[role].values()) | {'OPERATION_TIMEOUT', 'WATCHDOG_FAILED', 'BACKUP_FAILED'}:
        raise ValueError('INVALID_STATUS')
    print(json.dumps({'time': int(time.time()), 'worker': role, 'status': status}), flush=True)


def _stop(signum, frame):
    raise SystemExit(128 + signum)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=('run', 'once', 'child', 'plan'))
    parser.add_argument('role', choices=('watchdog', 'backup', 'both'))
    parser.add_argument('config')
    parser.add_argument('--prefix')
    parser.add_argument('--state')
    args = parser.parse_args()
    if args.action == 'plan':
        if args.role != 'both' or not args.prefix or not args.state:
            parser.error('plan requires both, prefix and state')
        print(json.dumps(plan(args.prefix, args.state, args.config)))
        return 0
    if args.role == 'both':
        parser.error('select a worker')
    if args.action == 'child':
        try:
            return _child(args.role, load_config(args.config))
        except Exception:
            return 1
    signal.signal(signal.SIGTERM, _stop)
    signal.signal(signal.SIGINT, _stop)
    while True:
        status = cycle(args.role, args.config)
        emit(args.role, status)
        if args.action == 'once':
            return 0 if status in ('SSH_AUTHENTICATED', 'BACKUP_OK', 'BACKUP_ROTATION_DEFERRED', 'NOT_DUE') else 1
        time.sleep(POLL[args.role])


if __name__ == '__main__':
    raise SystemExit(main())
