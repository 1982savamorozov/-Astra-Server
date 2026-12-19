# AS-002-HOST-07 — foreground entry points and inert supervisor plan

Date: 2026-12-18. Base 521f8117dacb2645800c5abdb71dec133fb39ecd.

Actual local Linux Python 3.13.5 execution. Base supervisor.py reconstructed and Git blob verified: ca25a5cd7e1bef5202915840c1fa348a7aa97162.

Initial eight-method test suite RED (missing module) before service.py existed; 8/8 GREEN, then expanded final suite 11/11 GREEN. Primary logs initial RED/final GREEN. No claim of behavioral RED for all tests. Real local subprocess exit, timeout on one sleeping child, output suppression, private configuration and symlink rejection, duplicate JSON key detection, actual shell syntax and inert down markers, invalid configuration CLI failure. Watchdog and backup adapter dependencies and status mapping mocked. Local workspace contains actual service/test/supervisor only; no full-stack execution of previous modules in this stage. OpenSSH not installed in local environment.

Two workers remain separate processes behind one entry point; watchdog observes discovery and pinned SSH only. It deliberately does not consume persistent recovery reservations or launch recovery; backup executes the existing local snapshot adapter when explicitly configured. Backup must run in the correct local filesystem context; it does not remotely back up Debian when run in Termux. Package and service inventory files are explicitly supplied and may be stale; no collection/provisioning implemented. No credentials or live configuration included.

Proposed settings: 60s/300s delay after completion, 25s/180s child deadlines, allowlisted JSON status on stdout, no raw child output. Parent attempts group SIGKILL and waits on timeout or ordinary interruption when child still running. No guarantee for uninterruptible I/O, parent SIGKILL or independently surviving descendants; actual process-tree/stop and recovery lifecycle tests pending. Config assumes trusted private paths and trusted operator, not an isolation sandbox. No actual runit execution or boot integration. Plan only returns paths/modes/text with down markers; those are not a runtime stop control.

Reproduce from host/native: python3 -m unittest -v test_service

SHA-256:
- service.py a22cbb871241375a47fd5f6f3490437fdd90b93b6214a0640501e1f1c4b49c99
- test_service.py 51a2a79e4cbbb9c532e0db07466e54fcad40a11bf9ec96471095d98f589903bb
- red.log 3925207ac7341aa01b4235a490f92f8b6ebf28019c33319d886a9a07df1e1719
- green.log 54b6134771a466edf3b1ee97a3a0519530f2100a0fe636d81eb8cba7fa0f20f1

Next: cumulative review, prioritized fixes, explicit provisioning, real SSH and isolated backup end-to-end trials, process ownership/cleanup, then independently reviewed device activation plan. No CI, paid services, device modifications or release.
