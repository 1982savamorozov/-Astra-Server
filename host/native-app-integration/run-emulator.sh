#!/usr/bin/env bash
set -euo pipefail
[[ "${GITHUB_ACTIONS:-}" == true && "${RUNNER_ENVIRONMENT:-}" == github-hosted ]]
api="$1"
apk="$2"
port="${ASTRA_SSH_LAB_PORT:?}"
client="${ASTRA_SSH_LAB_DIR:?}"
server="${ASTRA_SSH_LAB_CONTAINER:?}"
[[ "$server" =~ ^astra-bound-ssh-lab-[0-9]+$ ]]
lab="$(cd "$(dirname "$0")" && pwd)"
[[ "$port" =~ ^[0-9]{4,5}$ && "$port" -ge 1024 && "$port" -le 65535 ]]
package=com.atomgroup.astraserver
test_package=com.atomgroup.astraserver.test
test_apk="$3"
helpers="$(cd "$lab/../android-bound-ssh-lab" && pwd)"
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
name="astra-bound-ssh-$api"
log="$RUNNER_TEMP/emulator-$api.log"
"$emu" -version
"$emu" -accel-check
# Use one explicit directory for modern and legacy Android SDK tools.
export ANDROID_SDK_HOME="$RUNNER_TEMP/astra-bound-ssh-android-$api"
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
    timeout 10s "$adb" -s emulator-5554 reverse --remove "tcp:$port" >/dev/null 2>&1 || true
    timeout 10s "$adb" -s emulator-5554 shell pm clear "$package" >/dev/null 2>&1 || true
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
timeout 60s "$adb" -s emulator-5554 install "$test_apk"
timeout 15s "$adb" -s emulator-5554 reverse --no-rebind "tcp:$port" "tcp:$port"
timeout 10s "$adb" -s emulator-5554 reverse --list | grep -F "tcp:$port tcp:$port"
# Only the server PUBLIC pin enters the app. No client private key crosses ADB.
timeout 15s "$adb" -s emulator-5554 shell -T "run-as $package sh -c 'umask 077; mkdir -p files; cat > files/host.pub; chmod 600 files/host.pub'" < "$client/host.pub"
run_phase() {
    local phase="$1" count="$2" log_file="$RUNNER_TEMP/bound-$api-$1.txt"
    timeout 90s "$adb" -s emulator-5554 shell am instrument -w -r -e port "$port" -e phase "$phase" \
        "$test_package/com.atomgroup.astraserver.connection.ProductStatusProbe" 2>&1 | tee "$log_file"
    printf '%s\n' 'INSTRUMENTATION_RESULT: stream=' \
        "ASTRA_PRODUCT_SSH_PASS api=$api phase=$phase checks=$count" \
        'INSTRUMENTATION_CODE: -1' > "$log_file.expected"
    tr -d '\r' < "$log_file" | sed '/^$/d' > "$log_file.actual"
    cmp "$log_file.expected" "$log_file.actual"
    echo "PRODUCT_SSH_RECEIPT_PASS api=$api phase=$phase"
}
install_authorized() {
    local input="$1"
    timeout 10s docker exec -i "$server" sh -c 'umask 022; cat > /run/astra/authorized_keys.new && chmod 0644 /run/astra/authorized_keys.new && mv /run/astra/authorized_keys.new /run/astra/authorized_keys' < "$input"
    timeout 10s docker exec "$server" cat /run/astra/authorized_keys > "$client/actual"
    cmp "$input" "$client/actual"
}
run_phase enroll 5
for id in a b; do
    timeout 15s "$adb" -s emulator-5554 exec-out run-as "$package" cat "files/$id.pub" > "$client/$id.pub"
    ssh-keygen -lf "$client/$id.pub" >/dev/null
done
# Fixture starts empty; validate exact distinct public keys and fixed restriction.
timeout 10s docker exec "$server" test ! -s /run/astra/authorized_keys
python3 "$helpers/fixture_authorization.py" initial "$client/a.pub" "$client/b.pub" > "$client/initial.original"
# Exact two distinct validated public keys, with separate fixed scope commands.
sed '2s/astra-fixture good"/astra-fixture good-termux"/' "$client/initial.original" > "$client/initial"
test "$(wc -l < "$client/initial")" = 2
install_authorized "$client/initial"
echo "PRODUCT_SSH_PUBLIC_ONLY_ENROLL_PASS api=$api"
timeout 20s "$adb" -s emulator-5554 shell am force-stop "$package"
processes="$(timeout 10s "$adb" -s emulator-5554 shell ps -A -o NAME | tr -d '\r')"
if grep -Fxq "$package" <<< "$processes"; then exit 1; fi
echo "PRODUCT_SSH_PROCESS_STOP_PASS api=$api"
timeout 10s docker logs "$server" > "$client/auth-before" 2>&1
run_phase connect 5
timeout 10s docker logs "$server" > "$client/auth-connected" 2>&1
timeout 10s docker exec "$server" cat /run/astra/authorized_keys > "$client/before-revoke"
cmp "$client/before-revoke" "$client/initial"
tail -n 1 "$client/initial" > "$client/revoked"
install_authorized "$client/revoked"
echo "PRODUCT_SSH_REMOTE_REVOKE_EXACT_PASS api=$api"
run_phase revoked 6
timeout 10s docker logs "$server" > "$client/auth-revoked" 2>&1
python3 "$helpers/ssh_auth_receipt.py" "$client/auth-before" "$client/auth-connected" "$client/auth-revoked" "$client/a.pub" "$client/b.pub"
# Local B deletion must not be confused with remote revocation.
timeout 10s docker exec "$server" cat /run/astra/authorized_keys > "$client/after-local-delete"
cmp "$client/revoked" "$client/after-local-delete"
echo "PRODUCT_SSH_LOCAL_REMOTE_SEPARATION_PASS api=$api"
# Only A/B before revocation and B afterwards may invoke the fixed collector.
expected="$(printf '%s\n' good good-termux good-termux)"
actual="$(timeout 10s docker exec "$server" cat /home/astra/receipt)"
[[ "$actual" == "$expected" ]]
echo "PRODUCT_SSH_SERVER_RECEIPT_PASS api=$api"
timeout 15s "$adb" -s emulator-5554 reverse --remove "tcp:$port"
remaining="$(timeout 10s "$adb" -s emulator-5554 reverse --list)"
if grep -Fq "tcp:$port " <<< "$remaining"; then exit 1; fi
timeout 20s "$adb" -s emulator-5554 shell pm clear "$package" | tr -d '\r' | grep -Fx Success
timeout 20s "$adb" -s emulator-5554 uninstall "$test_package" | tr -d '\r' | grep -Fx Success
timeout 20s "$adb" -s emulator-5554 uninstall "$package" | tr -d '\r' | grep -Fx Success
echo "PRODUCT_SSH_APP_REMOVED_PASS api=$api"
