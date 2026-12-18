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
The native test workflow supports manual dispatch once available on the default branch and a narrowly scoped push trigger on the existing development branch, using only standard GitHub-hosted runners and read-only contents permission. It checks out the pushed source revision, runs existing Gradle unit tests/lint/build and records APK SHA-256, signature verification, package/SDK identity and permissions. Documentation-only commits outside native sources do not trigger it. This isolated developer test build does not waive independent review, device acceptance, main merge or release gates. Kotlin and its Compose compiler plugin are pinned together at 2.3.10 (fully supported with AGP 8.13.2 and Gradle 8.13 per JetBrains); no other direct dependency upgrade. Debug build is not a stable release and uses a disposable debug identity. Existing overlay workflow is historical, not the new product build.
 
## Next
Review native candidate and existing battery adapter for new integration; actual build/lint, real-device UI/telemetry acceptance. Then authenticated read-only native/guest status using existing infrastructure; strict host pinning, least privilege and no public management port. Only then add authorized service operations, logs, backups and remote SSH/SFTP. Existing autonomy, recovery, signing, public distribution gates remain open.

## First native test build (2026-12-18)
CI tests, lint, compilation, debug APK verification and upload succeeded for exact source `94eaeedd808e9a40e6092943bc5ad7ee78532066`: [run](https://github.com/1982savamorozov/-Astra-Server/actions/runs/50381615166). Test artifact expires 2026-12-25 20:29 UTC. Not a stable release or independent review; actual device acceptance remains pending.

## Actual artifact verification
Downloaded exact CI artifact and locally verified archive/APK SHA-256, v2 RSA signature and protected content digest, tamper rejection, signed manifest and DEX header checks. See [AS-003-03 evidence](../docs/host/AS-003-03-evidence.md). Not independent source review or device acceptance.

## AS-003-04 status integration preparation
An isolated Python Linux status collector/validator exists in host/native/status_snapshot.py. The app does not yet consume it; authenticated transport, strict Kotlin decoder and device validation remain pending. No new app permissions or APK build for this host-only change.

## AS-003-04-02 status decoder
The app sources now contain a bounded flat v1 Linux status decoder; no UI or network integration yet. Shared fixtures are exercised by Python and Kotlin, see [evidence](../docs/host/AS-003-04-02-evidence.md). mwiede/jsch is a candidate only; transport selection and Android compatibility/security acceptance pending.

## Isolated SSH lab
JSch candidate is confined to [host/ssh-lab](../host/ssh-lab/README.md), not a dependency of the APK. No permission or UI changes. Decoder CI 50384992202 succeeded; new artifact bytes not independently inspected.
