"""Explicit persistent observation key provisioning and exact revocation."""
import argparse
import fcntl
import json
import os
from pathlib import Path
import shlex
import shutil
import stat
import subprocess

from recovery import observe_ssh, ssh_argv, _validate_credentials
from policy import Observation
from ssh_trial import EDITOR, GATE, key_blob, pin_from_lookup


# Reuse the device-tested editor; only the expiry and owned comment differ.
ANCHOR = 'restrict,expiry-time="[0-9]{14}Z",command='
if EDITOR.count(ANCHOR) != 1 or EDITOR.count('astra-observation-trial') != 1:
    raise RuntimeError('EDITOR_CONTRACT_CHANGED')
PERSISTENT_EDITOR = EDITOR.replace(ANCHOR, 'restrict,command=').replace(
    'astra-observation-trial', 'astra-observation')
ABSENT = "        print('REMOVED_OR_ABSENT'); sys.exit(0)"
REMOVED = "    new = b''.join(x for x in old.splitlines(keepends=True) if x != entry)"
if PERSISTENT_EDITOR.count(ABSENT) != 1 or PERSISTENT_EDITOR.count(REMOVED) != 1:
    raise RuntimeError('EDITOR_CONTRACT_CHANGED')
PERSISTENT_EDITOR = PERSISTENT_EDITOR.replace(ABSENT,
    "        if line.split()[-2] in old: raise SystemExit(2)\n" + ABSENT).replace(REMOVED,
    REMOVED + "\n    if line.split()[-2] in new: raise SystemExit(2)")


def private(path, directory=False):
    info = path.lstat()
    if (path.resolve(strict=True) != path or info.st_uid != os.getuid()
            or not (stat.S_ISDIR if directory else stat.S_ISREG)(info.st_mode)
            or stat.S_IMODE(info.st_mode) != (0o700 if directory else 0o600)):
        raise ValueError('PRIVATE_PATH_REQUIRED')


def authorization(public):
    fields = public.split()
    if len(fields) != 3 or fields[0] != 'ssh-ed25519' or fields[2] != 'astra-observation':
        raise ValueError('INVALID_PUBLIC_KEY')
    return f'restrict,command="{GATE}" ssh-ed25519 {key_blob(fields[1])} astra-observation'


def write_new(path, value):
    with os.fdopen(os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600), 'w') as stream:
        stream.write(value)
        stream.flush()
        os.fsync(stream.fileno())


def admin_argv(ssh, address, user, alias, identity, pins):
    argv = ssh_argv(ssh, address, user, alias, identity, pins)
    argv.remove('-n')
    argv[argv.index('BatchMode=yes')] = 'BatchMode=no'
    argv[-1] = shlex.join(['python3', '-c', PERSISTENT_EDITOR])
    return argv


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=('install', 'check', 'revoke'))
    parser.add_argument('address'); parser.add_argument('user'); parser.add_argument('alias')
    parser.add_argument('admin_key'); parser.add_argument('known_hosts')
    a = parser.parse_args()
    os.umask(0o077)
    ssh, keygen = shutil.which('ssh'), shutil.which('ssh-keygen')
    if not ssh or not keygen:
        raise ValueError('OPENSSH_REQUIRED')
    home = Path.home().resolve() / '.ssh'
    private(home, True)
    root = home / 'astra-observer'
    key, public, pins, record, target = (root / n for n in ('key', 'key.pub', 'pins', 'authorization', 'target.json'))
    # Validate all target arguments before creating any files.
    ssh_argv(ssh, a.address, a.user, a.alias, str(key), str(pins))
    lookup = subprocess.run([keygen, '-F', a.alias, '-f', a.known_hosts], capture_output=True, text=True, timeout=5, check=True)
    pin = pin_from_lookup(lookup.stdout, a.alias)
    if a.action == 'install':
        root.mkdir(mode=0o700)  # Existing state is never overwritten.
    private(root, True)
    fd = os.open(root, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        if a.action == 'install':
            subprocess.run([keygen, '-q', '-t', 'ed25519', '-N', '', '-C', 'astra-observation', '-f', str(key)], check=True, timeout=10)
            public.chmod(0o600)
            write_new(pins, pin)
            write_new(record, authorization(public.read_text()))
            write_new(target, json.dumps({'user': a.user, 'alias': a.alias}, sort_keys=True))
            os.fsync(fd)  # Persist exact rollback record before remote modification.
            parent_fd = os.open(home, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
            try:
                os.fsync(parent_fd)
            finally:
                os.close(parent_fd)
        for path in (public, pins, record, target):
            private(path)
        line = record.read_text()
        if (pins.read_text() != pin or line != authorization(public.read_text())
                or json.loads(target.read_text()) != {'user': a.user, 'alias': a.alias}):
            raise ValueError('LOCAL_STATE_MISMATCH')
        if a.action != 'revoke':
            private(key)
            _validate_credentials(str(key), str(pins), a.alias)
        def edit(action):
            r = subprocess.run(admin_argv(ssh, a.address, a.user, a.alias, a.admin_key, str(pins)), input=json.dumps({'action': action, 'line': line}), text=True, stdout=subprocess.PIPE, timeout=120)
            if r.returncode or r.stdout.strip() != ('ADDED' if action == 'add' else 'REMOVED_OR_ABSENT'):
                raise RuntimeError('AUTHORIZATION_EDIT_FAILED')
        def check():
            result = observe_ssh(ssh, a.address, a.user, a.alias, str(key), str(pins))
            print('OBSERVATION=' + result.value, flush=True)
            if result is not Observation.AUTHENTICATED:
                raise RuntimeError('OBSERVATION_FAILED')
        if a.action == 'revoke':
            edit('remove')
            print('EXACT_KEY_REVOKED=PASS')
        elif a.action == 'check':
            check()
        else:
            try:
                edit('add')
                print('RESTRICTED_KEY_ADDED=PASS', flush=True)
                check()
            except BaseException:
                # Preserve local record even if removal fails or the connection is lost.
                try:
                    edit('remove')
                    print('ROLLBACK=PASS', flush=True)
                except BaseException:
                    print('ROLLBACK=NOT_CONFIRMED', flush=True)
                raise
            print('OBSERVATION_KEY_INSTALLED=PASS')
    finally:
        os.close(fd)


if __name__ == '__main__':
    try:
        main()
    except Exception as exc:
        print('OBSERVATION_KEY_ERROR=' + type(exc).__name__)
        print('OBSERVATION_KEY=FAIL')
        raise SystemExit(1)
