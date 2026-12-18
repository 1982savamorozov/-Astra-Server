#!/usr/bin/env bash
set -euo pipefail
repo="$(cd "$(dirname "$0")/../.." && pwd)"
dest="$repo/host/android-bound-ssh-lab/app/src/generated/java/com/atomgroup/astraserver"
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
mkdir -p "$dest/vaultlab"
copy_exact "$repo/host/android-vault-lab/app/src/main/java/com/atomgroup/astraserver/vaultlab/VaultFormat.java" "$dest/vaultlab/VaultFormat.java" ce6cd6a137389e1fd3a284370973f5f9ecc61db3
copy_exact "$repo/host/android-vault-lab/app/src/main/java/com/atomgroup/astraserver/vaultlab/VaultStore.java" "$dest/vaultlab/VaultStore.java" 0b54e5098fe4f3603c4132a88c79a7f77bfe20bc
echo ANDROID_BOUND_SSH_REUSED_SOURCE_BLOBS_PASS
