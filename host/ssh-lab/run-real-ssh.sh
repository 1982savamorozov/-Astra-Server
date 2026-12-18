#!/usr/bin/env bash
# Intended only for the disposable GitHub-hosted CI runner.
set -euo pipefail
[[ "${GITHUB_ACTIONS:-}" == true && "${RUNNER_ENVIRONMENT:-}" == github-hosted ]]
gradle_bin="$1"
repo="$(cd "$(dirname "$0")/../.." && pwd)"
umask 077
work="$(mktemp -d)"
name="astra-ssh-lab-$$"
cleanup() {
    docker rm -f "$name" >/dev/null 2>&1 || true
    rm -rf -- "$work"
}
trap cleanup EXIT
mkdir "$work/context" "$work/client" "$work/server"
cp "$repo/host/ssh-lab/fixture/"* "$work/context/"
cp "$repo/host/native/status_snapshot.py" "$work/context/"
docker build --pull --iidfile "$work/image" "$work/context"
image="$(cat "$work/image")"
docker image inspect --format 'SSH_FIXTURE_IMAGE_ID={{.Id}}' "$image"
for key in host wrong_host good wrong_key stdout stderr invalid exit timeout; do
    ssh-keygen -q -t ed25519 -N '' -f "$work/client/$key"
done
cp "$work/client/host" "$work/server/host"
for mode in good stdout stderr invalid exit timeout; do
    printf 'restrict,command="/usr/local/bin/astra-fixture %s" %s\n' \
        "$mode" "$(cat "$work/client/$mode.pub")" >> "$work/server/authorized_keys"
done
docker run --rm -d --name "$name" --publish 127.0.0.1::2222 \
    --mount "type=bind,src=$work/server,dst=/fixture,readonly" "$image" >/dev/null
port="$(docker port "$name" 2222/tcp | sed -n 's/^127\.0\.0\.1:\([0-9][0-9]*\)$/\1/p')"
[[ "$port" =~ ^[0-9]+$ ]]
export ASTRA_SSH_LAB_DIR="$work/client" ASTRA_SSH_LAB_PORT="$port"
python3 - <<'PY'
import os, socket, time
port = int(os.environ["ASTRA_SSH_LAB_PORT"])
deadline = time.monotonic() + 15
while True:
    try:
        with socket.create_connection(("127.0.0.1", port), timeout=1):
            break
    except OSError:
        if time.monotonic() >= deadline:
            raise SystemExit("SSH_FIXTURE_NOT_READY")
        time.sleep(0.2)
PY
docker exec "$name" dpkg-query -W openssh-server
# Prove the public collector is readable and runnable by the actual SSH account.
# Keep metrics out of the public job log.
docker exec "$name" stat -c 'COLLECTOR_MODE=%a' /opt/astra/status_snapshot.py
docker exec --user astra "$name" /usr/bin/python3 -I /opt/astra/status_snapshot.py debian > "$work/collector.json"
python3 - "$work/collector.json" <<'PY'
import json, sys
with open(sys.argv[1], encoding="ascii") as stream:
    value = json.load(stream)
assert value["version"] == 1 and value["scope"] == "debian"
assert type(value["uptime_s"]) is int and value["uptime_s"] >= 0
print("SSH_FIXTURE_UNPRIVILEGED_COLLECTOR_PASS")
PY
timeout --kill-after=10s 240s "$gradle_bin" -p "$repo/host/ssh-lab" --no-daemon recordJschDigest checkRealSsh
# Independently attempt a different command using OpenSSH, not the Kotlin adapter.
printf '[127.0.0.1]:%s %s\n' "$port" "$(cat "$work/client/host.pub")" > "$work/client/known_hosts"
set +e
timeout --kill-after=2s 15s ssh -F /dev/null -T -p "$port" \
    -o BatchMode=yes -o IdentitiesOnly=yes -o StrictHostKeyChecking=yes \
    -o GlobalKnownHostsFile=/dev/null -o "UserKnownHostsFile=$work/client/known_hosts" \
    -i "$work/client/good" astra@127.0.0.1 /usr/bin/true \
    > "$work/denied.out" 2> "$work/denied.err"
code=$?
set -e
[[ "$code" == 126 && ! -s "$work/denied.out" ]]
# No command may have run for wrong pin or unauthorized key.
expected="$(printf '%s\n' good good stdout stderr invalid exit timeout denied)"
actual="$(docker exec "$name" cat /home/astra/receipt)"
[[ "$actual" == "$expected" ]]
echo "REAL_SSH_FORCED_COMMAND_PASS"
echo "REAL_SSH_RECEIPT_PASS"
docker rm -f "$name" >/dev/null
bash "$repo/host/lab-support/verify-container-removed.sh" "$name"
echo "SSH_FIXTURE_REMOVED_PASS"
