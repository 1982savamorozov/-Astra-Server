#!/usr/bin/env bash
set -euo pipefail
if [ "$#" -ne 3 ]; then echo "Usage: collect.sh GRADLE_BIN PROJECT_ROOT OUTPUT_DIR" >&2; exit 2; fi
gradle_bin="$1"; project_root="$(cd "$2" && pwd)"; output_dir="$3"
repo_root="$(cd "$(dirname -- "${BASH_SOURCE[0]}")/../.." && pwd)"
gradle_home="${GRADLE_USER_HOME:-$HOME/.gradle}"
test -x "$gradle_bin"; mkdir -p "$output_dir/gradle-state"
if [ -f "$project_root/app/build.gradle.kts" ] || [ -f "$project_root/app/build.gradle" ]; then task=":app:dependencies"; else task="dependencies"; fi
"$gradle_bin" -p "$project_root" --no-daemon --write-verification-metadata sha256 --write-locks "$task" > "$output_dir/dependencies.txt"
lockfile=""
if [ -f "$project_root/app/gradle.lockfile" ]; then lockfile="$project_root/app/gradle.lockfile"; elif [ -f "$project_root/gradle.lockfile" ]; then lockfile="$project_root/gradle.lockfile"; fi
args=(--gradle-home "$gradle_home" --output "$output_dir/dependency-inventory.json")
if [ -n "$lockfile" ]; then args+=(--lockfile "$lockfile"); fi
python3 "$repo_root/scripts/dependency-inventory/gradle_dependency_inventory.py" "${args[@]}"
test -s "$project_root/gradle/verification-metadata.xml"
mkdir -p "$output_dir/gradle-state/gradle"
cp "$project_root/gradle/verification-metadata.xml" "$output_dir/gradle-state/gradle/verification-metadata.xml"
while IFS= read -r -d '' f; do rel="${f#"$project_root"/}"; mkdir -p "$output_dir/gradle-state/$(dirname "$rel")"; cp "$f" "$output_dir/gradle-state/$rel"; done < <(find "$project_root" -type f -name gradle.lockfile -print0)
(cd "$output_dir" && find . -type f ! -name SHA256SUMS -print0 | sort -z | xargs -0 -r sha256sum > SHA256SUMS)
echo "DEPENDENCY_EVIDENCE_PASS project=$project_root task=$task"
