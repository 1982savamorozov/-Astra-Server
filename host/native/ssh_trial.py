"""Explicit, temporary observation-key trial. No service activation."""
import argparse
import base64
import datetime
import json
import os
from pathlib import Path
import shlex
import subprocess
import tempfile

GATE = 'case ${SSH_ORIGINAL_COMMAND-} in /usr/bin/true) exec /usr/bin/true;; *) exit 126;; esac'
EDITOR = r'''
import base64, json, os, re, stat, sys, tempfile
from pathlib import Path
p = Path.home() / '.ssh' / 'authorized_keys'
d = p.parent
req = json.load(sys.stdin)
line = req['line'].encode('ascii')
if not re.fullmatch(rb'restrict,expiry-time="[0-9]{14}Z",command="case \$\{SSH_ORIGINAL_COMMAND-\} in /usr/bin/true\) exec /usr/bin/true;; \*\) exit 126;; esac" ssh-ed25519 [A-Za-z0-9+/]+={0,2} astra-observation-trial', line):
    raise SystemExit(2)
for path, mode, kind in ((d, 0o700, stat.S_ISDIR), (p, 0o600, stat.S_ISREG)):
    info = path.lstat()
    if not kind(info.st_mode) or info.st_uid != os.getuid() or stat.S_IMODE(info.st_mode) != mode:
        raise SystemExit(2)
old = p.read_bytes()
if len(old) > 1024*1024 or (old and not old.endswith(b'\n')):
    raise SystemExit(2)
entry = line + b'\n'
if req['action'] == 'add':
    if line in old.splitlines() or line.split()[-2] in old:
        raise SystemExit(2)
    new = old + entry
elif req['action'] == 'remove':
    if entry not in old.splitlines(keepends=True):
        print('REMOVED_OR_ABSENT'); sys.exit(0)
    if old.splitlines(keepends=True).count(entry) != 1:
        raise SystemExit(2)
    new = b''.join(x for x in old.splitlines(keepends=True) if x != entry)
else:
    raise SystemExit(2)
fd, tmp = tempfile.mkstemp(prefix='.astra-auth-', dir=d)
try:
    with os.fdopen(fd, 'wb') as f:
        f.write(new); f.flush(); os.fsync(f.fileno())
    if p.read_bytes() != old:
        raise SystemExit(2)
    os.replace(tmp, p)
    fd = os.open(d, os.O_RDONLY | os.O_DIRECTORY)
    try: os.fsync(fd)
    finally: os.close(fd)
finally:
    if os.path.exists(tmp): os.unlink(tmp)
print('ADDED' if req['action'] == 'add' else 'REMOVED_OR_ABSENT')
'''


def key_blob(value):
    raw = base64.b64decode(value, validate=True)
    if len(raw) != 51 or not raw.startswith(b'\x00\x00\x00\x0bssh-ed25519\x00\x00\x00\x20'):
        raise ValueError('INVALID_KEY')
    return value


def pin_from_lookup(output, alias):
    rows = [r.split() for r in output.splitlines() if r.strip() and not r.lstrip().startswith('#')]
    # Other ordinary host-key algorithms are not ambiguous ED25519 pins.
    # Never discard marker records: in particular, a revocation must fail closed.
    if any(len(row) != 3 or row[0].startswith('@') for row in rows):
        raise ValueError('UNSUPPORTED_HOST_RECORD')
    matches = [row for row in rows if row[1] == 'ssh-ed25519']
    if len(matches) != 1:
        raise ValueError('UNIQUE_ED25519_PIN_REQUIRED')
    return f'{alias} ssh-ed25519 {key_blob(matches[0][2])}\n'


