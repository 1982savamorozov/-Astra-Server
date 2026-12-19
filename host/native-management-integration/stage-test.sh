#!/usr/bin/env bash
# Test-only instrumentation staging in disposable GitHub-hosted runner checkout.
set -euo pipefail
[[ "${GITHUB_ACTIONS:-}" == true && "${RUNNER_ENVIRONMENT:-}" == github-hosted ]]
repo="$(cd "$(dirname "$0")/../.." && pwd)"
dest="$repo/native-app/app/src/androidTest/java/com/atomgroup/astraserver/connection"
mkdir -p "$dest"
install -m 0644 "$repo/host/native-management-integration/ManagementProbe.kt" "$dest/ManagementProbe.kt"
python3 - "$repo/native-app/app/build.gradle.kts" <<'PY'
from pathlib import Path
import sys
p = Path(sys.argv[1])
s = p.read_text()
needle = '        versionName = "0.1.0-dev"'
assert s.count(needle) == 1
p.write_text(s.replace(needle, needle + '\n        testInstrumentationRunner = "com.atomgroup.astraserver.connection.ManagementProbe"'))
PY
git -C "$repo" diff --exit-code -- native-app/app/src/main native-app/app/gradle.lockfile native-app/gradle/verification-metadata.xml
