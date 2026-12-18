# AS-002-BAT-02 operator-reported compile evidence

Date 2026-12-18. Tested commit 70ef1dc609e65c113f3ce17d4aabbd39e923fcec. Source: device operator console excerpt; not independent audit.

- SDK platform-36_r02.zip, 65878410 bytes.
- Google metadata SHA-1: 2c1a80dd4d9f7d0e6dd336ec603d9b5c55a6f576.
- Archive SHA-256: 37607369a28c5b640b3a7998868d45898ebcb777565a0e85f9acf36f29631d2e.
- android.jar SHA-256: d9eb9da824d9e247a352f570f01e1169e725b2954bca9e283a71786c59b59f9a; matches previously reported local JAR digest.
- SDK_ARCHIVE_VERIFIED; ANDROID_ADAPTER_COMPILE_PASS; BATTERY_SAMPLE_PASS checks=37; AS_002_BAT_02_COMPILE_PASS.
- Three obsolete Java 8 source/target option warnings, no compile error.

Compile evidence accepted as operator-reported PASS for this revision only. No sensor runtime, APK, independent review, or release acceptance.
