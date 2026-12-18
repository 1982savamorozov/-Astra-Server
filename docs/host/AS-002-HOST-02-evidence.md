# AS-002-HOST-02 — Runit inventory and supervisor staging candidate

Date: 2026-12-18. Base revision 3a8f8cb69a2ac620f522ce113509a0645184ba26.

Six operator-provided run/log-run texts (three existing services) were reconstructed locally; SHA-256 matched each reported digest (6/6). Original texts and device-specific paths are not published.

Review findings: SSH foreground exec is appropriate and must be preserved; its effective security configuration is separate from the launcher. Existing watchdog uses foreground exec. Existing backup shell loop retries after one hour even on failure, without an explicit failure receipt or timeout. Private log locations are inconsistent; actual rotation configuration not fully inspected. Common supervisor restart cause remains unknown.

The new pure renderer produces eight relative staging entries with proposed modes for two Astra-owned service names, including down markers and log config (1 MiB rotation, five old files). It does not write files, install services, replace SSH, or start processes. Workers must be reviewed foreground programs; no backup scheduler or authenticated watchdog worker is implemented by this renderer. Argument quoting is not a security sandbox: caller must supply trusted commands and paths. Log ownership, actual svlogd rotation, activation and process lifecycle still require device tests. A down marker is not a runtime stop or security control; never put the unreviewed output in the live supervisor directory.

Local verification on Linux, Python 3.13:
- RED: test import failed before supervisor module existed (missing-implementation RED, no behavioral RED claim).
- GREEN: 7 unittest methods passed (disabled service plan, shell syntax, literal argument and worker exit propagation, missing logger config, log path quoting, invalid paths, invalid command).
- supervisor.py SHA-256: 20b797dca510928476f7f32344e56ac72fe47dbccf7673274d2d54809e954175
- test_supervisor.py SHA-256: 2030821cd41f20b4f218bd56564154965c57712e0a412607c3f34b22edb660eb

Run from host/native: python3 -m unittest -v test_supervisor

Actual Linux shell execution only for harmless isolated fixture; no real runit/Android test, backup execution, or service modification. Independent review and live migration HOLD. Next collect only the restricted guest clock/helper and backup program/unit texts (not SSH keys, authorization lists, backups or personal logs). Battery probe review and long-duration acceptance unchanged.
