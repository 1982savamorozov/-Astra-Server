# Astra Server dependency inventory workflow

Isolated evidence generation for the six AS-003 Gradle build roots.

- Uses the checksum-pinned Gradle 8.14.9 installer.
- Runs full `:app:dependencies` graphs for Android roots and `dependencies` for the JVM SSH root.
- Generates SHA-256 verification metadata and Gradle lockfiles.
- Scopes cached modules by lockfile configurations: product runtime, product compile, test and build tooling.
- Records POM licenses, embedded LICENSE/NOTICE hashes, artifact SHA-256 and explicitly sourced manual license attributions.
- Reports missing license metadata instead of silently approving it.
- The workflow writes only generated metadata, lockfiles and evidence to the FIX01 branch; it never touches main, production, POCO, recovery or releases.
