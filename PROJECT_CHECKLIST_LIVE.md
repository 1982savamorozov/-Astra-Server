# Checklist
- [x] Pin upstream revision and verify seven source file anchors
- [x] Prepare overlay and test expectations
- [x] Execute baseline Flutter regression and ARM64 disposable test build (GitHub Actions run 50161218144, prior revision; new integrated build pending)
- [ ] Verify signature, package, SHA-256 and source correspondence
- [ ] Independent review
- [ ] Poco install, SSH/SFTP, monitoring, systemd, localization, no promotional UI or diagnostic uploads
- [ ] Stable signing and public release

## AS-002 — autonomous host toolkit
- [x] Record owner-approved scope in Astra Server
- [ ] Export exact deployed scripts using a sensitive-data allowlist; review and normalize portable source
- [ ] Verify watchdog discovery, authenticated health check, recovery, clock access control and boot behavior with regressions
- [ ] Verify configuration backup restoration; design application-data backup
- [ ] Implement and test local battery monitor without ADB/root
- [ ] Determine whether safe physical charge control is supported; do not simulate battery state
- [ ] Review 24/72/168-hour device evidence and security; publish reviewed toolkit

### AS-002-BAT-01
- [x] Implement pure Java snapshot and execute 37 assertions
- [x] Prepare read-only Android adapter source
- [ ] Verify SDK, compile and test adapter on device
- [ ] Integrate into one APK; local history, alerts and explicit background lifecycle

### AS-002-BAT-02
- [x] Prepare isolated official SDK retrieval and compile verification script
- [x] Execute script and verify Android compilation evidence (operator-reported PASS)
- [ ] Build and independently review device test harness; validate real sensor readings

### AS-002-BAT-03
- [x] Prepare temporary read-only probe and unsigned APK build
- [x] Execute unsigned build (operator-reported PASS)
- [x] Inspect full manifest, archive member list and hash (operator-reported PASS)
- [x] Compare all three member payloads across repeat builds (operator-reported PASS)
- [ ] Independently inspect DEX and source correspondence
- [ ] Independent review; local test signing and device acceptance

- [ ] AS-002 host stability: investigate service identity change during trial and document impact

  - [x] Record guest uptime evidence spanning observed native restart (operator-reported)
  - [ ] Correlate reported internet loss with local log gaps and Android exit history; establish cause

### AS-002-HOST-01
- [x] Collect four native script texts and match reported SHA-256 digests
- [x] Prepare portable AVF candidate discovery and pure watchdog policy; 10 local tests PASS
- [ ] Collect remaining allowlisted supervisor and guest helper sources
- [ ] Implement/test authenticated SSH observation, bounded persistent recovery, backup restoration and boot integration
- [ ] Independent review and isolated Android runtime validation before any live replacement

### AS-002-HOST-02
- [x] Collect six supervisor script texts and match reported SHA-256 digests
- [x] Create inert supervisor staging renderer; 7 local tests PASS
- [x] Collect restricted guest helper and backup unit sources
- [ ] Implement reviewed workers and test actual supervisor, log rotation and lifecycle in isolation

### AS-002-HOST-03
- [x] Match five guest scripts/units against operator SHA-256; Bash syntax check
- [x] Pure clock policy and isolated allowlisted regular-file restore; 7 local tests PASS
- [ ] Authenticated observation, durable recovery, portable snapshot writer and scheduler
- [ ] Metadata-preserving restore, actual device and independent review; one APK integration

### AS-002-HOST-04
- [x] Add pinned read-only SSH observation candidate and durable reservation wrapper
- [x] Local 10 tests PASS: SQLite concurrency, persistence, boot change, state failures and mock SSH outcomes
- [ ] Real OpenSSH effective configuration and positive/negative session tests with dedicated restricted key
- [ ] Trusted boot identity and serialized observation/dispatch, actual recovery, flapping/power-loss tests
- [ ] Portable backup writer/scheduler and disabled worker integration; independent review

### AS-002-HOST-05
- [x] Allowlisted regular-file snapshot writer with isolated verification, lock and managed rotation
- [x] 9 local tests PASS including archive restore, failure, corruption, concurrency and scheduler delay logic
- [ ] Mount identity, storage capacity, bounded worker duration, persistent schedule and metadata/application data design
- [ ] Integrate and independently review disabled workers; actual Android/Debian and power-loss tests

### AS-002-HOST-06
- [x] Persistent schedule and retry reservation, storage capacity/device preflight, backup_tick integration
- [x] Local 11 tests PASS including child-process exit and actual archive/restore; mount predicate mocked
- [ ] Foreground executable, bounded worker duration, sanitized error reporting, trusted boot/time and mount provisioning, inert supervisor activation plan
- [ ] Real device lifecycle, SSH/recovery and independent review

### AS-002-HOST-07
- [x] Foreground observation and backup entry points, deadline wrapper and sanitized JSON status
- [x] Generate inert runit plan using existing renderer; 11 local tests PASS (adapter mocks)
- [ ] Review cumulative candidate and process cleanup, real provisioning, full-stack backup/SSH tests
- [ ] Actual authorized recovery dispatch, boot lifecycle, device acceptance and independent battery review

### AS-002-HOST-08
- [x] Cumulative developer source review and behavioral RED/GREEN process-group leak fix
- [x] Real CLI backup/restore and persistent no-immediate-duplicate integration on local filesystem; affected regressions 13/13 GREEN
- [ ] Real Android waitid capability, restricted SSH positive/negative sessions, physical mount and separate native/guest contexts
- [ ] Parent SIGKILL/detached descendants and supervisor lifecycle, recovery dispatch and independent review

### AS-002-HOST-09
- [x] Prepare and locally exercise read-only platform/mount capability probe
- [x] Collect native Termux and guest Debian device results; manually authenticated pinned SSH (operator-reported PASS)
- [ ] Dedicated restricted unattended credential, positive/negative candidate SSH tests
- [ ] Separate native/guest provisioning, isolated backup disk write/restore and service lifecycle; independent review

### AS-002-HOST-10
- [x] Prepare and locally execute disposable mounted-filesystem backup/restore trial; wrong-source negative
- [x] Operator execution inside Debian on configured backup mount, without modifying existing backups (operator-reported PASS)
- [ ] Restricted unattended SSH and separate deployment contexts; independent review

- [x] Resolve HOST-10 temporary-directory creation failure with least-privilege isolated staging; no change to live backup permissions (operator-reported PASS).

### AS-002-HOST-10-FIX01
- [x] Diagnose mount permission mismatch; reproduce locally with unprivileged user
- [x] Add validated workspace and execute real local unprivileged backup/restore; preserve parent permissions and reject unsuitable workspaces
- [x] Operator explicitly provision disposable workspace, run device trial unprivileged and remove empty staging directory; no existing backup changes (operator-reported 8/8 PASS)

### AS-002-HOST-11
- [x] Inspect existing SSH effective configuration and SSH file modes read-only (operator receipt)
- [x] Verify unique ED25519 host pin and real strict client authentication (operator-reported PASS)
- [x] Verify temporary restricted unattended credential and negative authentication tests; exact removal (operator-reported PASS)
- [ ] Real isolated runit lifecycle, recovery dispatch gates and independent review

