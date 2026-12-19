#!/usr/bin/env bash
# End-to-end test of the actual Astra APK/JSch/Vault against a disposable OpenSSH + runit server.
set -euo pipefail
[[ "${GITHUB_ACTIONS:-}" == true && "${RUNNER_ENVIRONMENT:-}" == github-hosted ]]
api="$1"
apk="$2"
test_apk="$3"
image="$4"
[[ "$api" == 28 || "$api" == 36 ]]
[[ "$image" =~ ^sha256:[0-9a-f]{64}$ ]]
repo="$(cd "$(dirname "$0")/../.." && pwd)"
sdk="${ANDROID_HOME:?}"
manager="$sdk/cmdline-tools/latest/bin/sdkmanager"
avdmanager="$sdk/cmdline-tools/latest/bin/avdmanager"
adb="$sdk/platform-tools/adb"
emu="$sdk/emulator/emulator"
package=com.atomgroup.astraserver
test_package=com.atomgroup.astraserver.test
system_image="system-images;android-$api;google_apis;x86_64"
name="astra-management-fixture-$api-${BASHPID}"
avd="astra-management-$api"
work="$(mktemp -d)"
evidence="$RUNNER_TEMP/astra-management-evidence"
mkdir -p "$evidence"
log="$evidence/api-$api-instrumentation.log"
emulator_log="$RUNNER_TEMP/astra-management-emulator-$api.log"
emulator_pid=""
port=""

cleanup() {
    rc=$?
    trap - EXIT
    if [[ -n "$port" ]]; then
        timeout 10s "$adb" -s emulator-5554 reverse --remove "tcp:$port" >/dev/null 2>&1 || true
    fi
    timeout 10s "$adb" -s emulator-5554 shell pm clear "$package" >/dev/null 2>&1 || true
    timeout 15s "$adb" -s emulator-5554 uninstall "$test_package" >/dev/null 2>&1 || true
    timeout 15s "$adb" -s emulator-5554 uninstall "$package" >/dev/null 2>&1 || true
    timeout 10s "$adb" -s emulator-5554 emu kill >/dev/null 2>&1 || true
    if [[ -n "$emulator_pid" ]]; then
        kill "$emulator_pid" 2>/dev/null || true
        for attempt in $(seq 1 10); do
            kill -0 "$emulator_pid" 2>/dev/null || break
            sleep 1
        done
        kill -KILL "$emulator_pid" 2>/dev/null || true
        wait "$emulator_pid" 2>/dev/null || true
    fi
    docker rm -f "$name" >/dev/null 2>&1 || true
    if docker ps -a --format '{{.Names}}' | grep -Fxq "$name"; then
        echo "MANAGEMENT_CONTAINER_CLEANUP_FAIL api=$api"
        rc=1
    else
        echo "MANAGEMENT_CONTAINER_REMOVED_PASS api=$api"
    fi
    rm -rf -- "$work"
    if [[ "$rc" != 0 ]]; then
        echo "MANAGEMENT_INTEGRATION_FAIL api=$api exit=$rc"
        tail -n 100 "$emulator_log" 2>/dev/null || true
    fi
    exit "$rc"
}
trap cleanup EXIT

# Real disposable OpenSSH server with separate unprivileged Termux and Debian identities.
docker run --rm -d --name "$name" --publish 127.0.0.1::2222 \
    --mount "type=bind,src=$repo/host/native,dst=/opt/astra/native,readonly" "$image" >/dev/null
timeout 30s docker exec "$name" python3 /opt/astra/setup_fixture.py
docker exec "$name" python3 /opt/astra/control_fixture.py timeout-cleanup
docker exec "$name" awk '{print $1 " " $2}' /run/astra/host.pub > "$work/host.pub"
port="$(docker port "$name" 2222/tcp | sed -n 's/^127\.0\.0\.1:\([0-9][0-9]*\)$/\1/p')"
[[ "$port" =~ ^[0-9]+$ && "$port" -ge 1024 && "$port" -le 65535 ]]
python3 - "$port" <<'PY'
import socket, sys, time
port = int(sys.argv[1])
deadline = time.monotonic() + 20
while True:
    try:
        with socket.create_connection(("127.0.0.1", port), timeout=1):
            print("OPENSSH_FIXTURE_READY")
            break
    except OSError:
        if time.monotonic() >= deadline:
            raise SystemExit("OPENSSH_FIXTURE_NOT_READY")
        time.sleep(0.2)
