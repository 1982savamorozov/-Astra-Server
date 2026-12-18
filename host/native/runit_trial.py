"""Disposable native watchdog trial; never uses the live service directory."""
import argparse
import ipaddress
import json
import os
from pathlib import Path
import shutil
import socket
import subprocess
import sys
import time

from avf import discover
from supervisor import render


def select_interface(address, interfaces):
    suffix = int(ipaddress.IPv4Address(address)) & 255
    matches = []
    for name in interfaces:
        try:
            if discover(name, suffix) == address:
                matches.append(name)
        except (OSError, ValueError):
            pass
    if len(matches) != 1:
        raise ValueError('UNIQUE_INTERFACE_REQUIRED')
    return matches[0], suffix


def stage(root, prefix, entry, config):
    root.mkdir(mode=0o700)
    cfg = root / 'config.json'
    cfg.write_text(json.dumps({'watchdog': config}))
    cfg.chmod(0o600)
    argv = [sys.executable, '-E', '-s', str(entry), 'run', 'watchdog', str(cfg)]
    for name, (mode, content) in render(prefix, str(root), argv, argv).items():
        if 'astra-watchdog' not in name.split('/'):
            continue
        path = root / name
        path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
        path.write_text(content)
        path.chmod(mode)
    return root / 'service/astra-watchdog'


def statuses(path):
    if not path.exists():
        return []
    result = []
    for line in path.read_text().splitlines():
        try:
            item = json.loads(line[line.index('{'):])
            if item.get('worker') == 'watchdog':
                result.append(item['status'])
        except (ValueError, KeyError, AttributeError):
            continue
    return result


def wait_for(check, seconds):
    end = time.monotonic() + seconds
    while time.monotonic() < end:
        if check():
            return
        time.sleep(0.2)
    raise TimeoutError('TRIAL_DEADLINE')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('address'); parser.add_argument('user'); parser.add_argument('alias')
    parser.add_argument('--interface')
    a = parser.parse_args()
    os.umask(0o077)
    prefix = os.environ['PREFIX']
    if not all(shutil.which(x) for x in ('runsv', 'sv', 'svlogd', 'ssh')):
        raise ValueError('REQUIRED_TOOLS_MISSING')
    names = [a.interface] if a.interface else [n for _, n in socket.if_nameindex()]
    interface, suffix = select_interface(a.address, names)
    print('DISCOVERY_MATCH=PASS', flush=True)
    source = Path(__file__).resolve().parent
    root = source / 'trial'
    identity = Path.home().resolve() / '.ssh/astra-observer'
    svc = stage(root, prefix, source / 'service.py', dict(interface=interface, suffix=suffix,
                ssh=shutil.which('ssh'), user=a.user, alias=a.alias,
                identity=str(identity / 'key'), pins=str(identity / 'pins')))
    log = root / 'logs/astra-watchdog/current'
    def sv(command):
        return subprocess.run(['sv', '-w', '12', command, str(svc)], capture_output=True, text=True, timeout=16)
    def require(command):
        r = sv(command)
        if r.returncode != 0:
            raise RuntimeError('SUPERVISOR_COMMAND_FAILED')
        return r.stdout
    def authenticated(count):
        rows = statuses(log)
        if any(s != 'SSH_AUTHENTICATED' for s in rows):
            raise RuntimeError('WATCHDOG_OBSERVATION_FAILED')
        return len(rows) >= count
    proc = subprocess.Popen(['runsv', str(svc)], stdin=subprocess.DEVNULL,
                            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                            start_new_session=True)
    try:
        wait_for(lambda: sv('status').stdout.startswith('down:'), 10)
        print('DISABLED_START=PASS', flush=True)
        require('start')
        wait_for(lambda: authenticated(1), 35)
        print('FIRST_AUTHENTICATED=PASS', flush=True)
        require('stop')
        if not require('status').startswith('down:'):
            raise RuntimeError('STOP_NOT_VERIFIED')
        print('STOP=PASS', flush=True)
        before = len(statuses(log))
        require('start')
        wait_for(lambda: authenticated(before + 1), 35)
        print('RESTART_AUTHENTICATED=PASS', flush=True)
        require('stop')
        print('LOG_STATUS=PASS', flush=True)
    finally:
        # Only the owned runsv is addressed. Preserve the trial on cleanup failure.
        try:
            if proc.poll() is None:
                sv('exit')
            if proc.wait(timeout=20) != 0:
                raise RuntimeError('SUPERVISOR_EXIT_FAILED')
            print('SUPERVISOR_EXIT=PASS', flush=True)
        except (OSError, RuntimeError, subprocess.SubprocessError):
            print('SUPERVISOR_EXIT=NOT_CONFIRMED', flush=True)
            raise
    print('RUNIT_TRIAL=PASS')


if __name__ == '__main__':
    try:
        main()
    except Exception as exc:
        print('RUNIT_ERROR=' + type(exc).__name__)
        print('RUNIT_TRIAL=FAIL')
        raise SystemExit(1)
