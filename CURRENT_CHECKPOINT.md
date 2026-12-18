# Checkpoint AS-001
2026-12-18. Upstream 5f808fec62b85d22a403725646f488ca9e0ea537. Seven upstream source files matched by connector and patch anchors validated in memory. Build workflow prepared, not executed. Next: manually dispatch standard public runner; verify logs, artifact signature, then real-device test. Release HOLD.

## Parallel checkpoint AS-002 (2026-12-18)
Owner-approved host toolkit scope. See docs/host/AS-002.md for operator-reported observations and remaining gates. Next: collect allowlisted source files without credentials, compare against deployed versions, normalize for reproducibility and add tests. No host code or APK accepted for release. Existing AS-001 checkpoint remains active and unchanged.

### AS-002-BAT-01
Candidate battery reader in host/battery. Pure Java tests PASS (37 assertions); Android adapter compilation, Flutter integration and device checks pending. Next: verify SDK provenance, compile adapter and export allowlisted host source. AS-001 release HOLD unchanged.

### AS-002-BAT-02
Prepared host/battery/tools/verify_compile.py. Run from a pinned checkout on device with Python 3 and JDK 17+; network is only for build-time SDK download. Collect SDK_ARCHIVE_VERIFIED, SDK_JAR_SHA256 and AS_002_BAT_02_COMPILE_PASS or exact failure. No runtime acceptance. Existing host and client release gates unchanged.

### AS-002-BAT-03
BAT-02 operator-reported compile PASS, official JAR hash matched. Prepared host/battery/probe and tools/build_probe.sh. Next: execute pinned unsigned build using verified local JAR, review exact source and APK before signing/installing, then compare actual sensor readings. AS-001 and AS-002 release HOLD; host source export pending.

### AS-002-BAT-03 build receipt
Unsigned build operator-reported PASS for 0972c7bc286b35cd78b36628c02573a8e16ccb06. Next: read-only local artifact inspection, independent review AS-002-BAT-03-REVIEW-01, then test signing and device acceptance if gates pass. Release HOLD.

### AS-002-BAT-03 inspection receipt
Unsigned APK hash and manifest operator-reported PASS; DEX verification and independent review pending, signing/installation HOLD. Continue separate host diagnostics: supervised service identities changed during the 24-hour trial; determine whether the supervisor or phone restarted and whether guest uptime was affected. Do not reset the existing acceptance marker or claim uninterrupted uptime. Release HOLD.

### AS-002 host stability update
Guest monotonic uptime is consistent with survival of the native supervisor restart; native restart cause remains open. Operator reports internet loss, an unverified hypothesis rather than established causation. Inspect log coverage including rotations and obtain Android exit history when available. Preserve original acceptance marker. See docs/host/AS-002-stability.md. APK review/signing HOLD unchanged.

### AS-002-BAT-03 repeat build receipt
Operator-reported APK_CONTENT_REBUILD_PASS for revision 0972c7bc286b35cd78b36628c02573a8e16ccb06. Three member payloads match byte for byte; whole-archive reproducibility not established. Independent review AS-002-BAT-03-REVIEW-01 remains pending; no further identical builds required. Signing and installation HOLD. Parallel next step: read-only collection of explicitly allowlisted native host source files, compare with earlier local digests, inspect for device-specific values before publishing normalized source. Host runtime and AS-001 release gates unchanged.

### AS-002-HOST-01
Four native scripts collected via operator output and reconstructed hashes matched 4/4. Portable source candidate in host/native; 10 local tests PASS. Not a replacement for installed watchdog. Next: allowlisted runit and guest helper source export, authenticated read-only adapter, durable recovery limits, backup/restore and boot candidate tests. Keep host runtime unchanged and original acceptance marker intact. Independent battery probe review/signing HOLD.

### AS-002-HOST-02
Runit inventory 6/6 SHA-256 reconstruction PASS. Staging-only supervisor renderer and seven local tests in host/native. Next: collect restricted guest helper/backup source and units without keys or logs; implement authenticated read-only observation and persistent recovery limits, backup scheduler and restore tests. No active service migration. Battery probe independent review and long-duration acceptance HOLD.

### AS-002-HOST-03
Five guest helper/unit texts reconstructed, SHA-256 matched 5/5; Bash syntax PASS 3/3. Added pure clock decision and isolated regular-file restore candidate, 7 Linux unittest methods PASS. No live restore, clock mutation, install, scheduler integration or full APK integration. Next: reviewed authenticated read-only observation and durable recovery budget; portable backup writer/scheduler and metadata-preserving restore design; then integrate workers in disabled supervisor staging. Independent battery review and release HOLD.

