# AS-002-HOST-01 — native host core candidate

Scope: portable discovery and pure watchdog policy, NOT a deployable service. Python standard library only. No private device values, SSH identities, live configuration, raw logs or backups. The four existing native scripts were supplied by the device operator; their reconstructed text SHA-256 matched all four reported digests locally. The originals are not published.

Discovery accepts an explicitly configured Linux interface and observed guest suffix. Only IPv4 /24 subnets within 10/8 are supported. Output is an address candidate, never proof of peer identity. A fixed guest suffix is an AVF implementation assumption, not a supported cross-device contract. Unsupported layouts fail closed. No network scan.

Policy distinguishes discovery failure, unreachable transport, banner-only, auth failure and authenticated observations. Defaults: 3 consecutive unreachable samples, 300 s minimum interval, 3 attempts per in-memory failure episode. Successful authentication resets the budget; banner and address changes do not. This module only returns decisions. It does not authenticate, launch activities or adjust clocks. The budget is NOT durable across process restarts. A production integration must handle persistent restart limits, trusted local peer identification, independent clock status and application health, and refuse recovery on host-key/authentication failure. No runtime recovery claim.

Reproduce local tests:
```sh
cd host/native
python3 -m unittest -v test_host
```
Observed in isolated Linux environment: 10 tests passed, including negative subnet and address cases, monotonic timing, failure classification, bounded retry and address changes. Android ioctl and real SSH/recovery not exercised. No RED execution claimed.

## Audit of deployed scripts (not deployed changes)
- Discovery: suffix inferred from prior observations; validate candidate and verify a separately provisioned pinned host key.
- Watchdog: banner-only UP can mask authentication/clock errors; one recovery attempt blocks further attempts until a banner returns. New core separates observations and supports bounded retry decisions, but the live script is unchanged.
- Config backup: same-day snapshot can be stale; no explicit interprocess lock, possible concurrent target race; omits some supervisor configuration; archive integrity is not restoration. Need a complete allowlist, lock, atomic publication, retention and isolated restore tests. Never copy unrelated boot scripts or credential-containing configurations into the public repo.
- Boot: relies on Termux wake lock and services initialization; no proof of reliable first-unlock boot or whole-app termination recovery. Preserve active setup until reviewed.

Next: collect allowlisted runit service definitions and restricted guest helper source, excluding keys and unrelated scripts; design authenticated read-only observation and separately authorized clock synchronization. Then backup/restore and boot candidates. No installation, signing, production changes, paid resources or release acceptance. Battery probe independent review still HOLD.

## AS-002-HOST-02
Supervisor renderer in supervisor.py returns an inert staging plan for two Astra-owned services. It does not install or activate anything. See [inventory and evidence](../../docs/host/AS-002-HOST-02-evidence.md). Seven local test methods passed. Actual worker integration, backup scheduling, runit and Android validation remain pending.

## AS-002-HOST-03
Guest policy and isolated restore candidate in guest.py. Reproduce: `python3 -m unittest -v test_guest`. Restore only explicitly allowed regular files from administrator-controlled immutable local snapshots into a new private staging directory. No live destination, metadata replay, archive-defined links or arbitrary archive support. Proposed clock decisions do not change time; trusted SSH context, runtime timeout and privilege integration still required. See [evidence](../../docs/host/AS-002-HOST-03-evidence.md).

## AS-002-HOST-04
`recovery.py` adds a pinned ED25519 SSH observation candidate and SQLite reservation wrapper reusing `policy.py`. Run `python3 -m unittest -v test_recovery`. State must be explicitly provisioned in a private local directory; errors must stop recovery. Host reboot requires authenticated observation before further recovery. Only actual successful SSH command would be AUTHENTICATED; this does not establish guest workload health. No live SSH tested; provision a dedicated restricted credential separately without weakening existing keys. Caller must serialize observations and dispatch and never replay a reservation. See [evidence](../../docs/host/AS-002-HOST-04-evidence.md).

