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

printf 'GRADLE_INSTALL_PASS version=%s sha256=%s\n' "$GRADLE_VERSION" "$GRADLE_SHA256"
