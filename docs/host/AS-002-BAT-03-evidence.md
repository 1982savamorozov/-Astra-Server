# AS-002-BAT-03 unsigned build evidence
2026-12-18. Source revision 0972c7bc286b35cd78b36628c02573a8e16ccb06. Source: operator-provided device console excerpt, not independently obtained.

- BATTERY_SAMPLE_PASS checks=37
- PROBE_MANIFEST_PASS
- AS_002_BAT_03_UNSIGNED_BUILD_PASS
- Unsigned APK SHA-256: b9474e461e65b51ea458ff28d488525474b894ebe7404525253af70d3407f3b5
- Java compiler warnings and deprecated API notice; no reported failure.

## Review request AS-002-BAT-03-REVIEW-01
Review the exact source revision above: model, Android adapter, probe manifest, Activity and unsigned build script in host/battery. Check read-only behavior, absence of network/storage/background/privileged access, exported launcher behavior, SDK pin, units, missing values, current-sign caveat, lifecycle and artifact construction. The compiled artifact remains on the device; verify its SHA-256, full manifest, archive members and DEX evidence before signing. Source inspection alone does not establish artifact correspondence. Check that the candidate remains a temporary diagnostic and does not replace the final unified app.

Return PASS_STATIC_REVIEW_SCOPED, REQUEST_CHANGES or NOT_VERIFIABLE with exact scope and findings. Developer self-review is not independent review. No signing or installation before review gate. No production, CI, upload of private device files or public APK release.

## Remaining
Artifact inspection, independent review, local test signing, real sensor comparison and integration. Public release HOLD.

## Operator-reported artifact inspection, 2026-12-18
The SHA-256 matched the unsigned build receipt. Archive listing: AndroidManifest.xml (2028 bytes), resources.arsc (40 bytes), classes.dex (8676 bytes). Manifest: expected test-only package and launcher Activity, min SDK 28, target/compile SDK 36, debuggable=false, allowBackup=false, no requested permissions, no service/provider/receiver declarations. zipalign available. All three native supervised services reported running. This is inspection evidence, not independent review or DEX-to-source correspondence; DEX content verification remains pending. Signing and installation HOLD.
