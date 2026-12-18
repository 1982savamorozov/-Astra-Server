"""Validate scoped OpenSSH auth receipts; never print raw logs or fingerprints."""
import base64
import hashlib
import re
import sys
from pathlib import Path
from fixture_authorization import line

AUTH = re.compile(rb'(Accepted|Failed) publickey(?:-hostbound-v00@openssh\.com)? for astra from [^\s]+ port [0-9]+ ssh2: ED25519 (SHA256:[A-Za-z0-9+/]{43})(?: \[preauth\])?')


def fingerprint(public: bytes) -> bytes:
    line(public)
    blob = base64.b64decode(public.split()[1], validate=True)
    return b'SHA256:' + base64.b64encode(hashlib.sha256(blob).digest()).rstrip(b'=')


def verify(before: bytes, connected: bytes, revoked: bytes, a: bytes, b: bytes) -> bool:
    if max(map(len, (before, connected, revoked))) > 131072:
        return False
    if not connected.startswith(before) or not revoked.startswith(connected):
        return False
    fp_a, fp_b = fingerprint(a), fingerprint(b)
    if fp_a == fp_b:
        return False
    def records(data):
        return [match.groups() for row in data.splitlines() if (match := AUTH.fullmatch(row))]
    first = records(connected[len(before):])
    final = records(revoked[len(connected):])
    if first != [(b'Accepted', fp_a), (b'Accepted', fp_b)]:
        return False
    return (len(final) >= 2 and final[-1] == (b'Accepted', fp_b)
            and all(record == (b'Failed', fp_a) for record in final[:-1]))


def read(path, limit):
    with Path(path).open('rb') as stream:
        value = stream.read(limit + 1)
    if len(value) > limit:
        raise ValueError('INPUT_TOO_LARGE')
    return value


if __name__ == '__main__':
    try:
        before, connected, revoked, a, b = sys.argv[1:]
        if not verify(read(before, 131072), read(connected, 131072), read(revoked, 131072), read(a, 256), read(b, 256)):
            raise ValueError('AUTH_RECEIPT_MISMATCH')
    except (ValueError, OSError):
        raise SystemExit('BOUND_SSH_AUTH_RECEIPT_REJECTED')
    print('BOUND_SSH_AUTH_RECEIPT_PASS')
