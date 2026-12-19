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
name="astra-vault-$api"
log="$RUNNER_TEMP/emulator-$api.log"
"$emu" -version
"$emu" -accel-check
# Use one explicit directory for modern and legacy Android SDK tools.
export ANDROID_SDK_HOME="$RUNNER_TEMP/astra-vault-android-$api"
export ANDROID_USER_HOME="$ANDROID_SDK_HOME/.android"
export ANDROID_EMULATOR_HOME="$ANDROID_USER_HOME"
export ANDROID_AVD_HOME="$ANDROID_USER_HOME/avd"
mkdir -p "$ANDROID_AVD_HOME"
timeout 60s "$avdmanager" create avd --force --name "$name" --package "$image" --path "$ANDROID_AVD_HOME/$name.avd" <<< no
if [[ ! -s "$ANDROID_AVD_HOME/$name.ini" || ! -s "$ANDROID_AVD_HOME/$name.avd/config.ini" ]]; then
    echo "AVD_CREATION_RECEIPT_MISSING api=$api"
    exit 1
fi
grep -Fx "path=$ANDROID_AVD_HOME/$name.avd" "$ANDROID_AVD_HOME/$name.ini"
"$emu" -list-avds | grep -Fx "$name"
echo "AVD_DISCOVERY_PASS api=$api"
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
package=com.atomgroup.astraserver.vaultlab
timeout 60s "$adb" -s emulator-5554 install "$apk"
for phase in enroll verify; do
    count=4
    if [[ "$phase" == verify ]]; then count=14; fi
    log_file="$RUNNER_TEMP/vault-$api-$phase.txt"
    timeout 90s "$adb" -s emulator-5554 shell am instrument -w -r -e phase "$phase" \
        "$package/.VaultProbe" 2>&1 | tee "$log_file"
    # Exact three nonblank lines: preserve the final result code, reject extra errors.
    printf '%s\n' 'INSTRUMENTATION_RESULT: stream=' \
        "ASTRA_VAULT_PASS api=$api phase=$phase checks=$count" \
        'INSTRUMENTATION_CODE: -1' > "$log_file.expected"
    tr -d '\r' < "$log_file" | sed '/^$/d' > "$log_file.actual"
    cmp "$log_file.expected" "$log_file.actual"
    echo "VAULT_RECEIPT_PASS api=$api phase=$phase"
    if [[ "$phase" == enroll ]]; then
        timeout 20s "$adb" -s emulator-5554 shell am force-stop "$package"
        processes="$(timeout 10s "$adb" -s emulator-5554 shell ps -A -o NAME | tr -d '\r')"
        if grep -Fxq "$package" <<< "$processes"; then exit 1; fi
        echo "VAULT_PROCESS_STOP_PASS api=$api"
    fi
done
timeout 20s "$adb" -s emulator-5554 shell pm clear "$package" | tr -d '\r' | grep -Fx Success
timeout 20s "$adb" -s emulator-5554 uninstall "$package" | tr -d '\r' | grep -Fx Success
echo "VAULT_APP_REMOVED_PASS api=$api"
