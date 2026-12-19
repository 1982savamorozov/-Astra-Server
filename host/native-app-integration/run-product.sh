#!/usr/bin/env bash
# Intended only for the disposable GitHub-hosted CI runner.
set -euo pipefail
[[ "${GITHUB_ACTIONS:-}" == true && "${RUNNER_ENVIRONMENT:-}" == github-hosted ]]
api="$1"
apk="$2"
image="$3"
test_apk="$4"
[[ "$api" == 28 || "$api" == 36 ]]
[[ "$image" =~ ^sha256:[0-9a-f]{64}$ ]]
repo="$(cd "$(dirname "$0")/../.." && pwd)"
umask 077
name="astra-bound-ssh-lab-${BASHPID}"
[[ "$name" =~ ^astra-bound-ssh-lab-[0-9]+$ ]] || { echo "INVALID_FIXTURE_NAME"; exit 1; }
work="$(mktemp -d)"
cleanup() {
    docker rm -f "$name" >/dev/null 2>&1 || true
    rm -rf -- "$work"
}
trap cleanup EXIT
mkdir "$work/client" "$work/server"
docker image inspect --format 'SSH_FIXTURE_IMAGE_ID={{.Id}}' "$image"
ssh-keygen -q -t ed25519 -N '' -f "$work/server/host"
awk '{print $1 " " $2}' "$work/server/host.pub" > "$work/client/host.pub"
: > "$work/server/authorized_keys"
docker run --rm -d --name "$name" --publish 127.0.0.1::2222 \
    --mount "type=bind,src=$work/server,dst=/fixture,readonly" "$image" >/dev/null
port="$(docker port "$name" 2222/tcp | sed -n 's/^127\.0\.0\.1:\([0-9][0-9]*\)$/\1/p')"
[[ "$port" =~ ^[0-9]+$ ]]
export ASTRA_SSH_LAB_DIR="$work/client" ASTRA_SSH_LAB_PORT="$port" ASTRA_SSH_LAB_CONTAINER="$name"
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
bash "$repo/host/native-app-integration/run-emulator.sh" "$api" "$apk" "$test_apk"
docker rm -f "$name" >/dev/null
bash "$repo/host/lab-support/verify-container-removed.sh" "$name"
echo "PRODUCT_SSH_FIXTURE_REMOVED_PASS api=$api"
