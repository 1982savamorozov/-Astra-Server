#!/usr/bin/env bash
set -euo pipefail
repo="$(cd "$(dirname "$0")/../.." && pwd)"
dest="$repo/host/android-ssh-lab/app/src/generated/java/com/atomgroup/astraserver"
mkdir -p "$dest/sshlab"
copy_exact() {
    local source="$1" target="$2" expected="$3"
    [[ "$(git -C "$repo" hash-object "$source")" == "$expected" ]]
    install -m 0644 "$source" "$target"
    [[ "$(git -C "$repo" hash-object "$target")" == "$expected" ]]
}
copy_exact "$repo/native-app/app/src/main/java/com/atomgroup/astraserver/LinuxStatus.kt" "$dest/LinuxStatus.kt" d906ed3d2590f77489c51a608adbb9ce686b78aa
for file in JschStatusPeer SessionLimits; do
    case "$file" in
        JschStatusPeer) blob=1f8ec09f68bcc21b717d174d6b3bdb70b00b66b2 ;;
        SessionLimits) blob=e6c442f54a6f4ee677155331e69499d0a6b91e4f ;;
    esac
    copy_exact "$repo/host/ssh-lab/src/main/kotlin/com/atomgroup/astraserver/sshlab/$file.kt" "$dest/sshlab/$file.kt" "$blob"
done
echo ANDROID_SSH_REUSED_SOURCE_BLOBS_PASS
