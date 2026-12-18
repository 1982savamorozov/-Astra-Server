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

## Owner approval and trial preparation — 2026-12-18

Owner explicitly approved adding a separate restricted observation SSH key. To limit exposure, initial trial uses existing account with one-hour UTC expiry, restrict and exact shell case gate, and removes entry in finally. No new account, root, sudoers or sshd change. The local disposable private keys are removed on normal exception unwinding. Abrupt termination or failed cleanup can leave an expiring authorization entry; expiry relies on guest clock. No concurrency guarantee against noncooperating edits; do not edit authorization file concurrently. Existing entries are byte-preserved by fixture test. Trial's client tests use real SSH only when run on device; strict expected error messages can fail on differing client versions/locales. The candidate recovery.py integration remains pending.

Actual local checks (Python 3.13.5):
```
PIN_PARSE=PASS
AUTHORIZATION_EDITOR=PASS
FORCED_COMMAND_GATE=PASS
LOCAL_TESTS=PASS
```
Pin parser rejects duplicate rows; editor fixture verifies exact add/remove, mode, duplicate refusal and refusal of altered restriction; actual /bin/sh gate checks exact allowed command and four rejected alternatives. Python compilation PASS. No ssh/sshd/ssh-keygen executable in this local environment, no real SSH test claimed. No user key material published.
SHA-256 ssh_trial.py: fd7d7abc0eb6153376411eeee5dc7553b8c3292b2cc110967c8bc638bfbf6a84
Git blob: ac0648cf3d08563c51fc51a0d83eab19e5519c39
Operator execution and cleanup receipt pending. Release HOLD.

## First operator trial — early failure (2026-12-18)
Pinned revision 24f10216bb65aebf74eff84c2086f891069052d8. Operator reported SHA-256 OK followed only by SSH_TRIAL=FAIL. No TRUSTED_PIN=PASS, TEMPORARY_KEY_ADDED or cleanup marker. Source review: target validation, known_hosts lookup and pin parsing all occur before the first PASS marker and before temporary keys or remote authorization changes. Exact exception unavailable; cause unknown. Next collect only sanitized lookup counts, status codes and validity flags. Never replace existing host trust with an unauthenticated keyscan. No new key provisioned or real positive/negative session acceptance claimed.

## FIX01 — mixed-algorithm pin lookup
2026-12-18. Base 516937c73997e83f03ec9e96d7ccffc14fd6eae5. Operator reported GUEST_IP_VALID=True, KNOWN_HOSTS_EXISTS=True, LOOKUP_EXIT=0, MATCHING_RECORDS=3, algorithms ssh-ed25519, ssh-rsa, ecdsa-sha2-nistp256, ED25519_COUNT=1. No host identities published.
Local Python 3.13.5: exact old ssh_trial.py Git blob ac0648cf3d08563c51fc51a0d83eab19e5519c39 verified. RED actual 6 tests, one error in mixed algorithms. GREEN actual 6/6 after filtering ED25519; duplicate, missing, revoked, malformed and single record cases. Other algorithm key payloads in fixture are placeholders, not actual OpenSSH records; only ED25519 structure validated. Compile PASS. Marker records rejected conservatively. Generic exception class printed without raw details. No local ssh/ssh-keygen/sshd available; no actual device key provisioning or authentication claimed. Operator retry pending.
SHA-256:
- ssh_trial.py dc6974744723c85d930b8b0f2d8b7c2037acfb3bf780f76519044cff91329d1b
- test_ssh_trial.py a1e17fc4023daaa48eb5e4c4b6e9687a6e221b4b68a006e8ca64d90f129009cc
- red.log b191cee4cb4d9120a713f0ca7a6db2ca19b3eb210e60926d598ed1a15543deba
- green.log a7a815e323fd8fa73ead2269e60cf1721e43f5164873d39d11fb47844537e873
Primary logs in AS-002-HOST-11-FIX01. No trust relaxation, global SSH changes or release.

## FIX01 — successful device receipt (2026-12-18)
Operator-provided output for 67e1f919b3a0aff07f2320df5779645941839640, checksum OK:
```
TRUSTED_PIN=PASS
TEMPORARY_KEY_ADDED=PASS
UNATTENDED=PASS
OTHER_COMMAND_DENIED=PASS
SHELL_DENIED=PASS
SFTP_DENIED=PASS
WRONG_KEY_DENIED=PASS
WRONG_PIN_DENIED=PASS
PTY_DENIED=PASS
FORWARDING_DENIED=PASS
TEMPORARY_KEY_REMOVED=PASS
SSH_TRIAL=PASS
```
Manual administrative key passphrase prompts occurred for add/remove. All eleven checks reported PASS plus summary; exact temporary authorization removal reported, no persistent key installed by trial. No raw identity data. Real operator evidence, not independent review; actual recovery.py integration and service lifecycle remain pending. No repeat of these restriction tests without relevant change or new acceptance need.
