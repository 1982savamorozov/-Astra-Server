# AS-002-HOST-12 — persistent observation identity candidate
Date: 2026-12-18. Base 67e1f919b3a0aff07f2320df5779645941839640. Owner approval for a separate restricted observation key recorded in HOST-11. Temporary trial passed 11/11 on device according to operator. Reuse existing account and same tested restrict/exact-command gate; no new account, root, sudoers or sshd modification. Persistent no-passphrase key has no automatic expiry: accepted autonomy tradeoff within approved scope, requires local private storage and explicit revocation. Same-account restriction is not equivalent to a separate nonprivileged principal. No key material published.
Source uses exact existing recovery.py/ policy.py/ ssh_trial.py blobs (455701a54a47eafd6f8d901a18b404ddfebf154c, d0d545fbafea1b4ed71cddaf9bb34de749da3859, f0e27bbdb9e80b5554e8fd93433f295e225d688b). Creates private directory without overwriting existing state, writes exact authorization, pin and user/alias record before remote edit, fsyncs record files and parent directory, uses local flock. No physical power-loss guarantee. On reported install failure attempts exact rollback with admin identity; preserve local state if interrupted or cleanup fails. Revoke removes only exact entry; refuses if key blob remains in altered/duplicate entry in the target authorized_keys. Does not audit other authorization files. No claim of global revocation. Do not concurrently edit authorization file; pre-replace byte check is not atomic CAS against noncooperating writers. Editor preserves other bytes and mode, not arbitrary ACLs/xattrs. No private key deletion automatically; keep state for revocation. Never copy key material to GitHub. If install fails, don't rerun install or delete state; inspect outcome and use revoke when appropriate.
Actual local Python 3.13.5: initial four fixture tests PASS; behavioral RED five tests one failure (altered authorization erroneously reported absent); corrected GREEN five of five, compilation PASS. Actual editor subprocesses on disposable local files, wrong restrictions rejected, duplicate refused, exact add/remove preserved existing bytes, wrong mode/overwrite refused, argument list check. No ssh/ssh-keygen/sshd installed locally, no actual persistent key generation, installation, recovery adapter call or full CLI runtime tested. Operator device execution required. No independent review, live supervisor activation, recovery dispatch or release.
SHA-256:
- observation_key.py c899829bc84b0acbc83f500799d42ea5e36e2efa48ee5164eeab33f23aacae86
- test_observation_key.py ece6d35ad6391346671c0e7df52c0a8b7943f8b2ecf57a5e4df4bb70dc698d3c
- red.log 49063dd3a5ba61e196c2aa95efc085145a35dc02b8c3741f5cc5acbd4d9cac24
- green.log df71c5e4435e433e40dca7b1e457d7121e968aaa311c682e61aeb73a1190ff44
Primary logs in AS-002-HOST-12. Actual device installation pending; release HOLD.

## Device receipt — 2026-12-18
Operator provided output from the install procedure for 41e2d3bd12c6573bb0c25c9c0537427c95384c6f:
```
RESTRICTED_KEY_ADDED=PASS
OBSERVATION=AUTHENTICATED
OBSERVATION_KEY_INSTALLED=PASS
```
Interactive administrative passphrase prompt reported. Persistent restricted identity and actual recovery.observe_ssh authentication reported successful. No explicit exit code or checksum output in this excerpt; preceding requested command specified exact source digests and set -e. No actual revoke, post-install negative tests for the persistent credential, service activation, guest workload health, or independent acceptance. Prior temporary credential restriction tests remain evidence for the reused gate. Local rollback material must be retained. Release HOLD.