def line_for(public, expiry):
    fields = public.split()
    if len(fields) < 2 or fields[0] != 'ssh-ed25519':
        raise ValueError('INVALID_PUBLIC_KEY')
    return f'restrict,expiry-time="{expiry}",command="{GATE}" ssh-ed25519 {key_blob(fields[1])} astra-observation-trial'


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('address'); p.add_argument('user'); p.add_argument('alias')
    p.add_argument('admin_key'); p.add_argument('known_hosts')
    a = p.parse_args()
    import ipaddress, re
    if ipaddress.IPv4Address(a.address) not in ipaddress.IPv4Network('10.0.0.0/8') or not re.fullmatch(r'[A-Za-z_][A-Za-z0-9_-]*', a.user) or not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_.-]*', a.alias):
        raise ValueError('INVALID_TARGET')
    os.umask(0o077)
    result = subprocess.run(['ssh-keygen','-F',a.alias,'-f',a.known_hosts], capture_output=True, text=True, timeout=5, check=True)
    pin = pin_from_lookup(result.stdout, a.alias)
    print('TRUSTED_PIN=PASS', flush=True)
    with tempfile.TemporaryDirectory(prefix='astra-ssh-', dir=Path.home()/'.ssh') as d:
        d = Path(d)
        pins = d/'pins'; pins.write_text(pin)
        key, wrong = d/'key', d/'wrong'
        for path in (key, wrong):
            subprocess.run(['ssh-keygen','-q','-t','ed25519','-N','','-C','astra-trial','-f',str(path)], check=True, timeout=10)
        public = key.with_suffix('.pub').read_text()
        wrong_public = wrong.with_suffix('.pub').read_text().split()[1]
        wrong_pins = d/'wrong-pins'; wrong_pins.write_text(f'{a.alias} ssh-ed25519 {key_blob(wrong_public)}\n')
        expiry = (datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(hours=1)).strftime('%Y%m%d%H%M%SZ')
        line = line_for(public, expiry)
        target = a.user+'@'+a.address
        def ssh(identity, pinfile, batch=True):
            opts = ['StrictHostKeyChecking=yes','HostKeyAlgorithms=ssh-ed25519','UpdateHostKeys=no','GlobalKnownHostsFile=/dev/null','UserKnownHostsFile='+str(pinfile),'HostKeyAlias='+a.alias,'VerifyHostKeyDNS=no','IdentitiesOnly=yes','IdentityAgent=none','PreferredAuthentications=publickey','PasswordAuthentication=no','KbdInteractiveAuthentication=no','ForwardAgent=no','ForwardX11=no','ClearAllForwardings=yes','PermitLocalCommand=no','ProxyCommand=none','ProxyJump=none','ControlMaster=no','ControlPath=none','ConnectionAttempts=1','ConnectTimeout=5','EscapeChar=none','BatchMode='+('yes' if batch else 'no')]
            return ['ssh','-F','/dev/null','-i',str(identity),*[x for o in opts for x in ('-o',o)]]
        def edit(action):
            cmd=shlex.join(['python3','-c',EDITOR])
            r=subprocess.run(ssh(a.admin_key,pins,False)+['-T',target,cmd],input=json.dumps({'action':action,'line':line}),text=True,stdout=subprocess.PIPE,timeout=120)
            expected='ADDED' if action=='add' else 'REMOVED_OR_ABSENT'
            if r.returncode or r.stdout.strip()!=expected: raise RuntimeError('AUTHORIZATION_EDIT_FAILED')
        def test(name, args, expected, message=None):
            r=subprocess.run(args,stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=15,text=True)
            ok=r.returncode==expected and (message is None or message in r.stderr)
            print(name+'='+('PASS' if ok else 'FAIL'),flush=True)
            if not ok: raise RuntimeError('TRIAL_CHECK_FAILED')
        try:
            edit('add'); print('TEMPORARY_KEY_ADDED=PASS',flush=True)
            normal=ssh(key,pins)
            test('UNATTENDED',normal+['-T',target,'/usr/bin/true'],0)
            test('OTHER_COMMAND_DENIED',normal+['-T',target,'/usr/bin/false'],126)
            test('SHELL_DENIED',normal+['-T',target],126)
            test('SFTP_DENIED',normal+['-T','-s',target,'sftp'],126)
            test('WRONG_KEY_DENIED',ssh(wrong,pins)+['-T',target,'/usr/bin/true'],255,'Permission denied')
            test('WRONG_PIN_DENIED',ssh(key,wrong_pins)+['-T',target,'/usr/bin/true'],255,'Host key verification failed')
            # PTY allocation failure can still allow the fixed command to succeed.
            r=subprocess.run(normal+['-tt',target,'/usr/bin/true'],stdin=subprocess.DEVNULL,capture_output=True,text=True,timeout=15)
            if 'PTY allocation request failed' not in r.stderr: raise RuntimeError('PTY_DENIAL_NOT_VERIFIED')
            print('PTY_DENIED=PASS',flush=True)
            test('FORWARDING_DENIED',normal+['-W','127.0.0.1:22',target],255,'administratively prohibited')
        finally:
            edit('remove'); print('TEMPORARY_KEY_REMOVED=PASS',flush=True)
    print('SSH_TRIAL=PASS')


if __name__ == '__main__':
    try: main()
    except Exception as exc:
        print('SSH_TRIAL_ERROR=' + type(exc).__name__)
        print('SSH_TRIAL=FAIL')
        raise SystemExit(1)
