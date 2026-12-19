# AS-002-BAT-04-FIX01 — internal signature permission namespace

Date: 2026-12-18. Base dee533ce0636447297bc0da1ead21bc138ec00a0; pinned upstream 5f808fec62b85d22a403725646f488ca9e0ea537. Android documents duplicate custom permission names with different signing certificates as an installation conflict: https://developer.android.com/guide/topics/manifest/permission-element.

AS-002-BAT-04-FIX01: fixed inherited custom signature permission collision with ServerBox by renaming the manifest declaration/request and both Kotlin sender/receiver references to com.atomgroup.astraserver.permission.INTERNAL_BROADCAST. Developer static behavioral comparison of actual four pinned upstream source texts after applying old/new overlay operations: RED 3/8 (five identity checks failed), GREEN 8/8; connector blob IDs and unique patch anchors verified, not a local Android build or installation. Signature protection, package-scoped broadcast and RECEIVER_NOT_EXPORTED remain intact. Added actual post-overlay Python identity check to existing manual CI workflow; that Python check and new CI have not yet been executed. Remaining deep-link/merged-manifest compatibility, independently signed side-by-side installation and protected broadcast runtime behavior must be verified; independent BAT-03/BAT-04 review remains HOLD. No device or live service changes.

## Exact upstream source blobs
- android/app/src/main/AndroidManifest.xml: 020924ce7c49323bc7148612f1f179db97e50635
- android/app/src/main/kotlin/tech/lolli/toolbox/MainActivity.kt: 9040e9de7387cfb21dfb1ae6b333fe5f0283c141
- android/app/src/main/kotlin/tech/lolli/toolbox/ForegroundService.kt: 62af694dc5c9948521e73fc41d77d7401fa7cb9e
- android/app/build.gradle: 56999fb3382ce28ec28e03376feec25345541ce6

## Executed developer source comparison (JavaScript tool runtime, exact fetched text and overlay anchors)
| Check | RED old overlay | GREEN corrected overlay |
|---|---|---|
| Own signature declaration | FAIL | PASS |
| Own uses-permission | FAIL | PASS |
| Receiver permission | FAIL | PASS |
| Sender permission | FAIL | PASS |
| Old permission absent | FAIL | PASS |
| Astra applicationId | PASS | PASS |
| Receiver not exported | PASS | PASS |
| Broadcast package-scoped | PASS | PASS |

No Android runtime or independent review claim. The persistent CI check is added but not executed here. Prior accepted tests not repeated. Public data only. Release HOLD.
