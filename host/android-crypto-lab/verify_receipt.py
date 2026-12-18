"""Validate the raw output of the isolated Android crypto instrumentation."""
import sys
from pathlib import Path


def accepted(raw: bytes, api: int) -> bool:
    if api not in (28, 36) or len(raw) > 16384:
        return False
    try:
        lines = [line for line in raw.decode('utf-8').splitlines() if line]
    except UnicodeError:
        return False
    return lines == [
        'INSTRUMENTATION_RESULT: stream=',
        f'ASTRA_ANDROID_CRYPTO_PASS api={api} checks=7',
        'INSTRUMENTATION_CODE: -1',
    ]


if __name__ == '__main__':
    if len(sys.argv) != 3 or sys.argv[1] not in ('28', '36'):
        raise SystemExit('INVALID_RECEIPT_ARGUMENTS')
    with Path(sys.argv[2]).open('rb') as stream:
        raw = stream.read(16385)
    if not accepted(raw, int(sys.argv[1])):
        raise SystemExit('ANDROID_CRYPTO_RECEIPT_REJECTED')
    print(f'ANDROID_CRYPTO_RECEIPT_PASS api={sys.argv[1]}')
