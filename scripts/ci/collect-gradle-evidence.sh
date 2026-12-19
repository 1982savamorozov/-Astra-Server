#!/usr/bin/env bash
set -euo pipefail

if [ "$#" -ne 3 ]; then
  echo "Usage: collect-gradle-evidence.sh GRADLE_BIN PROJECT_ROOT OUTPUT_DIR" >&2
  exit 2
fi

gradle_bin="$1"
project_root="$2"
output_dir="$3"
repo_root="$(git rev-parse --show-toplevel)"
gradle_home="${GRADLE_USER_HOME:-$HOME/.gradle}"

test -x "$gradle_bin"
test -d "$project_root"
mkdir -p "$output_dir/gradle-state"

"$gradle_bin" -p "$project_root" --no-daemon \
  --write-verification-metadata sha256 --write-locks \
  dependencies > "$output_dir/dependencies.txt"

python3 "$repo_root/scripts/ci/gradle_dependency_inventory.py" \
  --gradle-home "$gradle_home" \
  --output "$output_dir/dependency-inventory.json"

verification="$project_root/gradle/verification-metadata.xml"
test -s "$verification"
mkdir -p "$output_dir/gradle-state/gradle"
cp "$verification" "$output_dir/gradle-state/gradle/verification-metadata.xml"

lock_count=0
while IFS= read -r -d '' lockfile; do
  relative="${lockfile#"$project_root"/}"
  destination="$output_dir/gradle-state/$relative"
  mkdir -p "$(dirname "$destination")"
  cp "$lockfile" "$destination"
  lock_count=$((lock_count + 1))
done < <(find "$project_root" -type f -name gradle.lockfile -print0)

printf 'GRADLE_EVIDENCE_PASS project=%s lockfiles=%s\n' "$project_root" "$lock_count"