PY

# Disposable Android emulator; no physical device, owner phone, or production host is used.
"$manager" "emulator" "platform-tools" "$system_image"
test -c /dev/kvm
sudo chmod 0666 /dev/kvm
export ANDROID_SDK_HOME="$RUNNER_TEMP/astra-management-android-$api"
export ANDROID_USER_HOME="$ANDROID_SDK_HOME/.android"
export ANDROID_EMULATOR_HOME="$ANDROID_USER_HOME"
export ANDROID_AVD_HOME="$ANDROID_USER_HOME/avd"
mkdir -p "$ANDROID_AVD_HOME"
timeout 60s "$avdmanager" create avd --force --name "$avd" --package "$system_image" \
    --path "$ANDROID_AVD_HOME/$avd.avd" <<< no
test -s "$ANDROID_AVD_HOME/$avd.ini"
test -s "$ANDROID_AVD_HOME/$avd.avd/config.ini"
timeout 20s "$adb" start-server
"$emu" -avd "$avd" -port 5554 -no-window -no-audio -no-snapshot -no-boot-anim \
    -gpu swiftshader_indirect -accel on > "$emulator_log" 2>&1 &
emulator_pid=$!
ready=0
deadline=$((SECONDS + 240))
while (( SECONDS < deadline )); do
    if ! kill -0 "$emulator_pid" 2>/dev/null; then
        echo "MANAGEMENT_EMULATOR_EXITED api=$api"
        exit 1
    fi
    if [[ "$(timeout 5s "$adb" -s emulator-5554 get-state 2>/dev/null || true)" == device ]] &&
       [[ "$(timeout 5s "$adb" -s emulator-5554 shell getprop sys.boot_completed 2>/dev/null | tr -d '\r' || true)" == 1 ]]; then
        ready=1
        break
    fi
    sleep 2
done
[[ "$ready" == 1 ]]
[[ "$(timeout 10s "$adb" -s emulator-5554 shell getprop ro.build.version.sdk | tr -d '\r')" == "$api" ]]
echo "MANAGEMENT_EMULATOR_BOOT_PASS api=$api"

timeout 60s "$adb" -s emulator-5554 install "$apk"
timeout 60s "$adb" -s emulator-5554 install "$test_apk"
timeout 15s "$adb" -s emulator-5554 reverse --no-rebind "tcp:$port" "tcp:$port"
timeout 10s "$adb" -s emulator-5554 reverse --list | grep -F "tcp:$port tcp:$port"
timeout 15s "$adb" -s emulator-5554 shell -T \
    "run-as $package sh -c 'umask 077; mkdir -p files; cat > files/host.pub; chmod 600 files/host.pub'" \
    < "$work/host.pub"

run_phase() {
    local phase="$1"
    local phase_log="$evidence/api-$api-$phase.log"
    timeout 150s "$adb" -s emulator-5554 shell am instrument -w -r \
        -e port "$port" -e phase "$phase" \
        "$test_package/com.atomgroup.astraserver.connection.ManagementProbe" 2>&1 | tee "$phase_log"
    cat "$phase_log" >> "$log"
    grep -Fq "ASTRA_MANAGEMENT_PASS api=$api phase=$phase" "$phase_log"
    grep -Fq "INSTRUMENTATION_CODE: -1" "$phase_log"
    if grep -Fq "ASTRA_MANAGEMENT_FAIL api=$api phase=$phase" "$phase_log"; then
        echo "MANAGEMENT_PHASE_REPORTED_FAILURE phase=$phase"
        exit 1
    fi
    echo "MANAGEMENT_PHASE_PASS api=$api phase=$phase"
}

run_phase enroll