- [x] Obtain explicit owner authorization before addition of a separate restricted observation key (2026-12-18); scope and rollback documented.

- [x] Prepare temporary expiring restricted credential trial; local pin parser, editor fixture and command gate checks pass
- [x] Operator real SSH positive/negative trial and exact entry removal (11/11 PASS); permanent credential provisioning and recovery integration pending

- [x] Diagnose early HOST-11 failure; fix mixed-algorithm lookup with behavioral RED/GREEN 6/6; preserve trusted host pin and existing keys.

- [x] HOST-11-FIX01 operator retry: actual pin/SSH restrictions and temporary entry removal reported PASS.

### AS-002-HOST-12
- [x] Prepare explicit persistent restricted observation-key install/check/revoke and actual recovery adapter call; local fixture RED/GREEN 5/5
- [x] Operator provision persistent key in existing approved scope; actual recovery observation AUTHENTICATED (operator receipt); retain local rollback record
- [x] Isolated native runit lifecycle (HOST-13 operator PASS); independent review and recovery/live migration remain pending

### AS-002-HOST-13
- [x] Prepare isolated native runit trial; local staging, shell syntax, discovery-boundary mock, log parsing and timeout tests 4/4 PASS
- [x] Real device runit disabled/start/stop/restart/logger/supervisor exit trial (operator 7/7 PASS)
- [ ] Independent review, bounded recovery dispatch, separate guest deployment and boot lifecycle; live services unchanged

- [x] Resolve HOST-13 pre-discovery PermissionError with explicit configured interface (operator errno 13, RUNIT_TRIAL=PASS).

### AS-002-HOST-14
- [x] Identify legacy launcher from operator-provided hash and relevant snippets; activity request is not VM lifecycle proof
- [x] Read-only AVF capability probe executed: executable present, list exit 1 (operator receipt); guest state UNKNOWN
- [ ] Classify suppressed AVF list error once without escalating privileges; close inaccessible route and retain observation-only if no trusted state
- [ ] Design serialized bounded recovery dispatch integrating durable reservation; prove fixture execution and refusal paths without stopping guest
- [ ] Independent review before real recovery action or live migration; keep existing services unchanged

### AS-002-BAT-04
- [x] Reconcile baseline CI metadata, do not repeat baseline build
- [x] Prepare pinned single-APK source overlay, manual read-only Android/Flutter battery page, RU/EN, no new manifest permissions
- [x] Local overlay helper and real Git fixture RED/GREEN 6/6; verify source patch includes added files
- [ ] Independent review of exact candidate and pending BAT-03 gate; run new affected Flutter widget tests, compile Android/ARM64 integration on reviewed candidate
- [ ] Device acceptance of readings, unavailable values, locale, accessibility and existing functionality; stable signing and release HOLD

### Public distribution (owner-confirmed 2026-12-18)
- [x] Record public download objective and public-repository data exclusions
- [ ] Verify portable defaults, public evidence sanitization and absence of embedded owner-specific configuration or secrets
- [ ] Document supported devices/Android versions, permissions, privacy, install/update/uninstall and known limitations
- [ ] Verify stable signing and upgrade compatibility, independent review, real-device acceptance, complete corresponding source and upstream notices
- [ ] Publish approved stable APK via GitHub Releases with version, SHA-256 and exact source revision; release HOLD until gates pass

### End-to-end smartphone server acceptance (owner objective 2026-12-18)
- [x] Record primary objective: autonomous POCO Linux server managed through the single Astra Server APK
- [ ] Verify local authenticated management connection and host/guest status distinction, including unknown/offline states
- [ ] Integrate actual monitoring, authorized service/workload management, logs and SSH/SFTP in the single UI; verify permission boundaries
- [ ] Verify configuration and workload-data backup/restore with documented coverage and safe rollback
- [ ] Verify local service operation without UI, PC, external VPS or internet; verify supported boot/restart/recovery and explicitly document unsupported cases
- [ ] Verify battery/thermal/storage observability and resource use; charge-control support must be proven or marked unavailable
- [ ] Complete existing 24/72/168-hour stability evidence, real device acceptance and independent review before claiming autonomous-server readiness

- [x] Reconcile handoff with GitHub: BAT-04 code unchanged across two subsequent documentation commits; no repeat of prior accepted tests
- [ ] Obtain independent BAT-03/BAT-04 review on exact revisions; independent executor not available in current chat, PR #1 draft and no reviews at reconciliation

### Handoff and release documentation maintenance
- [x] Record canonical GitHub handoff and per-task synchronization policy
- [ ] Before stable release: review public working documents, consolidate obsolete agent-only instructions without losing technical requirements, evidence, contributor guidance or license/source information; keep any private operational material outside the public repository
- [ ] Verify a new maintainer can recover the exact current task and build/test/release instructions from GitHub without chat history

No history rewrite or deletion is authorized; the current independent battery review, recovery and release gates are unchanged.

### AS-002-BAT-04-FIX01
- [x] Reproduce inherited custom signature permission mismatch and patch declaration/request/sender/receiver; developer exact-source static RED 3/8, GREEN 8/8
- [ ] Execute new post-overlay identity check and affected Android build after independent review; verify merged manifest, side-by-side installation and protected broadcast behavior
- [ ] Review remaining identifiers/deep links; independent battery review and stable release HOLD

### AS-003 native app (active; previous overlay UI tasks superseded, historical evidence retained)
- [x] Record owner-approved independent native architecture and initial reuse candidates
- [x] Create native Android source project; host read-only dashboard and existing battery adapter integration candidate; pure Kotlin metrics RED/GREEN 11/11
- [ ] Independent native source/adapter review, dependency integrity, actual native Gradle compile/lint/test and test APK verification
- [ ] Real-device host metrics, battery, RU/EN, lifecycle acceptance; no legacy APK rebuild required
- [ ] Authenticated read-only local server bridge; explicit host/guest/unknown states
- [ ] Authorized services, logs, backup/restore; remote SSH/SFTP and supported server management
- [ ] Existing autonomous boot/recovery, long-running, energy, stable signing and public release acceptance

### AS-003-02 build preflight
- [x] Confirm Gradle checksum and toolchain compatibility; align Kotlin and Compose plugins to 2.3.10
- [x] Prepare narrowly scoped branch test CI and artifact signature/identity/permissions/SHA checks; no main merge
- [x] Verify actual run, Gradle tests/lint/build and artifact metadata/log receipt on exact source SHA (CI 50381615166)
- [ ] Independent native source/adapter review, resolved dependency integrity, real device acceptance; release/recovery HOLD

- [x] Diagnose first actual CI failure: sdkmanager not on PATH; apply minimal absolute-path fix
- [x] Verify FIX01 CI run; previous run failed before compilation, new run GREEN

### AS-003-03 next
- [x] Inspect actual CI APK bytes, SHA-256, v2 signature, signed manifest and DEX headers/descriptors (developer scoped inspection; no full source equivalence claim)
- [ ] Independent native source/adapter and resolved dependency review before installation
- [ ] Verify authorized isolated test installation, actual Android metrics and battery values, RU/EN and lifecycle on POCO; no live service changes
- [ ] Preserve accepted build without rerun unless material source or toolchain change

- [x] Inspect existing observer command boundary: /usr/bin/true only; no workload health claim
- [ ] AS-003-04 isolated read-only status contract and authenticated transport selection; do not broaden existing key or deploy before review/acceptance