### AS-002-HOST-04
Added pinned SSH observation candidate and SQLite-backed persistent reservation wrapper around existing WatchdogPolicy. Local Linux tests 10/10 PASS; actual SQLite files and eight concurrent threads, SSH boundary mocked (OpenSSH unavailable). Source and logs in docs/host/AS-002-HOST-04-evidence.md. After host boot identity change no recovery until authenticated observation. Missing/corrupt state fails closed; no automatic reinitialization. No recovery dispatch, real SSH, Android, power-loss, or application-health claim. Next: portable backup writer/scheduler and serialized worker integration; scoped credential provisioning, real SSH and recovery tests, independent battery review. Release HOLD.

### AS-002-HOST-05
Portable allowlisted configuration snapshot writer, verified isolated restore, managed rotation, and foreground scheduling candidate in host/native/backup.py. Linux Python 3.13.5: 9 tests passed; exact guest.py base blob verified locally; real temporary archives, locking and restores; scheduler delays simulated. Defaults proposed: 7 copies, 24-hour success interval, 1-hour failure retry. No deployment, physical mount attestation, metadata-preserving or application-data backup, persistent scheduler state, power-loss or Android tests. Next: review/fix candidate gaps, portable inventory and mount preflight, persistent scheduling and serialized worker integration; real SSH/recovery, independent battery review. Release HOLD.

### AS-002-HOST-06
Persistent backup schedule, storage preflight and integration of backup_tick with existing snapshot and staged restore. Local Linux Python 3.13.5: 11/11 tests PASS, including actual SQLite, abrupt child-process exit, actual archive and restore with exact prior source blobs. Mount predicate mocked; no physical-device, actual service, Android, or power-loss acceptance. Schedule is start-based with trusted epoch time, rollback blocks execution; crash after snapshot commit before receipt can make an additional copy after retry. Next: separately reviewed worker executable and inert supervisor staging, inventory collection and real mount identity validation, authenticated SSH/recovery and battery independent review. Release HOLD.

### AS-002-HOST-07
Added foreground entry point service.py for separate observation-only watchdog and local backup workers, subprocess deadlines, sanitized JSON status and inert supervisor plan. Local Linux Python 3.13.5: 11/11 tests PASS, actual child execution/timeout/private files and shell syntax with exact supervisor blob; mocked adapter calls and status boundaries. No real SSH or actual backup through this entry point, recovery dispatch or service activation. Next: AS-002-HOST-08 review cumulative native candidate, fix prioritized integration/security defects, prepare explicit provisioning and isolated full-stack tests including real SSH and local backup on the correct filesystem. Independent battery review and release HOLD.

### AS-002-HOST-08
Cumulative developer review of native modules (not independent review). Fixed reproducible normal-exit process-group leak: preserve unreaped leader with waitid WNOWAIT, signal owned group before reaping; bounded wait. Behavioral RED 1 failure, GREEN 13/13 (2 integration + 11 affected service regressions). Actual Linux CLI backup, schedule reopening, no immediate duplicate, restore content match; real local root filesystem preflight, no mount predicate mock for this test. Not the phone backup disk. Next AS-002-HOST-09: isolated device provisioning and read-only pinned SSH/boot capability validation; split native/guest deployment contexts, separately validate recovery budget/dispatch and stale inventory, actual backup device, review parent-death cleanup. Battery independent review and release HOLD.

### AS-002-HOST-09 — device preflight prepared
Read-only device_probe.py prepared and exercised locally: guest root-mount positive exit 0, wrong-source negative exit 1, native capability probe exit 1 because SSH and runsv absent. No actual device execution. Next collect sanitized Termux and Debian probe outputs over existing pinned SSH, without changing credentials or services; then separately provision restricted unattended SSH and isolated guest backup. Native watcher and guest backup remain separate contexts; no runit installation. Release HOLD.

### AS-002-HOST-09 — operator receipt and AS-002-HOST-10 preparation
Operator reported verified probe download, native 5/5 PASS, guest 5/5 PASS, both exit 0, manual pinned SSH with passphrase successful. Device preflight complete at operator-evidence level. New device_backup_trial.py exercised locally on root filesystem with exact base modules: six PASS markers, wrong-source negative exit 1. Next execute disposable guest trial on configured mount without elevated permissions or existing backup writes. Actual device write/restore, unattended restricted SSH, runit lifecycle, recovery and independent review remain HOLD.

