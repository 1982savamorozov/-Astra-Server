# AS-002-HOST-13 — isolated native supervisor trial
Date: 2026-12-18. Base 41e2d3bd12c6573bb0c25c9c0537427c95384c6f. HOST-12 operator reported restricted persistent key added and actual recovery observation authenticated. No new credentials created.
Local exact base Git blobs verified: avf.py d1faa625ac8f3b012df8b1f96f3946726c74c2c6, policy.py d0d545fbafea1b4ed71cddaf9bb34de749da3859, recovery.py 455701a54a47eafd6f8d901a18b404ddfebf154c, service.py 8757c53115a32d596310a92e6fe64501c2bda343, supervisor.py ca25a5cd7e1bef5202915840c1fa348a7aa97162.
Python 3.13.5 compile and actual 4/4 tests via python -m unittest -v test_runit_trial. Actual private staging, shell syntax, no overwrite, only native service; discovery result mocked, log fixture parsed, deadline exercised. No RED execution claimed. No runsv or ssh in local environment. Real device runit and native AVF discovery not yet tested by this trial.
Trial enumerates local interfaces (or explicit --interface) and requires exactly one candidate matching supplied guest address; pinned SSH subsequently checks peer identity. No network scan. Stages only watchdog and logger outside live service directory. Initially down, then explicit start, authenticated log, stop, restart and second observation; requests owned runsv exit, waits for return. No recovery dispatch, no guest backup service, no live autostart, no reboot. Normal failure attempts supervisor shutdown; if not confirmed preserve workspace and diagnose, not blindly delete. Abrupt termination, uninterruptible I/O and independently surviving descendants not guaranteed cleaned. No proof of long-duration, reboot or application health. Do not repeat existing backup/SSH restriction tests absent relevant change.
SHA-256:
- runit_trial.py bbfc2280b57c5010f29d71210e4af027ba3b82b5649829c26d4cab67098c84fc
- test_runit_trial.py 6c86382fe71848a19e2fd6dab6a56d66dde0c59b40b8c3849fef60f0050bc9b1
- green.log a1968a1df14d3f849cb4f14c8f93deaa09915ce5e66351c9af0dd7df8918c2c1
Device operator receipt pending. Independent review/release HOLD.

## First device attempt — early failure (2026-12-18)
Operator receipt for 18434f6e7e856daf4ac3d8be5e2641bae846d20e: all six source checksum lines OK, RUNIT_ERROR=PermissionError, RUNIT_TRIAL=FAIL, TRIAL_PRESERVED reported. No device-specific workspace path published. No DISCOVERY_MATCH or supervisor start marker; if output complete, failure occurred before trial staging and runsv launch. The likely source is socket.if_nameindex() on Android; actual errno not captured. The already implemented --interface option bypasses enumeration and still verifies candidate address and pinned SSH. Use previously established local interface (not published), inspect whether the preserved workspace contains a trial directory before retry, and capture only enumeration status/errno and trial markers. No source changes or tests claimed this turn. No reboot, root, key change or live service activation. Release HOLD.

## Successful device retry — 2026-12-18
Operator reported using the same verified trial sources from revision 18434f6e7e856daf4ac3d8be5e2641bae846d20e, retry with explicitly configured interface. Sanitized output:
```
INTERFACE_ENUMERATION=FAIL
ERRNO=13
DISCOVERY_MATCH=PASS
DISABLED_START=PASS
FIRST_AUTHENTICATED=PASS
STOP=PASS
RESTART_AUTHENTICATED=PASS
LOG_STATUS=PASS
SUPERVISOR_EXIT=PASS
RUNIT_TRIAL=PASS
```
Interface enumeration permission denial reproduced by operator; explicit interface discovery and seven isolated lifecycle checks reported successful. No source changes. Trial supervisor exited; workspace deletion not reported and is not claimed. No boot, long-duration, abrupt parent-death, live service replacement, guest backup daemon or actual recovery dispatch acceptance. No device-specific interface name, network identifier or workspace path published. Independent review/release HOLD.
