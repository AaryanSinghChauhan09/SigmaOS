# SigmaOS — Open-Source OS Improvement Plan

> **Date:** 2027-01-02 | **Scope:** Fleet-wide architecture, packaging, security, installer, desktop UX, and reliability improvements inspired by leading open-source operating systems.

SigmaOS synthesizes proven mechanisms from multiple open-source OS families while keeping a strict, clean separation between mechanism and policy (`COMPONENT.toml` contracts + `tools-sigmaos.sh` interconnects). This plan captures concrete, verifiable engineering tracks to close remaining gaps and make SigmaOS a production-ready, daily-driver OS.

---

## 1. Debian GNU/Linux — Packaging Rigor, Policy & Reproducibility

**What Debian does best:** Strict binary policy (`lintian`, `DEBIAN/conffiles`, DEP-5 copyright, manpages), clean-room builds (`sbuild`), lifecycle QA (`piuparts`, `autopkgtest` DEP-8), `deb822` + `signed-by=` trust, and reproducible `.buildinfo` verification.

- **Already landed:**
  - `SigmaOS-pkgs-deb/tests/verify-deb-policy.sh` (control fields, DEP-5 `copyright`, compressed changelogs & manpages, `DEBIAN/conffiles`).
  - `SigmaOS-pkgs-deb/scripts/emit-buildinfo.sh` & `tests/verify-deb-repro.sh` (pinned `SOURCE_DATE_EPOCH` bit-for-bit `.deb` + `.buildinfo` verification).
  - `SigmaOS/scripts/generate_debian_gaps_md.py` (`DEBIAN-GAPS.md` across 1,292 local `SigmaOS*` repos).
- **Planned next steps:**
  1. **Automated `piuparts` + `autopkgtest` in CI (`SigmaOS-pkgs-deb`):** Run install -> upgrade-from-previous -> purge `piuparts` and DEP-8 `autopkgtest` suites across all `trixie-sigmaos` `.deb` packages before archive publish.
  2. **Offline Primary-Key Custody & Mirror Trust:** Complete offline master GPG key audit, key-rotation runbook, and `deb822` `signed-by=` enforcement across all ISO and container targets.
  3. **Multi-Arch `arm64` Installer E2E (`SigmaOS-ISO`):** Match `amd64` BIOS+UEFI unattended `d-i` preseed install -> serial boot -> `sigmaos-base` smoke gates on `arm64`.

---

## 2. Arch Linux & CachyOS — Rolling Velocity, Kernel Tuning & Minimalism

**What Arch & CachyOS do best:** Transparent PKGBUILD recipes, fast `pacman`/`libalpm` transactions, `mkinitcpio` Unified Kernel Images (UKI), and latency/throughput-tuned kernels (BORE/EEVDF, `sched-ext`, `ananicy-cpp`, `zram`).

- **Planned next steps:**
  1. **Unified Kernel Images (UKI) & Signed Boot (`SigmaOS-ISO`, `SigmaOS-kernel`):** Standardize UKI generation (`mkinitcpio` / `dracut`) with UEFI Secure Boot `shim-signed` + MOK signing for both Arch and Debian tracks.
  2. **Automated Scheduler & Memory Tuning (`SigmaOS-ananicy-cpp`, `SigmaOS-zram-generator`):** Ship calibrated default profiles for interactive desktop responsiveness and low-RAM pressure handling out of the box.
  3. **Delta & Cache Hygiene (`SigmaOS-paccache`, `SigmaOS-apt-cacher-ng`):** Enable automatic periodic package cache pruning and pull-through proxy support in both ISO builds and installed desktops.

---

## 3. Linux Mint, Ubuntu & Pop!_OS — Ready-to-Use Desktop UX, Snapshots & Recovery

**What Mint, Ubuntu & Pop!_OS do best:** Safe, curated updates (`mintupdate`), automatic pre-upgrade snapshots (`timeshift`), effortless hardware/GPU driver enablement (`mintdrivers`, `system76-power`), and `/home`-preserving OS refresh/recovery.

- **Already landed:**
  - `SigmaOS-timeshift` `pre-upgrade --keep` + `/var/lib/dpkg` backup + `/etc/apt/apt.conf.d/90sigmaos-timeshift` (`DPkg::Pre-Invoke` conffile).
  - `SigmaOS-welcome --tty --drivers` (headless fallback + `sigmaos-mint-drivers plan --dry-run` integration).
  - `SigmaOS-doctor` `deb822`, legacy `trusted.gpg`, `/var/run/reboot-required`, and AppArmor checks.
- **Planned next steps:**
  1. **`/home`-Preserving Refresh & Recovery Partition (`SigmaOS-ISO`, `SigmaOS-live-installer`):** Add a dedicated recovery partition option and in-place OS refresh mode that repairs system files while keeping `/home` and user configs intact.
  2. **Physical Hardware Certification Matrix:** Certify suspend/resume (S3/s2idle), hybrid GPU switching, HiDPI fractional scaling, PipeWire/Bluetooth audio, and Wi-Fi power management on physical laptops/desktops beyond QEMU.
  3. **GUI Software & Update Center Cohesion (`SigmaOS-mintinstall`, `SigmaOS-mintupdate`):** Surface `sigmaos-timeshift` snapshot status and `reboot-required` indicators directly in the desktop update flow.

---

## 4. NixOS, Fedora Silverblue & openSUSE MicroOS — Declarative & Atomic Reliability

