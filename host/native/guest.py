"""Guest policy and isolated regular-file restore candidate; never modifies live services."""
from contextlib import ExitStack
import hashlib
import ipaddress
import os
from pathlib import Path, PurePosixPath
import re
import shutil
import stat
import tarfile
import tempfile


PAYLOADS = ('config.tar.gz', 'packages.txt', 'services.txt')


def clock_decision(peer, gateway, command, epoch, now):
    """Inputs must come from trusted SSH/session and local route observation."""
    try:
        if command != '' or ipaddress.IPv4Address(peer) != ipaddress.IPv4Address(gateway):
            return 'CLOCK_ACCESS_DENIED'
    except (ValueError, TypeError):
        return 'CLOCK_ACCESS_DENIED'
    if (not isinstance(epoch, str) or not re.fullmatch(r'[1-9][0-9]{9}', epoch)
            or not 1577836800 <= int(epoch) <= 4102444800
            or type(now) is not int):
        return 'CLOCK_INPUT_REJECTED'
    delta = abs(int(epoch) - now)
    if delta <= 5:
        return 'CLOCK_OK'
    return 'CLOCK_ADJUST' if delta <= 300 else 'CLOCK_MANUAL_REQUIRED'


def _regular(path):
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    try:
        info = os.fstat(fd)
        if not stat.S_ISREG(info.st_mode) or info.st_size > 256 * 1024 * 1024:
            raise ValueError('INVALID_SNAPSHOT_FILE')
        return os.fdopen(fd, 'rb')
    except BaseException:
        os.close(fd)
        raise


def _relative(name):
    if (not isinstance(name, str) or not name or name == '.'
            or any(ord(c) < 32 or ord(c) == 127 for c in name)):
        raise ValueError('INVALID_PATH')
    path = PurePosixPath(name)
    if path.is_absolute() or '..' in path.parts or str(path) != name:
        raise ValueError('INVALID_PATH')
    return path


def stage_restore(snapshot, parent, allowed, max_bytes=64 * 1024 * 1024):
    """Verify a trusted, immutable local snapshot and restore only explicit files.

    Parent and snapshot paths must be administrator-controlled private directories.
    No live destination, symlinks, archive-defined ownership/modes or special files.
    Hashes detect corruption, not authenticity. Not an untrusted archive sandbox.
    """
    snapshot, parent = Path(snapshot), Path(parent)
    names = [_relative(name) for name in allowed]
    expected = set(names)
    if not expected or len(expected) != len(names) or type(max_bytes) is not int or max_bytes < 1:
        raise ValueError('INVALID_RESTORE_POLICY')
    if any(not stat.S_ISDIR(path.lstat().st_mode) for path in (snapshot, parent)):
        raise ValueError('INVALID_DIRECTORY')
    directories = {p for name in expected for p in name.parents if str(p) != '.'}
    if expected & directories:
        raise ValueError('CONFLICTING_PATHS')
    with ExitStack() as stack:
        manifest = stack.enter_context(_regular(snapshot / 'SHA256SUMS')).read(1025)
        if len(manifest) > 1024:
            raise ValueError('INVALID_MANIFEST')
        entries = {}
        for line in manifest.decode('ascii').splitlines():
            match = re.fullmatch(r'([0-9a-f]{64})  (config\.tar\.gz|packages\.txt|services\.txt)', line)
            if not match or match[2] in entries:
                raise ValueError('INVALID_MANIFEST')
            entries[match[2]] = match[1]
        if set(entries) != set(PAYLOADS):
            raise ValueError('INVALID_MANIFEST')
        streams = {name: stack.enter_context(_regular(snapshot / name)) for name in PAYLOADS}
        for name, stream in streams.items():
            if hashlib.file_digest(stream, 'sha256').hexdigest() != entries[name]:
                raise ValueError('SNAPSHOT_HASH_MISMATCH')
            stream.seek(0)
        dest = Path(tempfile.mkdtemp(prefix='astra-restore-', dir=parent))
        try:
            seen, total = set(), 0
            with tarfile.open(fileobj=streams['config.tar.gz'], mode='r|gz') as archive:
                for member in archive:
                    path = _relative(member.name)
                    if path in seen:
                        raise ValueError('DUPLICATE_MEMBER')
                    seen.add(path)
                    if member.isdir() and path in directories and member.size == 0:
                        continue
                    if (path not in expected or not member.isreg() or member.issparse()
                            or member.size < 0 or total + member.size > max_bytes):
                        raise ValueError('UNAPPROVED_MEMBER')
                    total += member.size
                    target = dest.joinpath(*path.parts)
                    target.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
                    with archive.extractfile(member) as source, os.fdopen(os.open(
                            target, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), 'wb') as out:
                        shutil.copyfileobj(source, out)
                    if target.stat().st_size != member.size:
                        raise ValueError('TRUNCATED_MEMBER')
            if not expected <= seen:
                raise ValueError('MISSING_MEMBER')
            return dest
        except BaseException:
            shutil.rmtree(dest)
            raise
