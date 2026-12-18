#!/usr/bin/env bash
set -euo pipefail
[[ "${GITHUB_ACTIONS:-}" == true && "${RUNNER_ENVIRONMENT:-}" == github-hosted ]]
api="$1"
apk="$2"
[[ "$api" == 28 || "$api" == 36 ]]
sdk="${ANDROID_HOME:?}"
manager="$sdk/cmdline-tools/latest/bin/sdkmanager"
avdmanager="$sdk/cmdline-tools/latest/bin/avdmanager"
adb="$sdk/platform-tools/adb"
emu="$sdk/emulator/emulator"
image="system-images;android-$api;google_apis;x86_64"
"$manager" "emulator" "platform-tools" "$image"
test -c /dev/kvm
# Disposable GitHub-hosted runner only.
sudo chmod 0666 /dev/kvm
name="astra-crypto-$api"
echo no | "$avdmanager" create avd --force --name "$name" --package "$image"
"$emu" -avd "$name" -port 5554 -no-window -no-audio -no-snapshot -no-boot-anim -gpu swiftshader_indirect -accel on > "$RUNNER_TEMP/emulator-$api.log" 2>&1 &
pid=$!
cleanup() {
    "$adb" -s emulator-5554 emu kill >/dev/null 2>&1 || true
    kill "$pid" 2>/dev/null || true
    wait "$pid" 2>/dev/null || true
}
trap cleanup EXIT
timeout 240s "$adb" -s emulator-5554 wait-for-device
ready=0
for i in $(seq 1 120); do
    if [[ "$("$adb" -s emulator-5554 shell getprop sys.boot_completed | tr -d '\r')" == 1 ]]; then
        ready=1
        break
    fi
    sleep 2
done
[[ "$ready" == 1 ]]
[[ "$("$adb" -s emulator-5554 shell getprop ro.build.version.sdk | tr -d '\r')" == "$api" ]]
timeout 60s "$adb" -s emulator-5554 install "$apk"
timeout 60s "$adb" -s emulator-5554 shell am instrument -w \
    com.atomgroup.astraserver.cryptolab/.CryptoProbe | tee "$RUNNER_TEMP/crypto-$api.txt"
grep -Fx "ASTRA_ANDROID_CRYPTO_PASS api=$api checks=7" "$RUNNER_TEMP/crypto-$api.txt"
grep -Fx "INSTRUMENTATION_CODE: -1" "$RUNNER_TEMP/crypto-$api.txt"
if grep -Eq 'ASTRA_ANDROID_CRYPTO_FAIL|INSTRUMENTATION_FAILED' "$RUNNER_TEMP/crypto-$api.txt"; then exit 1; fi