## AS-002-HOST-05
`backup.py` writes allowlisted regular-file configuration archives compatible with `guest.stage_restore`, verifies by isolated restore before commit and rotates only managed verified copies. `run_scheduler` is opt-in foreground scheduling logic with proposed 24h/1h intervals, default retention 7. Run `python3 -m unittest -v test_backup`. Trusted private roots and explicit provisioning are required; the marker is not physical mount attestation. No live restore, credentials, metadata/app data preservation, durable schedule or deployment. See [evidence](../../docs/host/AS-002-HOST-05-evidence.md).

## AS-002-HOST-06
`worker.py` connects a private explicitly provisioned SQLite schedule to the existing backup writer. `backup_tick` checks a configured mount/device and available space before writing. Run `python3 -m unittest -v test_worker`. Mount predicate mocked in tests; no actual device identity proof. State directory must be separate from backup root. Trusted epoch time required; rollback fails closed. Start-based retry reservation prevents immediate duplicate jobs after restart, but not exactly-once across snapshot commit and receipt. No executable worker or service activation yet. See [evidence](../../docs/host/AS-002-HOST-06-evidence.md).

## AS-002-HOST-07
`service.py` provides opt-in foreground `run`/`once` for separate observation-only watchdog and local backup workers, and `plan both` for JSON of an inert supervisor layout. It does not initialize databases, install or start services automatically. Private, trusted local JSON configuration and existing provisioned state are required. No recovery dispatch, remote guest backup or physical charge control. `python3 -m unittest -v test_service` tests real local subprocess timeout, private config and shell syntax; the adapter dependencies are mocked. Do not activate on the live device. See [evidence](../../docs/host/AS-002-HOST-07-evidence.md).

## AS-002-HOST-08
`run_bounded` now keeps the session leader unreaped until process group cleanup, including on normal exit; Linux `waitid(...WNOWAIT)` required. `python3 -m unittest -v test_integration test_service`: 13/13 local PASS after behavioral RED. Real local CLI backup/restore and schedule restart check; not the physical guest backup disk. No claim for parent SIGKILL, detached descendants or Android compatibility. See [evidence and review findings](../../docs/host/AS-002-HOST-08-evidence.md).

## AS-002-HOST-09
`device_probe.py native` reports Python, real waitid capability, boot ID readability and tool presence. `device_probe.py guest <mount> <expected-source>` reports guest capability plus configured mount-source and free-space checks. It does not expose the boot ID or mount source, write to the backup volume, authenticate SSH itself or activate services. See [evidence and operator procedure](../../docs/host/AS-002-HOST-09-evidence.md). Actual device results pending.

## AS-002-HOST-09 receipt / HOST-10 preparation
Operator reported both capability probes PASS (5/5 each) and manual pinned SSH. Unattended auth remains pending. `device_backup_trial.py` is an explicitly invoked disposable local trial, using a fresh temporary directory on the configured mount and separate local state. No live backup directories or keys are read. Locally tested on root filesystem; actual guest trial pending. See [trial evidence](../../docs/host/AS-002-HOST-10-evidence.md).

## AS-002-HOST-10-FIX01
`device_backup_trial.py` accepts optional `--workspace` pointing to an empty, canonical, private 0700, operator-owned direct child of the verified mount named astra-stage-XXXXXXXX. The parent mount remains protected. Provisioning is separate, never done by Python; no automatic sudo or permission changes. The trial cleans its own nested temporary directory, not the supplied workspace. Local unprivileged RED/GREEN and negative tests recorded; actual device retry pending. See [evidence](../../docs/host/AS-002-HOST-10-evidence.md).

## AS-002-HOST-10-FIX01 device receipt
Operator reported six source digests and eight PASS markers for the disposable guest trial, including unchanged parent permissions and empty staging removal. See updated [evidence](../../docs/host/AS-002-HOST-10-evidence.md). This does not activate the backup service or establish unattended SSH. Next HOST-11 read-only effective SSH configuration preflight, restricted credential design and isolated lifecycle tests.

