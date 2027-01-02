# SigmaOS — Plan to Become a Full-Fledged Operating System Like Debian Linux

> **Date:** 2027-01-02 | **Target:** Production-ready, self-hosting, reproducible, multi-architecture Debian-class Linux distribution (`trixie-sigmaos`).

This plan defines the concrete engineering phases required to close every remaining gap between SigmaOS's current state and a full-fledged, daily-driver Debian Linux distribution.

---

## Phase 1 — Archive, Packaging & Clean-Room QA (`SigmaOS-pkgs-deb`)

**Goal:** Every SigmaOS userland package is built cleanly, policy-checked, reproducible, and upgrade-tested just like Debian `main`.

1. **Debian Policy & Reproducibility Gates (Landed):**
   - `tests/verify-deb-policy.sh`: enforces control fields, `/usr/share/doc/<pkg>/copyright`, compressed changelogs & manpages, and `DEBIAN/conffiles`.
   - `scripts/emit-buildinfo.sh` & `tests/verify-deb-repro.sh`: enforces pinned `SOURCE_DATE_EPOCH` bit-for-bit `.deb` and `.buildinfo` reproducibility.
2. **Automated `piuparts` + DEP-8 `autopkgtest` in CI:**
   - Run `piuparts` (install -> upgrade-from-previous -> remove -> purge) in clean `debian:trixie` chroots on every `.deb` in `tests/components.list`.
   - Require `debian/tests/control` smoke tests (`autopkgtest`) for every binary package before `publish-repo.yml` promotes it to `trixie-sigmaos`.
3. **Offline Master GPG Key Custody & Mirroring:**
   - Complete offline primary-key custody audit, document subkey rotation, enforce `deb822` + `signed-by=` across all targets, and support `SigmaOS-apt-cacher-ng` pull-through mirroring.
4. **Source Package (`.dsc`) & `sbuild` Self-Hosting:**
   - Emit `.dsc` + `.orig.tar.xz` + `.debian.tar.xz` source packages for every component so SigmaOS can rebuild itself from source inside `SigmaOS-sbuild` (`amd64` + `arm64`).

---

## Phase 2 — Installer, Secure Boot, Multi-Arch & Recovery (`SigmaOS-ISO`)

**Goal:** Reliable unattended & guided installation, verified boot, and zero-data-loss recovery across architectures and real hardware.

1. **`arm64` Installer & First-Boot E2E Parity:**
   - Extend `scripts/ci/qemu_debian_install_e2e.sh` from `amd64` BIOS+UEFI to `arm64` UEFI (unattended `d-i` preseed install -> serial boot -> `sigmaos-base` + `installed_component_smoke.sh`).
2. **UEFI Secure Boot (`shim-signed` + MOK):**
   - Complete signed `shim` + `grub-efi-amd64-signed` / `grub-efi-arm64-signed` + kernel/DKMS MOK signing workflow on installed `trixie` systems.
3. **`/home`-Preserving Recovery & Refresh Mode:**
   - Add a dedicated recovery partition option and in-place OS refresh mode in `SigmaOS-live-installer` / `SigmaOS-debian-installer` that reinstalls system packages while preserving `/home` and `/etc` conffiles.
4. **Hardware Enablement & First-Boot Wizard:**
   - Wire `SigmaOS-mint-drivers` (GPU/Wi-Fi/DKMS/firmware) and `SigmaOS-welcome --drivers` into first-boot setup, with `SigmaOS-timeshift` (`90sigmaos-timeshift` `DPkg::Pre-Invoke`) protecting every `apt full-upgrade`.

---

## Phase 3 — Memory-Safe Core Userland & Component Completeness (`SigmaOS-*`)

**Goal:** Eliminate `unsafe` code across userland utilities and resolve every repository's `DEBIAN-GAPS.md` checklist.

1. **100% Safe Rust Userland (`#![forbid(unsafe_code)]`):**
   - Refactor the remaining 15 `libc`-FFI crates (`SigmaOS-chfn`, `SigmaOS-chsh`, `SigmaOS-coresched`, `SigmaOS-cpio`, `SigmaOS-eject`, `SigmaOS-last`, `SigmaOS-logger`, `SigmaOS-namei`, `SigmaOS-setarch`, `SigmaOS-swaplabel`, `SigmaOS-time`, `SigmaOS-unshare`, `SigmaOS-uuidparse`, `SigmaOS-who`, `SigmaOS-write`) to safe `std`/`rustix`/`nix` abstractions (following `SigmaOS-whereis` and `SigmaOS-svnpath`).
