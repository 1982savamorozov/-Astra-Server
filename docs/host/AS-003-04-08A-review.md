# AS-003-04-08A — independent static review

**Reviewed HEAD:** `9f65587ec015abc72bacbbc0870385035debb20a`  
**PR:** [#1](https://github.com/1982savamorozov/-Astra-Server/pull/1) — OPEN / DRAFT / NOT MERGED  
**Report source:** owner-supplied report received in ChatGPT on 2026-12-19.  
**Formal GitHub review:** not published for this report. The prior review #6420000478 remains limited to AS-R01–AS-R04.

## Verdict

`REQUEST_CHANGES`; P0 = 0, one P1 and three P2 findings.

| Area | Result |
|---|---|
| Android/Kotlin/Compose source | PASS_SCOPED |
| Existing battery adapter | PASS_SCOPED |
| Source-level isolation of lab components | PASS |
| Build-tool security | REQUEST_CHANGES |
| Dependency authenticity/provenance | HOLD |
| Full transitive dependency inventory | HOLD |
| Licensing | PASS_SCOPED; inventory incomplete |
| SSH integration into product APK | HOLD |

AS-R01–AS-R04 remain accepted within their prior scope. They were not repeated.

## Existing native CI evidence

Run [50384992202](https://github.com/1982savamorozov/-Astra-Server/actions/runs/50384992202), source `4b7adade7d3983fe03083451dd18e175ab6994de`, passed tests, lint, debug APK build and identity/signature checks. The report compared 14 source/workflow Git blobs against the reviewed HEAD and found them unchanged. No duplicate build was started.

The APK archive itself could not be independently retrieved for a full binary/DEX/merged-manifest inspection. Therefore that part remains NOT_CONFIRMED, not PASS.

## Findings

### AS-R05 — P1: Gradle 8.13

Six workflows use Gradle 8.13:
- `.github/workflows/native-build.yml`
- `.github/workflows/android-bound-ssh-lab.yml`
- `.github/workflows/android-crypto-lab.yml`
- `.github/workflows/android-ssh-lab.yml`
- `.github/workflows/android-vault-lab.yml`
- `.github/workflows/ssh-lab.yml`

Official Gradle 8.13 release notes enumerate 12 published security advisories, including critical and high severity issues. The proposed remediation is Gradle 8.14.9, with its distribution SHA-256 independently copied from Gradle's official checksum page:
`a74b0d619ee5e00f660528209c00d653b176ff2bdd98f449573c5817c74cb8ff`.

### AS-R06 — P2: Kotlin Gradle Plugin 2.3.10

The report identifies CVE-2026-53914 (unsafe deserialization in Kotlin build-cache metadata). GitHub's reviewed advisory lists versions below 2.4.20-Beta1 as affected. Proposed stable patch line: KGP 2.4.21, with the Compose Compiler plugin kept on the same Kotlin version.

### AS-R07 — P2: inconsistent JAR digest enforcement

- `host/android-crypto-lab/app/build.gradle.kts`: JSch digest is enforced; Bouncy Castle digest is only printed.
- `host/ssh-lab/build.gradle.kts`: JSch digest is only printed.
- Android SSH and bound-SSH labs already enforce both recorded digests; preserve those checks.

The fix should reuse the existing expected SHA-256 values and fail closed before a dependency is used. Do not introduce a second integrity framework.

### AS-R08 — P2: incomplete dependency inventory and provenance

The report found no complete resolved dependency graphs for product and test classpaths, no Gradle dependency-verification metadata covering all build roots, and no complete transitive license/notice inventory.

Required evidence:
- Product `debugCompileClasspath` and `debugRuntimeClasspath`.
- Product unit-test compile/runtime classpaths, separately labelled.
- Each isolated lab build's resolved dependencies, separated from product dependencies.
- SHA-256 verification metadata and dependency locks for the relevant Gradle build roots.
- Complete license and NOTICE inventory, with missing/ambiguous upstream metadata explicitly recorded.
- Independent upstream corroboration for JSch 2.28.9 and Bouncy Castle 1.87; matching CI digests alone establish byte consistency, not publisher authenticity.

JSch and Bouncy Castle remain test-lab-only. Do not import them into the product APK.

## Additional compatibility constraint discovered during follow-up research

Kotlin 2.4 requires R8 9.1.29 or newer. AGP 8.13.2 embeds R8 8.13.19. Therefore, upgrading KGP alone would leave the Android toolchain incomplete. Google's R8 project documents how to override the embedded R8 version. Proposed minimum override: R8 9.1.31.

Proposed minimum toolchain, **not applied**:
- Gradle 8.14.9.
- AGP 8.13.2 retained.
- KGP 2.4.21.
- Compose Compiler plugin 2.4.21.
- R8 9.1.31 override for Kotlin Android builds.

This combination is preferred for initial compatibility testing over an unnecessary AGP 9 migration. Actual compatibility still requires the targeted build/lint checks.

Official references:
- https://docs.gradle.org/8.14.9/release-notes.html
- https://gradle.org/release-checksums/
- https://github.com/advisories/GHSA-r937-wjx7-w2jp
- https://kotlinlang.org/docs/gradle-configure-project.html
- https://developer.android.com/build/kotlin-support
- https://r8.googlesource.com/r8/+/refs/tags/agp-9.1.0

## Boundaries and next step

No runtime code, workflow, build setting, dependency, GitHub review, CI run, POCO, recovery, production or release was changed for this report. PR #1 remains OPEN / DRAFT / NOT MERGED. Release remains HOLD.

Next: `AS-003-04-08-FIX01` — remediate AS-R05–AS-R08 in a scoped development branch, then request independent review of only the changed files and new evidence. No repeat of AS-R01–AS-R04 or already accepted runtime suites without a material cause.

**Owner approval is still required before changing the build-toolchain/workflow security settings.**


## Correction — Gradle 8.14.9 checksum (2026-12-19)

The earlier proposed remediation text in this report/checkpoint mistakenly recorded `4159b938ec734a8388ce03f52aa8f3c7ed0d31f5438622545de4f83a89b79788`. That was not the official Gradle 8.14.9 binary distribution checksum. The official Gradle release-checksum page lists the binary-only ZIP SHA-256 as `a74b0d619ee5e00f660528209c00d653b176ff2bdd98f449573c5817c74cb8ff`; the complete distribution and wrapper JAR have separate values. The FIX01 implementation uses only the corrected binary-only checksum. This correction supersedes the erroneous value above.

## FIX01 execution status

Owner approval was received on 2026-12-19. A scoped branch `fix/as-003-04-08-fix01-build-chain` was created from `c77c08f7faa865b1feb7cc5f21264a034b5b08bb`. Source changes are being prepared for Gradle 8.14.9, KGP/Compose 2.4.21, R8 9.1.31, digest enforcement and dependency evidence. CI and generated metadata are not yet verified. No main merge, production, POCO, recovery or release.


## FIX01 execution evidence update (2026-12-19)

**Candidate:** `c745469f16835c364aa79fa084d21e50547a1b68` on `fix/as-003-04-08-fix01-build-chain`.

- AS-R05: fixed with Gradle 8.14.9, official binary-only ZIP SHA-256 `a74b0d619ee5e00f660528209c00d653b176ff2bdd98f449573c5817c74cb8ff`; all six strict workflows pass.
- AS-R06: fixed with KGP/Compose 2.4.21, AGP 8.13.2 retained and R8 9.1.31 override; native and Android build/lint checks pass.
- AS-R07: expected digest checks fail closed; explicit negative tests reject forced BC/JSch mismatches (runs 50424163483 and 50424163481).
- AS-R08: metadata/locks present for six roots; product dependency license-review count is 0, but 38 build-tooling license-review entries remain unresolved. Keep partial/HOLD.
- Inventory workflow: transient plugin marker failure at run 50424163464; workflow now clears stale evidence, retries only plugin marker resolution, uploads only on success, and has no repository write/auto-commit permission. Read-only run 50424452491 pending.

The previous erroneous checksum value `4159b938...` is superseded; use only the corrected binary-only ZIP checksum above. Independent re-review is still required. No main merge, production, POCO, recovery or release.
