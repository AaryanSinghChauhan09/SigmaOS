---
name: sigmaos-debian-derivative-development
description: Develop and maintain SigmaOS components inspired by Debian Linux and Debian derivatives (LMDE/Linux Mint, Ubuntu, Pop!_OS, Devuan, MX Linux, antiX, Tails, Kali, Raspberry Pi OS, PureOS, Parrot, Proxmox) with strict SigmaOS identity, packaging, security, and verification gates.
---

# SigmaOS Debian & Derivative-Inspired Component Development Skill

Use this skill when designing, implementing, refactoring, packaging, or maintaining SigmaOS components that draw architectural inspiration from **Debian Linux** (`trixie`/stable) and **Debian derivatives/forks** (LMDE/Linux Mint, Ubuntu, Pop!_OS, Devuan, MX Linux, antiX, Tails, Kali, Raspberry Pi OS, PureOS, Parrot, Proxmox).

---

## 1. Non-Negotiable SigmaOS Mandates

- **SigmaOS Identity Only:** Never ship upstream distribution names, trademarks, or branding in user-facing UI, CLI output, comments, or packaged metadata. Keep external distro names strictly in internal skills, gap matrices, and wiki benchmarks. Maintain `GPL-3.0-or-later`.
- **No Demo, No Stub, No Unsafe:** Upgrade placeholders to real, tested implementations (`talk is cheap, show me the code`). Rust crates MUST enforce `#![forbid(unsafe_code)]` and `#![deny(clippy::all)]`.
- **Security & Fail-Closed Defaults:**
  - Zero hardcoded secrets, tokens, or default passwords; use environment variables or `SigmaOS-secret-manager`.
  - Enforce `0700` config directories and `0600` secret/state files on Unix.
  - Validate all paths (reject `/` and `..` traversal, reject untrusted symlinks); use atomic writes (temp file + `fsync` + `rename`) with RAII rollback guards on partial failure.
  - Fail closed on signature, checksum, authentication, or policy parse errors.
- **SOLID, GRASP & Systems Discipline:** Apply Single Responsibility, Interface Segregation, Separation of Mechanism & Policy, Law of Demeter, CQS/CQRS, Composition over Inheritance, DRY/KISS/YAGNI, Gall's Law, and Power of Ten.
- **Rolling `main` & Repo Hygiene:** Work on `main` (temporary feature branches only for isolated tests, merged back after passing; no stale tags/releases). Keep `COMPONENT.toml`, `AGENTS.md`, `.agents/skills/<repo>-maintenance/SKILL.md`, `STATUS.md`, `CHANGELOG.md`, `CONTRIBUTING.md`, `SECURITY.md`, `tools-sigmaos.sh`, `.github/workflows/*.yml`, and `wiki/` synchronized.

---

## 2. Debian Core Architecture & Packaging Discipline

### 2.1 Suite Pinning & Reproducible Builds
- **Named Releases Only:** Pin explicit codenames (e.g., `trixie`, never floating `stable` or `testing`) in live-build configs, `deb822` sources, and overlay suites (`trixie-sigmaos`).
- **Deterministic Build Provenance:** Record `SOURCE_DATE_EPOCH`, `snapshot.debian.org` timestamp (when pinned), `dpkg-query -W`, and `apt-cache policy` manifests alongside generated images/packages. Eliminate timestamp nondeterminism in `ar`/`tar`/squashfs/`xorriso` outputs.
- **No Forked Core Packages:** Follow the minimal-overlay rule (`SigmaOS-pkgs-deb` / `trixie-sigmaos`): ship SigmaOS tools and meta-packages (`Depends`/`Recommends`) without forking upstream base packages or holding back security updates.

### 2.2 Clean-Room Packaging & Debian QA Gates
- **Standard `debian/` Layout:** Maintain valid `debian/control`, `debian/changelog` (`dpkg-parsechangelog`-clean, `UNRELEASED` → codename + urgency via `SigmaOS-changelog`), `debian/rules` (`dh`, compat ≥ 13), and DEP-5 `debian/copyright`.
- **Isolated Chroot Builds:** Build `.deb` packages in clean chroots (`sbuild` / `pbuilder` / `SigmaOS-mmdebstrap`), never relying on dirty host state.
- **Mandatory Packaging QA Gates:**
  - `lintian` (treat errors as hard build failures).
  - `piuparts` (verify clean install, upgrade from previous point release, and purge without leftover files).
  - `autopkgtest` (smoke-test every shipped CLI for `--help`, `--json`, deterministic exit codes, and failure paths).

