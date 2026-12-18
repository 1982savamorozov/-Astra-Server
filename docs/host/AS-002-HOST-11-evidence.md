# AS-002-HOST-11 — SSH configuration receipt and restricted observation plan

Date: 2026-12-18. Base e45298ec3b28c1495bfcf445a27a6ee80620a893. Operator-provided read-only effective sshd configuration for current authenticated user context.

```
permitrootlogin no
pubkeyauthentication yes
passwordauthentication no
kbdinteractiveauthentication no
permittty yes
permituserrc yes
strictmodes yes
allowtcpforwarding yes
allowagentforwarding yes
disableforwarding no
forcecommand none
authorizedkeysfile .ssh/authorized_keys .ssh/authorized_keys2
authenticationmethods any
SSH_DIRECTORY_MODE=700
AUTHORIZED_KEYS_MODE=600
```

The account owned both reported SSH paths. No device-specific account, address, fingerprint, public/private key or raw authorization file published. Global/effective options permit capabilities that must be restricted for a dedicated monitoring identity; existing per-key restrictions were not inspected and must not be inferred. No evidence of remote exposure or compromise. Existing manual pinned authentication uses an encrypted private key and is not proof of unattended authentication.

Proposed authorization scope (not executed):
- Verify exactly one usable ED25519 host pin from the existing trusted known_hosts source; derive a dedicated private pin file locally, not via unauthenticated keyscan.
- Create a dedicated locally stored ED25519 key for observation only. A no-passphrase service key is a security tradeoff requiring private storage and strict server-side restriction. Never remove the passphrase from the existing administrative identity. Never export keys to this repository.
- Prefer separate nonprivileged observation account without sudo; if owner chooses an existing account, assess its startup files and per-key enforcement and retain its existing administrative credentials. Do not silently change account/sshd access policy. Forced command gate must compare SSH_ORIGINAL_COMMAND exactly to /usr/bin/true; reject missing/other commands; no eval or arbitrary shell, no elevation. Apply restrict (no port/agent/X11 forwarding, PTY or user RC). Shell startup behavior, accepted key algorithms and account access must be checked on the actual device.
- Obtain owner approval before any live authorization change. Prepare rollback limited to the exact newly added key/gate, preserve unrelated entries and modes, detect concurrent edits; no sshd restart, global configuration change or sudoers edit.
- Real acceptance: unattended correct pin and dedicated key succeed for fixed command; wrong host pin, wrong key, alternate command, no command, PTY, TCP forwarding and SFTP fail; existing administrative connection remains working; no secrets in output. Validate actual recovery.py observation status with dedicated key and trusted pin before enabling any worker. SSH success proves authenticated transport, not workload health. Recovery dispatch remains disabled.

No new credential created, installed or tested. No independent review or release acceptance. Pin uniqueness, actual auth restriction and runit lifecycle pending.