### AS-003-04-01 isolated status contract
- [x] Implement fixed read-only Linux resource snapshot and validate local candidate (10/10)
- [ ] Strict Kotlin status consumer, bounded authenticated transport selection and cross-language fixtures
- [ ] Review separate status credential and peer pin, test real device only after authorization; no changes to current observer or recovery

### AS-003-04-02 strict status consumer
- [x] Kotlin strict v1 decoder; Python/Kotlin shared 28/28 fixtures, 2 byte checks and live local producer-to-decoder PASS
- [ ] Verify affected native CI, JUnit wrapper, lint and APK; select exact reviewed SSH transport and implement bounded authenticated adapter
- [ ] Independent review and authorized device acceptance; no deployment or existing SSH changes

### AS-003-04-03A SSH lab
- [x] Verify decoder CI run 50384992202 success (metadata; binary inspection pending)
- [x] Pin JSch candidate and implement isolated loopback-only source; local I/O limit and socket deadline checks 15/15
- [ ] Verify lab compilation and real SSH tests, artifact/dependency integrity and Android provider compatibility
- [ ] Independent review; separate credential/pin and authorized device acceptance, no live changes

### AS-003-04-03B real SSH fixture
- [x] Verify preceding JVM lab CI compilation and 15 limit checks
- [x] Prepare isolated real OpenSSH scenarios, forced command and cleanup fixture
- [ ] Verify actual real SSH run, receipt, dependency digest and cleanup
- [ ] Independent dependency/source review and Android provider compatibility; POCO and release HOLD

### AS-003-04-03B-FIX01
- [x] Record failed first real SSH CI and reproduce fixture read permission defect RED/GREEN
- [x] Fix public collector file mode; add unprivileged fixture preflight and sanitized failure category
- [x] Verify actual SSH CI and all session/receipt/cleanup checks (FIX02); no device/release acceptance

### AS-003-04-03B-FIX02
- [x] Verify FIX01 unprivileged collector and positive real SSH session; record wrong-pin test failure and measured JSch digest
- [x] Correct typed host-key rejection classification and distinguish elapsed deadline from socket closure
- [x] Verify 17 limit checks and 9 real SSH sessions on exact CI 50392567413, including negative receipt, forced command and container cleanup; independent review and Android acceptance HOLD

### AS-003-04-04 next
- [ ] Independent artifact/dependency integrity and Android crypto compatibility probe
- [ ] Review separate restricted status credential and authenticated adapter integration before device deployment

### AS-003-04-04A Android crypto lab
- [x] Inspect pinned upstream source and tag provenance; record missing independent artifact authentication
- [x] Prepare separate no-network Android crypto probe, validate public RFC8032 reference vector locally
- [x] Verify actual CI build and Android API28/36 runtime assertions (50399655708)
- [ ] Independent dependency/source review and restricted Android SSH integration; POCO/release HOLD

### AS-003-04-04A-FIX01
- [x] Confirm probe build/signature/permission checks and record Android API28 boot timeout
- [x] Add bounded startup/process diagnostics and teardown to isolated emulator script
- [x] Diagnose emulator startup failure from FIX01 evidence: missing libpulse.so.0, exit 127

### AS-003-04-04A-FIX02
- [x] Verify missing library package from Ubuntu official file list; add temporary runner-only libpulse0 installation and presence check
- [x] Verify libpulse installation and KVM availability; new AVD discovery failure recorded

### AS-003-04-04A-FIX03
- [x] Implement explicit shared AVD directory and preflight discovery receipt
- [x] Inspect FIX03 exact log: AVD discovery/boot/install and API28 seven primitive assertions observed PASS; workflow receipt FAIL; API36 skipped
- [x] Owner approved revised approach to instrumentation receipt and remaining API36 acceptance

### AS-003-04-04B-RECEIPT-01
- [x] Confirm AOSP pretty/raw result behavior and locally test strict receipt validation (3 positive, 13 negative)
- [x] Verify actual raw instrumentation receipts API28 and API36 on exact CI 50399655708
- [ ] Independent dependency/source review and isolated Android SSH integration; POCO/release HOLD

### AS-003-04-05A
- [ ] Independent dependency/source provenance, security and license review
- [ ] Isolated real Android SSH and restricted credential lifecycle candidate; product integration and device gates remain open
- [x] Prepare isolated Android SSH candidate and developer dependency screening; document separate credential lifecycle design
- [x] Verify new raw SSH receipt local parser fixtures and exact candidate blobs
- [x] Verify actual API28/36 real SSH CI and server/cleanup receipts (50402040077; 9/9 on each API)
- [ ] Independent dependency/source review and authenticated encrypted credential storage implementation before product import

### AS-003-04-06A — isolated secure credential storage
- [x] Implement isolated Android Keystore-backed wrapping candidate, profile binding and fail-closed local lifecycle; local envelope tests PASS
- [ ] Actual Android runtime tests, independent review and subsequent physical device acceptance
- [x] Verify local Java format RED/GREEN and exact two tested source blobs
- [x] Verify actual API28/36 enrollment, force-stop/reopen, negative cases and local cleanup CI receipts (50404384186; 18/18 each API)
- [ ] Remote enrollment/revocation, device-lock behavior, fault recovery and independent review before product integration

### AS-003-04-07A — isolated encrypted credential to SSH integration
- [x] Prepare disposable bound SSH candidate, in-memory key generation and exact source guards; encrypted-only persistence runtime verification pending
- [ ] Actual runtime receipts, local deletion and separate server revocation tests; independent review and device/product gates remain open
- [x] Verify local exact authorization/revocation helper (four methods), RED/GREEN and seven source blob guards
- [ ] Verify actual API28/36 three-phase integration, enrollment/revocation and cleanup receipts

### AS-003-04-07B-FIX01
- [x] Record first CI build PASS and Docker name failure before runtime (50406183250)
- [x] Reproduce JS replacement and validate corrected Bash name; preflight before allocation
- [ ] Verify actual bound SSH runtime on API28/36 and server cleanup