## AS-002-HOST-11
Effective server configuration and SSH modes recorded from operator output. Dedicated unattended monitoring identity is proposed only. Never reuse the administrative or clock-adjustment key for unattended observation. Verify exact pin and server-side per-key restrictions, then real positive/negative sessions. No live authorization changes without explicit approval. See [SSH evidence and plan](../../docs/host/AS-002-HOST-11-evidence.md).

### HOST-11 temporary SSH trial
Owner approved one restricted observation key. `ssh_trial.py` uses the existing pinned administrative identity to add a temporary expiring restricted key, tests real sessions, then removes only its own exact authorization line. Local fixture checks only; operator execution pending. Do not edit authorized_keys concurrently during the trial. No worker activation or global sshd changes.

### HOST-11-FIX01
Mixed ordinary known_hosts algorithms no longer cause false rejection when exactly one valid ED25519 record exists. Marked records and ambiguous ED25519 still fail closed. Local RED/GREEN 6/6 via python3 -m unittest -v test_ssh_trial. Device retry pending; existing host trust and temporary key restrictions unchanged.

## AS-002-HOST-11 receipt / HOST-12
Temporary restricted SSH trial passed all eleven checks on operator device, including removal. `observation_key.py install|check|revoke <address> <user> <alias> <admin-key> <known-hosts>` explicitly provisions one separate persistent observation identity and validates the real recovery adapter when executed on device. State under private ~/.ssh/astra-observer is never overwritten; retain it for exact revocation. No root, service activation, global config changes or arbitrary commands. Do not edit authorized_keys concurrently. Local 5/5 fixture tests only; actual device installation pending. See [HOST-12 evidence](../../docs/host/AS-002-HOST-12-evidence.md).

## AS-002-HOST-12 receipt / HOST-13
Operator reported persistent restricted identity installed and actual recovery adapter authenticated. `runit_trial.py` creates a disposable native observation-only service in a fresh source workspace, outside active runit directory. It uses existing restricted identity and verifies candidate discovery against the supplied current address. `--interface` permits explicit interface when automatic enumeration is unavailable. Actual runit trial is device-only; local helper tests 4/4. Do not remove the workspace if supervisor exit is unconfirmed. No boot or recovery activation. See [HOST-13 evidence](../../docs/host/AS-002-HOST-13-evidence.md).

## AS-002-HOST-13 device receipt
Operator reported enumeration EACCES (errno 13), then all seven isolated native runit lifecycle checks PASS with an explicit interface. Use explicitly configured interface on platforms that deny enumeration; no permission escalation. The test did not activate production services or recovery, and did not verify boot or sustained uptime. HOST-14 must establish a safe launch contract; transport unreachability is not proof that the VM has stopped. See [receipt](../../docs/host/AS-002-HOST-13-evidence.md).

## AS-002-HOST-14 launcher inspection
Existing legacy watchdog requests Android Terminal activity startup on repeated failures; this is not a trusted VM status or idempotent launch contract. The new candidate remains observation-only. Restricted AVF status API accessibility and device behavior must be established before enabling recovery. See [HOST-14 evidence](../../docs/host/AS-002-HOST-14-evidence.md).

### HOST-14 AVF capability receipt
Operator reported AVF binary present but list exit 1. Trusted VM state remains UNKNOWN; exact reason not established because diagnostic output was suppressed. No automatic dispatch enabled. One error-category probe only; if restricted, retain observation-only and continue other independent work. Do not equate SSH failure or unsuccessful listing with VM absence.

## AS-003-04-01 isolated status candidate
`status_snapshot.py` emits the bounded version-1 resource snapshot defined in [evidence](../../docs/host/AS-003-04-01-evidence.md). From this directory: `python3 -m unittest -v test_status_snapshot`. Local 10/10 PASS; no authentication, service health, installation or deployment. Scope is a label, not proof of guest identity. Do not modify the existing observer key or forced command.

## Shared v1 fixtures
Run `python3 -m unittest -v test_status_fixtures` from host/native. The same 28 cases are consumed by the native Kotlin test. Existing producer unchanged.
