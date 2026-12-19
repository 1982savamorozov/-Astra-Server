# AS-003-04-16 SSH/SFTP and Interactive Terminal Implementation Plan

> **For agentic workers:** Implement task-by-task with TDD and retain exact CI receipts. Do not merge this branch or change main.

**Goal:** Add purpose-separated SSH terminal and SFTP to Astra Server for Termux, Debian AVF and remote Linux profiles.

**Architecture:** ConnectBot termlib renders the terminal; existing JSch provides pinned SSH shell/SFTP channels; the existing AndroidKeyStore-backed Vault stores distinct purpose-bound identities. Existing STATUS/MANAGEMENT formats remain byte-compatible.

**Tech Stack:** Kotlin, Jetpack Compose, JSch 2.28.9, Bouncy Castle 1.87, ConnectBot termlib 0.4.0, Android API 28/36, OpenSSH fixture.

**Spec:** `docs/superpowers/specs/2026-12-19-as-003-04-16-ssh-sftp-terminal-design.md`

## Global Constraints

- minSdk 28; compileSdk 36; JDK 17; existing AGP/Kotlin/Gradle baseline unchanged.
- No new Android permissions beyond existing INTERNET.
- No production/POCO provisioning, main merge, live restore or release.
- No STATUS/MANAGEMENT credential format or AAD changes.
- TERMINAL and SFTP credentials are separate, per profile and host-pinned.
- No SSH agent, X11 or TCP forwarding; terminal commands execute only on the selected SSH host.
- Private keys, host pins, terminal/file contents and raw server output never enter public logs/artifacts.

## Review Focus

- Host validation for DNS, IPv4, IPv6, port 22, malformed host key and Tailscale MagicDNS.
- Vault ciphertext replay, endpoint mutation, profile deletion and TERMINAL/SFTP cross-purpose substitution.
- Terminal output flood, partial UTF-8/escape sequences, resize races, activity disposal and write-queue saturation.
- SFTP traversal, symlink/TOCTOU behavior, overwrite races, partial upload/download and cancellation cleanup.
- Server-side policy differences between rootless Termux and Debian/remote chroot-capable hosts.

---

### Task 1: Pin and qualify ConnectBot termlib

**Files:**
- Modify: `native-app/app/build.gradle.kts`
- Modify: `native-app/app/gradle.lockfile`
- Modify: `native-app/gradle/verification-metadata.xml`
- Modify: `AGENTS.md`, `MASTER_DEVELOPMENT_PROMPT.md`
- Create/update: third-party notice and dependency evidence for termlib/libvterm.

**Interfaces:**
- Adds only `org.connectbot:termlib:0.4.0`; does not change existing JSch/BC pins.
- Public terminal APIs consumed later: `TerminalEmulatorFactory.create(...)`, `Terminal(..., keyboardEnabled = true, onImeVisibilityChanged = ...)`.

- [ ] Add the pinned dependency and required license attribution; keep compileSdk/minSdk unchanged.
- [ ] Generate and commit only the exact lock/verification entries for the resolved dependency graph.
- [ ] Run `gradle -p native-app --no-daemon --dependency-verification=strict :app:testDebugUnitTest :app:lintDebug :app:assembleDebug`.
- [ ] Expected: exit 0; existing JUnit suite green; APK minSdk 28 / targetSdk 36; strict verification passes; no other existing pin changes.
- [ ] Verify native library ABI packaging for arm64-v8a and x86_64; record termlib AAR SHA-256 and license evidence.

### Task 2: Add generic profiles and purpose-bound Vault identities

**Files:**
- Modify: `native-app/app/src/main/java/com/atomgroup/astraserver/connection/VaultFormat.java`
- Create: `connection/SshConnectionProfile.kt`, `connection/SshProfileStore.kt`
- Create: `connection/SshConnectionProfileTest.kt`, `connection/SshProfileStoreTest.kt`
- Modify only if required: `VaultStore.java`.

**Interfaces:**
- `SshCredentialPurpose { TERMINAL, SFTP }`.
- `SshConnectionProfile(id, name, scope, host, port, user, hostPin, terminalCredential, sftpCredential)`.
- `SshProfileStore.loadAll(context): List<SshConnectionProfile>`.
- `SshProfileStore.create(context, draft): SshConnectionProfile`.
- `SshProfileStore.enroll(context, profileId, purpose): SshConnectionProfile`.
- `SshProfileStore.delete(context, profileId)`.

- [ ] Write tests proving old STATUS/MANAGEMENT AAD values remain byte-for-byte identical and new purpose domains differ.
- [ ] Run the focused tests and verify RED on missing new-purpose implementation.
- [ ] Implement strict endpoint/profile parsing, metadata round-trip, pending enrollment, distinct UUIDs and immutable AAD binding.
- [ ] Verify deletion removes only the selected profile's Vault aliases/files; no remote revocation claim.
- [ ] Run `:app:testDebugUnitTest`; expected: all existing and new tests pass, old fixtures unchanged.

