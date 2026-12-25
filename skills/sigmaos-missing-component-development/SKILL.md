---
name: sigmaos-missing-component-development
description: Guide for discovering, scaffolding, implementing, testing, and documenting both missing (uncreated/registry-only) and existing SigmaOS components inspired by Arch, Bodhi, CachyOS, Debian, elementary OS, Fedora, Gentoo, Kali, Linux Mint, Pop!_OS, Qubes OS, and GNU (gitGNU).
---

# SigmaOS Missing & Existing Component Development Skill

Use this skill when building a **missing component** (not yet in `COMPONENTS.toml` or missing a local checkout) or upgrading an **already created component** in the SigmaOS fleet.

---

## 1. Discovering Missing or Incomplete Components

1. **Registry & Gap Audit:**
   - Check `SigmaOS/COMPONENTS.toml` vs local checkouts (`2,381` registry entries currently lack local checkouts, e.g. `SigmaOS-mintinstall`, `SigmaOS-lxc`, `SigmaOS-cachyos`, `SigmaOS-elementaryos`, `SigmaOS-ostree`, `SigmaOS-wireshark`, `SigmaOS-firmware-manager`, `SigmaOS-enlightenment`).
   - Review curated distro-parity gap pages in `SigmaOS.wiki`:
     - `Debian-And-Derivatives-Gap-Analysis.md` (`SigmaOS-ufw`, `SigmaOS-sbuild`, `SigmaOS-piuparts`, `SigmaOS-autopkgtest`, `SigmaOS-apparmor`, `SigmaOS-unattended-upgrades`, `SigmaOS-apt-cacher-ng`, `SigmaOS-firejail`, `SigmaOS-bubblewrap`, `SigmaOS-cloud-init`, `SigmaOS-pve-manager`)
     - `Pop-OS-Parity-And-Gaps.md` (`SigmaOS-system76-power`, `SigmaOS-kernelstub`, `SigmaOS-cosmic*`, `SigmaOS-pop-shell`, `SigmaOS-hidpi-daemon`, `SigmaOS-popsicle`, `SigmaOS-repoman`)
     - `Bodhi-Linux-Parity-And-Gaps.md` (`SigmaOS-enlightenment`, minimal low-RAM `zram` ISO profile)
     - `Multi-Distro-Parity-And-Gaps.md` (Arch, CachyOS, elementary OS, Fedora, Gentoo, Kali Linux, Qubes OS, and GNU `gitGNU`: `SigmaOS-gcc`, `SigmaOS-make`, `SigmaOS-autoconf`, `SigmaOS-gdb-multiarch`, `SigmaOS-gnu-*`, `SigmaOS-grep`, `SigmaOS-sed`)
2. **Existing Component Inspection:**
   - Before modifying an existing `SigmaOS-*` repo, read its `AGENTS.md`, `.agents/skills/*/SKILL.md`, `COMPONENT.toml`, `STATUS.md`, and `AI-AGENT-STATUS.md`.

---

## 2. Creating & Registering a Missing Component

```sh
cd /home/aaryansinghchauhan/sigmaos-work/SigmaOS
./scripts/sigma_hub.sh create SigmaOS-<name> \
  --desc "<SigmaOS-native description>" \
  --category "<Category>" \
  --tier 2 \
  --provides "<cap1>,<cap2>" \
  --depends "<SigmaOS-dep1>"
```

If GitHub `createRepository` rate-limits (`gh repo create` warning), retry `gh repo create AaryanSinghChauhan09/SigmaOS-<name> --public --source=... --remote=origin --push` after cooldown, or keep the repo committed locally until pushed.

---

## 3. Implementation & Quality Standards (Missing & Existing Repos)

- **No Demo, No Stub:** Replace scaffold placeholders (`Component`, `ComponentLifecycle`, `tests/integration_test.rs`) with real domain logic (`src/lib.rs`) and CLI (`src/main.rs`).
- **Rust Safety & Licensing:** Enforce `#![forbid(unsafe_code)]`, `#![warn(missing_docs)]`, and `GPL-3.0-or-later` in `Cargo.toml`, `COMPONENT.toml`, and `LICENSE`.
- **Safe Operational Defaults:** Default destructive operations (disk writes, chroot builds, firewall/MAC mutations) to `--dry-run`, support `--json` status output, reject `..` path traversal, and reject floating suites like `stable`/`testing`.
- **SigmaOS Identity Only:** Never emit external distro names or upstream project names in shipped code, `--help`/`--version`, `README.md`, `STATUS.md`, or `wiki/Home.md`.
- **Deterministic AAA Tests:** Write offline unit/integration tests in `tests/` using explicit `// Arrange`, `// Act`, `// Assert` sections covering both happy paths and failure/malformed-input paths.
- **Product Integration & Shipped-Status Honesty:** Prefer consolidating or packaging existing components into `SigmaOS-pkgs`/`SigmaOS-pkgs-deb` and `SigmaOS-ISO` over creating duplicate scaffolds, and always distinguish in docs/wikis between: (1) implemented library API, (2) working standalone CLI, (3) packaged and shipped, (4) enabled by default, (5) maintainer-supported, and (6) physical-hardware tested.

---

## 4. Generating Skills, Docs & Verifying

1. Generate the 4 repo-tailored AI agent skills and update `AGENTS.md` + `STATUS.md`:
   ```sh
   python3 /home/aaryansinghchauhan/sigmaos-work/SigmaOS/scripts/generate_fleet_skills.py SigmaOS-<name>
   ```
2. Generate `AI-AGENT-STATUS.md`:
   ```sh
   python3 /home/aaryansinghchauhan/sigmaos-work/SigmaOS-meta/scripts/generate_agent_status.py --only SigmaOS-<name>
   ```
3. Ensure `README.md`, `CHANGELOG.md`, and `wiki/Home.md` exist and accurately describe implemented features and test counts.
4. Run per-repo verification gates before committing:
   ```sh
   cargo fmt --check
   cargo clippy --offline --all-targets -- -D warnings
   cargo test --offline
   ```
5. Commit on `main`, push `origin main`, and run `make verify` (and `make debian-audit` if Debian/derivative-scoped) in `SigmaOS`.