### AS-002-HOST-10 — device trial blocked
Operator reported MOUNT_PREFLIGHT=PASS and MOUNT_WRITE=FAIL on the pinned trial. The trial stopped at temporary directory creation before backup or restore. Exact OSError not reported; permissions, read-only mount or other filesystem restriction remain possible. Next read-only inspection of mount flags, directory ownership/mode, effective access and existing backup service identity. Do not change permissions, run downloaded code as root, or retry until cause is established. Release HOLD.

### AS-002-HOST-10-FIX01
Operator diagnosis confirms mount read/write, root-owned mode 0755, ordinary account write denied, existing oneshot service default root and last Result=success. Exact original errno unavailable, but permission mismatch explains the failure and was reproduced locally as an unprivileged user on a root-owned 0755 mount. Added optional strictly validated private empty workspace on the same mount, plus errno reporting. Actual local unprivileged CLI backup/restore six PASS markers, root mount permissions unchanged, invalid/nonempty workspace rejected. Next operator explicitly provisions a fresh disposable 0700 child using existing Debian sudo rights (only mkdir/chown of that child and rmdir; never execute downloaded Python as root or alter parent/live archive permissions). Run trial unprivileged and collect result. If sudo denied, stop without modifying sudoers. Device trial and release HOLD.

### AS-002-HOST-10-FIX01 — device receipt
Operator reported six verified source digests and eight PASS markers for the pinned disposable guest backup/restore trial. Actual configured mount accepted, fixture backup and content restore succeeded, immediate duplicate refused, test data and staging directory removed, parent permissions unchanged. Close isolated backup trial at operator-evidence level. No live backup migration, full metadata/application data restoration, power-loss, or independent acceptance. Next HOST-11: read-only SSH effective-configuration preflight and design isolated restricted unattended credential trial; no modification of live authorized_keys or sshd configuration without owner approval. Actual runit lifecycle and recovery dispatch remain pending. Release HOLD.

### AS-002-HOST-11 — effective SSH configuration receipt and authorization gate
Operator supplied effective sshd configuration for current guest user: public key auth enabled, password/keyboard-interactive/root login disabled, StrictModes enabled; user shell/TTY, user RC and TCP/agent forwarding not globally disabled, no forced command. User SSH directory and authorized_keys modes 0700/0600. These are server/user-match settings, not proof of per-key restrictions. Existing manual identity requires a passphrase. Proposed dedicated ED25519 observation-only identity, exact independently trusted host pin, per-key restrict plus a root-independent fixed command gate denying everything except /usr/bin/true, no sudo or privileged command, private local key file. Live authorized_keys changes require explicit owner approval; isolated restricted authentication and negative tests pending. No existing keys or sshd settings modified. Pin uniqueness not yet checked. Release HOLD.

### AS-002-HOST-11 — owner approval and temporary credential trial
Owner explicitly approved adding a separate restricted observation SSH key. Prepared ssh_trial.py, locally checked Python compilation, unique ED25519 pin parsing, fixture authorization editor add/remove and preservation, and actual local shell gate. No real OpenSSH available in local environment. Trial uses existing account with per-key restrict, exact command gate, one-hour UTC expiration and temporary local identity. Operator runs it from Termux; actual positive/negative sessions and removal remain pending. No permanent key, global configuration change, recovery dispatch or service activation. Release HOLD.

### AS-002-HOST-11 — device trial stopped before trusted pin
Operator reported verified script checksum and SSH_TRIAL=FAIL, without TRUSTED_PIN=PASS or any key-addition marker. Source inspection places the observed failure before key generation and authorization editing, assuming complete output. Exact exception was suppressed by the trial wrapper; root cause not yet established. Next read-only validation of candidate address, existing known_hosts lookup return code, matching row count, key types and unique ED25519 blob validity without publishing any identity material. Do not retry mutation or weaken host checking before resolving the failure. Owner approval for restricted key remains valid; release HOLD.

### AS-002-HOST-11-FIX01
Operator read-only receipt: valid guest address, known_hosts present, lookup exit 0, three ordinary algorithm records (ED25519, RSA, ECDSA), exactly one ED25519. Original parser incorrectly required one total record. Behavioral RED reproduced on exact prior Git blob; corrected parser filters ED25519 only after rejecting malformed/marked records, still requires exactly one valid ED25519. Python compile and 6/6 local tests GREEN. Added sanitized exception-class output. No actual SSH session or authorization change this turn. Next operator retry pinned temporary restricted key trial. Release HOLD.
