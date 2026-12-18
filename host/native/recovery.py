"""Read-only SSH observation and durable reservation of recovery decisions."""
import base64
import errno
import ipaddress
import math
import os
from pathlib import Path
import re
import socket
import sqlite3
import stat
import subprocess
from contextlib import closing

from policy import Decision, Observation, WatchdogPolicy


class Budget:
    """One provisioned database per guest; private directory, trusted boot/time inputs.

    No launch occurs here. A True decision is a consumed reservation, not a
    reusable permit. Caller must serialize probe/dispatch and never replay it.
    """
    def __init__(self, path):
        self.path = Path(path).absolute()
        parent = self.path.parent.lstat()
        if not stat.S_ISDIR(parent.st_mode) or parent.st_uid != os.getuid() or parent.st_mode & 0o077:
            raise ValueError('PRIVATE_STATE_DIRECTORY_REQUIRED')

    def _connect(self):
        info = self.path.lstat()
        if not stat.S_ISREG(info.st_mode) or info.st_uid != os.getuid() or info.st_mode & 0o077:
            raise ValueError('PRIVATE_STATE_FILE_REQUIRED')
        return sqlite3.connect(self.path.as_uri() + '?mode=rw', uri=True, timeout=5)

    def initialize(self, boot):
        if not isinstance(boot, str) or not boot:
            raise ValueError('INVALID_BOOT_ID')
        fd = os.open(self.path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
        os.close(fd)
        with closing(self._connect()) as db, db:
            db.execute('CREATE TABLE budget (boot TEXT, failures INTEGER, attempts INTEGER, '
                       'last_attempt REAL, last_time REAL, address TEXT)')
            db.execute('INSERT INTO budget VALUES (?,0,0,NULL,NULL,NULL)', (boot,))

    def observe(self, observation, now, boot, address):
        if (not isinstance(boot, str) or not boot or not isinstance(observation, Observation)
                or not math.isfinite(now) or now < 0):
            raise ValueError('INVALID_OBSERVATION_CONTEXT')
        if observation is not Observation.DISCOVERY_FAILED and not address:
            raise ValueError('MISSING_ADDRESS')
        try:
            with closing(self._connect()) as db, db:
                db.execute('PRAGMA synchronous=FULL')
                db.execute('BEGIN IMMEDIATE')
                rows = db.execute('SELECT * FROM budget').fetchall()
                if len(rows) != 1:
                    raise ValueError('INVALID_BUDGET')
                old_boot, failures, attempts, last_attempt, last_time, old_address = rows[0]
                if (not isinstance(old_boot, str) or not old_boot or type(failures) is not int
                        or failures < 0 or type(attempts) is not int or not 0 <= attempts <= 3
                        or any(t is not None and (not math.isfinite(t) or t < 0)
                               for t in (last_attempt, last_time))
                        or (last_attempt is not None and (last_time is None or last_attempt > last_time))):
                    raise ValueError('INVALID_BUDGET')
                p = WatchdogPolicy()
                if old_boot != boot:
                    if observation is not Observation.AUTHENTICATED:
                        return Decision(observation, False)
                else:
                    p.failures, p.attempts = failures, attempts
                    p.last_attempt, p.last_time, p.address = last_attempt, last_time, old_address
                result = p.observe(observation, now, address)
                db.execute('UPDATE budget SET boot=?, failures=?, attempts=?, last_attempt=?, last_time=?, address=?',
                           (boot, p.failures, p.attempts, p.last_attempt, p.last_time, p.address))
                return result
        except sqlite3.Error as exc:
            raise ValueError('BUDGET_UNAVAILABLE') from exc


def _absolute(value):
    if (not isinstance(value, str) or not re.fullmatch(r'/[A-Za-z0-9_./-]+', value)
            or '..' in Path(value).parts or value.startswith('//') or value == '/dev/null'):
        raise ValueError('INVALID_PATH')
    return value


def ssh_argv(ssh, address, user, alias, identity, pins):
    ssh, identity, pins = map(_absolute, (ssh, identity, pins))
    ip = ipaddress.IPv4Address(address)
    if ip not in ipaddress.IPv4Network('10.0.0.0/8') or ip.packed[-1] in (0, 255):
        raise ValueError('INVALID_GUEST_ADDRESS')
    if not re.fullmatch(r'[A-Za-z_][A-Za-z0-9_-]*', user) or not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_.-]*', alias):
        raise ValueError('INVALID_SSH_IDENTITY')
    options = ['StrictHostKeyChecking=yes', 'HostKeyAlgorithms=ssh-ed25519', 'UpdateHostKeys=no',
               'GlobalKnownHostsFile=/dev/null', 'UserKnownHostsFile=' + pins, 'HostKeyAlias=' + alias,
               'VerifyHostKeyDNS=no', 'BatchMode=yes', 'IdentitiesOnly=yes', 'IdentityAgent=none',
               'PreferredAuthentications=publickey', 'PasswordAuthentication=no', 'KbdInteractiveAuthentication=no',
               'ForwardAgent=no', 'ForwardX11=no', 'ClearAllForwardings=yes', 'PermitLocalCommand=no',
               'ProxyCommand=none', 'ProxyJump=none', 'ControlMaster=no', 'ControlPath=none',
               'RequestTTY=no', 'ConnectionAttempts=1', 'ConnectTimeout=5', 'EscapeChar=none']
    return [ssh, '-F', '/dev/null', '-T', '-n', '-i', identity,
            *[item for opt in options for item in ('-o', opt)], user + '@' + str(ip), '/usr/bin/true']


