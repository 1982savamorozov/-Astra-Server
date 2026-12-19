# AS-002-HOST-06 — persistent scheduling and backup integration

Date: 2026-12-18. Base 4568f052f3ae8b123155956f73bd803758cecbd9.

Actual local Linux Python 3.13.5 execution. Base sources reconstructed and verified against Git blob IDs:
- guest.py cd78ab1f4818d1e31bbccb43405571c6cf2f5140
- backup.py 4845d859aeca06234c7d6f6b057c9b87457ecf64

Initial eight-test suite: missing-module RED before worker.py existed. Initial GREEN 8/8; final expanded suite GREEN 11/11. Logs below are initial RED and final GREEN, not behavioral RED for all final tests.

Real SQLite private files, nonblocking directory flock, persistence across reopening, interruption and child process exit(17), actual backup and staged restore via unchanged base modules. Mount predicate mocked; actual stat device and disk space used in temporary directory. No real mounted backup device, Android, power-loss, or actual runit tests.

Scheduling reserves retry before job. Proposed defaults 24h/1h from job start, not completion; input epoch time trusted. Backwards time blocks execution until corrected. A forward jump can schedule early. Process death after archive commit but before schedule success may create another archive after retry; no exactly-once claim. State storage must be private and stable. No automatic reset of missing state. Space threshold is a conservative preflight estimate, not guaranteed capacity (inode pressure and concurrent writers remain possible). Device number and mount predicate are not persistent hardware identity. No physical mount substitution test. Job duration remains unbounded; executable worker and activation are not implemented. No real data, credentials, CI, paid services or release.

Reproduce from host/native: python3 -m unittest -v test_worker

SHA-256:
- worker.py f2e88580a59f74f52331835eddb76ace0b48b8b35dc8a3d88aba22042671d2ab
- test_worker.py 18148b6c1a642fc859c54e398adf77f86a85ef0fb5ab2bcc82fb5a00a1725822
- red.log c02b76b4a5dff74c5dd9d6b6877636b710ec24c8585cc86369da26d9d971c6f6
- green.log cb338c7bdb0ad09b9bf2c649da02764416f55b91fb38c3bfb19ecbc74819974e

Next: bounded worker executable, inert supervisor integration, actual mount provisioning and inventory collection, real SSH/recovery, independent review.
