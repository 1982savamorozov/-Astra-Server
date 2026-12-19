"""Persistent backup scheduling and storage preflight; no automatic installation."""
from contextlib import closing, contextmanager
import fcntl
import os
from pathlib import Path
import shutil
import sqlite3
import stat


SUCCESS = ('BACKUP_OK', 'BACKUP_ROTATION_DEFERRED')


def _private(info, kind):
    if not kind(info.st_mode) or info.st_uid != os.getuid() or info.st_mode & 0o077:
        raise ValueError('PRIVATE_STATE_REQUIRED')


class Schedule:
    """One explicitly provisioned schedule per private, trusted state directory.

    Epoch seconds are trusted local clock inputs. Due times are start-based;
    reserve a retry slot before executing the job. A crash may leave a committed
    backup without a success receipt; retry can then make an extra copy.
    """
    def __init__(self, root):
        self.root = Path(root).absolute()
        self.path = self.root / 'schedule.db'

    @contextmanager
    def _lock(self):
        fd = os.open(self.root, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
        try:
            _private(os.fstat(fd), stat.S_ISDIR)
            try:
                fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except BlockingIOError:
                yield False
            else:
                yield True
        finally:
            os.close(fd)

    def _connect(self):
        _private(self.path.lstat(), stat.S_ISREG)
        db = sqlite3.connect(self.path.as_uri() + '?mode=rw', uri=True, timeout=5)
        try:
            db.execute('PRAGMA synchronous=FULL')
            return db
        except BaseException:
            db.close()
            raise

    def initialize(self):
        with self._lock() as acquired:
            if not acquired:
                raise ValueError('SCHEDULE_BUSY')
            fd = os.open(self.path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
            os.close(fd)
            with closing(self._connect()) as db, db:
                db.execute('CREATE TABLE schedule (last INTEGER, due INTEGER)')
                db.execute('INSERT INTO schedule VALUES (0,0)')

    def tick(self, now, job, *, interval=86400, retry=3600):
        if any(type(x) is not int or not 1 <= x <= 2**60 for x in (now, interval, retry)) or retry > interval:
            raise ValueError('INVALID_SCHEDULE')
        with self._lock() as acquired:
            if not acquired:
                return 'BUSY'
            with closing(self._connect()) as db:
                with db:
                    rows = db.execute('SELECT last,due FROM schedule').fetchall()
                    if (len(rows) != 1 or any(type(x) is not int for x in rows[0])
                            or not 0 <= rows[0][0] <= rows[0][1]):
                        raise ValueError('INVALID_STATE')
                    last, due = rows[0]
                    if now < last:
                        raise ValueError('CLOCK_ROLLBACK')
                    if now < due:
                        db.execute('UPDATE schedule SET last=?', (now,))
                        return 'NOT_DUE'
                    db.execute('UPDATE schedule SET last=?,due=?', (now, now + retry))
                # Reservation is committed before the caller can start its job.
                try:
                    status = job()
                except Exception:
                    status = 'BACKUP_FAILED'
                if status not in SUCCESS:
                    return 'BACKUP_FAILED'
                with db:
                    db.execute('UPDATE schedule SET due=?', (now + interval,))
                return status


def preflight(root, mount, device, max_bytes, reserve=128 * 1024 * 1024):
    """Conservative capacity check on an explicitly configured mounted device.

    Trusted paths and device identity; this does not establish hardware identity
    or prevent an administrator from replacing the mount during a backup.
    """
    if any(type(x) is not int or x < 0 for x in (device, reserve)) or type(max_bytes) is not int or not 1 <= max_bytes <= 64 * 1024 * 1024:
        raise ValueError('INVALID_STORAGE_POLICY')
    root, mount = Path(root).absolute(), Path(mount).absolute()
    if (root.resolve(strict=True) != root or mount.resolve(strict=True) != mount
            or not root.is_relative_to(mount) or not os.path.ismount(mount)
            or root.stat().st_dev != device or mount.stat().st_dev != device):
        raise ValueError('BACKUP_MOUNT_MISMATCH')
    _private(root.stat(), stat.S_ISDIR)
    # Source, archive and verification scratch plus two inventories (up to 64 MiB each).
    if shutil.disk_usage(root).free < 3 * max_bytes + 128 * 1024 * 1024 + reserve:
        raise ValueError('INSUFFICIENT_SPACE')


def backup_tick(schedule, now, source, root, mount, device, allowed, packages, services,
                *, retain=7, max_bytes=64 * 1024 * 1024, reserve=128 * 1024 * 1024):
    """Connect persistent scheduling to the existing snapshot writer.

    Use a separate private state directory on local storage. All configuration
    is explicitly supplied by a trusted caller; no service starts here.
    """
    from backup import Receipt, snapshot

    if schedule.root.resolve() == Path(root).resolve():
        raise ValueError('SEPARATE_STATE_REQUIRED')

    def job():
        preflight(root, mount, device, max_bytes, reserve)
        receipt = snapshot(source, root, allowed, packages, services,
                           retain=retain, max_bytes=max_bytes)
        if not isinstance(receipt, Receipt):
            return 'BACKUP_FAILED'
        return 'BACKUP_ROTATION_DEFERRED' if receipt.rotation_deferred else 'BACKUP_OK'

    return schedule.tick(now, job)
