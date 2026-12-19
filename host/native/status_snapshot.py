"""Bounded local Linux metrics, not identity, connectivity, or service health."""
import json
import os
from pathlib import Path
import re
import sys

MAX_BYTES = 1024
MAX_VALUE = (1 << 63) - 1
SCOPES = {'termux', 'debian'}
PAIRS = (('memory_total_bytes', 'memory_available_bytes'),
         ('root_total_bytes', 'root_available_bytes'))
FIELDS = {'version', 'scope', 'uptime_s', *(key for pair in PAIRS for key in pair)}


def _read(path, limit):
    with path.open('rb') as stream:
        raw = stream.read(limit + 1)
    if len(raw) > limit:
        raise ValueError('METRIC_TOO_LARGE')
    return raw.decode('ascii')


def _integer(value):
    return type(value) is int and 0 <= value <= MAX_VALUE


def _pair(total, available):
    if _integer(total) and _integer(available) and 0 < total and available <= total:
        return total, available
    return None, None


def _memory(proc):
    values = {}
    for line in _read(proc / 'meminfo', 65536).splitlines():
        key, sep, rest = line.partition(':')
        if key not in ('MemTotal', 'MemAvailable'):
            continue
        match = re.fullmatch(r'\s*([0-9]{1,19}) kB\s*', rest)
        if not sep or not match or key in values:
            raise ValueError('INVALID_MEMORY')
        values[key] = int(match[1]) * 1024
    return _pair(values.get('MemTotal'), values.get('MemAvailable'))


def _uptime(proc):
    match = re.fullmatch(r'([0-9]{1,19})(?:\.[0-9]+)?\s+[0-9]+(?:\.[0-9]+)?\s*',
                         _read(proc / 'uptime', 256))
    if not match:
        return None
    value = int(match[1])
    return value if _integer(value) else None


def _storage(statvfs):
    info = statvfs('/')
    return _pair(info.f_blocks * info.f_frsize, info.f_bavail * info.f_frsize)


def _optional(read, fallback):
    try:
        return read()
    except (OSError, ValueError, OverflowError):
        return fallback


def collect(scope, proc=Path('/proc'), statvfs=os.statvfs):
    if scope not in SCOPES:
        raise ValueError('INVALID_SCOPE')
    memory = _optional(lambda: _memory(proc), (None, None))
    storage = _optional(lambda: _storage(statvfs), (None, None))
    return dict(version=1, scope=scope, uptime_s=_optional(lambda: _uptime(proc), None),
                memory_total_bytes=memory[0], memory_available_bytes=memory[1],
                root_total_bytes=storage[0], root_available_bytes=storage[1])


def _validate(value, scope):
    if (scope not in SCOPES or not isinstance(value, dict) or set(value) != FIELDS
            or type(value['version']) is not int or value['version'] != 1
            or value['scope'] != scope):
        raise ValueError('INVALID_STATUS_SCHEMA')
    for key in FIELDS - {'version', 'scope'}:
        if value[key] is not None and not _integer(value[key]):
            raise ValueError('INVALID_STATUS_METRIC')
    for total, available in PAIRS:
        a, b = value[total], value[available]
        if (a, b) != (None, None) and _pair(a, b) == (None, None):
            raise ValueError('INVALID_STATUS_CAPACITY')
    return value


def _unique(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError('DUPLICATE_STATUS_KEY')
        result[key] = value
    return result


def encode(value):
    _validate(value, value['scope'])
    return (json.dumps(value, separators=(',', ':'), sort_keys=True) + '\n').encode('ascii')


def decode(raw, expected_scope):
    if not isinstance(raw, bytes) or len(raw) > MAX_BYTES:
        raise ValueError('INVALID_STATUS_SIZE')
    try:
        value = json.loads(raw.decode('ascii'), object_pairs_hook=_unique)
    except (ValueError, RecursionError) as exc:
        raise ValueError('INVALID_STATUS_JSON') from exc
    return _validate(value, expected_scope)


def main():
    if len(sys.argv) != 2 or sys.argv[1] not in SCOPES:
        return 2
    sys.stdout.buffer.write(encode(collect(sys.argv[1])))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