# Install only public keys generated in the actual Android app; private keys never leave Android Keystore.
for scope in termux debian; do
    timeout 15s "$adb" -s emulator-5554 exec-out run-as "$package" \
        cat "files/$scope-management.pub" > "$work/$scope-management.pub"
    timeout 15s "$adb" -s emulator-5554 exec-out run-as "$package" \
        cat "files/$scope-status.pub" > "$work/$scope-status.pub"
    ssh-keygen -lf "$work/$scope-management.pub" >/dev/null
    ssh-keygen -lf "$work/$scope-status.pub" >/dev/null
    python3 - "$scope" "$work/$scope-management.pub" "$work/$scope-authorized_keys" <<'PY'
from pathlib import Path
import sys
scope, key_path, output = sys.argv[1:]
user = "astra-" + scope
fields = Path(key_path).read_text(encoding="ascii").strip().split()
if len(fields) != 2 or fields[0] != "ssh-ed25519":
    raise SystemExit("INVALID_APP_PUBLIC_KEY")
command = f'python3 -E -s /opt/astra/native/management.py /home/{user}/.config/astra/management.json'
Path(output).write_text(
    f'restrict,command="{command}" ssh-ed25519 {fields[1]} astra-management\n',
    encoding="ascii")
PY
    if [[ "$scope" == termux ]]; then
        docker exec -i "$name" sh -c \
            'cat > /home/astra-termux/.ssh/authorized_keys && chown astra-termux:astra-termux /home/astra-termux/.ssh/authorized_keys && chmod 0600 /home/astra-termux/.ssh/authorized_keys' \
            < "$work/$scope-authorized_keys"
    else
        docker exec -i "$name" sh -c \
            'cat > /home/astra-debian/.ssh/authorized_keys && chown astra-debian:astra-debian /home/astra-debian/.ssh/authorized_keys && chmod 0600 /home/astra-debian/.ssh/authorized_keys' \
            < "$work/$scope-authorized_keys"
    fi
done
echo "ANDROID_MANAGEMENT_PUBLIC_KEY_AUTHORIZATION_PASS"

run_phase operations
for scope in termux debian; do
    docker exec "$name" python3 /opt/astra/control_fixture.py mutate "$scope"
done
run_phase restore
for scope in termux debian; do
    docker exec "$name" python3 /opt/astra/control_fixture.py verify "$scope"
done

# Cross-scope, cross-account and read-only credential separation are also exercised by JSch in the app.
run_phase denials

# A separate temporary attacker key is authorized under the same fixed forced command.
# Valid authentication still cannot invoke a shell, status command, other scope or SFTP.
ssh-keygen -q -t ed25519 -N '' -C astra-management-negative-fixture -f "$work/attacker"
python3 - "$work/attacker.pub" "$work/attacker-line" <<'PY'
from pathlib import Path
import sys
fields = Path(sys.argv[1]).read_text(encoding="ascii").strip().split()
if len(fields) != 2 or fields[0] != "ssh-ed25519":
    raise SystemExit("INVALID_NEGATIVE_TEST_KEY")
command = "python3 -E -s /opt/astra/native/management.py /home/astra-termux/.config/astra/management.json"
Path(sys.argv[2]).write_text(
    f'restrict,command="{command}" ssh-ed25519 {fields[1]} astra-negative-test\n',
    encoding="ascii")
PY
docker exec -i "$name" sh -c 'cat >> /home/astra-termux/.ssh/authorized_keys' < "$work/attacker-line"
ssh_base=(ssh -F /dev/null -p "$port" -i "$work/attacker" -o "UserKnownHostsFile=$work/known_hosts" \
    -o HostKeyAlias=astra-management-test -o StrictHostKeyChecking=yes -o HostKeyAlgorithms=ssh-ed25519 \
    -o GlobalKnownHostsFile=/dev/null -o UpdateHostKeys=no -o IdentitiesOnly=yes -o IdentityAgent=none \
    -o PreferredAuthentications=publickey -o PasswordAuthentication=no -o KbdInteractiveAuthentication=no \
    -o BatchMode=yes -o ConnectTimeout=5 -o ClearAllForwardings=yes -T astra-termux@127.0.0.1)
