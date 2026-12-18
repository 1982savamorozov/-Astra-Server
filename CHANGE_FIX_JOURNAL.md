# Work journal
2026-12-18 AS-001: overlay prepared against 5f808fec62b85d22a403725646f488ca9e0ea537; remove sponsor and other-app promotions; disable Sentry DSN; separate Android application ID and rename; adapt widget assertions; restore AGPL-3.0. Static anchor checks only. Flutter/CI/device tests not run.

2026-12-18 AS-002: owner confirmed the same public Astra Server repository for autonomous Android-host functionality. Device operator reported successful local SSH, dynamic AVF subnet discovery, restricted clock synchronization, configuration archive integrity and watchdog checks after a network change. This entry is a documentation checkpoint only; deployed source not exported or independently verified. AS-001 build and release gates unchanged.

2026-12-18 AS-002-BAT-01: owner confirmed one final Astra Server APK. Added read-only battery snapshot and Android adapter candidate, no separate product. Local JDK 21 test: 37 assertions pass; missing-class compilation RED. Android compile/device tests not run. No APK, no charge control, no CI. Host source export remains open.

2026-12-18 AS-002-BAT-02: prepared isolated SDK API 36 acquisition and compile check. Official Google metadata must supply archive size and checksum; old device SDK is not trusted or modified. Script not executed yet; Android compile and device runtime remain pending. No APK, no CI, no server changes.

2026-12-18 AS-002-BAT-02: operator reported verified SDK and Android compile PASS, 37 JVM assertions; evidence in docs/host/AS-002-BAT-02-evidence.md. AS-002-BAT-03: prepared foreground-only temporary diagnostic and unsigned local APK build script; build and independent review NOT RUN. No signing, installation, server changes or release.

2026-12-18 AS-002-BAT-03: operator reported unsigned build PASS (37 assertions, manifest check, SHA-256); evidence and independent review request AS-002-BAT-03-REVIEW-01 in docs/host/AS-002-BAT-03-evidence.md. Artifact not independently retrieved; signing and runtime HOLD. No server changes.

2026-12-18 AS-002-BAT-03: operator-reported artifact SHA-256, archive member listing and full manifest inspection PASS (no permissions). DEX correspondence and independent review remain pending. Separately, all three native supervised service process IDs changed between acceptance-start and a later sample, suggesting a common restart. Cause and impact on Debian uptime unknown. No uninterrupted 24-hour acceptance; collect read-only supervisor and guest evidence. No signing, installation or server changes.

2026-12-18 AS-002 host stability: operator evidence indicates guest uptime spans the native supervisor restart; guest SSH active and watchdog resumed. Operator reports internet connectivity loss; causal relationship with native restart not established. Android exit-history collection blocked by disconnected ADB. Root cause and full availability still unknown. See docs/host/AS-002-stability.md. No device changes; no release acceptance.

2026-12-18 AS-002-BAT-03: operator-reported repeat build of same source revision passed 37 assertions and manifest check; all three member payloads byte-identical. Full ZIP hashes differ; cause not verified. Evidence recorded in AS-002-BAT-03-evidence.md. Independent review pending. Continue allowlisted host source inventory in parallel; no signing, installation or server changes.

2026-12-18 AS-002-HOST-01: four operator-supplied native script texts reconstructed and SHA-256 matched 4/4. Reviewed discovery, watchdog, daily backup and boot risks; originals with device-specific configuration not published. Added portable discovery and pure recovery policy candidate, 10 local Linux unittest cases PASS. No RED or Android runtime claim. SSH adapter, persistent recovery limits, backup and boot migration remain pending. No device changes. Battery probe review HOLD unchanged.

2026-12-18 AS-002-HOST-02: reconstructed six runit scripts, reported SHA-256 matched 6/6. Prepared inert supervisor renderer with down markers and bounded log rotation configuration. Missing-module RED; 7 local Linux tests GREEN, including actual isolated shell argument and exit handling. No live runit test or device changes. Original scripts not published; guest helper inventory and worker integration pending. See docs/host/AS-002-HOST-02-evidence.md.
