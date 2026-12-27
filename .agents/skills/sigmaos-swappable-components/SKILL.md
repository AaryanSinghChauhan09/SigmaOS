---
name: sigmaos-swappable-components
description: Swappable component system for SigmaOS — kernel, init, display, desktop, package-manager, bootloader, window-manager, configuration, and software-packages categories with variant management.
---

# SigmaOS Swappable Components Skill

Use this skill when working with swappable OS components in SigmaOS. This covers
kernel variants, init systems, display servers, desktop environments, window
managers, package managers, bootloaders, configuration/dotfiles, and software
package stacks — all swappable at build/deploy time via `sigma_hub.sh swap`.

## 1. Swap Categories

| Category | Contract | Default Variant | Required | Description |
|----------|----------|-----------------|----------|-------------|
| `kernel` | `kernel-interface` | SigmaOS-kernel | Yes | OS kernel core |
| `init` | `init-interface` | SigmaOS-system | Yes | Process supervision & service management |
| `display` | `display-interface` | SigmaOS-desktop | No | Display server (Wayland/X11) |
| `desktop-environment` | `desktop-interface` | SigmaOS-desktop | No | Full desktop environment |
| `window-manager` | `wm-interface` | SigmaOS-hyprland | No | Window manager |
| `package-manager` | `package-manager-interface` | SigmaOS-packages | Yes | Package install/remove/update |
| `bootloader` | `bootloader-interface` | SigmaOS-grub | Yes | Boot loader |
| `configuration` | `configuration-interface` | SigmaOS-config | No | Config/dotfiles management |
| `software-packages` | `software-package-interface` | SigmaOS-office | No | Application software stack |

## 2. Component Swap Metadata (`COMPONENT.toml`)

Components that participate in swapping must include a `[swap]` section:

```toml
[swap]
category = "kernel"        # swap category name
variant = "SigmaOS-kernel" # currently selected variant
```

Registry entries in `COMPONENTS-ACTIVE.toml` include:

```toml
swap_category = "kernel"
swap_role = "variant"
swap_default = true
```

## 3. Swap Commands

### List variants in a category
```sh
./scripts/sigma_hub.sh swap kernel --swap-list
```

### Preview a swap (dry-run)
```sh
./scripts/sigma_hub.sh swap kernel SigmaOS-kernel-hardened --dry-run
```

### Apply a swap
```sh
./scripts/sigma_hub.sh swap init SigmaOS-systemd --swap-apply
```

### List all categories
```sh
./scripts/sigma_hub.sh swap --help
```

## 4. Swap Rules

- **One variant per category**: Only one variant can be active per swap category at a time.
- **Required categories**: `kernel`, `init`, `package-manager`, `bootloader` must always have a variant selected.
- **Conflicts**: Some variants conflict (e.g., `SigmaOS-kernel-hardened` conflicts with `SigmaOS-kernel-rt`).
- **Requirements**: Some variants require other variants (e.g., `SigmaOS-systemd` requires `bootloader:SigmaOS-systemd-boot`).
- **Default variants**: Each category has a default variant marked in SWAP.toml.
- **Validation**: Swaps check for conflicts and missing requirements before applying.

## 5. Adding a New Swap Variant

1. Add the variant to `SWAP.toml` under the appropriate `[[swap_category]]`
2. Create or update the component's `COMPONENT.toml` with a `[swap]` section
3. Add swap metadata to `COMPONENTS-ACTIVE.toml`
4. Run `./scripts/sigma_hub.sh verify` to validate the registry
5. Run `./scripts/sigma_hub.sh swap <category> --swap-list` to confirm visibility

## 6. AI Agent Guidelines

- Before swapping, always run `--swap-list` to see available variants
- Check conflicts and requirements before applying a swap
- After applying a swap, run `cargo build` and `cargo test` on affected components
- Update `COMPONENTS-ACTIVE.toml` when adding new swap variants
- Run `./scripts/sigma_hub.sh verify` after any swap-related registry change
- Never hardcode variant names in component code — read from `[swap]` section at runtime