printf 'astra-management-test %s\n' "$(cat "$work/host.pub")" > "$work/known_hosts"
negative() {
    local label="$1"
    shift
    local output code
    set +e
    output="$(timeout 15s "$@" 2>"$work/$label.stderr")"
    code=$?
    set -e
    [[ "$code" != 0 && -z "$output" ]]
    echo "$label=PASS"
}
valid_output="$(timeout 15s "${ssh_base[@]}" "astra-manage-v1 termux services")"
expected=$'astra-manage-v1 termux services\nwatchdog RUNNING\nbackup RUNNING'
[[ "$valid_output" == "$expected" ]]
echo "VALID_FORCED_COMMAND_ACCEPTED=PASS"
negative ARBITRARY_COMMAND_DENIED "${ssh_base[@]}" id
negative STATUS_COMMAND_DENIED "${ssh_base[@]}" astra-status-v1
negative CROSS_SCOPE_COMMAND_DENIED "${ssh_base[@]}" "astra-manage-v1 debian services"
negative COMMAND_INJECTION_DENIED "${ssh_base[@]}" "astra-manage-v1 termux services;id"
negative EMPTY_SHELL_DENIED "${ssh_base[@]}"
negative TCP_FORWARDING_DENIED ssh -F /dev/null -p "$port" -i "$work/attacker" \
    -o "UserKnownHostsFile=$work/known_hosts" -o HostKeyAlias=astra-management-test \
    -o StrictHostKeyChecking=yes -o HostKeyAlgorithms=ssh-ed25519 -o GlobalKnownHostsFile=/dev/null \
    -o IdentitiesOnly=yes -o IdentityAgent=none -o PreferredAuthentications=publickey \
    -o PasswordAuthentication=no -o KbdInteractiveAuthentication=no -o BatchMode=yes \
    -o ConnectTimeout=5 -W 127.0.0.1:22 astra-termux@127.0.0.1
negative SFTP_SUBSYSTEM_DENIED ssh -F /dev/null -p "$port" -i "$work/attacker" \
    -o "UserKnownHostsFile=$work/known_hosts" -o HostKeyAlias=astra-management-test \
    -o StrictHostKeyChecking=yes -o HostKeyAlgorithms=ssh-ed25519 -o GlobalKnownHostsFile=/dev/null \
    -o IdentitiesOnly=yes -o IdentityAgent=none -o PreferredAuthentications=publickey \
    -o PasswordAuthentication=no -o KbdInteractiveAuthentication=no -o BatchMode=yes \
    -o ConnectTimeout=5 -s astra-termux@127.0.0.1 sftp
echo "MANAGEMENT_FORCED_COMMAND_NEGATIVES_PASS"

# The 20s server-side deadline must kill the complete child process group; the client has a 30s budget.
docker exec "$name" python3 /opt/astra/control_fixture.py slow termux
run_phase timeout
docker exec "$name" python3 /opt/astra/control_fixture.py timeout-cleanup

# Deliberately hostile 20KiB server response verifies the Android JSch 16KiB output cap.
python3 - "$work/termux-management.pub" "$work/termux-overflow-authorized_keys" <<'PY'
from pathlib import Path
import sys
fields = Path(sys.argv[1]).read_text(encoding="ascii").strip().split()
if len(fields) != 2 or fields[0] != "ssh-ed25519":
    raise SystemExit("INVALID_OVERFLOW_KEY")
Path(sys.argv[2]).write_text(
    f'restrict,command="python3 -I /opt/astra/overflow.py" ssh-ed25519 {fields[1]} astra-overflow\n',
    encoding="ascii")
PY
docker exec -i "$name" sh -c \
    'cat > /home/astra-termux/.ssh/authorized_keys && chown astra-termux:astra-termux /home/astra-termux/.ssh/authorized_keys && chmod 0600 /home/astra-termux/.ssh/authorized_keys' \
    < "$work/termux-overflow-authorized_keys"
run_phase overflow
run_phase cleanup

timeout 15s "$adb" -s emulator-5554 reverse --remove "tcp:$port"
timeout 15s "$adb" -s emulator-5554 shell pm clear "$package" | tr -d '\r' | grep -Fx Success
timeout 20s "$adb" -s emulator-5554 uninstall "$test_package" | tr -d '\r' | grep -Fx Success
timeout 20s "$adb" -s emulator-5554 uninstall "$package" | tr -d '\r' | grep -Fx Success
if timeout 10s "$adb" -s emulator-5554 shell pm list packages | tr -d '\r' | grep -Fx "package:$package"; then
    echo "MANAGEMENT_APP_CLEANUP_FAIL"
    exit 1
