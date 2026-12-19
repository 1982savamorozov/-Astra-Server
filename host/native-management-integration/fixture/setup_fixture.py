#!/usr/bin/python3
"""Create two isolated unprivileged management fixtures inside a disposable container."""
import json
import os
from pathlib import Path
import pwd
import shutil
import subprocess
import sys
import time

sys.path.insert(0, "/opt/astra/native")
from backup import MARKER
from worker import Schedule

ROOT = Path("/opt/astra/native")
sv_found = shutil.which("sv")
runsv_found = shutil.which("runsv")
if not sv_found or not runsv_found:
    raise SystemExit("RUNIt_EXECUTABLES_MISSING")
SV = Path(sv_found).resolve(strict=True)
RUNSV = Path(runsv_found).resolve(strict=True)


def write(path, data, uid, gid, mode=0o600):
    path = Path(path)
    if isinstance(data, str):
        data = data.encode("utf-8")
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, mode)
    with os.fdopen(fd, "wb") as stream:
        stream.write(data)
        stream.flush()
        os.fsync(stream.fileno())
    os.chown(path, uid, gid)
    os.chmod(path, mode)


def mkdir(path, uid, gid):
    path = Path(path)
    path.mkdir(mode=0o700, exist_ok=True)
    os.chown(path, uid, gid)
    os.chmod(path, 0o700)
    return path


def as_user(uid, gid, argv, timeout=15, check=True):
    return subprocess.run(argv, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                          stderr=subprocess.PIPE, timeout=timeout, check=check,
                          user=uid, group=gid, extra_groups=())


for scope, username in (("termux", "astra-termux"), ("debian", "astra-debian")):
    subprocess.run(["useradd", "--create-home", "--home-dir", f"/home/{username}",
                    "--shell", "/bin/sh", username], check=True, stdout=subprocess.DEVNULL)
    subprocess.run(["passwd", "-d", username], check=True, stdout=subprocess.DEVNULL,
                   stderr=subprocess.DEVNULL)
    account = pwd.getpwnam(username)
    uid, gid, home = account.pw_uid, account.pw_gid, Path(account.pw_dir)

    ssh_dir = mkdir(home / ".ssh", uid, gid)
    config_dir = mkdir(home / ".config", uid, gid)
    config_dir = mkdir(config_dir / "astra", uid, gid)
    sv_wrapper = config_dir / "sv"
    write(sv_wrapper, f'#!/bin/sh\nexec {SV} "$@"\n', uid, gid, 0o700)
    local = mkdir(home / ".local", uid, gid)
    local_share = mkdir(local / "share", uid, gid)
    astra_data = mkdir(local_share / "astra", uid, gid)
    services_root = mkdir(astra_data / "services", uid, gid)
    source = mkdir(astra_data / "backup-source", uid, gid)
    backup_root = mkdir(astra_data / "backup-store", uid, gid)
    restore_parent = mkdir(astra_data / "restore-staging", uid, gid)
    local_state = mkdir(local / "state", uid, gid)
    state_root = mkdir(local_state / "astra", uid, gid)
    schedule_state = mkdir(state_root / "backup-schedule", uid, gid)
    logs_root = mkdir(state_root / "logs", uid, gid)

    write(ssh_dir / "authorized_keys", b"", uid, gid)
    write(source / "config.ini", f"before-backup-{scope}\n", uid, gid)
    write(backup_root / ".astra-backup-root", MARKER, uid, gid)
    packages = config_dir / "packages.txt"
    services_inventory = config_dir / "services.txt"
    write(packages, b"synthetic-package-list\n", uid, gid)
    write(services_inventory, b"synthetic-service-list\n", uid, gid)

    for role, status in (("watchdog", "SSH_AUTHENTICATED"), ("backup", "BACKUP_OK")):
        service_dir = mkdir(services_root / f"astra-{role}", uid, gid)
        write(service_dir / "run", "#!/bin/sh\nexec /bin/sleep 3600\n", uid, gid, 0o700)
        log_path = logs_root / f"{role}.jsonl"
        rows = []
        for n in range(60):
            payload = json.dumps({"time": 1700000000 + n, "worker": role, "status": status},
                                 sort_keys=True, separators=(",", ":"))
            rows.append(f"2026-12-19T00:00:{n:02d}Z {payload}\n")
        write(log_path, "".join(rows), uid, gid)
    worker_config = config_dir / "workers.json"
    worker_value = {"backup": {
        "state": str(schedule_state), "source": str(source), "root": str(backup_root),
        "mount": "/", "device": int(os.stat("/").st_dev), "allowed": ["config.ini"],
        "packages": str(packages), "services": str(services_inventory)
    }}
    write(worker_config, json.dumps(worker_value, sort_keys=True), uid, gid)
    management_config = config_dir / "management.json"
    management_value = {
        "scope": scope, "sv": str(sv_wrapper),
        "services": {role: str(services_root / f"astra-{role}") for role in ("watchdog", "backup")},
        "logs": {role: str(logs_root / f"{role}.jsonl") for role in ("watchdog", "backup")},
        "worker_config": str(worker_config), "restore_parent": str(restore_parent)
    }
    write(management_config, json.dumps(management_value, sort_keys=True), uid, gid)

    as_user(uid, gid, ["/usr/bin/python3", "-c",
        "import sys; sys.path.insert(0, '/opt/astra/native'); "
        "from worker import Schedule; Schedule(sys.argv[1]).initialize()",
        str(schedule_state)])

    for role in ("watchdog", "backup"):
        service_dir = services_root / f"astra-{role}"
        subprocess.Popen([str(RUNSV), str(service_dir)], stdin=subprocess.DEVNULL,
                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                         start_new_session=True, user=uid, group=gid, extra_groups=())
        deadline = time.monotonic() + 10
        while time.monotonic() < deadline:
            status = as_user(uid, gid, [str(SV), "status", str(service_dir)], timeout=2, check=False)
            if status.returncode == 0 and status.stdout.startswith(b"run: "):
                break
            time.sleep(0.1)
        else:
            raise SystemExit(f"RUNIt_SERVICE_NOT_READY:{scope}:{role}")

    print(f"FIXTURE_SCOPE_READY {scope} services=2 schedule=initialized", flush=True)

print("MANAGEMENT_FIXTURE_SETUP_PASS")
