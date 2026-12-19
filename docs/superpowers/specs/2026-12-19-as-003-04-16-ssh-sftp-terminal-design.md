# AS-003-04-16 — SSH/SFTP and interactive terminal design

**Date:** 2026-12-19  
**Status:** OWNER-APPROVED SCOPE; IMPLEMENTATION IN PROGRESS  
**Project:** Astra Server  
**Baseline:** `f437b0cecfba7f2807320d97afa0da5bb5fc2ead` — current open PR #1 head.  
**Task:** `AS-003-04-16-SSH-SFTP`

## Intent

Add usable SSH connections to the native Astra Server Android app for local Termux, Debian AVF and user-configured remote Linux/VPS hosts. Provide a real interactive SSH terminal and SFTP file operations without weakening the existing status or management credentials.

The owner explicitly approved interactive SSH terminal access with arbitrary commands on the selected remote host and selected ConnectBot termlib as the terminal renderer on 2026-12-19.

## Goals

- Maintain multiple named connection profiles with host, port, user, independently verified Ed25519 host key and target kind (Termux, Debian AVF or remote).
- Support ordinary DNS names, IPv4/IPv6 literals and Tailscale IP/MagicDNS endpoints. No Tailscale SDK or special network permission is required.
- Generate distinct app-owned Ed25519 identities for TERMINAL and SFTP purposes. Private keys remain in the existing AndroidKeyStore-backed Vault; public keys may be shown for manual server authorization.
- Preserve the exact existing STATUS and MANAGEMENT Vault AAD formats, metadata formats and behavior. No silent migration or key reuse.
- Provide an interactive PTY terminal with keyboard input, terminal resizing, bounded scrollback and explicit disconnect.
- Provide SFTP list/stat/upload/download/rename/mkdir/delete with streaming, progress, cancellation, bounded transfers and explicit destructive confirmations.
- Preserve RU/EN strings, Android minSdk 28, compileSdk 36, existing permissions and the current Kotlin/Compose/JSch/Bouncy Castle baseline unless a compatibility test proves a change is necessary and the owner separately approves it.

## Non-goals

- No local Android shell, root escalation, privilege changes or command execution outside the explicitly selected SSH host.
- No automatic provisioning or editing of sshd, authorized_keys, firewall, users, chroot or Tailscale configuration.
- No import, export or migration of existing Termux/Debian private keys.
- No SSH agent, X11 or TCP port forwarding; no always-on/background terminal service.
- No live server changes, POCO provisioning, production deployment, live restore or stable release.
- No reuse of STATUS, MANAGEMENT, TERMINAL and SFTP credentials across purposes.

## Approaches considered

1. **ConnectBot termlib + existing JSch + existing Vault — selected.** Reuse the app's Compose stack and JSch 2.28.9 transport; termlib supplies terminal emulation only. It supports 256/true color, selection, zoom, resize, Compose keyboard handling and bounded 1,000-line scrollback. Inline images remain disabled. This avoids implementing a terminal emulator or introducing a WebView.
2. **Google vtfx — rejected for this slice.** Its newer architecture is attractive, but its API and dependency publication are not stable enough for this app's current build baseline.
3. **Custom terminal emulator — rejected.** It would duplicate complex VT parsing, keyboard, resize, selection and accessibility behavior and create avoidable maintenance/security risk.

## Selected architecture

### Terminal

- Pin `org.connectbot:termlib:0.4.0`; use its `TerminalEmulatorFactory` and Compose `Terminal` component. The library is a renderer/emulator, not an SSH client.
- Use the existing JSch 2.28.9 for SSH and `ChannelShell` with an explicit PTY type `xterm-256color`. Feed remote output to the emulator and write emulator keyboard bytes to the SSH channel using a bounded I/O queue.
- Apply strict Ed25519 host-key pinning before authentication/channel use. Disable SSH agent forwarding, X11 and TCP forwarding.
- A TERMINAL-purpose Vault identity is the only identity the terminal adapter may load. The selected remote account's server-side permissions determine what arbitrary commands can do; the app does not promise root or unrestricted host privileges.
- Set `InlineImages.Off`, do not wire OSC 52 clipboard writes, and do not auto-open detected URLs. Pasting is user-initiated only.
- Close channel, session, I/O workers and native emulator deterministically when the user disconnects or leaves the session.

### SFTP