fi
echo "MANAGEMENT_APP_CLEANUP_PASS api=$api"

# Explicitly stop the disposable emulator and remove the SSH container before recording cleanup PASS.
timeout 10s "$adb" -s emulator-5554 emu kill >/dev/null 2>&1 || true
if [[ -n "$emulator_pid" ]]; then
    kill "$emulator_pid" 2>/dev/null || true
    wait "$emulator_pid" 2>/dev/null || true
    emulator_pid=""
fi
docker rm -f "$name" >/dev/null
if docker ps -a --format '{{.Names}}' | grep -Fxq "$name"; then
    echo "MANAGEMENT_FIXTURE_CLEANUP_FAIL api=$api"
    exit 1
fi
echo "MANAGEMENT_FIXTURE_CLEANUP_PASS api=$api"

# Keep only sanitized phase receipts; never upload keys, host pins, SSH logs or backup contents.
python3 - "$evidence/api-$api.json" "$api" <<'PY'
import json, os, sys
path, api = sys.argv[1:]
value = {
    "api": int(api),
    "server": "OpenSSH on isolated Ubuntu 24.04 container",
    "service_manager": "runit",
    "scopes": ["termux", "debian"],
    "operations_per_scope": 11,
    "actual_product_ssh_operations": 22,
    "service_lifecycle": "PASS",
    "structured_logs": "PASS_50_RECORD_LIMIT",
    "backup_creation": "PASS",
    "restore_staging_and_content_integrity": "PASS",
    "scope_and_account_isolation": "PASS",
    "status_key_separation": "PASS",
    "forced_command_and_shell_sftp_denials": "PASS",
    "server_timeout_20s_and_process_group_cleanup": "PASS",
    "android_response_cap_16KiB": "PASS",
    "ui_confirmation_contract": "STATIC_PASS",
    "android_vault_cleanup": "PASS",
    "app_uninstall": "PASS",
    "fixture_cleanup": "PASS",
    "emulator_cleanup": "PASS",
    "source_sha": os.environ.get("GITHUB_SHA", "unknown"),
    "run_id": os.environ.get("GITHUB_RUN_ID", "unknown")
}
with open(path, "w", encoding="utf-8") as f:
    json.dump(value, f, sort_keys=True, indent=2)
    f.write("\n")
PY
echo "MANAGEMENT_INTEGRATION_PASS api=$api"
astra-manage-v1 termux services\nwatchdog RUNNING\nbackup RUNNING' ]]
echo "VALID_FORCED_COMMAND_ACCEPTED=PASS"
negative ARBITRARY_COMMAND_DENIED "${ssh_base[@]}" id
negative STATUS_COMMAND_DENIED "${ssh_base[@]}" astra-status-v1
negative CROSS_SCOPE_COMMAND_DENIED "${ssh_base[@]}" "astra-manage-v1 debian services"
negative COMMAND_INJECTION_DENIED "${ssh_base[@]}" "astra-manage-v1 termux services;id"
negative EMPTY_SHELL_DENIED "${ssh_base[@]}"
negative SFTP_SUBSYSTEM_DENIED ssh -F /dev/null -p "$port" -i "$work/attacker" \
    -o "UserKnownHostsFile=$work/known_hosts" -o HostKeyAlias=astra-management-test \
    -o StrictHostKeyChecking=yes -o HostKeyAlgorithms=ssh-ed25519 -o GlobalKnownHostsFile=/dev/null \
    -o IdentitiesOnly=yes -o IdentityAgent=none -o PreferredAuthentications=publickey \
    -o PasswordAuthentication=no -o KbdInteractiveAuthentication=no -o BatchMode=yes \
    -o ConnectTimeout=5 -s astra-termux@127.0.0.1 sftp
echo "MANAGEMENT_FORCED_COMMAND_NEGATIVES_PASS"

# The 20s server-side deadline must kill the complete child process group; the client has a 30s budget.
docker exec "$name" python3 /opt/astra/control_fixture.py slow termux
run_phase timeout
docker exec "$name" python3 /opt/astra/control_fixture.py timeout-cleanup

