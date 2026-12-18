"""One disposable guest-local backup trial; never uses existing backup directories."""
import argparse
import json
import os
import re
import stat
from pathlib import Path
import subprocess
import sys
import tempfile

from backup import MARKER
from device_probe import mount_probe
from guest import stage_restore
from worker import Schedule


def trial_workspace(mount, workspace):
    """Accept only a new, empty, operator-owned private child of the mount."""
    mount, path = Path(mount), Path(workspace)
    if (path.parent != mount or not re.fullmatch(r'astra-stage-[A-Za-z0-9]{8}', path.name)
            or path.resolve(strict=True) != path or os.path.ismount(path)):
        raise ValueError('INVALID_TRIAL_WORKSPACE')
    info = path.lstat()
    if (not stat.S_ISDIR(info.st_mode) or info.st_uid != os.getuid()
            or stat.S_IMODE(info.st_mode) != 0o700 or info.st_dev != mount.stat().st_dev
            or any(path.iterdir())):
        raise ValueError('INVALID_TRIAL_WORKSPACE')
    return path


def trial(mount, expected, workspace=None):
    if mount_probe(mount, expected) != (True, True):
        print('MOUNT_PREFLIGHT=FAIL')
        return 1
    print('MOUNT_PREFLIGHT=PASS', flush=True)
    try:
        parent = mount if workspace is None else trial_workspace(mount, workspace)
    except (OSError, ValueError):
        print('WORKSPACE=FAIL')
        return 1
    try:
        disk = tempfile.TemporaryDirectory(prefix='astra-trial-', dir=parent)
    except OSError as exc:
        print('MOUNT_WRITE_ERRNO=' + str(exc.errno))
        print('MOUNT_WRITE=FAIL')
        return 1
    with disk as d, tempfile.TemporaryDirectory(prefix='astra-state-') as local:
        root, copies = Path(local).resolve(), Path(d)
        source, state = root / 'source', root / 'state'
        source.mkdir(mode=0o700)
        state.mkdir(mode=0o700)
        payload = b'Astra isolated backup fixture\n'
        (source / 'fixture').write_bytes(payload)
        marker = copies / '.astra-backup-root'
        marker.write_bytes(MARKER)
        marker.chmod(0o600)
        inventory = root / 'inventory'
        inventory.write_bytes(b'fixture only\n')
        inventory.chmod(0o600)
        Schedule(state).initialize()
        cfg = root / 'config.json'
        cfg.write_text(json.dumps({'backup': dict(state=str(state), source=str(source), root=str(copies), mount=mount, device=copies.stat().st_dev, allowed=['fixture'], packages=str(inventory), services=str(inventory))}))
        cfg.chmod(0o600)
        print('MOUNT_WRITE=PASS', flush=True)
        def run(expected_status):
            result = subprocess.run([sys.executable, '-E', '-s', str(Path(__file__).with_name('service.py')), 'once', 'backup', str(cfg)], capture_output=True, text=True, timeout=195)
            return result.returncode == 0 and json.loads(result.stdout)['status'] == expected_status
        if not run('BACKUP_OK'):
            print('BACKUP_CLI=FAIL')
            return 1
        print('BACKUP_CLI=PASS', flush=True)
        archives = list(copies.glob('astra-*'))
        if len(archives) != 1 or not run('NOT_DUE') or list(copies.glob('astra-*')) != archives:
            print('NO_DUPLICATE=FAIL')
            return 1
        print('NO_DUPLICATE=PASS', flush=True)
        restored = stage_restore(archives[0], root, ['fixture'])
        if (restored / 'fixture').read_bytes() != payload:
            print('RESTORE_CONTENT=FAIL')
            return 1
        print('RESTORE_CONTENT=PASS', flush=True)
    print('TRIAL_CLEANUP=PASS')
    return 0


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('mount')
    parser.add_argument('expected_source')
    parser.add_argument('--workspace')
    args = parser.parse_args()
    try:
        sys.exit(trial(args.mount, args.expected_source, args.workspace))
    except Exception:
        print('TRIAL=FAIL')
        sys.exit(1)
