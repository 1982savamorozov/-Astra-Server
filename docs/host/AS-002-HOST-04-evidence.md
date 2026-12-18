# AS-002-HOST-04 — recovery budget and read-only SSH candidate

Date: 2026-12-18. Base 90f70be22e3162fef06680476f594375eff7c9d8. Existing policy.py Git blob verified locally: d0d545fbafea1b4ed71cddaf9bb34de749da3859.

Local Linux Python 3.13.5:
- RED exit 1: final test suite run with recovery.py temporarily absent after implementation; missing-module check, not a behavioral RED or claimed strict test-first sequence. Initial eight-method suite was also run before implementation and failed to import.
- GREEN exit 0: ten unittest methods, real SQLite files, file corruption, repeated opening, concurrency with eight threads and one reservation, pin fixture validation. SSH subprocess and TCP classifications are mocks, not real SSH tests. OpenSSH executable unavailable in this environment.
- Existing policy reused: 3 consecutive unavailable observations, 300s minimum interval, 3 reservations per failure episode; authenticated observation resets episode. SQLite transaction commits before the caller receives a reservation. Explicit initialization only, private state. After changed boot ID, fail closed until authenticated observation. This intentionally blocks recovery when a guest is unreachable immediately after reboot; safe bootstrap design remains pending. Monotonic time and boot ID are trusted inputs, not yet acquired by a worker. Fresh authenticated success resets the per-episode budget, so a separate long-window cap for flapping may be needed. No replay protection for caller dispatch, no physical crash/power-loss testing.
- SSH options: no user config, exact dedicated host pin alias, ED25519 only, public-key batch mode, no agent/forwarding/proxy, fixed read-only command. Assumes administrator-provisioned trusted binary and private credential paths, one pin file, port 22, AVF 10/8 candidate. No proof of credential suitability, actual host identity or effective SSH options. A TCP refusal/unreachable may also indicate network failure; no actual recovery action implemented. Timeout and SSH failure are conservatively not eligible for recovery. No system time mutation or real credential handling. Real authentication, workload health, restricted credential provisioning and serialized probe/dispatch must be tested separately.

Reproduce from host/native: python3 -m unittest -v test_recovery

SHA-256:
- recovery.py: c0b46b7687d468e6c3a4ab7b040e313fec56ee36976ba9fa0a8a4b8e2b0c9f4d
- test_recovery.py: f2ea09856b11f9fbe2bcb4650b5b8b8161d590385c5f214170bcbe56abc4a685
- red.log: cfc38f690c3ba6b7efbf81eda6def656ba4648d9dc609cd33dbdc9cc51cdb434
- green.log: 6204cdd0858f48470f064aad619675e767d685b48693b359687224342a1f879e

Primary logs: AS-002-HOST-04/red.log and green.log. No device changes, CI run, independent review or release acceptance. Next: portable backup writer/scheduler, disabled worker integration and real SSH/recovery testing.
