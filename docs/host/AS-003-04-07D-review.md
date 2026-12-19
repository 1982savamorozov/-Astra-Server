# AS-003-04-07D — targeted remediation review

Date: 2026-12-19  
Reviewed remediation range: `c0d16194d6e24dd71855d2f536503926a9c3a336..fcc09a87554aeae9ccc756d3517afbcafceda929`  
Review scope: AS-R01 through AS-R04 and the directly related test/workflow/receipt changes only. This is not a review or approval of the entire 194-file draft PR #1.

## Evidence checked

- AS-R01 runtime: Actions `50407527383` and strengthened bound run `50409030671`.
- AS-R02 authentication evidence: Actions `50409030671`, job `155530489045`; actual OpenSSH server log fingerprints and post-revocation result checked on API 28 and API 36.
- AS-R03 cleanup evidence: Actions `50409030671`; exact Docker container-list absence on both APIs and three negative helper cases.
- AS-R04 host-pin validator: Actions `50410432422`, job `155535208778`; actual full `recovery.py` module plus `test_pin_limit.py`, 4/4 methods PASS.
- Exact changed source and test files inspected against the original reviewed candidate. No broad previously accepted test suite was rerun.

## Findings

| ID | Review result | Basis |
|---|---|---|
| AS-R01 | PASS scoped | Bash PID-based container name is numeric and validated before allocation; API 28/36 bound runtime passed. |
| AS-R02 | PASS scoped | Receipt binds actual OpenSSH Accepted/Failed records to exact A/B Ed25519 fingerprints; append-only snapshots, ordering, revocation and retained B control are enforced. Both API runs emitted the auth receipt PASS marker. |
| AS-R03 | PASS scoped | Shared helper fails closed if Docker listing is unavailable or exact container name remains; positive/negative helper tests and both bound runtime cleanup receipts passed. |
| AS-R04 | PASS scoped | Pin file is read in binary mode with a 4097-byte sentinel and rejects any file above 4096 bytes before decode; full-module CI 4/4 passed. |

No new code defect was reproduced in the four remediation deltas.

## Documentation correction

The nested `as_r04.full_module_ci` value remained `PENDING` in `state.json`, `REQUIREMENTS_MATRIX.json`, and `REGRESSION_REGISTER.json`, despite the successful run 50410432422. Corrected those three records to the exact CI receipt.

## Boundaries and remaining gates

- Runtime coverage is GitHub-hosted x86_64 emulators at API 28 and API 36, not a physical POCO.
- The tested APK is a disposable integration probe, not the released `native-app/` product APK; product integration has not occurred.
- These checks are not a whole-device forensic proof of absence of plaintext and do not attest Android Keystore hardware backing.
- Third-party publisher authenticity, dependency provenance and complete license/notice inventory remain open.
- The original independent review verdict remains `REQUEST_CHANGES`. This targeted review is a separate technical pass in the same ChatGPT workstream that prepared the fixes; it does not replace the required independent acceptance gate.
- PR #1 remains Draft. No approval of the entire PR, merge, APK release, POCO provisioning, recovery activation, or live-service change is authorized by this review.

## Verdict

`SCOPED_REMEDIATION_REVIEW_PASS` for AS-R01..AS-R04 only.  
`INDEPENDENT_ACCEPTANCE_PENDING`; `FULL_PR_APPROVAL_NOT_GRANTED`.

2026-12-19 review submission boundary: GitHub confirms PR #1 author is atomgroup2026, the same account used by the connected GitHub integration. No separate reviewer identity/request is configured in the project records. Therefore no formal GitHub APPROVE/COMMENT review event was submitted from the author's own account and no independent acceptance is claimed. The targeted technical review report is saved at docs/host/AS-003-04-07D-review.md. A separate reviewer account must inspect the exact remediation range and receipts before the original REQUEST_CHANGES gate can close. PR remains Draft; no merge or release.


## Subsequent independent scoped acceptance — 2026-12-19

GitHub review #6420000478 was submitted by `1982savamorozov` (account ID 318956676), distinct from PR author `atomgroup2026` (account ID 367128671), as a `COMMENTED` review against PR #1 HEAD `5fed929c2d3fba3104c116ff17d211d9aab12011`: https://github.com/1982savamorozov/-Astra-Server/pull/1#pullrequestreview-6420000478.

The reviewer accepted AS-R01, AS-R02, AS-R03 and AS-R04 (4/4 PASS) within the stated scope only. Existing CI receipts 50407527383, 50409030671 and 50410432422 were verified; no broad or duplicate test runs were started. The initial REQUEST_CHANGES findings are closed only for these four remediation items. The full PR is not approved and remains OPEN/DRAFT/NOT MERGED.

Native-app CI run 50384992202 completed successfully at source `4b7adade7d3983fe03083451dd18e175ab6994de`; comparison to the reviewed HEAD showed only a native-app README change after that run, not source/build/test changes. No duplicate native build was needed. Physical POCO acceptance remains NOT_RUN.

This does not close the independent native-app/battery-adapter review, dependency provenance/authenticity/security/license inventory, product integration, physical POCO acceptance, authenticated native/guest bridge, recovery, signing or release gates. Main merge, recovery activation and release remain HOLD.

Next: AS-003-04-08A: independent read-only review of the Kotlin/Compose native app and existing battery adapter, plus dependency provenance/authenticity/security/license inventory (including test-only JSch 2.28.9 and BouncyCastle 1.87). Preserve current architecture and AGPL-3.0 notices. Do not import lab dependencies into the product APK, change code, provision POCO, activate recovery, merge main or release. After PASS, separately plan product integration and physical device acceptance.
