# AS-003-04-08-FIX01 — first-pass CI receipts

**Candidate source:** `341f19de98a9c7d65a11532750eee8af9f64225a`  
**Working branch:** `fix/as-003-04-08-fix01-build-chain`  
**Date:** 2026-12-19  
**Overall:** all six workflows succeeded; Bound SSH required one retry of the failed job only.

| Workflow | GitHub Actions run | Result |
|---|---:|---|
| Native Android build | [50418811159](https://github.com/1982savamorozov/-Astra-Server/actions/runs/50418811159) | PASS |
| Android Crypto lab | [50418811264](https://github.com/1982savamorozov/-Astra-Server/actions/runs/50418811264) | PASS |
| Android SSH lab | [50418811224](https://github.com/1982savamorozov/-Astra-Server/actions/runs/50418811224) | PASS |
| Android Vault lab | [50418811368](https://github.com/1982savamorozov/-Astra-Server/actions/runs/50418811368) | PASS |
| JVM SSH lab | [50418811143](https://github.com/1982savamorozov/-Astra-Server/actions/runs/50418811143) | PASS |
| Android Bound SSH lab | [50418811173](https://github.com/1982savamorozov/-Astra-Server/actions/runs/50418811173) | PASS after retry |

Bound SSH first attempt job `155563621779` failed while resolving the Kotlin Android plugin marker. Only that failed job was rerun as `155564551059`; it passed without source changes. Record this as a transient first-attempt resolution failure, not as a code fix.

## Checks passed

- Gradle 8.14.9 binary ZIP installed only after the official SHA-256 matched: `a74b0d619ee5e00f660528209c00d653b176ff2bdd98f449573c5817c74cb8ff`.
- Gradle installer checksum-mismatch test: PASS.
- Dependency inventory parser unit tests: PASS.
- Synthetic local Maven test: strict Gradle dependency verification rejected a tampered JAR: PASS.
- All six Gradle build roots compiled with Gradle 8.14.9.
- Android/Kotlin toolchain: AGP 8.13.2, KGP/Compose 2.4.21, R8 9.1.31 override: first-pass builds PASS.
- JSch 2.28.9 and Bouncy Castle 1.87 expected SHA-256 positive checks: PASS in isolated labs.
- Native unit tests, lint, debug APK build, package identity and signature verification: PASS.
- Android API 28 and API 36 isolated runtime checks: PASS.
- JVM real OpenSSH loopback and session-limit checks: PASS.

## Native debug APK receipt

- Artifact run: [50418811159](https://github.com/1982savamorozov/-Astra-Server/actions/runs/50418811159)
- SHA-256: `ea1aeb8c9bdd0208df785aa848862c64673d229de49f704b9b0f23e077597156`
- Application ID: `com.atomgroup.astraserver`
- Version: `0.1.0-dev`
- minSdk 28; targetSdk 36; compileSdk 36.
- Debuggable and signed with the Android Debug certificate; this is not a stable/release signature.
- INTERNET permission absent; only the dynamic receiver permission is present.
- The APK itself is not committed or presented as a public release.

## Evidence limitations and next work

1. The first-pass evidence collector ran the root `dependencies` task for Android roots instead of `:app:dependencies`. Therefore the Android project dependency reports are incomplete.
2. The first-pass cache inventory did not map modules to lockfile configurations; build-tooling artifacts were mixed with product/test modules.
3. First-pass verification metadata and lockfiles are provisional and not yet committed.
4. Strict dependency verification against committed metadata has not yet been run.
5. The custom JSch/BC positive digest checks passed; a separate negative mismatch test for those custom tasks was not run. Gradle's generic dependency-verification tamper test did pass.

Next: run the isolated dependency-inventory workflow, generate full app dependency graphs and lockfile-scoped license evidence, commit verification metadata/lockfiles, then switch the six build workflows to strict dependency verification and rerun the affected gates. Independent review of AS-R05..AS-R08 remains pending. Main merge, production, POCO, recovery and release remain HOLD.