**What NixOS, Silverblue & MicroOS do best:** Declarative system configuration, generational rollback, immutable/atomic root updates, and transactional health checks on first boot.

- **Planned next steps:**
  1. **Declarative System Profile Bridge (`SigmaOS-sys-declare`, `SigmaOS-nixos-configuration`):** Compile a single declarative TOML/Nix-style system manifest into repeatable `apt`/`pacman` package sets, systemd units, sysctls, and firewall rules with drift detection (`sigmaos-doctor`).
  2. **Boot-Success Verification & Auto-Rollback (`SigmaOS-ab-boot`, `SigmaOS-fallback-boot`):** Pair `ab-boot` / `timeshift` pre-upgrade snapshots with a post-boot health check (`systemd` / `sigmaos-doctor --json`) that automatically rolls back failed kernel or display-manager upgrades.

---

## 5. OpenBSD, FreeBSD, Tails & Qubes OS — Memory Safety, Sandboxing & Least Privilege

**What BSD & security-focused distros do best:** Zero-trust defaults (`pf`/`nftables` default-deny), `pledge`/`unveil`-style syscall/filesystem restriction, memory-safe userland, and compartmentalized app execution.

- **Already landed:**
  - Enforced `#![forbid(unsafe_code)]` across 17 userland Rust crates (including `SigmaOS-whereis` and `SigmaOS-svnpath` refactored off `libc` FFI).
- **Planned next steps:**
  1. **100% Safe Rust Userland:** Refactor the remaining 15 `libc`-FFI crates (`SigmaOS-chfn`, `SigmaOS-chsh`, `SigmaOS-coresched`, `SigmaOS-cpio`, `SigmaOS-eject`, `SigmaOS-last`, `SigmaOS-logger`, `SigmaOS-namei`, `SigmaOS-setarch`, `SigmaOS-swaplabel`, `SigmaOS-time`, `SigmaOS-unshare`, `SigmaOS-uuidparse`, `SigmaOS-who`, `SigmaOS-write`) to safe `std`/`rustix`/`nix` abstractions and enforce `#![forbid(unsafe_code)]`.
  2. **Default-On AppArmor + `bubblewrap` App Sandboxing (`SigmaOS-apparmor`, `SigmaOS-bubblewrap`):** Enforce AppArmor profiles for network-facing services and browsers, and wrap untrusted desktop apps in `bubblewrap` namespaces by default.
  3. **Init-Freedom CI Matrix (`SigmaOS-deb-systemd-helper`, `SigmaOS-openrc`, `SigmaOS-runit`, `SigmaOS-s6`):** Test `policy-rc.d` and non-systemd service supervision contracts in CI.

---

## 6. Foundational Upstream Stack Tracks

- **Kernel, Boot & Firmware (`Linux Kernel`, `GRUB`, `coreboot`, `OpenFirmware`):** Standardize Unified Kernel Images (UKI) + `shim-signed` UEFI Secure Boot, coreboot/OpenFirmware devicetree/ACPI validation, and atomic A/B boot-slot rollback (`SigmaOS-ab-boot`, `SigmaOS-grub`, `SigmaOS-kernel`).
- **Toolchain, Build & VCS (`GCC`, `LLVM/Clang`, `GNU Binutils`, `GNU Make`, `Git`, `Rust`):** Enforce `#![forbid(unsafe_code)]` across userland Rust, `SOURCE_DATE_EPOCH` deterministic builds (`SigmaOS-pkgs-deb/scripts/emit-buildinfo.sh`), and sanitizer/clippy `-D warnings` CI gates.
- **Core Userspace & IPC (`glibc`, `D-Bus`, `systemd`, `GNU Coreutils`, `util-linux`, `GNU Bash`):** Full POSIX/GNU streaming CLI parity (`SIGPIPE`/`EPIPE`, `LC_ALL`, `--`), typed D-Bus service contracts, systemd socket/watchdog readiness, and `policy-rc.d` multi-init adapters.
- **Auth & Cryptography (`sudo`, `PAM`, `OpenSSL`, `GnuTLS`, `OpenSSH`):** PAM/capability-scoped privilege escalation, TLS 1.3 + `signed-by=` APT keyring custody, zeroized key handling, and hardened OpenSSH/live-credential defaults.
- **Networking & Compression (`NetworkManager`, `systemd-networkd`, `nftables`, `iptables`, `WireGuard`, `cURL`, `zlib`):** Default-deny `nftables` rulesets, WireGuard/NetworkManager declarative profiles, bounded HTTP/TLS client timeouts, and zlib decompression-bomb guards.
- **Graphics, Audio & UI (`Mesa3D`, `Wayland`, `X.Org Server`, `PipeWire`, `PulseAudio`, `GTK`, `Qt`):** Wayland-first compositor/DRM hotplug + XWayland fallback, low-latency PipeWire/WirePlumber audio routing, HiDPI fractional scaling, and GTK/Qt theme + `AT-SPI` accessibility parity.

---

## 7. Verification & Release Gates

Every track above gates on:
- `make -C SigmaOS verify` (`31/31` connector/registry/doctor checks green)
- `SigmaOS-pkgs-deb/tests/verify-deb-policy.sh` & `tests/verify-deb-repro.sh`
- `SigmaOS-ISO/scripts/ci/hygiene-checks.sh` & QEMU BIOS/UEFI (`amd64` + `arm64`) E2E suites
- Per-crate `cargo fmt --all -- --check && cargo clippy --all-targets --all-features -- -D warnings && cargo test --offline`
