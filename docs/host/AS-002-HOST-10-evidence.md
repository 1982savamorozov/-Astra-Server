# AS-002-HOST-10 — disposable guest backup trial preparation

Date: 2026-12-18. Base 305d22c0b83c6b3a4d8c60566097b05f1fd94b93. Actual local Linux Python 3.13.5 execution, root filesystem only, no device changes.

Exact Git blob IDs verified locally:
- backup.py 4845d859aeca06234c7d6f6b057c9b87457ecf64
- device_probe.py cf10336ab2e3e4ed2a5623e97a5c13993143ae16
- guest.py cd78ab1f4818d1e31bbccb43405571c6cf2f5140
- service.py 8757c53115a32d596310a92e6fe64501c2bda343
- worker.py f934db76a281ac5368a41c3ba77de2344ee62ad4

Local positive exit 0:
```
MOUNT_PREFLIGHT=PASS
MOUNT_WRITE=PASS
BACKUP_CLI=PASS
NO_DUPLICATE=PASS
RESTORE_CONTENT=PASS
TRIAL_CLEANUP=PASS
```
Local deliberate wrong-source negative exit 1:
```
MOUNT_PREFLIGHT=FAIL
```

Trial uses exact existing modules and actual service CLI, private temporary state and fixture, newly created temporary destination on configured mount. No live backup directory, privileged action or source data. Normal completion removes only the trial's own temporary directories; abrupt process death can leave isolated trial artifacts. No claim of physical disk identity, elevated service-user rights, full backup metadata, power-loss, or independent acceptance. If mount write denied, stop rather than changing permission or using sudo automatically. Device execution pending.

SHA-256 device_backup_trial.py: c87ad3b3bf81d852e0832f479ba165cccac87e1acfdb9f003daee8f26ea469ad
Git blob: d7c668511aed98ce47a20c4133fe517191d70279

Operator transfer only exact pinned verified files: backup.py, device_backup_trial.py, device_probe.py, guest.py, service.py, worker.py. Use existing strict pinned SSH and temporary guest workspace; execute trial with locally configured mount/source. Report only status markers and exit. Existing live services and backup directories remain unchanged. No unattended auth or release claim.

## Operator receipt — 2026-12-18
Tested published revision d516d8d2b5cc0b36131f563ffd1db746e794eb2e. Sanitized output:
```
worker.py: OK
MOUNT_PREFLIGHT=PASS
MOUNT_WRITE=FAIL
```
Interactive passphrase prompt reported. No backup/restore success or cleanup marker. Source matches mount and capacity preflight; temporary-directory creation raised OSError, exact errno unavailable. No inference of physical disk failure or confirmed permission denial. Next inspect effective access and service identity read-only. Retain protected mount and existing backup directory permissions. Do not escalate trial automatically.

## FIX01 — operator diagnosis and local RED/GREEN

2026-12-18. Base 1369613fd44323c07dde5eb070408a46f02dfb7b. Operator reported mounted ext4 rw, mount owner UID/GID 0, mode 0755, ordinary user WRITE_DENIED; backup service User/Group empty, Result=success, ActiveState=inactive (oneshot). No raw device identifiers published. Permission mismatch explains failure; exact original errno was suppressed. No evidence of disk malfunction, nor full physical disk health proof.

Actual Linux Python 3.13.5 execution under unprivileged account (runuser) on local root-owned 0755 overlay mount. Six base module Git blob IDs verified; only trial script changed. Local administrator created a disposable private child and assigned only that child to test account. All Python trial execution unprivileged. The supplied workspace is required to be empty, canonical, non-mountpoint, operator-owned 0700, on same device, a direct child with exact naming pattern. No broad permission changes. Trust administrator-controlled parent; no adversarial concurrent mount/path replacement guarantee.

RED: original trial under unprivileged account, exit 1, MOUNT_PREFLIGHT=PASS, MOUNT_WRITE=FAIL.
GREEN: updated trial with --workspace, all six markers pass, workspace empty, mount permissions unchanged; exit 0.
Negative: unsuitable path and nonempty workspace both exit 1, sentinel preserved. Local administrator removed test directory. Logs below. Device retry pending; no claim of actual disk write or restore yet.

SHA-256:
- device_backup_trial.py 9a983b74bd0cabc058d364a4cb52e4e8e431bd05407ee5f6e9598cd198f20ef0
- red.log ce04264e1b0d53e294922b88ae002be6fd64a01fcfdadd7b8a748e29b2ea0c9d
- green.log bffb0edbd665f5d4ab0c4b939c2e3b26b18a9cb8dbfaaddc8cd28050f2322c6c
- negative.log 520cb588e82106231172844cc3819a4996a230b6eb6a94cc0e885c01ab74eb04

Device procedure: operator explicitly authorizes creating a fresh private staging child on verified mount with existing Debian sudo rights. Only trusted system mktemp/chown/rmdir commands may run with sudo; no downloaded code runs as root. No permission changes to mount or existing backups, no sudoers edits. If existing permissions do not allow provisioning or empty-directory cleanup, stop and report; never recursively delete an unknown directory. Device acceptance and release HOLD.

## FIX01 — device receipt (2026-12-18)
Operator-provided terminal output, pinned revision f96d8430c260c61155847a426501f13d6889d2db. All six source checksum lines reported OK. Sanitized result:
```
backup.py: OK
device_backup_trial.py: OK
device_probe.py: OK
guest.py: OK
service.py: OK
worker.py: OK
MOUNT_PREFLIGHT=PASS
MOUNT_WRITE=PASS
BACKUP_CLI=PASS
NO_DUPLICATE=PASS
RESTORE_CONTENT=PASS
TRIAL_CLEANUP=PASS
MOUNT_PERMISSIONS_UNCHANGED=PASS
STAGE_REMOVED=PASS
```
Manual pinned SSH with passphrase. Isolated fixture backup and content restore on configured guest mount reported successful. Parent ownership/mode check passed; scope is the disposable fixture, not full production archive restoration, metadata replay, power-loss, device hardware health or migration. No separately printed exit code in receipt; all expected markers present. Operator evidence, not independent review. No repeat required without changed relevant source or new acceptance need. Release HOLD.
