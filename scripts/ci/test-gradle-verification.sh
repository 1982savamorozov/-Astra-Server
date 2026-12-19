#!/usr/bin/env bash
set -euo pipefail

if [ "$#" -ne 1 ]; then
  echo "Usage: test-gradle-verification.sh GRADLE_BIN" >&2
  exit 2
fi

gradle_bin="$1"
test -x "$gradle_bin"
tmp="$(mktemp -d)"
trap 'rm -rf -- "$tmp"' EXIT

project="$tmp/project"
repo="$project/repo/com/example/probe/1.0"
mkdir -p "$repo" "$tmp/probe-src/probe" "$tmp/probe-classes" "$project/src/main/java/app"

cat > "$tmp/probe-src/probe/Marker.java" <<'JAVA'
package probe;
public final class Marker {
    public static final String NAME = "verified";
}
JAVA
javac --release 17 -d "$tmp/probe-classes" "$tmp/probe-src/probe/Marker.java"
jar cf "$repo/probe-1.0.jar" -C "$tmp/probe-classes" .

cat > "$repo/probe-1.0.pom" <<'POM'
<project xmlns="http://maven.apache.org/POM/4.0.0">
  <modelVersion>4.0.0</modelVersion>
  <groupId>com.example</groupId>
  <artifactId>probe</artifactId>
  <version>1.0</version>
  <licenses><license><name>Apache-2.0</name></license></licenses>
</project>
POM

cat > "$project/settings.gradle" <<'GRADLE'
rootProject.name = "verification-probe"
GRADLE
cat > "$project/build.gradle" <<'GRADLE'
plugins {
    id 'java'
}
repositories {
    maven { url = uri("$rootDir/repo") }
}
dependencies {
    implementation 'com.example:probe:1.0'
}
GRADLE
cat > "$project/src/main/java/app/App.java" <<'JAVA'
package app;
import probe.Marker;
public final class App {
    public String name() { return Marker.NAME; }
}
JAVA

GRADLE_USER_HOME="$tmp/home-generate" "$gradle_bin" -p "$project" --no-daemon \
  --write-verification-metadata sha256 compileJava > "$tmp/generate.log"
test -s "$project/gradle/verification-metadata.xml"

GRADLE_USER_HOME="$tmp/home-valid" "$gradle_bin" -p "$project" --no-daemon \
  --dependency-verification=strict compileJava > "$tmp/valid.log"

printf 'tampered-artifact\n' >> "$repo/probe-1.0.jar"
if GRADLE_USER_HOME="$tmp/home-tampered" "$gradle_bin" -p "$project" --no-daemon \
  --dependency-verification=strict --refresh-dependencies compileJava \
  > "$tmp/tampered.log" 2>&1; then
  echo "GRADLE_DEPENDENCY_VERIFICATION_ACCEPTED_TAMPERED_ARTIFACT" >&2
  exit 1
fi
grep -Eiq 'verification|checksum|sha-256|sha256|trusted' "$tmp/tampered.log"

echo GRADLE_DEPENDENCY_VERIFICATION_NEGATIVE_PASS
