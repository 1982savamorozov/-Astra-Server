"""Check the patched Android internal broadcast identity before compiling."""
import sys
import xml.etree.ElementTree as ET
from pathlib import Path


def main():
    root = Path(sys.argv[1]) / "android/app"
    src = root / "src/main"
    kt = src / "kotlin/tech/lolli/toolbox"
    manifest = (src / "AndroidManifest.xml").read_text(encoding="utf-8")
    activity = (kt / "MainActivity.kt").read_text(encoding="utf-8")
    service = (kt / "ForegroundService.kt").read_text(encoding="utf-8")
    gradle = (root / "build.gradle").read_text(encoding="utf-8")
    name = "com.atomgroup.astraserver.permission.INTERNAL_BROADCAST"
    old = "tech.lolli.toolbox.permission.INTERNAL_BROADCAST"
    ns = "{http://schemas.android.com/apk/res/android}"
    xml = ET.fromstring(manifest)
    declarations = [p for p in xml.findall("permission") if p.get(ns + "name") == name]
    checks = {
        "signature_declaration": len(declarations) == 1 and declarations[0].get(ns + "protectionLevel") == "signature",
        "uses_permission": sum(p.get(ns + "name") == name for p in xml.findall("uses-permission")) == 1,
        "receiver_permission": f'private val INTERNAL_BROADCAST_PERMISSION = "{name}"' in activity,
        "sender_permission": f'sendBroadcast(stopAllIntent, "{name}")' in service,
        "old_name_absent": all(old not in text for text in (manifest, activity, service)),
        "application_id": 'applicationId "com.atomgroup.astraserver"' in gradle,
        "receiver_not_exported": "INTERNAL_BROADCAST_PERMISSION,\n            null,\n            ContextCompat.RECEIVER_NOT_EXPORTED," in activity,
        "package_scoped": 'Intent("tech.lolli.toolbox.STOP_ALL_CONNECTIONS")\n                    .setPackage(packageName)' in service,
    }
    for key, passed in checks.items():
        print(f"{key}={'PASS' if passed else 'FAIL'}")
    return 0 if all(checks.values()) else 1


if __name__ == "__main__":
    sys.exit(main())
