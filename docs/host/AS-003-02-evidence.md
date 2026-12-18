# AS-003-02 native build preflight

2026-12-18 AS-003-02: developer build preflight at fda77da4561a815f8b2df04b7022d3c281690352. Official JetBrains compatibility matrix excludes AGP 8.13.2 from the fully supported Kotlin 2.2.20 range (upper bound 8.11.1); this is a compatibility risk, not an observed compiler error. Both Kotlin plugins moved to 2.3.10, published in Gradle Plugin Portal, fully supported with existing AGP/Gradle. Official Android AGP requirements (JDK17, Gradle8.13, API36/build tools35.0.0) and Gradle distribution SHA-256 matched. Source review confirms read-only Android/battery scope, no new privileges or guest state claim; not independent. Local environment has Java/Kotlin but no Android SDK/Gradle and git network DNS fails. Added scoped push trigger on existing working branch so isolated free test CI can run without merging to main, with path filtering, read-only token, no secrets/deploy, cancellation of superseded runs. Post-build APK signature/identity/permissions/SHA verification added. No completed CI/build/device test claimed at publication; verify actual run metadata against the resulting source SHA. Independent review, dependency resolution/integrity and public release HOLD; no runtime changes. Previous accepted component tests not repeated.

## Primary-source verification (2026-12-18)
- https://kotlinlang.org/docs/gradle-configure-project.html — KGP 2.2.20–2.2.21: AGP through 8.11.1; KGP 2.3.10: Gradle 7.6.3–9.0.0 and AGP 8.2.2–9.0.0.
- https://plugins.gradle.org/plugin/org.jetbrains.kotlin.android/2.3.10 and https://plugins.gradle.org/plugin/org.jetbrains.kotlin.plugin.compose/2.3.10 — both plugin versions published.
- https://developer.android.com/build/releases/agp-8-13-0-release-notes — Gradle 8.13, SDK build tools 35.0.0, JDK 17; maximum API 36.1.
- https://gradle.org/release-checksums/ — Gradle 8.13 binary checksum 20f1b1176237254a6fc204d8434196fa11a4cfb387567519c61556e8710aed78 matches workflow (archive not downloaded here).
- https://docs.github.com/en/actions/reference/workflows-and-actions/events-that-trigger-workflows — push can run workflow before default-branch merge; branches and paths filter.
- https://docs.github.com/en/actions/concepts/billing-and-usage — standard GitHub-hosted runners free on public repos.

## Boundaries
No dependency download, Android build, new unit-test execution or independent review in this environment. No claim that official compatibility guarantees compilation. Verify run and APK receipt separately. No release or live service change.

2026-12-18 AS-003-02-FIX01: real CI run 50381404043, job 155434847265, source 28332b7f9921184982adc531ffb2cbf0e0f99573 completed failure. Checkout/JDK/Gradle download and SHA-256 PASS, then sdkmanager: command not found, exit 127; compile/unit tests/lint/APK/signature/upload skipped. Changed only SDK invocation to executable ${ANDROID_HOME:?}/cmdline-tools/latest/bin/sdkmanager, the absolute-path approach used in prior successful pinned ServerBox setup action; no new dependencies or SDK version change. New scoped push CI result pending; no GREEN claimed until actual run succeeds. Release and independent review remain HOLD.
