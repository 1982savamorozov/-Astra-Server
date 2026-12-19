# AS-002-BAT-04 — single APK battery integration candidate

Date: 2026-12-18. Base 0c951faacf0b3494a8ae7c541662fe9f130a2c6f; upstream 5f808fec62b85d22a403725646f488ca9e0ea537. Owner requested next stage. Recovery HOLD (AVF state UNKNOWN), existing services unchanged; no repeated device tests.

## Verified baseline CI metadata
Run https://github.com/1982savamorozov/-Astra-Server/actions/runs/50161218144, head fe13c2e0aaac6f48a5b5bb429bbc5eb5960866d5, completed/success. Job 154684391622 steps Apply verified overlay, Flutter widget regression, Build unsigned ARM64, Sign and verify disposable test APK, upload artifact all reported success. Artifact 17166928155, Astra-Server-ARM64-TEST, archive digest sha256:b26c631ed87d32a9f6b8ea10114a6d4799ed50b2d738207a3d75b83f8339c48c, unexpired as checked; expiry 2026-12-24T21:54:04Z. Archive bytes, APK SHA-256/certificate, installation and full source correspondence not independently inspected. This is historical baseline, not evidence of this battery integration build.

## Candidate
- Reuse AndroidBatteryReader and BatterySample exact existing Java blobs. Add one argument-free read-only snapshot method to existing MainActivity channel, sanitized error. No manifest changes. Binder call is synchronous; Dart five-second timeout does not cancel native work.
- Add Android-only settings leaf and RU/EN page with manual request, busy guard, unavailable values and raw signed current. No continuous sampling, stored history, alerts, charging control, new IPC to Termux, new permissions or network calls. Existing app permissions/functionality remain untouched.
- Validate four new file destinations and source Git blobs before overlay writes. No concurrent untrusted checkout mutation assumed; writes are not transactionally atomic across disk failure. New files included in build source.patch using intent-to-add. Upstream exact MainActivity and nodes blobs and unique anchors verified via connector; recursive tree checked for destination collisions.
- Add Flutter widget tests for on-demand channel request, null/zero/signed values and sanitized platform failure. These tests are authored, not executed. No Kotlin compile, Flutter analysis, full upstream checkout, new APK build, Android runtime, accessibility or Russian locale runtime test performed in this environment. No claim of sensor validation or full application readiness.

## Actual local verification
Python compile PASS. Test fixture creates a real isolated Git repository and exercises apply_personal.py. RED: prior overlay did not reject invalid new-file digest (1 failure/6). GREEN: all six tests pass, including wrong hash refusal before writes, path traversal, symlink parent, collision/no overwrite, inert preparation and real patch/addition plus Git diff check. No real Flutter toolchain available. Primary logs in AS-002-BAT-04/.
- apply_personal.py sha256 6fdc5bee2eaa4db2d4e299f47f4810e20091d4d008e8881a3bb955211f8ff593
- overlay_additions.py sha256 f1c602d1ffe9cc90c97cc921b0fd6d80763ef1d4ccfa0bf11c6c3e53932f916a
- test_overlay_additions.py sha256 6f543dbf5a054bef8f15aca72b1f99d923c92fbec7a3485ca66b301c0319d03c
- red.log sha256 23615e2bdbbc069f459943ac48a6397deb804ba26d032ee0107514f321f3f252
- green.log sha256 65a76b45175ee3e5396235339078964c49498f32c06a3054c995656941445d51
- astra_battery.dart sha256 26bc526e43d2d7e9429be4cbaadde75655093f72f5aa606d89279de905f59a78
- astra_battery_page_test.dart sha256 23c74440038727d02d8b14846010ec739ec12162360415c90198ab52dbf92e26

Next: independent scoped review of exact integration candidate including prior BAT-03 source/artifact review gate, actual affected Flutter tests and ARM64 compilation; device sensor comparison and language/functional acceptance before stable signing/release. No paid resources or workflow dispatch performed. Release HOLD.
