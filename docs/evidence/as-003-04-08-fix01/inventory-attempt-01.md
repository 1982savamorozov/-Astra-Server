# FIX01 dependency-inventory attempt 01

- Workflow run: [50420717560](https://github.com/1982savamorozov/-Astra-Server/actions/runs/50420717560)
- Source commit: `08abb6b9a0ce2880f7eeb9495268a90479ecd251`
- Result: failed in the new inventory harness before evidence collection or auto-commit.
- Failing root/task: `host/android-ssh-lab :app:compileDebugKotlin`.
- Compiler diagnostics: unresolved `LabResult` and `JschStatusPeer`.

## Root cause

The accepted Android SSH workflow runs `host/android-ssh-lab/stage-sources.sh` before invoking Gradle. The new inventory workflow omitted that source-staging step. The staged support classes were therefore absent from the app source set.

This is a defect in the newly added inventory workflow, not evidence of a product regression. The original Android SSH workflow passed at run [50418811224](https://github.com/1982savamorozov/-Astra-Server/actions/runs/50418811224), where the staging script is executed. The original six first-pass build/runtime workflows remain PASS.

## Impact

- No product source code changed.
- No verification metadata or lockfiles were committed by this failed attempt.
- No evidence auto-commit ran.
- Python inventory unit tests passed.
- Native, JVM SSH and Android Crypto build roots completed before the failure.

## Correction

The inventory workflow now mirrors the accepted build sequence:
- Run `stage-sources.sh` before building Android SSH and Bound SSH.
- Use only the same build tasks as the accepted workflows; do not add unrelated lab unit-test tasks.
- Isolate `GRADLE_USER_HOME` per build root to keep dependency inventories independent.
- Rerun inventory generation; commit only after all six roots complete.
