#!/usr/bin/env bash
# Build an unsigned, local-only diagnostic APK. Never install or publish it.
set -euo pipefail
umask 077
root=$(cd -- "$(dirname -- "$0")/.." && pwd)
sdk=$(realpath -- "${1:?Usage: bash tools/build_probe.sh /path/to/verified/android.jar}")
expected=d9eb9da824d9e247a352f570f01e1169e725b2954bca9e283a71786c59b59f9a
actual=$(sha256sum "$sdk")
test "${actual%% *}" = "$expected" || { echo SDK_HASH_MISMATCH >&2; exit 1; }
for tool in javac java aapt2 aapt d8 python3 sha256sum; do
    command -v "$tool" >/dev/null || { echo "MISSING_TOOL=$tool" >&2; exit 1; }
done
work=$(mktemp -d "$HOME/astra-battery-probe.XXXXXXXX")
trap 'rm -rf -- "$work"' EXIT
mkdir "$work/classes" "$work/dex"
src="$root/src/main/java/com/atomgroup/astraserver/battery"
javac --release 8 -proc:none -classpath "$sdk" -d "$work/classes" \
    "$src/BatterySample.java" "$src/AndroidBatteryReader.java" \
    "$root/probe/ProbeActivity.java" "$root/tests/BatterySampleTest.java"
java -cp "$work/classes" com.atomgroup.astraserver.battery.BatterySampleTest
mapfile -d '' -t classes < <(find "$work/classes" -name '*.class' ! -name 'BatterySampleTest*' -print0)
test "${#classes[@]}" -ge 3
d8 --lib "$sdk" --min-api 28 --output "$work/dex" "${classes[@]}"
test -s "$work/dex/classes.dex"
test "$(find "$work/dex" -type f -name '*.dex' | wc -l)" -eq 1
aapt2 link -I "$sdk" --manifest "$root/probe/AndroidManifest.xml" -o "$work/probe.apk"
python3 - "$work/probe.apk" "$work/dex/classes.dex" <<'PY'
import sys
import zipfile
with zipfile.ZipFile(sys.argv[1], "a", compression=zipfile.ZIP_DEFLATED) as z:
    assert "classes.dex" not in z.namelist()
    z.write(sys.argv[2], "classes.dex")
with zipfile.ZipFile(sys.argv[1]) as z:
    assert len(z.namelist()) == len(set(z.namelist()))
    assert z.testzip() is None
    assert "AndroidManifest.xml" in z.namelist()
    assert z.read("classes.dex").startswith(b"dex\n")
PY
aapt dump badging "$work/probe.apk" > "$work/badging.txt"
grep -Fq "package: name='com.atomgroup.astraserver.batterytest'" "$work/badging.txt"
grep -Fxq "sdkVersion:'28'" "$work/badging.txt"
grep -Fxq "targetSdkVersion:'36'" "$work/badging.txt"
aapt dump permissions "$work/probe.apk" > "$work/permissions.txt"
if grep -Eq 'uses-permission|^permission:' "$work/permissions.txt"; then
    echo UNEXPECTED_PERMISSION >&2
    exit 1
fi
echo PROBE_MANIFEST_PASS
out=$(mktemp -d "$HOME/astra-probe-output.XXXXXXXX")
mv "$work/probe.apk" "$out/astra-battery-test-unsigned.apk"
mv "$work/badging.txt" "$work/permissions.txt" "$out/"
sha256sum "$out/astra-battery-test-unsigned.apk"
echo "PROBE_OUTPUT=$out"
echo AS_002_BAT_03_UNSIGNED_BUILD_PASS
