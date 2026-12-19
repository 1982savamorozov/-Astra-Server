# AS-003-04-16 — SSH/SFTP design

**Status:** design prepared; implementation not started.
**Baseline:** 8ff10bb7f9420420362a0c95fec87a796af8ab77; AS-003-04-15 management integration accepted.

## Product scope
- Multiple server profiles: local Termux, local Debian AVF and remote Linux servers/VPS.
- Separate app-generated Ed25519 identity per server and purpose. Keep private keys in the Android Keystore-backed Vault; do not import or move the existing Termux private key.
- Verify and pin each server host key. Support a Tailscale-routed host as a normal user-configured endpoint; no Tailscale API dependency.
- Reuse accepted JSch 2.28.9 / Bouncy Castle 1.87 pins, Vault lifecycle and bounded-session patterns. Do not rewrite accepted STATUS or MANAGEMENT paths.
- SFTP file operations: list/stat, upload/download, rename, mkdir, delete. Stream files; confirm overwrite and destructive actions; reject traversal and unsafe symlink traversal; bound size, concurrency and deadlines; support cancellation and cleanup.

## Security boundaries
- SFTP uses a distinct purpose-bound Vault identity; it must not reuse STATUS or MANAGEMENT credentials. Preserve existing STATUS/MANAGEMENT AAD compatibility; add a new purpose discriminator/version with negative cross-purpose tests.
- Use a separate SFTP-only server identity where supported: no exec/shell, PTY, agent/X11/TCP forwarding or tunnel. Keep Termux and Debian identities/data separate.
- Termux is rootless: do not claim OpenSSH ChrootDirectory enforcement there. Limit SFTP to the Termux app sandbox and enforce an app-visible home/workspace boundary. Debian and remote hosts should use a dedicated unprivileged SFTP account and server-side directory permissions/chroot when supported.
- Remote file paths are untrusted. Canonicalize paths, reject '..', reject symlinks for writes/reads outside the selected root, use same-directory temporary uploads followed by rename, and verify final size. Client checks do not replace server-side permissions.
- No new dependencies by default; use JSch ChannelSftp. Any dependency or architecture change requires provenance, license, security and compatibility review.

## Test plan
- Real OpenSSH SFTP subsystem fixture with separate Termux/Debian users and an additional remote-server profile; Android API 28 and 36.
- Positive: list/stat, upload/download, overwrite confirmation, rename, mkdir/rmdir/delete, bounded streaming file, cancellation and cleanup.
- Negative: wrong host pin, wrong key/purpose/scope, cross-profile access, path traversal, symlink escape, unauthorized exec/shell, PTY, forwarding, oversized transfer, timeout and interrupted upload; verify no partial final file and no leaked local temporary data.
- No physical POCO, production host, live restore or main merge during isolated acceptance.

## Policy gate
Current AGENTS.md forbids arbitrary shell execution. A prior SSH-terminal requirement conflicts with that rule. Until the owner explicitly resolves it, implement only pinned SSH transport for typed/allowlisted operations and SFTP; do not add an interactive arbitrary-command shell or weaken the forced-command policy.

## Next step
Owner decision on the interactive SSH terminal policy; then split implementation into remote-profile/Vault purpose, SFTP transport, UI/file operations and API 28/36 integration acceptance. Preserve release HOLD.
