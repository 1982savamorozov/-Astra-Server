# AS-002-HOST-08 — cumulative developer review and integration

Date: 2026-12-18. Base ae9e5608bb3c97eacb6f7d2e7651a2dc6e6d8da2. Developer review, not independent review.

## Findings and disposition

| ID | Priority | Finding | Disposition |
|---|---|---|---|
| H08-01 | P1 | service.run_bounded reaped a successful leader before cleaning up its process group; surviving descendants can continue side effects. | Fixed and behavioral RED/GREEN. |
| H08-02 | P1 deployment gate | Existing service plan renders both workers in one local filesystem context. Termux cannot directly back up Debian guest files with this adapter. | Separate guest backup and native observer provisioning required; no activation. |
| H08-03 | P1 deployment gate | Observation-only worker does not call Budget or recovery launcher; SSH authentication is not application health. Boot identity, flapping cap, restricted credential and actual dispatch remain unverified. | Deliberate HOLD; no recovery activation. |
| H08-04 | P1 deployment gate | Process-group cleanup does not guarantee cleanup after parent SIGKILL, detached descendants or uninterruptible I/O. Android waitid capability unknown. | Targeted device lifecycle tests required; no automatic service activation. |
| H08-05 | P2 | Configured st_dev and mount predicate are not stable physical disk identity; inventory inputs may be stale, clock jumps can change scheduling; a crash between archive commit and receipt can produce extra copies. | Existing constraints retained; actual device mount/provisioning and scheduling review pending. |

## Evidence

Local Python 3.13.5. Existing locally available base Git blobs match the fetched candidate:
- supervisor.py ca25a5cd7e1bef5202915840c1fa348a7aa97162
- worker.py f934db76a281ac5368a41c3ba77de2344ee62ad4
- backup.py 4845d859aeca06234c7d6f6b057c9b87457ecf64
- guest.py cd78ab1f4818d1e31bbccb43405571c6cf2f5140
- recovery.py 455701a54a47eafd6f8d901a18b404ddfebf154c
- policy.py d0d545fbafea1b4ed71cddaf9bb34de749da3859
- test_service.py 70f1dc1a62529fdaa5ca49a99c47340a80fc5206

Initial short-delay exploratory test passed unexpectedly; a readiness handshake reproduced descendant survival. RED command python3 -m unittest -v test_integration: exit 1, 1 failed, 1 passed. Fixed service to retain unreaped leader via waitid WNOWAIT until SIGKILL to owned process group before reaping, with 5-second reap timeout. This requires platform support and exclusive ownership of the child wait; no process-tree isolation sandbox.

GREEN command python3 -m unittest -v test_integration test_service: exit 0, 13/13 tests. Existing affected service regressions repeated for the changed function. The integration executes real CLI backup, actual SQLite, actual mount predicate and device/free-space checks against the local root filesystem, real archive creation, no immediate repeat backup, and content restore. No physical backup device, Android, real SSH, runit, or application data tests. ssh, sshd, runsv unavailable in local environment. Existing SSH mocks are not real sessions. No real credentials or raw device data.

SHA-256:
- service.py: 5d53f2084b231ada14e227280471c4f19a271560d6a3330e801a57c45e94fce3
- test_integration.py: a77ab3460115242bf6a704089cafa64bef704a1922a31af7918eae690a7f6f21
- red.log: 431fc05a9705b2877dc9be438c66fcf7152d530f93cfb34c3715ab9fdf564daf
- green.log: d0abd607d18e7bedcfe04e6570921cbf3978c0e7cbade5a8fb119f0fedbbd1a2

Primary logs: AS-002-HOST-08/red.log and green.log. No device changes, CI, paid services or release. Next isolated device validation and independent review.