### AS-003-INDEPENDENT-REVIEW-01 — REQUEST_CHANGES
- [x] Record independent review of c0d16194; preserve scoped accepted components
- [x] AS-R01: FIX01 run 50407527383 successful runtime API28/36 (12 assertions each)
- [x] AS-R02: implement exact server auth receipt validator; five local fixture methods PASS; actual runtime pending
- [x] AS-R03: all three wrappers use shared cleanup verifier; three local stubbed cases PASS; actual bound cleanup receipt pending
- [x] AS-R04: candidate byte limit and four targeted validator tests PASS; deployment not authorized
- [x] Targeted independent review of AS-R01..R04 fixes: scoped independent acceptance PASS, GitHub review #6420000478 (COMMENTED) at the reviewed HEAD.
- [ ] Independent dependency/source provenance, authenticity, security and license inventory remains open.
- [x] Verify strengthened bound CI authentication and cleanup receipts on API28/36 (50409030671; 24 Android assertions + exact OpenSSH auth and cleanup receipts)
- [x] Add isolated full-module native host-pin validation workflow for AS-R04 (no full Android suite rerun)
- [x] Verify native-pin-validation full-module CI receipt (50410432422; 4/4 PASS)
- [x] Confirm AS-R01..AS-R04 fixes have scoped runtime/full-module CI evidence
- [x] Obtain targeted independent reviewer PASS for the exact AS-R01..AS-R04 remediation delta (review #6420000478).
- [ ] Product APK integration and physical POCO/device lifecycle acceptance remain blocked
- [x] Perform targeted technical re-review of AS-R01..AS-R04; no new code defect reproduced
- [x] Correct stale AS-R04 CI status in state/requirements/regression registers
- [x] Obtain designated independent reviewer acceptance for AS-R01..AS-R04; initial REQUEST_CHANGES is resolved only within this scope.
- [ ] Native app/battery adapter review, dependency provenance/security/license inventory, product integration and physical POCO acceptance remain open.
- [x] Separate reviewer `1982savamorozov` submitted scoped COMMENTED review #6420000478; no whole-PR APPROVE.


### AS-003-04-07E — targeted independent remediation acceptance
- [x] Verify reviewer account `1982savamorozov` is distinct from PR author `atomgroup2026`.
- [x] Verify PR #1 exact reviewed HEAD `5fed929c2d3fba3104c116ff17d211d9aab12011` and formal COMMENTED review #6420000478.
- [x] Accept AS-R01, AS-R02, AS-R03 and AS-R04 within the scoped review only (4/4 PASS).
- [x] Verify existing CI receipts 50407527383, 50409030671 and 50410432422; do not rerun accepted suites.
- [x] Verify native-app CI run 50384992202 at source 4b7adade7d3983fe03083451dd18e175ab6994de; no native-app code/build/test changes since that run.
- [ ] Independent native-app source and existing battery adapter review.
- [ ] Dependency provenance/authenticity/security/license inventory; keep JSch 2.28.9 and BouncyCastle 1.87 confined to test labs until approved.
- [ ] Product APK integration only after independent review; preserve AGPL-3.0 and upstream notices.
- [ ] Physical POCO acceptance and authenticated read-only native/guest status remain pending.
- [ ] Main merge, recovery activation and stable public release remain HOLD.

### AS-003-04-08A — independent native source and dependency review
- [x] Static review of Kotlin/Compose sources and existing battery adapter: PASS_SCOPED; no architecture rewrite recommended.
- [ ] Complete dependency provenance, artifact authenticity, security advisories, full transitive inventory and licenses/notices; JSch/BC provenance remains OPEN.
- [x] Source-level isolation of lab JSch/BC dependencies confirmed; final APK binary composition remains not independently confirmed.
- [x] Verdict returned: REQUEST_CHANGES (AS-R05 P1, AS-R06–AS-R08 P2); no code, CI, POCO, recovery or release changes.


### AS-003-04-08A — static native and build-chain review (2026-12-19)
- [x] Kotlin/Compose and existing battery adapter static review: PASS_SCOPED.
- [x] Lab dependency source isolation: PASS; JSch/BC remain lab-only.
- [x] Existing native CI run 50384992202 rechecked; no duplicate build.
- [x] Review result recorded: REQUEST_CHANGES; AS-R05 P1 and AS-R06–AS-R08 P2.
- [ ] AS-R05: update six Gradle workflows to a patched, checksum-pinned Gradle distribution.
- [ ] AS-R06: upgrade Kotlin Gradle/Compose plugins to a patched, compatible stable version; account for required R8 level.
- [ ] AS-R07: enforce existing JSch and BC digests in the two incomplete lab builds.
- [ ] AS-R08: generate dependency verification metadata, locks, resolved product/test/lab graphs and full license/NOTICE inventory.
- [ ] Obtain independent re-review of AS-R05–AS-R08 only; preserve AS-R01–AS-R04 acceptance.

### AS-003-04-08-FIX01 — build-chain remediation (owner-approved, in progress)
- [ ] Apply the proposed Gradle 8.14.9 / KGP 2.4.21 / Compose 2.4.21 / R8 9.1.31 compatibility set; retain AGP 8.13.2 unless actual checks demonstrate a blocker.
- [ ] Enforce JSch/BC digest checks in Android Crypto and JVM SSH labs.
- [ ] Produce complete dependency verification, resolved classpath, lock and license/notice evidence for each separate Gradle build root.
- [ ] Run only materially affected checks and obtain independent re-review; do not repeat accepted AS-R01–AS-R04 suites.
- [ ] Do not merge main, use production/POCO, activate recovery or release.


#### FIX01 execution record — 2026-12-19
- [x] Owner approval received; scoped fix branch created from exact base `c77c08f7faa865b1feb7cc5f21264a034b5b08bb`.
- [x] Corrected Gradle 8.14.9 binary ZIP SHA-256 to official value `a74b0d619ee5e00f660528209c00d653b176ff2bdd98f449573c5817c74cb8ff`; previous recorded value was erroneous and is superseded.
- [x] Added shared installer with fail-closed checksum verification and a checksum-mismatch test.
- [x] Added synthetic local-Maven negative test for Gradle dependency-verification rejection of a tampered artifact.
- [x] Updated Kotlin plugin versions to 2.4.21 and added R8 9.1.31 override to the three Android/Kotlin build roots.
- [x] Added fail-closed JSch/BC digest checks in Android Crypto and JVM SSH lab builds.
- [x] Enabled dependency locking and CI collection of verification metadata, lockfiles, dependency graphs and license/notice metadata across six Gradle roots.
- [ ] Commit source changes and synchronize the scoped candidate to the existing PR branch.
- [ ] Run affected Gradle builds, lint, APK identity/signature checks and existing isolated Android/JVM runtime suites.
- [ ] Collect and review generated dependency verification metadata, lockfiles, full dependency graphs and license/NOTICE inventory.
- [ ] Independently re-review AS-R05..AS-R08 only; preserve AS-R01..AS-R04 scoped acceptance.
- [ ] Keep main merge, production, POCO, recovery and release HOLD.


### AS-003-04-08-FIX01 — toolchain, integrity and dependency evidence
- [x] Owner approval received; no main merge or release authorization.
- [x] Gradle 8.14.9 binary distribution SHA-256 pinned to official value.
- [x] KGP/Compose 2.4.21 and R8 9.1.31 compatibility set applied; AGP 8.13.2 retained.
- [x] JSch/BC digest mismatch and missing-artifact fail-closed checks implemented.
- [x] Synthetic tampered Maven artifact rejected by strict Gradle dependency verification.
- [x] First six workflows passed at 341f19de98a9c7d65a11532750eee8af9f64225a.
- [x] First artifact review detected incomplete Android app classpath reporting and unresolved license metadata; no false PASS recorded.
- [x] Collector amended at 752fc577aa239ff35cc15b33cc0a9a7859c18f3c to capture Android app and JVM compile/runtime/test graphs.
- [ ] Six second-pass workflows at 752fc577aa239ff35cc15b33cc0a9a7859c18f3c complete successfully.
- [ ] Inspect all six second-pass evidence artifacts and verify classpath reports contain resolved coordinates.
- [ ] Commit generated verification metadata and dependency lockfiles for all six build roots.
- [ ] Triage every unresolved license/NOTICE item; unknown license status remains HOLD, not PASS.
- [ ] Independent re-review AS-R05..AS-R08 only; preserve AS-R01..AS-R04 acceptance.


#### AS-003-04-08-FIX01 collector correction — 2026-12-19
- [x] Root cause identified from six failed evidence-collection jobs: Android unit-test configurations were named `testDebugUnitTest*`; AGP exposes `debugUnitTest*`.
- [x] Removed the invalid requirement that every resolved classpath contain at least one external coordinate; empty test graphs are valid and still reported.
- [x] Added failure diagnostics that print the last 100 lines of a failed Gradle report.
- [x] Added synthetic Android/JVM collector regression test and wired it into the native CI preflight.
- [x] Commit `583107f9408895bc5c0ec2871541c1212d712fa2` pushed to the existing PR branch with expected-HEAD guard.
- [x] Native CI preflight, including the synthetic collector test, passed.
- [ ] Six affected Gradle/Android/JVM workflows complete; inspect all per-root reports and artifacts.
- [ ] Commit generated verification metadata and lockfiles only after artifact review; triage unresolved license metadata.
- [ ] Independent re-review AS-R05..AS-R08 only. AS-R01..AS-R04 remain accepted; no merge/main/POCO/recovery/release.


#### AS-003-04-08-FIX01 — six-root CI and dependency evidence accepted — 2026-12-19
- [x] All six second-pass workflows at source commit `583107f9408895bc5c0ec2871541c1212d712fa2` completed SUCCESS: native 50470181282; Android SSH 50470181418; bound SSH 50470181355; Android crypto 50470181413; Android vault 50470181320; JVM SSH 50470181286.
- [x] Downloaded and SHA-256 verified all six dependency-evidence archives against GitHub artifact digests; native APK artifact archive also verified.
- [x] Inspected all per-root compile/runtime/unit-test reports, inventories, Gradle lockfiles and verification XML. XML parsed; six metadata roots contain 778, 471, 467, 547, 547 and 92 SHA-256 artifact hashes respectively.
- [x] Committed all six Gradle verification-metadata.xml files and six lockfiles in `4b6a06a4eb0f80fe82e88572f73bd46c164a3c01`; verified Git blob IDs against the downloaded source files.
- [x] One-shot artifact-commit workflow was removed after use; its first run's shallow-history guard failure was corrected with full-history checkout, second run passed and pushed the evidence commit.
- [x] Native APK candidate SHA-256 `3050df5d3c6c410bf418a0c0d00498d57a2cebab07b9696924cb111fa7dd81aa`; package `com.atomgroup.astraserver`, min API 28, target API 36, v2 debug signature, debuggable, no INTERNET permission. Test APK only; not a release artifact.
- [ ] Complete license triage. Cache inventory still flags missing POM declarations: native 74/461; crypto 69/273; vault 69/271; Android SSH 69/312; bound SSH 69/312; JVM SSH 1/48. These counts include build/plugin/cache-only modules and must not be interpreted as all being shipped dependencies.
- [ ] Native app runtime graph includes `com.google.guava:listenablefuture:1.0` with no POM license declaration; unit-test graph includes `org.hamcrest:hamcrest-core:1.3` with no POM license declaration. Resolve from authoritative source or exclude/replace where appropriate.
- [x] Crypto and both Android SSH graphs use JSch 2.28.9 and Bouncy Castle 1.87 with POM license declarations and embedded notices; JVM SSH uses JSch 2.28.9 with embedded notices. Vault app compile/runtime graphs are empty; its checks are scoped to isolated probe/test code.
- [ ] Independent re-review AS-R05..AS-R08 only. Preserve AS-R01..AS-R04 acceptance. No main merge, POCO provisioning, recovery activation or release.


#### AS-003 strict verification and license-inventory parser v2 — 2026-12-19
- [x] Removed `--write-verification-metadata` and `--write-locks` from all six routine CI builds and the evidence collector. Routine Gradle resolution now uses `--dependency-verification=strict`.
- [x] Added `check-gradle-pins.sh`; all six strict CI runs at `bab995044da3aa25061c6c53df2845c96bea9e9f` completed SUCCESS, including the tampered-JAR rejection test, all six runtime/build checks, and unchanged committed verification/lock files.
- [x] Identified POM parent-license inheritance as the reason the inventory falsely marked `listenablefuture:1.0` and `hamcrest-core:1.3` unresolved. Updated inventory schema to v2 with recursive parent-POM resolution, parent POM SHA-256 provenance, cycle/missing-parent handling and regression tests.
- [x] Parser v2 regression tests passed in native CI preflight.
- [x] First schema-v2 inventory completed for JVM SSH run 50472189931: 48 cached modules, one unresolved entry `org.jetbrains.kotlin.jvm:org.jetbrains.kotlin.jvm.gradle.plugin:2.4.21`; it is a build-environment marker POM with no binary artifact, not an application runtime dependency. Compile/runtime/test classpaths have no unresolved license entries.
- [ ] Remaining five schema-v2 CI runs and inventory artifacts are still executing; refresh counts only from their new artifacts.
- [ ] Finish license triage for unresolved cache/build-only metadata and authoritative publisher provenance for JSch 2.28.9 and Bouncy Castle 1.87. Do not equate cache-wide unresolved counts with shipped runtime dependencies.
- [ ] Request independent AS-R05..AS-R08 re-review from the repository owner after all six schema-v2 runs pass. PR remains Draft/open; no main merge, POCO provisioning, recovery activation or release.


#### AS-003 final scanner + six-root acceptance checkpoint — 2026-12-19
- [x] Final source candidate: `4c0026dc441f06ec793450c88ecf953d86c9a4f2`.
- [x] All six final CI workflows completed SUCCESS at that exact SHA: native 50473634934; bound SSH 50473634928; Android crypto 50473634937; Android SSH 50473634948; Android vault 50473634964; JVM SSH 50473634968. Every post-build committed-pin check and dependency-evidence collector passed.
- [x] Routine Gradle resolution uses `--dependency-verification=strict`; no automatic metadata/lockfile write flags. Synthetic tampered-JAR test rejects the altered artifact. All six committed verification metadata/lock files remain unchanged.
- [x] Inventory schema v2 resolves recursive Maven parent-POM licenses with SHA-256 provenance. Final notice scanner excludes binary `.class` false positives while retaining `META-INF/AL2.0` and `META-INF/LGPL2.1`; regression tests pass.
- [x] Final inventory: native 430 (356 direct, 70 inherited, 4 POM-only unresolved); JVM SSH 48 (47 direct, 1 marker POM-only unresolved); Android crypto 269 (200 direct, 65 inherited, 4 POM-only unresolved); Android vault 267 (198 direct, 65 inherited, 4 POM-only unresolved); Android SSH 308 (239 direct, 65 inherited, 4 POM-only unresolved); bound SSH 308 (239 direct, 65 inherited, 4 POM-only unresolved).
- [x] All unresolved POM coordinates are metadata-only, have no binary artifacts and are absent from the full `dependencies-all` configuration reports. No unresolved license coordinate appears in any application/build/test configuration report. The JVM Kotlin plugin marker is also POM-only with no binary artifact.
- [x] JNA 5.6.0 and jna-platform 5.6.0 dual Apache-2.0/LGPL-2.1 notices are recorded; they appear in internal Unified Test Platform configurations, not app runtime. JSch 2.28.9 and Bouncy Castle 1.87 POM license data and embedded notices are recorded.
- [x] Native test APK SHA-256 `bd01428a86f37d140ba331d4efcfbd8ec0bdf82b1865b63f0fdae7155e9a8ccc`; V2 signature verified; debug certificate; package `com.atomgroup.astraserver`; min API 28/target API 36; no INTERNET permission. APK not installed or released.
- [x] PR #1 remains Draft/open, base `main` unchanged, no merge/release/POCO/recovery. Independent review requested from `1982savamorozov` for AS-R05..AS-R08; response pending.
- [x] Publisher provenance cryptographic verification completed; see current AS-003-04-08-PROVENANCE receipt below.


Documentation-only checkpoint: latest PR branch HEAD is `c2e9e51a11695658f47f08f79abc3867f15b6938`; final code candidate and all six accepted CI runs remain at `4c0026dc441f06ec793450c88ecf953d86c9a4f2`. PR #1 remains Draft/open, base `main` SHA `fe13c2e0aaac6f48a5b5bb429bbc5eb5960866d5`; reviewer `1982savamorozov` requested for AS-R05..AS-R08.


## AS-003-04-08-PROVENANCE — 2026-12-19 (current; supersedes prior provenance HOLD)
- [x] Both original Maven Central JAR SHA-256 values match committed project pins; detached PGP signatures verified with GnuPG GOODSIG/VALIDSIG and exit 0. JSch run 50476834254; BC scoped result in run 50476338628 (overall failure was JSch missing key). No repeat of accepted tests.
- [x] JSch key identity corroborated by pinned Gradle trusted-key registry, not a direct publisher declaration; BC key sourced from official publisher repository. Unsigned source tags are not claimed signed. Owner accepted recording this distinction.
- [x] Durable CI excerpts and exact fingerprints/hashes: `docs/evidence/publisher-provenance/receipt.json` and `gpg-receipts.txt` in the same directory.
- [ ] Independent AS-R05..AS-R08 review pending; preserve AS-R01..AS-R04 acceptance. Release HOLD.
- Next: Independent AS-R05..AS-R08 review remains pending. In parallel prepare isolated read-only status integration plan using existing accepted contracts and lab boundaries; no product SSH/Vault import before applicable review, no device/recovery/production/main/release.


## AS-003-04-09-UI — 2026-12-19
Code candidate `82534b3c422e46187395be56993138f511b3797f`. Separate Android host, Termux and Debian AVF metrics; RU/EN connection state, null metrics and error handling; existing LinuxStatusDecoder/Capacity reused; independent generation per scope and monotonic 60s expiry (presentation default), no synthetic data or new dependencies. Production dashboard intentionally supplies no transport while AS-R05..AS-R08 review is pending. Ten targeted unit tests added, not yet reported as passed; Native CI [50483062758](https://github.com/1982savamorozov/-Astra-Server/actions/runs/50483062758), job 155769121206, started; existing native workflow required preflight passed, build/test/lint running. No other workflows triggered; physical/visual device testing NOT_RUN. Release HOLD.

Next integration: retain `host/native/status_snapshot.py` v1 producer and decoder; reuse `JschStatusPeer.kt` and `SessionLimits.kt` fixed-command, loopback, pinned Ed25519, bounded output and total deadline; reuse VaultFormat/VaultStore authenticated envelope and BoundIdentity binding, not instrumentation probes. Existing JschStatusPeer returns decoded LinuxStatus; align future UI adapter with typed result instead of re-encoding JSON. Keep distinct scope/profile, no arbitrary command, no fallback on missing credential or wrong pin, no real secrets in evidence; review-gated transport/permission changes, only affected integration tests. Validate expiration on activity resume when real source is connected. No scope expansion. Next: Read native CI 50483062758 once complete; fix only material failures. After independent AS-R05..AS-R08 PASS, integrate existing loopback status SSH and bound credential components into native app. Preserve no-network offline state until reviewed transport is installed. No main, POCO, recovery, production or release.


## AS-003-04-09-UI completion — 2026-12-19
Native CI 50483062758 / job 155769121206 SUCCESS at `82534b3c422e46187395be56993138f511b3797f`. Gradle :app:testDebugUnitTest actually executed, lint, assembleDebug, APK identity/signature/hash, strict dependency verification and unchanged pins all passed. Source contains 10 new and 2 retained JUnit methods (12 total); this workflow did not retain individual test XML or print numeric totals, so count is source-derived, not a per-test receipt. Artifact 17308002292 archive SHA-256 `f8eff29209aab3f1298bb1720e123c848ccf52e33fb42d005f0603c173b765d5`; dependency artifact 17307807585 archive SHA-256 `b24567d41f75a47a06bdef53704cef9eb6bbf081936bbe63024c68dc168ceb4e`. No rerun of accepted candidate; device/visual acceptance not run.

## AS-003-04-10-STATUS-ADAPTER — next approved status integration preparation
Existing JschStatusPeer produces a decoded LinuxStatus; UI source contract now consumes that same typed result rather than re-encoding JSON. Scope mismatch/negative clock fail closed. Resume observer re-evaluates monotonic freshness and reschedules remaining expiry; refresh starts generation synchronously, no fake data, no actual SSH/Vault import, no new dependencies. Two extra expiry tests (12 state test methods, 14 total declared JUnit methods after this change); current native workflow now records actual XML counts in artifact/log, not new test suites. Candidate CI pending, Android lifecycle runtime not yet device-tested. User approval for direct library integration still requires positive AS-R05..AS-R08 review. Release HOLD. Next: Check only new native CI for typed status adapter and elapsed-time resume handling. Independent AS-R05..AS-R08 pending; after scoped PASS connect existing bound SSH/Vault transport and run affected integration checks. No main, POCO, recovery, production or release.


## AS-003-04-10 — CI attempt 1 failure / targeted retry
Candidate `88943f8ac2dffdc99834b600ceee88dda367ebca`; run 50484772280, job 155774308363: Gradle configuration failed resolving org.jetbrains.kotlin.android:org.jetbrains.kotlin.android.gradle.plugin:2.4.21 in both native build and evidence collector. Compilation, JUnit and APK acceptance NOT_RUN. Same pinned plugin passed previous candidate 82534b3c; exact repository/network cause not established by log. No code defect established. One failed-job-only retry requested successfully; no version/pin changes, no rerun of previously accepted candidate, no lab workflow triggered. Independent AS-R05..AS-R08 still pending. Next: Check failed-job-only retry of Native CI 50484772280 (attempt 2). If plugin resolution still fails, diagnose repository transport/status and strict verification before changes; do not change pinned versions or relax verification. On successful CI record actual JUnit XML counts. After independent AS-R05..AS-R08 PASS integrate existing SSH/Vault. Release HOLD.


## AS-003-04-10 completion — 2026-12-19
Native CI [50484772280](https://github.com/1982savamorozov/-Astra-Server/actions/runs/50484772280), attempt 2, job 155774849473, exact code `88943f8ac2dffdc99834b600ceee88dda367ebca`: SUCCESS. JUnit XML summary: 14 executed, 14 passed, 0 failures/errors/skips (LinuxStatusStateTest 12, LinuxStatusTest 1, HostMetricsTest 1). Debug APK, lint, signature, SHA-256, strict dependency verification and unchanged pin files PASS. APK artifact 17308189239 archive SHA-256 `b5143da4f5a1fd474a9805729f89cf38783e6cb449c7a4776ecc84bd8a8a7bd2`; dependency artifact 17308383344 archive SHA-256 `269cbd7c7f6df529646ba91aec572c69ecd4b28bc8ea1698843cd9340339bfc2`. First attempt plugin resolution failure did not recur at the same revision; root repository/network cause remains unconfirmed. No accepted build rerun or dependency changes. Device NOT_RUN. AS-R05..AS-R08 independent review pending; release HOLD. Next: AS-003-04-11: prepare native connection configuration UI without importing SSH/Vault or accessing credentials; preserve separate Termux/Debian settings, no network until applicable review. After scoped AS-R05..AS-R08 PASS integrate existing bound SSH/Vault. No main, POCO, recovery, production or release.


## AS-003-04-11-CONNECTION-DRAFT — 2026-12-19
Implemented separate unsaved Termux/Debian local connection settings in native UI (RU/EN), using fixed IPv4 loopback, existing restricted SSH port/account/public Ed25519 pin format, exact bounded parser, no password/private key input, no disk persistence, no network/credential enrollment, no new dependencies. Format-valid does not mean authenticated. Five new JUnit methods cover endpoint, port/account rejection, exact key shape, scope isolation and defensive pin copy; pending native CI (19 total declared methods). Existing decoder, Vault and SSH lab source unchanged; applicable independent review pending. This is the connection UI step of the owner-approved integration plan, not completed transport. Device NOT_RUN, release HOLD. Next: Check only new Native CI for local connection draft. On independent AS-R05..AS-R08 PASS, connect existing SSH/Vault using the scoped loopback endpoint and existing authenticated binding; actual credential enrollment remains reviewed integration, not the draft. No main, POCO, recovery, production or release.


## AS-003-04-11 completion — 2026-12-19
Native CI 50485873423 attempt 1 / job 155777679300 SUCCESS at `b9f3cdfd264cec53e5b80b6a2f1e1c116616cabe`. Actual JUnit XML summary: 19 passed, 0 failures/errors/skips; suites HostMetricsTest 1, LinuxStatusStateTest 12, LinuxStatusTest 1, LocalStatusEndpointTest 5. APK build, lint, signature/hash, dependency verification and unchanged pins PASS. APK artifact 17308832500, archive SHA-256 `8514f3435c62c22762d5cc4ea4ed309f88030595aef3733043182962693b31bb`; dependency artifact 17308583136, archive SHA-256 `305f5c8b9d75142387bc2f3a1fe640d6f9ac625891476124751b3894d501a9e8`. No rerun required. Independent AS-R05..AS-R08 pending; device NOT_RUN.

## AS-003-04-12-HOST-TELEMETRY — 2026-12-19
Owner-approved host monitoring slice: expose Android runtime available logical processors (not utilization), cumulative device-wide RX/TX TrafficStats when supported (negative -> unknown, zero valid), Android PowerManager thermal severity on API 29+ (not CPU degrees, API 28/unknown -> unavailable), independent per-field failures, RU/EN. Existing manual refresh and host/Linux separation retained. No permissions, no network requests, no new dependencies, no guest protocol changes. Four new JUnit methods, 23 total declared; CI pending. Actual device behavior remains NOT_RUN. No unsupported CPU utilization claims. Release HOLD. Next: Check the new native CI once complete; fix only material failures. Once AS-R05..AS-R08 independent PASS is recorded, integrate existing reviewed bound SSH/Vault transport and actual Linux status. No main, POCO, recovery, production or release.


## AS-003-04-12 completion — 2026-12-19
Native CI [50489729189](https://github.com/1982savamorozov/-Astra-Server/actions/runs/50489729189), job 155789510925, exact code `69df0024621eae8e0956fea9c3390414fd1d1178`: SUCCESS. Actual JUnit XML summary: 23/23 PASS, failures=0, errors=0, skipped=0 (HostMetricsTest 1, HostTelemetryTest 4, LinuxStatusStateTest 12, LinuxStatusTest 1, LocalStatusEndpointTest 5). Debug APK, lint, signature/hash, strict dependency verification, unchanged pins PASS. APK artifact 17310318069 archive SHA-256 `a850fa6b7de734d082792f1e25381fbf6bb9f0f4d64ba6c62b48cdb58a479ee5`; dependency artifact 17309679463 archive SHA-256 `f0f47c325e983e8bcca97ad72e8826e12c9afd0cf0eb3a0f324641f44b8fbefe`. No rerun required. Device NOT_RUN.

## Current execution gate — independent review pending
PR #1 Draft/open, base main `fe13c2e0aaac6f48a5b5bb429bbc5eb5960866d5`, requested reviewer 1982savamorozov (318956676). Existing review covers AS-R01..AS-R04 only; no AS-R05..AS-R08 acceptance received. Publisher signature checks closed; do not repeat. Owner directs stopping at this gate rather than adding secondary telemetry or placeholder features. Next: STOP_AT_INDEPENDENT_REVIEW_GATE: owner directed no filler tasks or repeated polling. Await actual scoped AS-R05..AS-R08 review from 1982savamorozov on PR #1. On PASS, integrate existing bound SSH/Vault and authenticated Linux status; on findings, fix only scoped defects. Reuse host/native/service.py, backup.py, guest.py for subsequent authorized management features; no arbitrary commands or unreviewed privilege changes. No main, POCO, recovery, production or release.


## Independent AS-R05–AS-R08 — scoped PASS (4/4)
Verified review [6423770863](https://github.com/1982savamorozov/-Astra-Server/pull/1#pullrequestreview-6423770863) at exact HEAD `9c098edebc29766bd5df8d1c82a2a95deaceae9f`, reviewer 1982savamorozov ID 318956676, COMMENTED (not entire PR approval). All four findings closed; retain AS-R01..AS-R04 PASS. Reviewer ZIP unpacking limited by environment; primary logs, sources, artifact metadata and saved evidence verified. Product dependency inventory still required after composition change. Crypto and previously accepted lab runs not repeated.

## AS-003-04-13-PRODUCT-LOCAL-SSH-VAULT — first product integration
Integrated existing bounded fixed-command local SSH and authenticated AES-GCM/AndroidKeyStore vault; copied reviewed source with package/name adaptation only (see provenance receipt). UI uses separate persistent public profiles, generates dedicated Ed25519 keys into vault, explicit public key authorization and connect, immutable endpoint/pin/scope binding, no password/private-key input/export, explicit local deletion (not remote revocation), no network until explicit read. No arbitrary commands, external peers, recovery, service/backup writes, live authorization or automatic activation. Android INTERNET normal permission required for 127.0.0.1 socket; no privileged permission. Existing versions unchanged; product classpaths gain exactly JSch 2.28.9 and BC 1.87 with reviewed lock/checksum entries and fail-closed digest task. Three new JUnit methods (26 declared total), native CI pending, product emulator/physical runtime NOT_RUN. Release HOLD. Next: Check new native CI once complete; reconcile any actual dependency lock/packaging discrepancies without weakening strict verification. Then run targeted real integrated APK/Android emulator + restricted OpenSSH status and vault lifecycle tests using existing fixture (not the old lab APK). Verify product dependency/license inventory, scope isolation, host pin, explicit enrollment/deletion, and no secret leakage. Then authorized service/log/backup operations via existing host toolkit. No main, POCO, recovery, production or release.


## AS-003-04-13 completion — native build scope
Native CI 50491503545 / job 155794922208 at `6b363cdffff9a14e876b5d5d85545bac63fb32a1` SUCCESS, actual JUnit 26/26, no failures/errors/skips, debug APK/lint/signature/hash/strict verification/exact JSch/BC digest and unchanged pins PASS. Product inventory 432 modules, 4 unresolved metadata entries, six reports; archive not independently unpacked here. APK artifact 17311112217, dependency artifact 17311705623; archive digests in receipt. No accepted lab reruns.

## AS-003-04-14-PRODUCT-SSH-RUNTIME
Added product-target instrumentation runner using actual LocalStatusConnections, StatusProfile, VaultStore and JschStatusPeer in the native application process. Separate test APK built alongside unchanged main sources with same debug signer; only test runner configuration is staged on disposable hosted CI. Existing restricted OpenSSH fixture, emulator boot/cleanup and server auth receipt validator reused with a second scope variant. Runtime checks: enroll distinct profiles, no overwrite, encrypted storage, actual scoped Debian/Termux readings, cross-scope and wrong binding/pin rejection, remote revocation, unaffected second profile, local deletion/stale source/ciphertext replay, cleanup. 16 assertions per API 28/36 declared; NOT_RUN until CI completes. No new dependencies/permissions, no repeat of prior JUnit suites or laboratory APK, no physical device. Next: Check the new product integration CI once complete; fix only concrete failures. On PASS continue authorized service/log/backup operations reusing host/native/service.py, backup.py, guest.py; no arbitrary commands, real production/POCO or release.


## AS-003-04-14 completion — 2026-12-19
[CI 50492951586](https://github.com/1982savamorozov/-Astra-Server/actions/runs/50492951586), job 155799447179, exact source `523694853bb11253a949cf3f2a1d0b7a60d4e6bd`: SUCCESS. Primary logs show API 28 and 36 each enroll 5/5, connect 5/5, revoked 6/6 (16/16 each, 32/32 total). Public-only enrollment, process stop, remote exact revocation, bound server authorization receipt, local/remote separation, app and fixture cleanup PASS on both APIs; dependency pins unchanged. Debug APK SHA-256 `bdfefab76725ff8f8368c5c3aa5a122da1456c1d1615a7fcb13c15f68b04b15b`; instrumentation APK SHA-256 `56fdd35ce2c337a627fa77af0624c30ce09ab1c0a99f0676c56b283a9f6897cb`. Owner confirmed scoped independent AS-R01..AS-R08 and prior native 26/26; no repeat of accepted labs. Emulator acceptance only; physical POCO, independent final product review, stable signing and release still HOLD. Next: Implement authorized service/log/backup/restore vertical slice reusing host/native/service.py, backup.py, guest.py and reviewed SSH/Vault. Separate management authorization from read-only status; allowlisted operations, bounded I/O, no arbitrary commands or live provisioning. Then SSH/SFTP and remaining approved features. No main, POCO, recovery activation, production or release.

- [x] Actual product SSH/Vault integration on Android API 28 and 36: 32/32 PASS.
- [ ] Authorized service/log/backup/restore and SSH/SFTP integration; final device and release gates.


## AS-003-04-15-MANAGEMENT — authorized management vertical slice
Reused service.run_bounded and existing worker configuration/schedule/backup.py/guest.py; new restricted host/native/management.py exposes 11 typed operations (two Astra-owned runit services, structured bounded logs, scheduled backup check, latest verified backup to isolated restore staging). Trusted private administrator policy; exact command/scope allowlist, fixed paths, no shell expansion or privilege elevation. Server-side operation deadlines 20/190s; SSH 30/205s, bounded response 16KiB, no automatic retry after uncertain outcome. Existing status transport retains 10s/1024-byte budget. Separate management credentials per scope with purpose-specific preferences and authenticated vault AAD; old status profile encoding/AAD retained, no automatic key upgrade. UI provides explicit action and confirmation for all mutations, RU/EN, server receipts; no live restore, generic workloads/systemd, unrestricted logs, deployment, remote SSH/SFTP or physical device claim. Existing accepted 32/32 product runtime evidence remains historical for prior SHA; affected integrated management runtime not yet executed. Six new targeted host Python test methods (disposable real snapshot/restore, stub mount preflight and supervisor); four new JUnit methods (30 total declared). One native workflow with host tests; no new dependencies or permissions. Scope and provisioning contract: docs/host/AS-003-04-15-management.md. Release HOLD. Next: Check new native CI once complete (six targeted Python methods and 30 declared JUnit methods). Then verify actual management forced-command transport with a disposable server/Android target, including separation from the status key; address only material defects. Continue SSH/SFTP with separate explicit authorization and remaining approved product features. Live restore and arbitrary shell not authorized; no main, POCO, recovery activation, production or release.



### AS-003-04-15 build and management integration
- [x] Close build substage on CI 50494899276: Python 6/6, Android JUnit 30/30, APK, lint, signature and dependency controls PASS.
- [x] Actual product management integration through OpenSSH/runit on Android API 28 and 36: 11 operations per Termux/Debian scope, backup and staging restore, isolation/denials, timeout/output caps and cleanup PASS.
- [ ] After integration PASS, proceed to separately authorized SSH/SFTP. Physical device, POCO, live restore and stable release remain HOLD.


- [x] Correct the negative SSH fixture key parser and evidence digest generation; API 28 and API 36 runtime receipts now confirm the negative SSH checks and artifact digests.
- [x] API 28 and API 36 forced-command denials, timeout/process cleanup, 16 KiB output cap and Vault/app/fixture/emulator cleanup passed; API 36 artifact hashes independently verified.


- [x] API 28 product integration evidence verified: 22 SSH operations, 8/8 enrollment, 20/20 operations, 2/2 restore, 6/6 isolation denials, timeout/output-cap and cleanup PASS. Evidence receipt: `docs/evidence/as-003-04-15/api-28-receipt.json`; GitHub Actions artifact 17314427268.
- [x] API 36 runtime phases passed: 22 product SSH operations, 8/8 enrollment, 20/20 operations, 2/2 restore, 6/6 denials and cleanup; artifact 17315017143 verified 12/12.
- [x] API 28 and API 36 integration accepted; AS-003-04-15 closed. Proceed to AS-003-04-16 SSH/SFTP.

- [x] Fix duplicated runner tail and retain one success marker plus explicit exit 0; supplementary run 50501823680 completed SUCCESS. Per owner decision, no additional acceptance gate or rerun.


- [x] Disable automatic reruns of the completed management integration workflow; retain manual dispatch for exceptional future revalidation.
- [ ] Continue AS-003-04-16 SSH/SFTP without repeating AS-003-04-15.

- [ ] AS-003-04-16 — design and implement multi-profile SSH/SFTP for Termux, Debian AVF and remote servers; use separate app-generated per-profile keys, Vault purpose binding and host-key pinning; bounded SFTP transfers; API 28/36 OpenSSH tests. Resolve interactive-terminal policy before adding arbitrary shell.
