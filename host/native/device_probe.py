"""Read-only platform capability probe; no service, key or backup changes."""
import argparse
import os
from pathlib import Path
import shutil
import subprocess
import sys
import time
import uuid


def waitid_probe():
    if not all(hasattr(os, n) for n in ('waitid', 'P_PID', 'WEXITED', 'WNOHANG', 'WNOWAIT')):
        return False
    try:
        with subprocess.Popen([sys.executable, '-c', 'raise SystemExit(17)'],
                              stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                              stderr=subprocess.DEVNULL) as child:
            try:
                end = time.monotonic() + 5
                while time.monotonic() < end:
                    result = os.waitid(os.P_PID, child.pid, os.WEXITED | os.WNOHANG | os.WNOWAIT)
                    if result is not None:
                        return result.si_status == 17 and child.wait(timeout=1) == 17
                    time.sleep(0.05)
                return False
            finally:
                if child.returncode is None:
                    child.kill()
                    child.wait(timeout=1)
    except (OSError, ValueError, subprocess.SubprocessError):
        return False


def boot_probe():
    try:
        uuid.UUID(Path('/proc/sys/kernel/random/boot_id').read_text().strip())
        return True
    except (OSError, ValueError):
        return False


def mount_probe(path, expected):
    try:
        mount = Path(path)
        if not mount.is_absolute() or mount.resolve(strict=True) != mount or not os.path.ismount(mount):
            return False, False
        result = subprocess.run(['findmnt', '-rn', '-o', 'SOURCE', '--mountpoint', str(mount)],
                                capture_output=True, text=True, timeout=5, check=True)
        matched = result.stdout.splitlines() == [expected]
        # Same conservative maximum as the candidate preflight (448 MiB).
        return matched, matched and shutil.disk_usage(mount).free >= 448 * 1024 * 1024
    except (OSError, ValueError, subprocess.SubprocessError):
        return False, False


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('context', choices=('native', 'guest'))
    parser.add_argument('mount', nargs='?')
    parser.add_argument('source', nargs='?')
    args = parser.parse_args()
    if args.context == 'guest' and (not args.mount or not args.source):
        parser.error('guest requires expected mount and source')
    checks = {'PYTHON_311': sys.version_info >= (3, 11),
              'WAITID_WNOWAIT': waitid_probe(), 'BOOT_ID_READABLE': boot_probe()}
    if args.context == 'native':
        checks['SSH_PRESENT'] = shutil.which('ssh') is not None
        checks['RUNSV_PRESENT'] = shutil.which('runsv') is not None
    else:
        checks['MOUNT_MATCH'], checks['SPACE_PREFLIGHT'] = mount_probe(args.mount, args.source)
    print('CONTEXT=' + args.context)
    for key, passed in checks.items():
        print(key + '=' + ('PASS' if passed else 'FAIL'))
    return 0 if all(checks.values()) else 1


if __name__ == '__main__':
    raise SystemExit(main())
