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
log="$RUNNER_TEMP/emulator-$api.log"
"$emu" -version
"$emu" -accel-check
echo no | "$avdmanager" create avd --force --name "$name" --package "$image"
timeout 20s "$adb" start-server
"$emu" -avd "$name" -port 5554 -no-window -no-audio -no-snapshot -no-boot-anim -gpu swiftshader_indirect -accel on > "$log" 2>&1 &
pid=$!
cleanup() {
    rc=$?
    trap - EXIT
    if [[ "$rc" != 0 ]]; then
        echo "EMULATOR_FAILURE api=$api exit=$rc"
        timeout 10s "$adb" devices -l || true
        tail -n 100 "$log" || true
    fi
    timeout 10s "$adb" -s emulator-5554 emu kill >/dev/null 2>&1 || true
    kill "$pid" 2>/dev/null || true
    for attempt in $(seq 1 10); do
        if ! kill -0 "$pid" 2>/dev/null; then break; fi
        sleep 1
    done
    kill -KILL "$pid" 2>/dev/null || true
    wait "$pid" 2>/dev/null || true
    exit "$rc"
}
trap cleanup EXIT
ready=0
deadline=$((SECONDS + 240))
while (( SECONDS < deadline )); do
    if ! kill -0 "$pid" 2>/dev/null; then
        echo "EMULATOR_EXITED_BEFORE_BOOT"
        exit 1
    fi
    if [[ "$(timeout 5s "$adb" -s emulator-5554 get-state 2>/dev/null || true)" == device ]] &&
       [[ "$(timeout 5s "$adb" -s emulator-5554 shell getprop sys.boot_completed 2>/dev/null | tr -d '\r' || true)" == 1 ]]; then
        ready=1
        break
    fi
    sleep 2
done
if [[ "$ready" != 1 ]]; then
    echo "EMULATOR_BOOT_DEADLINE"
    exit 124
fi
echo "EMULATOR_BOOT_PASS api=$api"
[[ "$(timeout 10s "$adb" -s emulator-5554 shell getprop ro.build.version.sdk | tr -d '\r')" == "$api" ]]
timeout 60s "$adb" -s emulator-5554 install "$apk"
timeout 60s "$adb" -s emulator-5554 shell am instrument -w \
    com.atomgroup.astraserver.cryptolab/.CryptoProbe | tee "$RUNNER_TEMP/crypto-$api.txt"
grep -Fx "ASTRA_ANDROID_CRYPTO_PASS api=$api checks=7" "$RUNNER_TEMP/crypto-$api.txt"
grep -Fx "INSTRUMENTATION_CODE: -1" "$RUNNER_TEMP/crypto-$api.txt"
if grep -Eq 'ASTRA_ANDROID_CRYPTO_FAIL|INSTRUMENTATION_FAILED' "$RUNNER_TEMP/crypto-$api.txt"; then exit 1; fi
