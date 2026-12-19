#!/usr/bin/env bash
set -euo pipefail

readonly GRADLE_VERSION="8.14.9"
readonly GRADLE_SHA256="a74b0d619ee5e00f660528209c00d653b176ff2bdd98f449573c5817c74cb8ff"

: "${RUNNER_TEMP:?RUNNER_TEMP must be provided}"

zip="$RUNNER_TEMP/gradle-${GRADLE_VERSION}-bin.zip"
distribution="$RUNNER_TEMP/gradle-${GRADLE_VERSION}"

mkdir -p "$RUNNER_TEMP"
curl --proto '=https' --tlsv1.2 --fail --location --retry 2 \
  --output "$zip" \
  "https://services.gradle.org/distributions/gradle-${GRADLE_VERSION}-bin.zip"

printf '%s  %s\n' "$GRADLE_SHA256" "$zip" | sha256sum --check -
unzip -q -o "$zip" -d "$RUNNER_TEMP"

gradle="$distribution/bin/gradle"
test -x "$gradle"
version_output="$("$gradle" --version)"
printf '%s\n' "$version_output" | grep -Fqx "Gradle $GRADLE_VERSION" || {
  echo "GRADLE_VERSION_MISMATCH" >&2
  exit 1
}

mv "$gradle" "$distribution/bin/gradle.real"
cat > "$gradle" <<'WRAPPER'
#!/usr/bin/env bash
set -euo pipefail
real="$(cd -- "$(dirname -- "\${BASH_SOURCE[0]}")" && pwd)/gradle.real"
tmp="$(mktemp)"
trap 'rm -f -- "$tmp"' EXIT
attempt=1
while true; do
  if "$real" "$@" >"$tmp" 2>&1; then
    cat "$tmp"
    exit 0
  else
    status=$?
  fi
  cat "$tmp"
  if [ "$attempt" -ge 3 ] || ! grep -Eiq '429 Too Many Requests|status code 429|HTTP 429' "$tmp"; then
    exit "$status"
  fi
  delay=$((attempt * 15))
  printf 'GRADLE_TRANSIENT_429_RETRY attempt=%s/3 delay_seconds=%s\n' "$attempt" "$delay" >&2
  sleep "$delay"
  attempt=$((attempt + 1))
done
WRAPPER
chmod +x "$gradle"

printf 'GRADLE_INSTALL_PASS version=%s sha256=%s\n' "$GRADLE_VERSION" "$GRADLE_SHA256"