# Deliberately hostile 20KiB server response verifies the Android JSch 16KiB output cap.
python3 - "$work/termux-management.pub" "$work/termux-overflow-authorized_keys" <<'PY'
from pathlib import Path
import sys
fields = Path(sys.argv[1]).read_text(encoding="ascii").strip().split()
if len(fields) != 2 or fields[0] != "ssh-ed25519":
    raise SystemExit("INVALID_OVERFLOW_KEY")
Path(sys.argv[2]).write_text(
    f'restrict,command="python3 -I /opt/astra/overflow.py" ssh-ed25519 {fields[1]} astra-overflow\n',
    encoding="ascii")
PY
docker exec -i "$name" sh -c \
    'cat > /home/astra-termux/.ssh/authorized_keys && chown astra-termux:astra-termux /home/astra-termux/.ssh/authorized_keys && chmod 0600 /home/astra-termux/.ssh/authorized_keys' \
    < "$work/termux-overflow-authorized_keys"
run_phase overflow
run_phase cleanup

timeout 15s "$adb" -s emulator-5554 reverse --remove "tcp:$port"
timeout 15s "$adb" -s emulator-5554 shell pm clear "$package" | tr -d '\r' | grep -Fx Success
timeout 20s "$adb" -s emulator-5554 uninstall "$test_package" | tr -d '\r' | grep -Fx Success
timeout 20s "$adb" -s emulator-5554 uninstall "$package" | tr -d '\r' | grep -Fx Success
if timeout 10s "$adb" -s emulator-5554 shell pm list packages | tr -d '\r' | grep -Fx "package:$package"; then
    echo "MANAGEMENT_APP_CLEANUP_FAIL"
    exit 1
fi
echo "MANAGEMENT_APP_CLEANUP_PASS api=$api"

# Explicitly stop the disposable emulator and remove the SSH container before recording cleanup PASS.
timeout 10s "$adb" -s emulator-5554 emu kill >/dev/null 2>&1 || true
if [[ -n "$emulator_pid" ]]; then
    kill "$emulator_pid" 2>/dev/null || true
    wait "$emulator_pid" 2>/dev/null || true
    emulator_pid=""
fi
docker rm -f "$name" >/dev/null
if docker ps -a --format '{{.Names}}' | grep -Fxq "$name"; then
    echo "MANAGEMENT_FIXTURE_CLEANUP_FAIL api=$api"
    exit 1
fi
echo "MANAGEMENT_FIXTURE_CLEANUP_PASS api=$api"

# Keep only sanitized phase receipts; never upload keys, host pins, SSH logs or backup contents.
python3 - "$evidence/api-$api.json" "$api" <<'PY'
import json, os, sys
path, api = sys.argv[1:]
value = {
    "api": int(api),
    "server": "OpenSSH on isolated Ubuntu 24.04 container",
    "service_manager": "runit",
    "scopes": ["termux", "debian"],
    "operations_per_scope": 11,
    "actual_product_ssh_operations": 22,
    "service_lifecycle": "PASS",
    "structured_logs": "PASS_50_RECORD_LIMIT",
    "backup_creation": "PASS",
    "restore_staging_and_content_integrity": "PASS",
    "scope_and_account_isolation": "PASS",
    "status_key_separation": "PASS",
    "forced_command_and_shell_sftp_denials": "PASS",
    "server_timeout_20s_and_process_group_cleanup": "PASS",
    "android_response_cap_16KiB": "PASS",
    "ui_confirmation_contract": "STATIC_PASS",
    "android_vault_cleanup": "PASS",
    "app_uninstall": "PASS",
    "fixture_cleanup": "PASS",
    "emulator_cleanup": "PASS",
    "source_sha": os.environ.get("GITHUB_SHA", "unknown"),
    "run_id": os.environ.get("GITHUB_RUN_ID", "unknown")
}
with open(path, "w", encoding="utf-8") as f:
    json.dump(value, f, sort_keys=True, indent=2)
    f.write("\n")
PY
echo "MANAGEMENT_INTEGRATION_PASS api=$api"
