# Goal
Build a minimal independent ARM64 Android variant of ServerBox without sponsor/other-app promotions and remote diagnostic uploads. Preserve existing functionality and Russian/English. Test first; no public APK release before independent review, stable signing and device acceptance.

## AS-002: autonomous Android host toolkit
Owner-approved scope extension within the same repository (2026-12-18). Keep the AS-001 ServerBox-derived client and host toolkit separately maintained. Publish portable, reviewed scripts, documentation, tests and a local battery monitor under the existing licensing and attribution policy. Local services must not depend on a VPS, ADB, root or an internet connection. Do not copy device-specific credentials, addresses, fingerprints, logs or backup contents into this public repository.

Owner clarification: the final graphical product is one Astra Server APK based on ServerBox. Battery telemetry is an internal component; any standalone harness is test-only. No claim of unrestricted OS or charge control.
