#!/usr/bin/env bash
set -euo pipefail

if [ "$#" -ne 2 ]; then
  echo "Usage: check-gradle-pins.sh PROJECT_ROOT LOCKFILE_RELATIVE_PATH" >&2
  exit 2
fi

project_root="$1"
lockfile_relative="$2"
repo_root="$(git rev-parse --show-toplevel)"
metadata="$project_root/gradle/verification-metadata.xml"
lockfile="$project_root/$lockfile_relative"

for file in "$metadata" "$lockfile"; do
  test -s "$file"
  git -C "$repo_root" ls-files --error-unmatch "$file" >/dev/null
done

if ! git -C "$repo_root" diff --quiet HEAD -- "$metadata" "$lockfile"; then
  echo "GRADLE_PIN_FILES_CHANGED_DURING_BUILD" >&2
  git -C "$repo_root" diff -- "$metadata" "$lockfile" >&2
  exit 1
fi

echo "GRADLE_PIN_FILES_UNCHANGED_PASS project=$project_root"
