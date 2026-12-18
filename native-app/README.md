# Astra Server native application (AS-003)
Owner-approved successor to the ServerBox overlay, not a second user-facing app. Kotlin, Jetpack Compose, Android-only. This first candidate provides local Android memory, data-volume capacity, uptime and battery readings; guest state is explicitly unknown. Reuses the existing Astra battery Java sources directly via sourceSets, without copying or modifying them. No network permissions, root, ADB, persistent service, remote telemetry, authentication, or guest-management actions in this increment.
 
## Borrow selectively
- [ServerBox](https://github.com/lollipopkit/ServerBox/tree/5f808fec62b85d22a403725646f488ca9e0ea537), AGPL-3.0: dashboard and service/monitoring workflow references, SSH/SFTP UX. Do not copy the full Flutter/Rust application or its cloud integrations.
- [ConnectBot](https://github.com/connectbot/connectbot), Apache-2.0: reference for SSH transport, strict host verification and terminal. Select an exact reviewed revision and required library/module before importing any code.
- [Termux](https://github.com/termux/termux-app) and [Termux:API](https://github.com/termux/termux-api), GPLv3: study documented supported local integration; separate Android sandboxes and signature restrictions still apply. No direct access to private Termux files or unrestricted RUN_COMMAND API.
- Keep existing host/native Python code and host/battery Java adapter, license and upstream notices. No new third-party project source was imported in AS-003-01; candidates are references, not verified or installed dependencies. Keep a provenance entry (URL, revision, path, license, modifications, tests) for each future import.
 
## Build
Requires JDK 17, verified Gradle 8.13 (binary SHA-256 20f1b1176237254a6fc204d8434196fa11a4cfb387567519c61556e8710aed78), Android SDK 36 and build-tools 35.0.0. Direct dependency versions pinned; transitive dependency lock/verification and audit pending.
From repo root: `gradle -p native-app --no-daemon :app:testDebugUnitTest :app:lintDebug :app:assembleDebug`.
A manual test workflow is prepared; it is not dispatched. A new workflow must be available on the default branch for manual dispatch; do not merge without applicable review. Debug build is not a stable release and uses a disposable debug identity. Existing overlay workflow is historical, not the new product build.
 
## Next
Review native candidate and existing battery adapter for new integration; actual build/lint, real-device UI/telemetry acceptance. Then authenticated read-only native/guest status using existing infrastructure; strict host pinning, least privilege and no public management port. Only then add authorized service operations, logs, backups and remote SSH/SFTP. Existing autonomy, recovery, signing, public distribution gates remain open.