### 2.3 Archive, Metadata & Tooling Fidelity
- **`deb822` & Signed Keyrings:** Use `.sources` (`deb822`) stanzas preserving field ordering and continuation-line folding (` ` / `\t`). Always use `signed-by=/usr/share/keyrings/sigmaos-archive-keyring.gpg`; **never** use deprecated `apt-key`.
- **Pure-Rust Archive & Index Handling:** Parse and emit `ar` + `tar` (`gzip`/`xz`/`zstd`) `.deb` archives, synthesize `MD5sum`/`SHA1`/`SHA256`/`Size` fields for `Packages`/`Sources`/`Release`/`InRelease`, index `Contents-<arch>`, and support `dpkg-divert` (`--local` / `--package`), `update-alternatives`, `dpkg-buildflags`, `apt-mark` (`auto`/`manual`/`hold`), and Debian override files (`<pkg> <priority> <section> [<maintainer>]`, including `old => new` rewrites) without brittle shell pipelines.
- **Overlay Repository Discipline:** Manage `trixie-sigmaos` via `reprepro`/`aptly` pipelines (`incoming` → `lintian` → GPG-signed `InRelease`) with documented key custody (offline master key, scoped CI signing subkey).
- **Maintainer-Script & Trigger Discipline:** Keep `preinst`/`postinst`/`prerm`/`postrm` strictly idempotent, respect `policy-rc.d` via `invoke-rc.d`/`deb-systemd-invoke`, preserve user-edited `conffiles`, and use `dpkg-trigger` instead of ad-hoc global hooks.

---

## 3. SigmaOS Subsystem Engineering Patterns (No External Origin Mapping)

Describe and implement every capability as a native SigmaOS subsystem; never add comments, metadata, or docs that attribute a component to an external distribution:

- **Desktop & Hardware Polish:** Beginner-friendly live + installable desktop UX; graphical modalias/PCI/USB/DKMS/firmware driver matching; locale/input-method setup; ordered USB image writer; security-pocket / risk-filtered updates; Btrfs/rsync pre-update snapshots without duplicating `SigmaOS-update`.
- **Hardware Enablement & Audio:** Out-of-the-box firmware (`firmware-linux`, `firmware-sof-signed`), PipeWire + WirePlumber audio defaults (never legacy PulseAudio), laptop power/thermal profiles, and recovery/refresh partition workflows.
- **Init-Freedom & Mechanism/Policy Separation:** Decouple process supervision mechanism from service policy; maintain swappable init contracts (`systemd`, `OpenRC`, `runit`, `s6`) in `COMPONENT.toml` and `tools-sigmaos.sh` without hardcoding PID-1 assumptions.
- **Ephemeral Live Hardening:** Per-boot live credentials (`sigmaos-live-credentials.service`) held only in volatile `/run`, locked root, disabled SSH password auth, AppArmor enforcement, and `nftables`/`ufw` default-deny inbound firewalling.
- **Low-Overhead Live Persistence & Remastering:** Lightweight live-USB persistence, deterministic snapshot/remaster tooling, and responsive low-memory streaming utilities that avoid unbounded allocations.
- **Isolated Diagnostic & Security Tooling:** Curated task/meta-package composition (`Depends`/`Recommends` only) and isolated least-privilege / sandboxed execution for diagnostic and security utilities.
- **Multi-Arch Rootfs & Firmware Separation:** Cross-architecture rootfs bootstrapping (`amd64`, `arm64`, `armhf`, `riscv64`) via `qemu-*-static` user-mode staging when host != target arch, plus clean separation of `main` vs `non-free-firmware` toggles.
- **Virtualization & Storage Pools:** Declarative QEMU/KVM, ZFS/Btrfs storage pools, and container/VM lifecycle contracts with pre-flight disk-space, mount, and quota validation.

