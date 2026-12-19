# AS-002-BAT-01 — Local battery reader

Candidate component for the single Astra Server Android APK (not a separate user-facing product). Pure Java data model and Android pull adapter. No dependencies, network calls, background service, charge-control action, or stored telemetry. The adapter is not yet wired into the Flutter application.

The snapshot carries nullable fields, percent, degrees Celsius, millivolts, signed microamperes, raw Android status/plug flags, wall-clock and monotonic sample times. These timestamps mark collection, not sensor update time. Sticky values and current properties may have different update times. Temperature outside -100..150 C is rejected as a broad sanity bound, not a safety threshold. Current is reported with its original sign; do not infer charging from it until device calibration. Zero is distinct from unsupported. Pre-28 target apps report current fields as unavailable.

## Reproduce pure Java tests (JDK 17+)
From this directory:
```sh
out=$(mktemp -d)
trap 'rm -rf "$out"' EXIT
javac --release 8 -d "$out" src/main/java/com/atomgroup/astraserver/battery/BatterySample.java tests/BatterySampleTest.java
java -cp "$out" com.atomgroup.astraserver.battery.BatterySampleTest
```
Observed locally: OpenJDK 21, 37 assertions passed. Initial compile without implementation failed as expected; this is a missing-implementation RED, not a runtime failure test. Android adapter compilation and device tests NOT RUN. The SDK found on the device has not been independently provenance-verified. No APK assembled or signed.

## Integration gates
Use a verified Android SDK, compile the adapter, verify measurements against system battery state, handle unavailable reads and vendor sign differences, then integrate via the existing Android/Flutter bridge. Design bounded local history and explicit background start/stop before enabling sampling. Keep the final app unified. Charge control remains unsupported/unverified.

References: https://developer.android.com/reference/android/os/BatteryManager and https://developer.android.com/reference/android/content/Context#registerReceiver(android.content.BroadcastReceiver,%20android.content.IntentFilter).

## AS-002-BAT-02 compile verification
From a pinned repository checkout, run `python3 host/battery/tools/verify_compile.py`. Requires Python 3, JDK 17+, internet during the build check, and acceptance of the Android SDK license (https://developer.android.com/studio/terms). Downloads the stable Android SDK platform API 36 archive from Google using live official metadata, verifies declared size and checksum before extracting only android.jar, prints SHA-256 evidence, compiles the model and Android adapter and runs the existing pure Java test. Temporary files are cleaned automatically. No APK, installation, background operation or server modification. Metadata selection can fail closed if Google changes its format or package naming. The script has not yet been executed; no claim of Android compile success.

## AS-002-BAT-04 integration candidate
Android-only Battery settings leaf calls one snapshot method on the existing Flutter channel, only on button tap. Null/unavailable numbers displayed as a dash; signed raw microampere readings, no sign-to-charge-state inference. RU/EN. No extra manifest permissions, persistent storage, background service or charge control. The Android Java adapter is copied from existing pinned source; the four additions are hash checked before patch writes. Local overlay tests 6/6; Flutter widget tests authored but not executed, Kotlin/Android build and actual sensor acceptance pending. See [evidence](../../docs/host/AS-002-BAT-04-evidence.md).