- Use a separate SFTP-purpose Vault identity and JSch `ChannelSftp`; never reuse the TERMINAL identity in the SFTP adapter.
- Stream with a fixed-size buffer; enforce a hard per-transfer byte cap, progress-based inactivity timeout, cancellation and cleanup. Do not buffer whole files in memory.
- Upload through a same-directory temporary name and rename only after a complete transfer. Download to an app-private temporary file and publish to the user-selected document only after verification/completion.
- Reject NUL, lexical `..`, malformed paths and symlink components for destructive operations. Require confirmation for delete and overwrite. Server-side account permissions/chroot remain the primary boundary; client checks are not a substitute for server confinement.
- Termux is rootless: do not claim `ChrootDirectory` enforcement there. Keep Termux access within its app sandbox. For Debian/remote hosts, document a dedicated unprivileged SFTP account and server-side chroot/permissions where supported.

### Profiles and Vault

- Add a new generic profile store for named Termux, Debian and remote endpoints; do not overload the existing fixed-loopback `StatusProfile`.
- Bind each credential to profile ID, scope, host, port, user, pinned host key and explicit purpose in Vault AAD.
- Add new TERMINAL and SFTP AAD domains while preserving the existing STATUS and MANAGEMENT AAD byte-for-byte. Each purpose has a distinct UUID/keypair.
- Store only public metadata and public keys outside Vault. Incomplete enrollment remains pending and requires explicit local deletion; no automatic repair.
- Show public keys and purpose-specific manual authorization guidance. Deleting a local profile destroys its local Vault identities but does not claim remote key revocation.

## Dependency and compatibility gate

The selected upstream termlib source is [ConnectBot termlib 0.4.0](https://github.com/connectbot/termlib/tree/0.4.0); the published coordinate is [org.connectbot:termlib:0.4.0](https://central.sonatype.com/artifact/org.connectbot/termlib/0.4.0). Upstream source declares minSdk 24 and builds native libvterm JNI for arm64-v8a and x86_64 (among other ABIs). The source tag is unsigned. Pin the exact resolved artifacts with Gradle strict verification, record the digest and license/NOTICE inventory, and do not claim publisher authenticity until independently established.

Upstream currently builds with compileSdk 37 and a newer Compose BOM than this app. Therefore the dependency must be proven compatible with this app's compileSdk 36, AGP 8.13.2, Kotlin/Compose plugin 2.4.21 and API 28/36. Do not silently raise compileSdk, minSdk, AGP or the app's Compose baseline. If the pinned artifact cannot build/run within those constraints, stop and report the exact incompatibility before changing the build baseline.

## Security and privacy constraints

- Host-key pinning is mandatory; no trust-on-first-use or silent pin replacement.
- Credentials are per-profile and per-purpose. Existing STATUS/MANAGEMENT keys and ciphertext must remain readable without migration.
- Private keys never leave Android Keystore/Vault and never enter GitHub artifacts, logs, clipboard or UI.
- Do not log terminal content, file contents, credentials, pins or raw server output to CI evidence.
- No automatic shell/exec fallback for STATUS, MANAGEMENT or SFTP. Only an explicitly selected TERMINAL profile may open an interactive PTY.
- No password authentication, SSH agent, X11, TCP forwarding or automatic server-side configuration.
- All transfers and sessions are cancellable and clean up streams, channels, temporary files and emulators on success, failure and cancellation.

## Acceptance

1. Existing app build remains minSdk 28 / compileSdk 36 and all current dependency pins are preserved except the explicit termlib dependency and its verified transitive closure.
2. Existing STATUS and MANAGEMENT profile/vault compatibility tests remain green; new tests prove cross-purpose and cross-profile isolation.
3. A disposable real OpenSSH fixture accepts the TERMINAL key for PTY shell only and the SFTP key for the internal SFTP subsystem; SFTP identity cannot execute a shell/command or obtain a PTY. Existing STATUS/MANAGEMENT restrictions are not weakened.
4. Actual product APK instrumentation passes on Android API 28 and API 36 for pinned SSH terminal handshake, interactive input/output, PTY resize, disconnect/cleanup, SFTP operations, transfer cancellation/limits, pin mismatch, path/symlink rejection and credential-purpose isolation.
5. Unit tests, lint, debug APK/signature checks, strict dependency verification, license/NOTICE inventory and evidence hashes pass.
6. No production host, POCO or live service is modified. No stable release or main merge is performed. Independent review remains required.

## Deferred acceptance

- Physical POCO/Honor device validation is not part of this CI slice.
- Server-side provisioning and actual host authorization are operator actions and remain separate.
- Public stable release remains HOLD pending independent review, device acceptance and existing signing/release gates.
