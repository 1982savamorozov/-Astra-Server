"""Validate explicitly pinned additional source files before overlay writes."""
import hashlib
from pathlib import Path


def relative_path(value):
    p = Path(value)
    if p.is_absolute() or not p.parts or '..' in p.parts or str(p) != value:
        raise ValueError('INVALID_ADDITION_PATH')
    return p


def prepare(root, base, additions):
    result = {}
    for name, cfg in additions.items():
        target = root / relative_path(name)
        source = base / relative_path(cfg['source'])
        if target.resolve() != target or target.exists() or target.is_symlink():
            raise ValueError('ADDITION_COLLISION')
        if source.resolve(strict=True) != source or not source.is_file():
            raise ValueError('INVALID_ADDITION_SOURCE')
        data = source.read_bytes()
        digest = hashlib.sha1(f'blob {len(data)}\0'.encode() + data).hexdigest()
        if digest != cfg['blob']:
            raise ValueError('ADDITION_SOURCE_MISMATCH')
        result[target] = data
    return result
