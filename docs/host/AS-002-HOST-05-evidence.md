# AS-002-HOST-05 — configuration snapshot and scheduling candidate

Date: 2026-12-18. Base cfe5391d4a0d96270440987593051e1ac1ed76dd. Existing guest.py Git blob reconstructed locally and matched cd78ab1f4818d1e31bbccb43405571c6cf2f5140.

Local Linux Python 3.13.5, isolated /tmp/astra05:
- RED exit 1: test_backup import failed before backup.py existed; missing implementation RED, not behavioral failure.
- GREEN exit 0: 9 unittest methods, real temporary configuration archives and restoration, file permissions, rotation, failure preserves old, corruption defers rotation, four concurrent writes, source link/traversal rejection, unprovisioned/private-root rejection, simulated scheduler waits. No Android or Debian guest trial.
- Source paths are explicitly selected, parent components opened without following symlinks, regular single-link files only; check size and timestamps across copy. Caller must provide trusted roots/allowlist and quiescent config. Not a consistent live multi-file database snapshot.
- Private destination must be explicitly provisioned with a marker; flock serializes writers, fsync/rename publishes a verified copy, rotation after success validates expired managed copies first. Marker alone does not establish actual backup mount or space. Corrupt/changed-policy copies are preserved and rotation may exceed retention. Interrupted rotation and power-loss behavior still need tests; pending directories may remain after abrupt death. Directory-path trust and same-filesystem semantics are assumptions.
- Proposed defaults: seven retained snapshots, 24h after success, 1h after failure. The scheduler starts immediately after a process restart, has no durable timing state and requires a bounded job. A restart can create an extra snapshot. It reports sanitized statuses; wait timing is simulated in tests. No automatic installation or service start.
- Inventory inputs supplied by caller; no actual package/service inventory collection yet. Restore is staged content only; no owner/mode/ACL/xattr replay or application-data backup. No physical mount preflight, free-space preflight, battery load or real runtime acceptance; verification uses extra temporary disk and CPU. Independent review HOLD.

Reproduce from host/native: python3 -m unittest -v test_backup

SHA-256:
- backup.py: e1af06f964f705994bdbf73e50b968a2dce958127c53a9fa4d0e3c9f6c352bfd
- test_backup.py: 3e3fcc8226935c06854dbba828be48152a5f8d6ce6a04ebb2388b2f88c72f87c
- red.log: 08dc97ceb783d8bd3c9b539d011b4a21c563442d64df3b7b46f3637f3aa89a71
- green.log: c379dd4b19c1f6b0038b52fa32e3256fc1aab9a5631aec795ca35f673953eb61

Primary logs: AS-002-HOST-05/red.log and green.log. No device change, paid API, CI or release.
