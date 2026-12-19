#!/usr/bin/env bash
set -euo pipefail

script_dir="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
tmp="$(mktemp -d)"
trap 'rm -rf -- "$tmp"' EXIT

mock_bin="$tmp/mock-bin"
mkdir -p "$mock_bin" "$tmp/success" "$tmp/failure"

cat > "$mock_bin/curl" <<'MOCK'
#!/bin/sh
while [ "$#" -gt 0 ]; do
  if [ "$1" = "--output" ]; then
    shift
    printf 'synthetic-gradle-zip' > "$1"
    exit 0
  fi
  shift
done
exit 2
MOCK

cat > "$mock_bin/sha256sum" <<'MOCK'
#!/bin/sh
[ "$#" -eq 2 ] && [ "$1" = "--check" ] && [ "$2" = "-" ] || exit 2
IFS=' ' read -r expected file
if [ "${MOCK_SHA256_FAIL:-0}" = "1" ]; then
  printf '%s: FAILED\n' "$file" >&2
  exit 1
fi
printf '%s: OK\n' "$file"
MOCK

cat > "$mock_bin/unzip" <<'MOCK'
#!/bin/sh
[ "$#" -eq 5 ] && [ "$1" = "-q" ] && [ "$2" = "-o" ] && [ "$4" = "-d" ] || exit 2
destination="$5"
mkdir -p "$destination/gradle-8.14.9/bin"
cat > "$destination/gradle-8.14.9/bin/gradle" <<'GRADLE'
#!/bin/sh
printf 'Gradle 8.14.9\n'
GRADLE
chmod +x "$destination/gradle-8.14.9/bin/gradle"
MOCK

chmod +x "$mock_bin/curl" "$mock_bin/sha256sum" "$mock_bin/unzip"

PATH="$mock_bin:$PATH" RUNNER_TEMP="$tmp/success" \
  bash "$script_dir/install-gradle.sh" > "$tmp/success.log"
grep -Fq 'GRADLE_INSTALL_PASS version=8.14.9' "$tmp/success.log"
test -x "$tmp/success/gradle-8.14.9/bin/gradle"

if PATH="$mock_bin:$PATH" MOCK_SHA256_FAIL=1 RUNNER_TEMP="$tmp/failure" \
  bash "$script_dir/install-gradle.sh" > "$tmp/failure.log" 2>&1; then
  echo "EXPECTED_CHECKSUM_FAILURE_DID_NOT_FAIL" >&2
  exit 1
fi
test ! -e "$tmp/failure/gradle-8.14.9/bin/gradle"
grep -Fq 'FAILED' "$tmp/failure.log"

cat > "$tmp/success/gradle-8.14.9/bin/gradle.real" <<'MOCK'
#!/usr/bin/env bash
set -euo pipefail
if [ ! -e "$MOCK_RETRY_STATE" ]; then
  : > "$MOCK_RETRY_STATE"
  echo "Received status code 429 from server: Too Many Requests" >&2
  exit 1
fi
echo GRADLE_RETRY_WRAPPER_PASS
MOCK
chmod +x "$tmp/success/gradle-8.14.9/bin/gradle.real"
MOCK_RETRY_STATE="$tmp/retry-state" "$tmp/success/gradle-8.14.9/bin/gradle" --version > "$tmp/retry.log" 2>&1
grep -Fq 'GRADLE_TRANSIENT_429_RETRY attempt=1/3' "$tmp/retry.log"
grep -Fq 'GRADLE_RETRY_WRAPPER_PASS' "$tmp/retry.log"

echo GRADLE_INSTALLER_TEST_PASS
