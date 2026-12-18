# AS-002-HOST-03 — guest inventory and staging candidate

Date: 2026-12-18. Base c6365f3ad69ef10289bd1b0daaa6a5d6702dd4f0.

Five operator-supplied texts reconstructed locally; SHA-256 matches 5/5. Three shell scripts pass bash -n. Original device-specific source texts, authentication settings, archives and raw logs not published.

Review:
- Existing clock helper requires peer equal to the AVF default gateway and no original command. Verify actual restricted-key/privilege configuration independently; gateway address alone is not cryptographic identity. Existing epoch validation accepts changes greater than 5 seconds without a maximum adjustment. Candidate is pure policy only; proposed 300-second maximum automatic offset requires review; larger changes need explicit recovery. No system time changes.
- Existing backup checks the configured mount source, private target ownership/mode, serializes with flock, verifies three payload hashes and publishes by rename. Existing same-day reuse may be stale; manifest hashes do not authenticate the backup. Broad configuration paths can contain secrets; archives remain private. Symlink/ownership/ACL/xattr handling, retention, disk capacity, durability and actual restoration still need testing.
- Existing timer runs after boot and then hourly after completion; same-day reuse is not an hourly new snapshot.
- Candidate stage_restore verifies exact three payload digests, permits explicit regular files and ancestor directory entries only, rejects links, duplicate/unapproved paths, missing entries and oversized extracted payload; restores into a new temporary staging directory with private file permissions. It assumes trusted immutable local snapshots and private administrator-controlled parent paths. No full legacy archive compatibility, metadata restoration, untrusted-archive sandbox, live restore or scheduler claim.

Local Python 3.13 tests:
RED: import failed with ModuleNotFoundError before guest.py existed (missing implementation, not behavioral RED).
GREEN: 7/7 unittest methods passed, real fixture archive restore and negative cases (hash corruption, extra manifest entry, symlink, traversal, absolute path, duplicate, unexpected/missing member, size limit, clock access/input and offset boundaries).
Run from host/native: python3 -m unittest -v test_guest

SHA-256:
- guest.py: d66c7bad4c73bfaef13a3bcbe58726b93022109814a819fcb69a8cbeee0e52f8
- test_guest.py: 924f3647643f6458c8f62ac97391d212fa2985ddaf0a9ba5f5e9b3987a376533

No actual Android or Debian guest execution, active service migration, signing, paid API or release. Next authenticated read-only observation, durable recovery, portable backup writer/scheduler and integration. Independent review HOLD.
