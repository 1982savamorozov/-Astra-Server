# AS-002-HOST-09 — device preflight preparation

Date: 2026-12-18. Base 9d94eaf9179b2e5b9423a2704f58fdd85582c745.

Native Termux and guest Debian must be treated as separate contexts. Probe local platform capabilities, then guest capabilities over existing independently pinned SSH. Use existing locally stored credentials and host-key alias; do not generate or publish keys, use trust-on-first-use, change authorized_keys, install dependencies, restart services, modify the acceptance marker, or change system time. An interactive passphrase is allowed for this initial operator test; unattended restricted credential validation remains a separate gate.

Actual local Linux Python 3.13.5 executions:
```
guest_exit=0
CONTEXT=guest
PYTHON_311=PASS
WAITID_WNOWAIT=PASS
BOOT_ID_READABLE=PASS
MOUNT_MATCH=PASS
SPACE_PREFLIGHT=PASS
negative_exit=1
CONTEXT=guest
PYTHON_311=PASS
WAITID_WNOWAIT=PASS
BOOT_ID_READABLE=PASS
MOUNT_MATCH=FAIL
SPACE_PREFLIGHT=FAIL
native_exit=1
CONTEXT=native
PYTHON_311=PASS
WAITID_WNOWAIT=PASS
BOOT_ID_READABLE=PASS
SSH_PRESENT=FAIL
RUNSV_PRESENT=FAIL
```
Guest positive and deliberate wrong-source negative used the local root filesystem only. Native tool absence is a real local limitation, not an Android result. Probe creates and waits for one harmless short-lived child. It reads boot ID only to validate UUID syntax, prints no ID. Mount and capacity checks are read-only and do not prove physical identity, writability or actual restore. Capacity threshold 448 MiB follows prior maximum default estimate. Tool presence does not prove service operation.

SHA-256 device_probe.py: 3da240904c2d16ce58a3ce6480e0d1ce535334fed988eb5b7af6740b34ba1dad
Git blob: cf10336ab2e3e4ed2a5623e97a5c13993143ae16

Operator: retrieve probe from exact published revision, verify SHA-256, run with native argument in Termux; stream same verified script as stdin to python3 - guest with locally configured mount path and expected source over strict pinned SSH. Record only PASS/FAIL and exit statuses. No actual device execution claimed. No device source values or credentials in repository. Real unattended candidate SSH and wrong-host-key tests, boot recovery, actual guest backup write/restore, independent review and release remain HOLD.

## Operator receipt — 2026-12-18

Operator-provided terminal output for published probe 305d22c0b83c6b3a4d8c60566097b05f1fd94b93; verified download reported OK. Sanitized receipt (no private paths, identity or boot values):
```
CONTEXT=native
PYTHON_311=PASS
WAITID_WNOWAIT=PASS
BOOT_ID_READABLE=PASS
SSH_PRESENT=PASS
RUNSV_PRESENT=PASS
NATIVE_EXIT=0
CONTEXT=guest
PYTHON_311=PASS
WAITID_WNOWAIT=PASS
BOOT_ID_READABLE=PASS
MOUNT_MATCH=PASS
SPACE_PREFLIGHT=PASS
GUEST_EXIT=0
```
Manual pinned SSH with interactive key passphrase reported successful. This is operator evidence, not independent review or validation of unattended candidate authentication. Tool presence is not runit lifecycle acceptance. Mount source/capacity is not physical disk identity or write/restore acceptance. Device changes and release remain HOLD.
