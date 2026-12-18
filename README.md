# Astra Server

**Current development target (AS-003): an independent native Android application, Kotlin/Jetpack Compose, in [native-app/](native-app/README.md).** The owner approved replacing the whole ServerBox overlay with selective reuse of useful open-source components. The existing overlay and its CI evidence below are historical reference, not the current release target. Host toolkit remains intact. First native debug APK built successfully in [CI](https://github.com/1982savamorozov/-Astra-Server/actions/runs/50381615166); device acceptance and stable release still HOLD.

**Your servers. Your control. Zero ads.**

Independent open-source Android server management based on [ServerBox](https://github.com/lollipopkit/ServerBox) v1.0.2129. Intended to retain SSH, SFTP, monitoring, Docker, Podman, systemd and Tailscale, without sponsor buttons, other-app promotions or remote diagnostic uploads. No mandatory subscriptions are planned.

**Status: baseline ARM64 disposable test APK build succeeded in GitHub Actions (run 50161218144, revision fe13c2e0aaac6f48a5b5bb429bbc5eb5960866d5). New battery integration candidate not yet built or independently reviewed. No release.** The upstream functionality, privacy claims and Android compatibility must be verified before release. System-level ads from Android/HyperOS are outside this project's control.

## Русский

Astra Server — независимая бесплатная сборка для управления Linux-серверами, VPS и домашней инфраструктурой со смартфона. Цель: сохранить функции ServerBox, русский и английский интерфейсы, убрать рекламу и необязательные диагностические отправки.

## Build and verification

Use the manually dispatched **Astra Server ARM64 test build** in Actions. It checks the upstream revision and Git blob digests, applies the overlay, runs the widget regression suite, builds ARM64 and verifies a disposable test signature. No paid runners. Test APKs cannot be updated in place by later independently signed builds. Stable protected signing and real-device acceptance are required before release.

## Source and attribution

Based on [ServerBox at 5f808fec62b85d22a403725646f488ca9e0ea537](https://github.com/lollipopkit/ServerBox/tree/5f808fec62b85d22a403725646f488ca9e0ea537) by lollipopkit and contributors. Original notices and AGPL-3.0 retained. The complete corresponding source is the pinned upstream tree plus its pinned recursive submodules, this overlay and build scripts; provide complete corresponding source and notices with any binary distribution. No affiliation with OpenAI or the upstream authors is claimed. Name uniqueness is not established.

Android package: com.atomgroup.astraserver (separate installation intended, not yet tested).

## Autonomous Android host (AS-002)

Astra Server also includes a planned, separately maintained Android-host server toolkit for local Termux and Debian AVF operation. POCO M6 Pro is a test device, not a required product dependency. See [host checkpoint](docs/host/AS-002.md). Device trials are not a public release or proof of compatibility on other phones. No root, external VPS, or mandatory internet connection for local services.

### Local battery (AS-002-BAT-04)
Candidate Android-only Battery settings page in the same APK: manual read, RU/EN, signed current and unavailable values, no added permissions, storage, network calls, background monitor or charge control. Flutter/native build and device validation pending. See [integration evidence](docs/host/AS-002-BAT-04-evidence.md). Recovery dispatch remains HOLD independently of this component.

## Public downloads / Публичное скачивание
Astra Server is intended to be freely available to everyone as an open-source Android app. Stable APK downloads are planned via [GitHub Releases](https://github.com/1982savamorozov/-Astra-Server/releases), with version, APK SHA-256, signing identity, corresponding source and installation instructions. No stable release is claimed yet; disposable CI builds are test-only.

Astra Server предназначен для свободного публичного скачивания и использования, а не только для телефона владельца. Поддерживаемые устройства, ограничения Android, разрешения, установка и обновление будут документированы по результатам проверок. POCO — тестовое устройство. Стабильный релиз пока не выпущен.

## Smartphone server / Смартфон как сервер
The primary project objective is to make a supported Android phone (POCO as the reference test device) a usable autonomous Linux server and manage it through one Astra Server APK. The intended runtime uses the existing native Termux and Debian AVF components; the graphical app provides monitoring and authorized management, while services run independently of its UI. Existing remote-server management is retained. Local operation should not require a PC, root, external VPS or internet connectivity. Boot recovery, hardware controls and compatibility remain subject to actual device verification.

Основная цель — полноценный автономный Linux-сервер на смартфоне с управлением через Astra Server: состояние системы, службы и приложения, SSH/SFTP, журналы, резервные копии, питание и стабильность 24/7 в пределах возможностей Android. POCO — эталонное устройство испытаний; публичное приложение не должно зависеть от конкретного экземпляра телефона. Это целевое состояние, а не заявление о готовности.

## Development continuity
Contributors and maintainers: see [AGENTS.md](AGENTS.md), [project requirements](MASTER_DEVELOPMENT_PROMPT.md), [live checklist](PROJECT_CHECKLIST_LIVE.md) and [current checkpoint](CURRENT_CHECKPOINT.md). These files describe development and verification state, not stable product guarantees. Keep public evidence sanitized; never add secrets or personal deployment configuration.
