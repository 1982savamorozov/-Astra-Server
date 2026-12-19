"""Private configuration snapshots and an opt-in foreground scheduler candidate."""
from contextlib import contextmanager
from dataclasses import dataclass
import fcntl
import hashlib
import os
from pathlib import Path
import re
import shutil
import stat
import tarfile
import tempfile

from guest import PAYLOADS, _relative, stage_restore

MARKER = b'astra-backup-v1\n'
NAME = re.compile(r'astra-[0-9]{20}')
LIMIT = 64 * 1024 * 1024
DIR = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW


@dataclass(frozen=True)
class Receipt:
    path: Path
    rotation_deferred: bool


@contextmanager
def _directory(path):
    fd = os.open(path, DIR)
    try:
        yield fd
    finally:
        os.close(fd)


def _private(info, kind):
    if not kind(info.st_mode) or info.st_uid != os.getuid() or info.st_mode & 0o077:
        raise ValueError('PRIVATE_BACKUP_PATH_REQUIRED')


@contextmanager
def _source(root_fd, path):
    fd = os.dup(root_fd)
    try:
        for part in path.parts[:-1]:
            child = os.open(part, DIR, dir_fd=fd)
            os.close(fd)
            fd = child
        file_fd = os.open(path.name, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=fd)
        with os.fdopen(file_fd, 'rb') as stream:
            info = os.fstat(stream.fileno())
            if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1:
                raise ValueError('REGULAR_SOURCE_REQUIRED')
            yield stream, info
    finally:
        os.close(fd)


def _new(path):
    return os.fdopen(os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), 'wb')


def _write(path, content):
    with _new(path) as stream:
        stream.write(content)
        stream.flush()
        os.fsync(stream.fileno())


def _digest(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def _verify(path, parent, names, limit):
    _private(path.lstat(), stat.S_ISDIR)
    if {p.name for p in path.iterdir()} != set(PAYLOADS) | {'SHA256SUMS'}:
        raise ValueError('UNRECOGNIZED_SNAPSHOT')
    for child in path.iterdir():
        _private(child.lstat(), stat.S_ISREG)
    restored = stage_restore(path, parent, names, max_bytes=limit)
    shutil.rmtree(restored)


def snapshot(source, root, allowed, packages, services, *, retain=7, max_bytes=LIMIT):
    """Explicit regular-file allowlist; trusted roots and quiescent configuration.

    No mount provisioning, privileged metadata, application data or live restore.
    Caller supplies inventories; no shell, network or credentials are collected.
    """
    names = [_relative(name) for name in allowed]
    if (not names or len(set(names)) != len(names) or type(retain) is not int
            or not 1 <= retain <= 365 or type(max_bytes) is not int or not 1 <= max_bytes <= LIMIT
            or any(not isinstance(x, bytes) or len(x) > LIMIT for x in (packages, services))):
        raise ValueError('INVALID_BACKUP_POLICY')
    root = Path(root).absolute()
    with _directory(root) as lock, _directory(source) as source_fd:
        _private(os.fstat(lock), stat.S_ISDIR)
        fcntl.flock(lock, fcntl.LOCK_EX)
        fd = os.open('.astra-backup-root', os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=lock)
        with os.fdopen(fd, 'rb') as marker:
            _private(os.fstat(marker.fileno()), stat.S_ISREG)
            if marker.read(len(MARKER) + 1) != MARKER:
                raise ValueError('UNPROVISIONED_BACKUP_ROOT')
        old = sorted(p for p in root.iterdir() if NAME.fullmatch(p.name))
        for p in old:
            _private(p.lstat(), stat.S_ISDIR)
        seq = int(old[-1].name[6:]) + 1 if old else 1
        if seq >= 10**20:
            raise ValueError('SEQUENCE_EXHAUSTED')
        dest = root / f'astra-{seq:020d}'
        pending = Path(tempfile.mkdtemp(prefix='.pending-', dir=root))
        try:
            total = 0
            with _new(pending / PAYLOADS[0]) as out:
                with tarfile.open(fileobj=out, mode='w:gz') as archive:
                    for name in names:
                        with _source(source_fd, name) as (stream, before):
                            total += before.st_size
                            if total > max_bytes:
                                raise ValueError('BACKUP_SIZE_LIMIT')
                            member = tarfile.TarInfo(str(name))
                            member.size, member.mode = before.st_size, 0o600
                            archive.addfile(member, stream)
                            after = os.fstat(stream.fileno())
                            if (after.st_size, after.st_mtime_ns, after.st_ctime_ns) != (
                                    before.st_size, before.st_mtime_ns, before.st_ctime_ns):
                                raise ValueError('SOURCE_CHANGED')
                out.flush()
                os.fsync(out.fileno())
            _write(pending / PAYLOADS[1], packages)
            _write(pending / PAYLOADS[2], services)
            manifest = ''.join(f'{_digest(pending / name)}  {name}\n' for name in PAYLOADS)
            _write(pending / 'SHA256SUMS', manifest.encode('ascii'))
            _verify(pending, root, [str(n) for n in names], max_bytes)
            with _directory(pending) as fd:
                os.fsync(fd)
            pending.rename(dest)
            os.fsync(lock)
        finally:
            if pending.exists():
                shutil.rmtree(pending)
        # Never rotate before committing and verifying a new snapshot.
        try:
            expired = old[:max(0, len(old) + 1 - retain)]
            for path in expired:
                _verify(path, root, [str(n) for n in names], max_bytes)
            for path in expired:
                shutil.rmtree(path)
            os.fsync(lock)
        except (OSError, ValueError, tarfile.TarError, EOFError):
            return Receipt(dest, True)
        return Receipt(dest, False)


def run_scheduler(job, stop, report, *, interval=86400, retry=3600):
    """Run one job at a time; monotonic event wait after completion.

    Starts immediately on process restart; no persistent scheduling claim.
    Job must have bounded runtime and return a durable Receipt.
    """
    if any(type(x) is not int or x < 1 for x in (interval, retry)) or retry > interval:
        raise ValueError('INVALID_BACKUP_INTERVAL')
    while not stop.is_set():
        try:
            receipt = job()
            if not isinstance(receipt, Receipt):
                raise ValueError('MISSING_RECEIPT')
        except (OSError, ValueError, tarfile.TarError, EOFError):
            report('BACKUP_FAILED')
            delay = retry
        else:
            report('BACKUP_ROTATION_DEFERRED' if receipt.rotation_deferred else 'BACKUP_OK')
            delay = interval
        if stop.wait(delay):
            break
