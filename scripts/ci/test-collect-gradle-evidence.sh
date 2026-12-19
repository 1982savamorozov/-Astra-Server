#!/usr/bin/env bash
set -euo pipefail

repo_root="$(git rev-parse --show-toplevel)"
tmp="$(mktemp -d)"
trap 'rm -rf -- "$tmp"' EXIT

mkdir -p "$tmp/bin" "$tmp/gradle-home/caches/modules-2/files-2.1/org.example/demo/1.0/fixture"
cat > "$tmp/gradle-home/caches/modules-2/files-2.1/org.example/demo/1.0/fixture/demo-1.0.pom" <<'POM'
<project xmlns="http://maven.apache.org/POM/4.0.0">
  <modelVersion>4.0.0</modelVersion>
  <groupId>org.example</groupId>
  <artifactId>demo</artifactId>
  <version>1.0</version>
  <licenses><license><name>Apache-2.0</name><url>https://www.apache.org/licenses/LICENSE-2.0</url></license></licenses>
</project>
POM

cat > "$tmp/bin/fake-gradle" <<'GRADLE'
#!/usr/bin/env bash
set -euo pipefail
project=""
configuration=""
previous=""
for arg in "$@"; do
  if [ "$previous" = "-p" ]; then project="$arg"; fi
  if [ "$previous" = "--configuration" ]; then configuration="$arg"; fi
  previous="$arg"
done
test -n "$project"
case " $* " in
  *" --write-verification-metadata "*|*" --write-locks "*) echo UNSAFE_GRADLE_BOOTSTRAP_FLAGS >&2; exit 1 ;;
esac
case " $* " in
  *" --dependency-verification=strict "*) ;;
  *) echo GRADLE_STRICT_VERIFICATION_FLAG_MISSING >&2; exit 1 ;;
esac
mkdir -p "$project/gradle"
printf '<verification-metadata/>\n' > "$project/gradle/verification-metadata.xml"
if [ -d "$project/app" ]; then
  mkdir -p "$project/app"
  printf 'empty=\n' > "$project/app/gradle.lockfile"
else
  printf 'empty=\n' > "$project/gradle.lockfile"
fi
printf '%s\n' "$*" >> "${FAKE_GRADLE_CALLS:?}"
if [ -n "$configuration" ]; then
  printf '%s - No dependencies\n' "$configuration"
else
  printf 'Synthetic Gradle report\n'
fi
GRADLE
chmod +x "$tmp/bin/fake-gradle"

export GRADLE_USER_HOME="$tmp/gradle-home"
export FAKE_GRADLE_CALLS="$tmp/gradle-calls.txt"

mkdir -p "$tmp/android/app" "$tmp/jvm"
: > "$tmp/android/app/build.gradle.kts"
: > "$tmp/jvm/build.gradle.kts"

bash "$repo_root/scripts/ci/collect-gradle-evidence.sh" \
  "$tmp/bin/fake-gradle" "$tmp/android" "$tmp/android-output"
grep -Fq 'debugUnitTestCompileClasspath' "$FAKE_GRADLE_CALLS"
grep -Fq 'debugUnitTestRuntimeClasspath' "$FAKE_GRADLE_CALLS"
! grep -Eq -- '--write-verification-metadata|--write-locks' "$FAKE_GRADLE_CALLS"
grep -Fq -- '--dependency-verification=strict' "$FAKE_GRADLE_CALLS"
if grep -Eq 'testDebugUnitTest(Compile|Runtime)Classpath' "$FAKE_GRADLE_CALLS"; then
  echo 'Legacy invalid Android configuration name was requested' >&2
  exit 1
fi
test -s "$tmp/android-output/dependency-inventory.json"
test -s "$tmp/android-output/gradle-state/gradle/verification-metadata.xml"
test -s "$tmp/android-output/gradle-state/app/gradle.lockfile"

: > "$FAKE_GRADLE_CALLS"
bash "$repo_root/scripts/ci/collect-gradle-evidence.sh" \
  "$tmp/bin/fake-gradle" "$tmp/jvm" "$tmp/jvm-output"
grep -Fq -- '--configuration compileClasspath' "$FAKE_GRADLE_CALLS"
grep -Fq -- '--configuration testRuntimeClasspath' "$FAKE_GRADLE_CALLS"
! grep -Eq -- '--write-verification-metadata|--write-locks' "$FAKE_GRADLE_CALLS"
grep -Fq -- '--dependency-verification=strict' "$FAKE_GRADLE_CALLS"
test -s "$tmp/jvm-output/dependency-inventory.json"
test -s "$tmp/jvm-output/gradle-state/gradle.lockfile"

echo GRADLE_EVIDENCE_COLLECTOR_TEST_PASS
