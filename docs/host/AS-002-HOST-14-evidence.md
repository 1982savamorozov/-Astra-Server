# AS-002-HOST-14 — launcher inspection and state gate
Date: 2026-12-18. Base c3806025a392f70187eef766c2a17230ca884939.

Operator-provided SHA-256 and excerpts (not independently reconstructed full files):
- Legacy pre-clock watcher: d68d9c00a36181ab38faf0770343ad8de665b991f1ae4ef5f15603f0754e856b
- Current watcher: 7ace3cd21e851ad7957a68749f79ae491bac226b2fa7197687dba4f323664b3d

Both excerpts show three failed observations, an in-memory attempted flag, a 15-second timeout wrapping Android Activity Manager start with wait (-W), and a recovery exit receipt. Neither excerpt provides independently authenticated VM absence. The action requests a UI activity, not a VM lifecycle API, and exit success is not a guest boot or health receipt. The flag is not a durable recovery budget. The snippets do not establish all current script behavior, locking, background-launch success, idempotence, or crash recovery.

External primary-source verification (2026-12-18):
- AOSP VirtualizationService implementation, pinned source: https://android.googlesource.com/platform/packages/modules/Virtualization/+/5f8e75df64e6f6cb64b7e10930e98784327a20a4/android/virtmgr/src/aidl.rs — dump checks android.permission.DUMP; debugListVms is intended for shell/debug access.
- AOSP Java framework documentation, pinned source: https://android.googlesource.com/platform/packages/modules/Virtualization/+/dfda72e1f3006d721d8a297f0bcfe32a295d3ad0/javalib/ — restricted system API and MANAGE_VIRTUAL_MACHINE permission.
- Android Developers: https://developer.android.com/guide/components/activities/secure-bal — background activity launch restrictions.

These sources describe AOSP, not a verification of the device vendor implementation. Next check only the existing unprivileged Termux capability to invoke the read-only vm list operation, without exporting listing or raw errors. A positive listing result alone does not establish exact guest identity or absence. Missing executable, timeout, denied access, parse failure, stale or ambiguous status means UNKNOWN. Never treat missing processes, missing SSH, or missing output as proof of absence. Do not grant privileges, use ADB, stop the guest, launch the activity, or alter existing services. If no trusted state source is available, retain observation-only mode and surface the limitation; do not activate automatic dispatch.

No source changes or new execution tests in this task. Previously accepted backup/SSH/runit tests not repeated. Independent review, bounded dispatch, boot acceptance and release HOLD.

## AVF capability device receipt — 2026-12-18
Operator provided:
```
AVF_TOOL=PASS
AVF_LIST=FAIL EXIT=1
```
The command tested executable access and ran a bounded read-only list request, discarding stdout/stderr. Exit 1 does not distinguish an authorization failure, unsupported command, service/binder failure or other error. No successful VM list, identity, running-state or absence evidence. Classify state UNKNOWN and prohibit new automatic dispatch. No claim that all AVF status mechanisms are impossible.
Additional AOSP reference checked: https://android.googlesource.com/platform/packages/modules/Virtualization/+/main/android/virtualizationservice/aidl/android/system/virtualizationservice/IVirtualizationService.aidl — debugListVms documented as intended for shell debugging, not general app access. Not a verification of this device's exact error.
One follow-up read-only list error classification is permitted; capture output locally and report only exit and category. If access denied, do not repeat or escalate. Preserve existing legacy service unchanged; its existing launch behavior is not certified safe. Observation-only candidate, previous backup/SSH/runit acceptance and APK work remain separable from blocked recovery. No actual recovery action, root, ADB, configuration change or release.
