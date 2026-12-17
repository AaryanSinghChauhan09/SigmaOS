---
name: sigmaos-debian-derivative-development
description: Develop and maintain SigmaOS components inspired by Debian Linux and Debian derivatives (LMDE/Mint, Ubuntu, Pop!_OS, Devuan, MX Linux, Tails, Kali) with strict SigmaOS identity, safety, and verification gates.
---

# SigmaOS Debian & Derivative-Inspired Component Development Skill

Use this skill when designing, implementing, refactoring, packaging, or maintaining SigmaOS components that draw architectural inspiration from **Debian** (`trixie`/stable) and **Debian derivatives** (LMDE/Linux Mint, Ubuntu, Pop!_OS, Devuan, MX Linux, Tails, Kali).

## 1. Core SigmaOS Mandates (Non-Negotiable)

- **SigmaOS Identity Only:** Never ship upstream distribution names, trademarks, or branding in user-facing UI, CLI output, or shipped code. Maintain `GPL-3.0-or-later`.
- **No Demo & No Stub:** Upgrade placeholders to real, tested implementations. Enforce `#![forbid(unsafe_code)]` and `#![deny(clippy::all)]` in Rust crates.
- **Security & Secrets:** Zero hardcoded secrets, tokens, or default passwords. Enforce `0700` config dirs / `0600` state files on Unix, reject path traversal (`/` and `..`) and untrusted symlinks, and fail closed on signature/checksum errors.
- **Rolling `main` & Repo Hygiene:** Work on `main` (temporary feature branches only for isolated tests, merged after passing). Keep `COMPONENT.toml`, `AGENTS.md`, `.agents/skills/<repo>-maintenance/SKILL.md`, `STATUS.md`, `CHANGELOG.md`, `CONTRIBUTING.md`, `SECURITY.md`, `tools-sigmaos.sh`, `.github/workflows/*.yml`, and `wiki/` synchronized.

## 2. Debian & Derivative Engineering Patterns

### 2.1 Debian Core (`dpkg`, `apt`, `debconf`, `mmdebstrap`, `live-build`)
- **Pinned Suites & Reproducibility:** Pin named releases (e.g., `trixie`, never floating `stable`) and record build manifests (`dpkg-query -W`) and `SOURCE_DATE_EPOCH`.
- **Archive & Metadata Fidelity:** Support `deb822` `.sources` stanzas, `Contents-<arch>` indices (`-i`, `-l`, `--json`), `dpkg-divert`, `dpkg-buildflags`, `apt-mark` (`auto`/`manual`/`hold`), and `ar`/`tar` (`gzip`/`xz`/`zstd`) archive handling in pure Rust without shelling out unnecessarily.
- **Signed Overlay Repositories:** Use `signed-by=` keyrings (`/usr/share/keyrings/sigmaos-archive-keyring.gpg`); never use deprecated `apt-key`.

### 2.2 Derivative Inspirations (Adapted to SigmaOS)
- **LMDE / Linux Mint:** Beginner-friendly live + installable desktop UX, graphical driver & firmware matching (`SigmaOS-mint-drivers`), locale management (`SigmaOS-mintlocale`), ordered USB/image writer (`SigmaOS-mintstick`), security-pocket update filtering (`SigmaOS-apt-mint`), and Btrfs/rsync snapshot rollback (`SigmaOS-timeshift`) without duplicating update/snapshot engines.
- **Ubuntu & Pop!_OS:** Out-of-the-box hardware/firmware (`firmware-linux`, `firmware-sof-signed`), PipeWire + WirePlumber audio defaults, and recovery/refresh partitions.
- **Devuan:** Init-freedom and swappable supervision (`systemd`, `OpenRC`, `runit`, `s6`) via `COMPONENT.toml` contracts (`tools-sigmaos.sh`).
- **Tails:** Ephemeral per-boot live credentials (`sigmaos-live-credentials.service`) held in volatile `/run`, disabled SSH password auth, and `nftables`/`ufw` default-deny inbound firewalling.
- **MX Linux / antiX:** Lightweight live-USB persistence, snapshot/remaster tooling, and responsive low-overhead system utilities.

### 2.3 Clean-Install & Preseed Discipline
- Support declarative unattended preseed (`PreseedConfig` in `SigmaOS-live-installer`), UEFI + BIOS firmware detection, LUKS2 encryption, and `--dry-run` safety defaults before any destructive disk operation (`--destructive --confirm-disk DEV`).

## 3. Verification & Fleet Sync Gate

Before marking any change done (never report a check as passing unless run on the final tree):

```sh
cargo fmt --all -- --check
cargo clippy --all-targets --all-features -- -D warnings
cargo build
cargo test --offline
```

For shell/ISO changes:

```sh
bash -n scripts/*.sh scripts/ci/*.sh
bash scripts/ci/hygiene-checks.sh
bash scripts/build_debian_live.sh --validate-only
```

For registry/contract changes (`[contract]` `provides` or `depends_on`), run `make verify` in `SigmaOS` and sync `SigmaOS.wiki.git`.
