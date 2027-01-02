# SigmaOS

SigmaOS is a Linux distribution shipped on two base tracks: an **Arch-based**
edition (stock kernel + official Arch packages, pre-configured
Hyprland desktop) and a **Debian-based** edition (Debian trixie, APT, XFCE
live image, d-i preseed installer). It is not a custom-kernel project.

## Try SigmaOS

- **Arch rolling ISO:** download the latest build from the
  [ISO build workflow](https://github.com/AaryanSinghChauhan09/SigmaOS-ISO/actions/workflows/build-iso.yml)
  or the [SigmaOS download page](https://aaryansinghchauhan09.github.io/Sigma/download.html).
  The Arch image is published as split parts; reassemble and check its
  checksum using the steps in [ISO Build](ISO-Build.md). The GitHub Releases
  page is not the rolling download entry point.
- **Debian trixie ISO:** use the
  [`sigmaos-debian-rolling` release assets](https://github.com/AaryanSinghChauhan09/SigmaOS-ISO/releases/tag/sigmaos-debian-rolling);
  the [Debian live build workflow](https://github.com/AaryanSinghChauhan09/SigmaOS-ISO/actions/workflows/debian-live-build.yml)
  builds and checks that image.
- **Verified (2026-12-30):** Debian unattended install → installed-system boot → first-boot
  `sigmaos-base` install and component smoke check → `apt dist-upgrade` rc=0,
  green on **BIOS+UEFI** in [debian-installer-e2e run 52775096006](https://github.com/AaryanSinghChauhan09/SigmaOS-ISO/actions/runs/52775096006).
  Arch full-install QEMU also passed on both firmwares in
  [installer-e2e run 52516130424](https://github.com/AaryanSinghChauhan09/SigmaOS-ISO/actions/runs/52516130424).
  [Signed Debian overlay runs 53015641196 + 53030437441](https://github.com/AaryanSinghChauhan09/SigmaOS-pkgs-deb/actions/runs/53030437441) published the full 101-package set on amd64 **and** arm64 (arm64 via cross-builds; `sigmaos-base` install verified on arm64 trixie). Signatures verified, and the pinned-snapshot co-install of all 101 packages **passed** on snapshot `20261220T000000Z`.

## Repository map

| Repo | Role |
|------|------|
| [SigmaOS](https://github.com/AaryanSinghChauhan09/SigmaOS) | Fleet connector, templates, hub, and project documentation |
| [SigmaOS-meta](https://github.com/AaryanSinghChauhan09/SigmaOS-meta) | Canonical `COMPONENTS.toml` registry and control-plane tooling |
| [SigmaOS-ISO](https://github.com/AaryanSinghChauhan09/SigmaOS-ISO) | Arch and Debian images, installers, CI checks, and rolling build workflows |
| [SigmaOS-repo](https://github.com/AaryanSinghChauhan09/SigmaOS-repo) · [SigmaOS-pkgs-deb](https://github.com/AaryanSinghChauhan09/SigmaOS-pkgs-deb) | Arch pacman overlay · Debian APT overlay |
| `SigmaOS-*` components | Individually maintained tools, libraries, desktops, themes, and packaging components; registry membership does not imply publication |

Fleet registry: `SigmaOS/COMPONENTS.toml` (4,450 declarations across
4,444 distinct components in the current local registry; each has a generated page in
[Components](Components.md)).
Distro-inspiration roadmaps: [Future Plan — Linux & BSD Parity](Future-Plan-Linux-and-BSD-Parity.md) ·
[LFS & Core Linux / GNU Stack Plan](LFS-Core-Linux-GNU-Stack-Plan.md).

## Documentation

- [Installation](Installation.md) — install paths for both tracks
- [API](API.md) — system-library API surface
- [Architecture](Core-Library-Architecture.md) — module layout & design
- [5-Layer OS Architecture & Repo Mapping](OS-Layer-Architecture-Mapping.md) — `/boot`, `/kernel`, `/lib`, `/user`, `/build` mapping across the SigmaOS fleet
- [SigmaOS 1.0 Product Integration & 90-Day Roadmap](SigmaOS-1.0-Product-Integration-Roadmap.md) — hardware certification, unified installer/recovery, package coherence, and fleet consolidation
- [Fleet Status](Fleet-Status.md) · [Fleet Connector & Control Plane](Fleet-Connector.md) — fleet evidence, repo roles, and current release gates
- [Consolidation Guide](Consolidation-Plan.md) — dated inventory evidence and the safe repository migration process
- [Debian Edition & Packaging Guide](Debian-Edition-And-Packaging-Guide.md) · [Debian Edition Parity Checklist](Debian-Edition-Parity-Checklist.md)
- [Debian & Derivatives Gap Analysis](Debian-And-Derivatives-Gap-Analysis.md) — `audit_debian_derivative_parity.py` (`206/206` passing, `0` failed) & `219/219` checked-out Rust suites passing `cargo test --offline`
- [Mint 27 Parity & Gaps](Mint-27-Parity-And-Gaps.md) · [Pop!_OS Parity & Gaps](Pop-OS-Parity-And-Gaps.md) · [Remaining Work](REMAINING_WORK.md) · [Skills Registry](Skills-Registry.md)
- [ISO Build](ISO-Build.md) — image pipeline
- [Development](Development.md) · [Contributing](Contributing.md) ·
  [Testing](Testing.md) · [Security](Security.md)
- [FAQ](FAQ.md) · [Troubleshooting](Troubleshooting.md) ·
  [Repository Restructuring](Repository-Restructuring.md)

## Status legend

✅ verified end-to-end · 🧪 implemented, unit-tested · 📋 planned.
Per-component truth lives in each repo's `COMPONENT.toml`, `STATUS.md`,
`AGENTS.md`, and generated `AI-AGENT-STATUS.md`.
