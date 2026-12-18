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
