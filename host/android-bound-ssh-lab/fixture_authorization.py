"""Disposable integration fixture only: exact two-key authorization and one-key revoke."""
import base64
import re
import sys
from pathlib import Path

PREFIX = b'\x00\x00\x00\x0bssh-ed25519\x00\x00\x00\x20'
OPTIONS = b'restrict,command="/usr/local/bin/astra-fixture good" '


def line(raw: bytes) -> bytes:
    if not re.fullmatch(rb'ssh-ed25519 [A-Za-z0-9+/]{68}\n', raw):
        raise ValueError('INVALID_PUBLIC_KEY_LINE')
    blob = base64.b64decode(raw.split()[1], validate=True)
    if len(blob) != 51 or not blob.startswith(PREFIX):
        raise ValueError('INVALID_PUBLIC_KEY_BLOB')
    return OPTIONS + raw


def initial(a: bytes, b: bytes) -> bytes:
    first, second = line(a), line(b)
    if first == second:
        raise ValueError('DUPLICATE_IDENTITY')
    return first + second


def revoke(current: bytes, a: bytes, b: bytes) -> bytes:
    if current != initial(a, b):
        raise ValueError('UNEXPECTED_AUTHORIZED_KEYS_STATE')
    return line(b)


def bounded(path: str, limit: int) -> bytes:
    with Path(path).open('rb') as stream:
        data = stream.read(limit + 1)
    if len(data) > limit:
        raise ValueError('INPUT_TOO_LARGE')
    return data


if __name__ == '__main__':
    try:
        mode, a_path, b_path, *rest = sys.argv[1:]
        a, b = bounded(a_path, 256), bounded(b_path, 256)
        if mode == 'initial' and not rest:
            value = initial(a, b)
        elif mode == 'revoke' and len(rest) == 1:
            value = revoke(bounded(rest[0], 1024), a, b)
        else:
            raise ValueError('INVALID_ARGUMENTS')
        sys.stdout.buffer.write(value)
    except (ValueError, OSError):
        raise SystemExit('FIXTURE_AUTHORIZATION_REJECTED')