2. **Component Packaging & Fleet Consolidation:**
   - Ensure every active component tracked in `DEBIAN-GAPS.md` ships `scripts/build-deb.sh`, `debian/{changelog,copyright}`, `tests/`, and `.github/workflows/ci.yml`, and is registered in `SigmaOS-pkgs-deb/tests/components.list`.
   - Consolidate or archive stub/duplicate registry entries so `audit_debian_derivative_parity.py` reaches `100%` without local-missing skips.

---

## Phase 4 — Security, Init Freedom, Desktop & Hardware Certification

**Goal:** Harden defaults, certify physical hardware, and ensure desktop and server profiles work out of the box.

1. **Mandatory Confinement & Firewalling:**
   - Enable enforced AppArmor profiles (`SigmaOS-apparmor`), `bubblewrap` app sandboxing (`SigmaOS-bubblewrap`), and default-deny `nftables` (`SigmaOS-ufw`) on both live and installed images, verified by `sigmaos-doctor --json`.
2. **Init-Freedom & Declarative Profiles:**
   - Test `policy-rc.d` / `deb-systemd-helper` alongside OpenRC/runit/s6 unit adapters in CI, and integrate `SigmaOS-sys-declare` drift checks with `sigmaos-doctor`.
3. **Physical Hardware & Desktop Polish:**
   - Certify suspend/resume (S3/s2idle), hybrid GPU switching, HiDPI fractional scaling, PipeWire/WirePlumber audio, Bluetooth, printing (CUPS), and `AT-SPI` accessibility across real laptops and desktops.
   - Surface `sigmaos-timeshift` snapshot status and `/var/run/reboot-required` directly in `SigmaOS-mintupdate` / desktop notifications.

---

## Phase 5 — LFS / GNU / Linux Base System Components

Audit of `COMPONENTS.toml` against core Linux From Scratch (LFS) & GNU/Linux base packages:
- **Already Registered (28):** `SigmaOS-mpc`, `SigmaOS-meson`, `SigmaOS-ninja`, `SigmaOS-autoconf`, `SigmaOS-pkgconf`, `SigmaOS-bison`, `SigmaOS-flex`, `SigmaOS-m4`, `SigmaOS-python`, `SigmaOS-perl`, `SigmaOS-gawk`, `SigmaOS-sed`, `SigmaOS-grep`, `SigmaOS-findutils`, `SigmaOS-tar`, `SigmaOS-xz`, `SigmaOS-file`, `SigmaOS-e2fsprogs`, `SigmaOS-kmod`, `SigmaOS-procps-ng`, `SigmaOS-psmisc`, `SigmaOS-shadow`, `SigmaOS-readline`, `SigmaOS-sysvinit`, `SigmaOS-man-db`, `SigmaOS-kbd`, `SigmaOS-vim`, `SigmaOS-iana-etc`.
- **Missing from `COMPONENTS.toml` (19 — scaffold or consolidate):**
  - *Math & Build Toolchain:* `SigmaOS-gmp`, `SigmaOS-mpfr`, `SigmaOS-automake`, `SigmaOS-libtool`, `SigmaOS-tcl`
  - *Text, Compression & Regex:* `SigmaOS-diffutils`, `SigmaOS-bzip2`, `SigmaOS-zstd`, `SigmaOS-lz4`, `SigmaOS-pcre2`
  - *Auth, Capabilities & FS Attributes:* `SigmaOS-libxcrypt`, `SigmaOS-libcap`, `SigmaOS-attr`, `SigmaOS-acl`
  - *TUI, Networking, Init & Logging:* `SigmaOS-ncurses`, `SigmaOS-iproute2`, `SigmaOS-inetutils`, `SigmaOS-lfs-bootscripts`, `SigmaOS-sysklogd`

---

## Release & Verification Gates

- `make -C SigmaOS verify` (`31/31` checks green)
- `SigmaOS/scripts/audit_debian_derivative_parity.py` (`100%` green)
- `SigmaOS-pkgs-deb/tests/verify-deb-policy.sh`, `tests/verify-deb-repro.sh`, `tests/smoke-debs.sh`, `piuparts`, and `autopkgtest`
- `SigmaOS-ISO/scripts/ci/hygiene-checks.sh` & QEMU BIOS/UEFI (`amd64` + `arm64`) E2E suites
