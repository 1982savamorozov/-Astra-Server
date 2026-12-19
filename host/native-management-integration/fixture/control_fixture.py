#!/usr/bin/python3
"""Mutate and verify only synthetic per-user fixture files inside the disposable SSH container."""
import json
import os
from pathlib import Path
import pwd
import re
import stat
import sys


def user(scope):
    name = "astra-" + scope
    account = pwd.getpwnam(name)
    return name, account.pw_uid, account.pw_gid, Path(account.pw_dir)


def paths(scope):
    name, uid, gid, home = user(scope)
    data = home / ".local/share/astra"
    config = home / ".config/astra"
    return {
        "uid": uid, "gid": gid, "source": data / "backup-source",
        "root": data / "backup-store", "restore": data / "restore-staging",
        "config": config / "management.json", "slow": config / "slow",
    }


def mutate(scope):
    p = paths(scope)
    target = p["source"] / "config.ini"
    target.write_text(f"after-backup-{scope}\n", encoding="ascii")
    os.chown(target, p["uid"], p["gid"])
    os.chmod(target, 0o600)
    print(f"SOURCE_MUTATED {scope}")


def slow(scope):
    p = paths(scope)
    p["slow"].mkdir(mode=0o700, exist_ok=True)
    os.chown(p["slow"], p["uid"], p["gid"])
    os.chmod(p["slow"], 0o700)
    executable = p["slow"] / "sv"
    executable.write_text("#!/bin/sh\nexec /bin/sleep 30\n", encoding="ascii")
    os.chown(executable, p["uid"], p["gid"])
    os.chmod(executable, 0o700)
    value = json.loads(p["config"].read_text(encoding="ascii"))
    value["sv"] = str(executable)
    p["config"].write_text(json.dumps(value, sort_keys=True), encoding="ascii")
    os.chown(p["config"], p["uid"], p["gid"])
    os.chmod(p["config"], 0o600)
    print(f"SLOW_SUPERVISOR_INSTALLED {scope}")


def verify_restore(scope):
    p = paths(scope)
    source = (p["source"] / "config.ini").read_bytes()
    candidates = sorted(x for x in p["restore"].iterdir()
                        if re.fullmatch(r"astra-restore-[A-Za-z0-9_-]{1,32}", x.name))
    if len(candidates) != 1:
        raise SystemExit("RESTORE_STAGE_COUNT_INVALID")
    staged = candidates[0]
    info = staged.lstat()
    if not stat.S_ISDIR(info.st_mode) or info.st_uid != p["uid"] or info.st_mode & 0o077:
        raise SystemExit("RESTORE_STAGE_PERMISSIONS_INVALID")
    restored = (staged / "config.ini").read_bytes()
    if source != f"after-backup-{scope}\n".encode() or restored != f"before-backup-{scope}\n".encode():
        raise SystemExit("RESTORE_CONTENT_MISMATCH")
    print(f"RESTORE_CONTENT_PASS {scope}")


def verify_timeout_cleanup():
    import glob
    found = []
    for path in glob.glob("/proc/[0-9]*/cmdline"):
        try:
            args = Path(path).read_bytes().split(b"\0")
        except OSError:
            continue
        if args[:2] in ([b"/bin/sleep", b"30"], [b"sleep", b"30"]):
            found.append(path)
    if found:
        raise SystemExit("TIMEOUT_DESCENDANT_REMAINS")
    print("TIMEOUT_PROCESS_GROUP_CLEANUP_PASS")


if __name__ == "__main__":
    action = sys.argv[1]
    if action in ("mutate", "slow", "verify"):
        if len(sys.argv) != 3 or sys.argv[2] not in ("termux", "debian"):
            raise SystemExit("INVALID_SCOPE")
        {"mutate": mutate, "slow": slow, "verify": verify_restore}[action](sys.argv[2])
    elif action == "timeout-cleanup" and len(sys.argv) == 2:
        verify_timeout_cleanup()
    else:
        raise SystemExit("INVALID_ACTION")
