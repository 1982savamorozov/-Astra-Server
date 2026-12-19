# AS-002-BAT-03: temporary device diagnostic

This diagnostic is not the final product. Separate package com.atomgroup.astraserver.batterytest, min SDK 28, target SDK 36. It reads a snapshot on resume and user refresh. No Android permissions, network, background work, stored history, battery modification or installation automation. English technical fields and a bilingual refresh button are for testing only.

Build locally with the verified Android API 36 r02 android.jar:
`bash host/battery/tools/build_probe.sh /path/to/android.jar`

The script verifies the previously observed official JAR SHA-256, compiles Java, runs JVM tests, packages the DEX and checks package identity, SDK levels and manifest permissions. It emits an unsigned APK to a fresh private output directory. It does not sign, align, install, upload or modify existing apps. Independent review, alignment/signature checks and device acceptance are pending; the unsigned APK is not a release artifact.

Device acceptance after review and approved local signing: compare level, temperature, voltage, status and plug flags against Android battery state; test disconnected and connected states without manipulating simulated battery properties; record unsupported current fields as N/A and preserve raw sign. Check refresh, screen reopen, and unchanged server services. No root or mandatory ADB in the component; ADB may optionally supply independent test evidence. Do not bypass Android installation protections.