---

## 4. Canonical Component Map (Add Code Here — Avoid Fragmentation)

Always extend existing canonical repositories rather than creating duplicate tools:

- **Low-level `.deb` & build flags:** `SigmaOS-dpkg`, `SigmaOS-dpkg-deb`, `SigmaOS-dpkg-buildflags`, `SigmaOS-dpkg-divert`, `SigmaOS-dpkg-scan`, `SigmaOS-debhelper`, `SigmaOS-devscripts`
- **APT, QA & repository metadata:** `SigmaOS-apt`, `SigmaOS-apt-cache`, `SigmaOS-apt-file`, `SigmaOS-apt-ftparchive`, `SigmaOS-apt-listbugs`, `SigmaOS-apt-listchanges`, `SigmaOS-apt-mark`, `SigmaOS-apt-mint`, `SigmaOS-apt-utils`, `SigmaOS-aptitude`, `SigmaOS-debconf`, `SigmaOS-debtags`, `SigmaOS-lintian`, `SigmaOS-piuparts`, `SigmaOS-sbuild`, `SigmaOS-autopkgtest`, `SigmaOS-reprepro`, `SigmaOS-pkgs-deb`
- **Rootfs, ISO & installation:** `SigmaOS-mmdebstrap`, `SigmaOS-live-build`, `SigmaOS-debian-installer`, `SigmaOS-live-installer`, `SigmaOS-ISO`
- **Hardware, desktop polish & snapshots:** `SigmaOS-udev`, `SigmaOS-mint-drivers`, `SigmaOS-mintlocale`, `SigmaOS-mintstick`, `SigmaOS-timeshift`, `SigmaOS-welcome`, `SigmaOS-doctor`
- **Changelog & release hygiene:** `SigmaOS-changelog` (supports both rolling JSON and `dpkg-parsechangelog`-valid `debian/changelog` output)

---

## 5. Clean-Install, Preseed & Testing Discipline

### 5.1 Installer & Disk-Safety Rules
- Support declarative unattended preseed (`PreseedConfig` in `SigmaOS-live-installer`), automatic UEFI + BIOS firmware detection, LUKS2 encryption, and guided/manual partitioning.
- **Dry-Run Default:** Destructive disk/partition/flash operations MUST default to non-destructive `--dry-run` inspection and require explicit confirmation flags (`--destructive --confirm-disk DEV`).
- **Credential Hygiene:** Never copy live-session credentials to the installed target; enforce fresh user creation or locked-root + explicit provisioning.

### 5.2 CLI Parity & FIRST + AAA Testing
- Maintain consistent CLI flags across tools: `-h`/`--help`, `-V`/`--version`, `--json`, `--dry-run`, `-a`/`--arch`, and deterministic exit codes; keep library logic (`src/lib.rs`) decoupled from CLI parsing (`src/main.rs`).
- Every repo MUST provide unit tests and `tests/` CLI integration tests following **Arrange-Act-Assert (AAA)** and **FIRST** principles, including negative/failure-path tests (malformed `deb822`, bad checksums, path traversal, symlink rejection, missing args).

---

## 6. Mandatory Verification & Fleet Sync Gate

Before committing or reporting any change as complete (never claim a check passes unless run on the final tree):

```sh
cargo fmt --all -- --check
cargo clippy --all-targets --all-features -- -D warnings
cargo build
cargo test --offline
```

For shell / ISO / live-build changes:

```sh
bash -n scripts/*.sh scripts/ci/*.sh
bash scripts/ci/hygiene-checks.sh
bash scripts/build_debian_live.sh --validate-only
bash scripts/run_debian_live.sh --dry-run
bash scripts/run_debian_live.sh --boot-check   # when QEMU + ISO are present
```

For `[contract]` (`provides` / `depends_on`) or `SigmaOS` control-plane changes:
- Run `make verify` and `make debian-audit` in `SigmaOS`.
- Sync `STATUS.md`, `COMPONENT.toml`, `CHANGELOG.md`, and `SigmaOS.wiki.git` before pushing to `origin/main`.
