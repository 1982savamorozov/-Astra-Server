# AS-003-04-15 management integration fixture

This fixture exists only for GitHub-hosted CI. It is not a deployment recipe and is never installed on POCO, a production host, or the user's infrastructure.

## What is exercised

- The actual native Astra APK and its LocalStatusConnections, Android Keystore Vault, JSch transport, typed management commands and response decoder.
- An isolated Ubuntu 24.04 container running a real OpenSSH daemon and two unprivileged Linux accounts (astra-termux, astra-debian).
- Two runit-supervised disposable services per account, private management policies, synthetic structured worker receipts, a real persistent schedule database, and the existing backup.py/guest.py snapshot and staging restore.
- Eleven typed operations per scope, through the product JSch client: service status; start/stop/restart of the two Astra services; two structured log tails; scheduled backup; restore to a new staging directory.
- Cross-scope, cross-account, status-key misuse, shell/status-command/SFTP denial, 20-second server deadline and process-group cleanup, 16 KiB client output cap, and app/Vault/container/emulator cleanup.
- Mutation confirmation is guarded by a source-contract check: every mutation is marked as requiring confirmation and the UI routes it through an AlertDialog confirm action.

## Isolation and evidence

All keys and host keys are ephemeral. Android private keys remain in the emulator Keystore. The runner exports only generated public keys to install the test account's forced-command authorized_keys; no private key, host pin, raw SSH log, backup archive or file contents are uploaded. Evidence contains only operation names, pass/fail categories, API levels, source SHA and artifact hashes.

The server-side forced command points to the exact host/native/management.py candidate on a read-only bind mount. Each scope has a separate account, configuration, service directories, logs, backup root and restore staging directory. The SSH restrict option plus the forced command denies shell, forwarding, PTY and SFTP. No sudo, root service control or arbitrary executable is granted to the test account.

The restore check mutates the synthetic live source after backup and proves that the original bytes appear only in the newly staged directory while the changed live file remains unchanged. This is staging acceptance only; live restore remains out of scope.

The timeout test substitutes a private fixture-only sv wrapper that sleeps; the existing bounded process-group runner must kill it at 20 seconds. The output-cap test substitutes a fixture-only command that emits 20 KiB; the actual JSch CappedOutput must reject it at 16 KiB.

## Limits

This is Android emulator plus isolated Linux runtime acceptance, not physical-device acceptance, deployment, POCO acceptance, boot/recovery acceptance, unrestricted system logs, general-purpose service management, or live restore. The fixture is destroyed after each API run.