def _validate_credentials(identity, pins, alias):
    for path in (identity, pins):
        info = Path(path).lstat()
        if not stat.S_ISREG(info.st_mode) or info.st_uid != os.getuid() or info.st_mode & 0o077:
            raise ValueError('PRIVATE_CREDENTIAL_FILE_REQUIRED')
    with open(pins, 'rb') as f:
        data = f.read(4097)
    if len(data) > 4096:
        raise ValueError('HOST_PIN_FILE_TOO_LARGE')
    fields = data.decode('ascii').split()
    if len(fields) != 3 or fields[:2] != [alias, 'ssh-ed25519'] or not re.fullmatch(r'[A-Za-z0-9+/]+={0,2}', fields[2]):
        raise ValueError('EXACT_HOST_PIN_REQUIRED')
    raw = base64.b64decode(fields[2], validate=True)
    if len(raw) != 51 or not raw.startswith(b'\x00\x00\x00\x0bssh-ed25519\x00\x00\x00\x20'):
        raise ValueError('INVALID_ED25519_PIN')


def observe_ssh(ssh, address, user, alias, identity, pins):
    """Only a successful pinned SSH command is authenticated; no health claim.

    Unambiguous TCP refusal/unreachable before SSH can feed recovery policy.
    Ambiguous timeout, SSH error or local config error never requests recovery.
    """
    argv = ssh_argv(ssh, address, user, alias, identity, pins)
    try:
        _validate_credentials(identity, pins, alias)
        if not os.access(ssh, os.X_OK):
            return Observation.AUTH_FAILED
    except (OSError, ValueError):
        return Observation.AUTH_FAILED
    try:
        with socket.create_connection((address, 22), timeout=3):
            pass
    except OSError as exc:
        return (Observation.UNREACHABLE if exc.errno in
                (errno.ECONNREFUSED, errno.EHOSTUNREACH, errno.ENETUNREACH) else Observation.AUTH_FAILED)
    try:
        result = subprocess.run(argv, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                                stderr=subprocess.DEVNULL, timeout=10, check=False)
        return Observation.AUTHENTICATED if result.returncode == 0 else Observation.AUTH_FAILED
    except (OSError, subprocess.TimeoutExpired):
        return Observation.AUTH_FAILED
