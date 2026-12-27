---
name: sigmaos-distro-parity-and-swapping
description: Swappable OS stack architecture, NixOS-like declarative config, Omarchy UX parity, and multi-distro Linux/BSD fallback standards for SigmaOS.
---

# SigmaOS Distro Parity & Swappable Stack Architecture

## 1. Swappable Component Architecture
Design SigmaOS subsystems so users and integrators can swap implementations cleanly via `COMPONENT.toml` contracts and `tools-sigmaos.sh` interconnects:
- **Kernel**: Stock Arch/Linux kernel, hardened, LTS, or BSD-track kernels.
- **Init System**: systemd, OpenRC, runit, s6.
- **Display Server & DE/WM**: Wayland (Hyprland, Sway, River) or X11 / Deskland.
- **Package Managers**: `pacman` / `sigmaos-pm`, declarative NixOS-like manifests, `apt`/`dnf`/`zypper` fallback bridges.
- **Bootloaders & Recovery**: GRUB, systemd-boot, Limine, Btrfs snapshot rollback (`sigmaos-snapshot`).
- **Configuration & Dotfiles**: Declarative system configuration (`SigmaOS-declarative-operating-system-configuration`, `SigmaOS-nixos-configuration`) and Omarchy-style `.theme` / menu / bar / overlay parity.

## 2. Multi-Distro Fallback & Competitor Parity Matrix
Maintain compatibility/fallback layers and feature parity against:
- **Rolling & Declarative**: Arch Linux, Omarchy Linux, NixOS.
- **Stable Enterprise & Desktop**: Debian, Linux Mint, Ubuntu, openSUSE Slowroll, Red Hat Enterprise Linux (RHEL), Rocky Linux.
- **BSD Family Roadmap**: FreeBSD, OpenBSD, DragonFlyBSD, GhostBSD, HardenedBSD, MidnightBSD, NomadBSD.

## 3. Quota & New Component Policy
- Consolidate duplicate/overlapping repos before creating new ones.
- If GitHub repo creation quota is reached, document the missing component in the consolidated future plan (Linux & BSD roadmap) in `SigmaOS.wiki.git` and stage implementations in existing canonical fleet repos.

## 4. Debian-Derived Swapping Practices

- **`update-alternatives` mechanics:** every swappable component must register a priority-ordered alternative so `sigmaos-pm`/hub can select, symlink, and roll back implementations deterministically.
- **Diversion model:** when a component shadows a system path, use explicit diversion/overlay rules rather than silent file replacement — preserve the admin's original and record the mapping.
- **Essential/required semantics:** mark components that the system cannot boot without; the installer and rollback paths must treat them as non-removable.
- **Conffile preservation:** configuration owned by the user survives package/component swaps — merge new defaults, never clobber.
- **Pin-before-swap:** record the active implementation + version before switching; every swap must be reversible in one step (dpkg `--force` downgrade analog).