### Task 3: Implement pinned SSH shell and SFTP transports

**Files:**
- Create: `connection/JschTerminalSession.kt`, `connection/JschSftpClient.kt`, `connection/SftpPathPolicy.kt`, `connection/SftpTransfer.kt`
- Create: focused tests for path policy, transfer limits and channel policy.

**Interfaces:**
- Terminal adapter loads only TERMINAL-purpose credentials and opens `ChannelShell` with PTY `xterm-256color`.
- SFTP adapter loads only SFTP-purpose credentials and opens `ChannelSftp`.
- Both use strict pinned Ed25519 host verification, bounded connection setup, cancellation and deterministic cleanup.

- [ ] Write RED tests for wrong pin, wrong purpose, disabled forwarding, SFTP path traversal/symlink rejection, transfer cap and cancellation.
- [ ] Implement separate key-loading paths; do not refactor or weaken the accepted STATUS/MANAGEMENT adapter.
- [ ] Implement terminal input/output streaming with a bounded queue and PTY resize.
- [ ] Implement SFTP list/stat/upload/download/rename/mkdir/delete with streaming, atomic upload and explicit overwrite/delete policy.
- [ ] Run focused unit tests; expected: all negative policy cases fail closed and no whole-file buffering is used.

### Task 4: Add terminal and connection-profile UI

**Files:**
- Create: `ui/TerminalScreen.kt`, `ui/SshProfilesPanel.kt`
- Modify: `MainActivity.kt`, `strings.xml`, `values-ru/strings.xml`.

- [ ] Add profile create/edit/delete UI for Termux, Debian AVF and remote endpoints.
- [ ] Display the server fingerprint and purpose-specific public keys for manual authorization.
- [ ] Add an explicit terminal connect/confirm/disconnect flow. Show that arbitrary commands run with the selected remote account's privileges.
- [ ] Use termlib with inline images off, OSC52 clipboard writes disabled, URL auto-open disabled and bounded scrollback.
- [ ] Verify static UI contract in RU/EN; no password/private-key input, no automatic connection and no privileged permissions.

### Task 5: Add SFTP browser and safe file operations UI

**Files:**
- Create: `ui/SftpBrowserScreen.kt`
- Modify: profile navigation and RU/EN strings.

- [ ] Add directory listing/stat and explicit navigation.
- [ ] Add upload/download using Android document picker and app-private temporary staging.
- [ ] Add rename/mkdir/delete with explicit confirmation; overwrite is never implicit.
- [ ] Expose progress and cancellation; clean temporary files on all exit paths.
- [ ] Verify UI contract and unit tests; expected: no broad storage permission and no silent destructive operation.

### Task 6: Real OpenSSH product integration on API 28 and 36

**Files:**
- Create: `host/native-ssh-sftp-integration/fixture/**`, `run-ssh-sftp-product.sh`, `SshSftpProbe.kt`, workflow `.github/workflows/native-ssh-sftp-integration.yml`.
- Reuse the existing disposable emulator, artifact hashing and cleanup patterns without changing the closed management workflow.

- [ ] Build a disposable OpenSSH fixture with separate TERMINAL and SFTP public-key restrictions and synthetic files only.
- [ ] Run the actual product APK and instrumentation APK on API 28 and API 36.
- [ ] Verify PTY shell input/output, resize, host pin, terminal-key binding, SFTP operations, SFTP forced-command restrictions, transfer cap/cancellation, symlink/path rejection and cleanup.
- [ ] Expected: all phases pass on both APIs; no secrets or file contents in uploaded evidence; fixture/emulators removed.
- [ ] Run native unit tests/lint/build/strict verification and collect dependency/license evidence; do not rerun accepted AS-003-04-15 management tests.

### Task 7: Reconcile project records and prepare independent review

**Files:**
- Update: `AGENTS.md`, `MASTER_DEVELOPMENT_PROMPT.md`, `PROJECT_CHECKLIST_LIVE.md`, `CURRENT_CHECKPOINT.md`, `CHANGE_FIX_JOURNAL.md`, `REQUIREMENTS_MATRIX.json`, `REGRESSION_REGISTER.json`, `state.json`.
- Create: `docs/evidence/as-003-04-16/**`.

- [ ] Record exact base/head SHA, dependency digest, CI run/job IDs, JUnit XML counts, APK identity/hash, runtime receipts and cleanup evidence.
- [ ] Reconcile stale SHA fields in the current state/checkpoint against the actual PR #1 head before recording this task.
- [ ] Record limitations: physical device NOT_RUN, server provisioning NOT_RUN, stable release HOLD.
- [ ] Request independent review of the complete branch; do not merge or modify main.
