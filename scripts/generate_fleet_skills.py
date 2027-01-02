#!/usr/bin/env python3
"""Generate per-repository AI agent maintenance skills, AGENTS.md links, and missing STATUS.md.

This script inspects each SigmaOS-* repository in the fleet root, records only
observable facts (manifest, source files, tests, safety guards, git state),
maps the component to its OS domain's engineering rules and competitor parity
benchmarks, and writes:
  - .agents/skills/<repo-lowercase>-maintenance/SKILL.md (preserving existing custom skills)
  - AGENTS.md skill-reading directive (if not already present)
  - STATUS.md (if missing)

Usage:
  python3 scripts/generate_fleet_skills.py [--dry-run] [--limit N] [repo ...]
"""

from __future__ import annotations

import argparse
import datetime as dt
import re
import subprocess
import sys
import tomllib
from dataclasses import dataclass
from pathlib import Path

TODAY = dt.date.today().isoformat()


@dataclass(frozen=True)
class DomainSpec:
    name: str
    benchmarks: str
    rules: tuple[str, ...]
    gaps_checklist: tuple[str, ...]


DOMAINS: dict[str, DomainSpec] = {
    "kernel_boot": DomainSpec(
        name="Kernel, Bootloader & Hardware Abstraction",
        benchmarks="Arch/Linux LTS & hardened kernels, FreeBSD/OpenBSD kernel isolation, Redox/seL4 capability microkernel & Tock capsule patterns, systemd-boot/GRUB/Limine/coreboot/OpenFirmware, kmod/e2fsprogs.",
        rules=(
            "Enforce strict memory discipline, deterministic error handling, and explicit hardware/ABI boundaries.",
            "Keep kernel/boot configuration declarative and swappable across Linux LTS/hardened and BSD-track targets.",
            "Validate boot parameters, partition UUIDs, and firmware paths fail-fast before mutating boot state.",
            "Never hardcode host-specific device paths or weaken Secure Boot / signature verification defaults.",
        ),
        gaps_checklist=(
            "Verify swappable kernel/bootloader contract in `COMPONENT.toml` and `tools-sigmaos.sh`.",
            "Add deterministic parser/config validation tests (including malformed boot entries and failure paths).",
            "Document hardware/QEMU boot verification evidence in `STATUS.md` and `wiki/`.",
        ),
    ),
    "init_services": DomainSpec(
        name="Init System & Service Supervision",
        benchmarks="Devuan init-freedom, systemd unit/socket activation, OpenRC dependency graphs, runit/s6 lightweight supervision, FreeBSD rc.d.",
        rules=(
            "Separate mechanism (process supervision, socket activation) from policy (service enablement, targets) without hardcoding PID-1 assumptions.",
            "Avoid deadlocks and priority inversion in dependency startup; fail fast on cyclic or missing service units.",
            "Enforce least-privilege service execution, clean signal/exit-code handling, and structured logging.",
            "Maintain swappable init unit parity across systemd, OpenRC, runit, and s6.",
        ),
        gaps_checklist=(
            "Ensure unit/service lifecycle transitions are covered by isolated AAA tests.",
            "Verify dependency ordering and cyclic-graph rejection tests pass.",
            "Document swappable init integration in `STATUS.md` and `wiki/`.",
        ),
    ),
    "package_mgmt": DomainSpec(
        name="Package Management & Distro Parity",
        benchmarks="Arch pacman/libalpm + AUR, Debian trixie dpkg/apt/deb822/sbuild/lintian/piuparts/autopkgtest, LMDE/Mint apt-mint, NixOS declarative manifests, Fedora dnf, openSUSE zypper, FreeBSD pkg.",
        rules=(
            "Validate package names, versions, architectures, and archive paths; reject `/` or `..` path traversal and untrusted symlinks.",
            "Pin named suites (`trixie`, never floating `stable`), use `deb822` `.sources` with `signed-by=` keyrings (never `apt-key`), and record `SOURCE_DATE_EPOCH`.",
            "Never bypass cryptographic signature or checksum verification by default; fail closed on malformed manifests or bad hashes.",
            "Use atomic temp-file + fsync + rename for package database and state mutations with RAII rollback on error.",
            "Preserve `sigmaos-pm` dispatcher compatibility and fallback bridges across Arch/Debian/Mint/RHEL/SUSE/Nix/BSD.",
        ),
        gaps_checklist=(
            "Verify lockfile/manifest/`deb822` parsing, checksum validation, and failure-path tests.",
            "Maintain CLI flag parity (`--dry-run`, `--arch`, `--json`, `-h/--help`).",
            "Keep `COMPONENT.toml` `[contract]` `provides`/`depends_on` synced with `SigmaOS/COMPONENTS.toml`.",
        ),
    ),
    "security_auth": DomainSpec(
        name="Security, Sandboxing & Identity",
        benchmarks="Tails/Parrot ephemeral live hardening, Kali isolated tooling, Linux Landlock/seccomp, AppArmor/SELinux, OpenBSD pledge/unveil, FreeBSD Capsicum, KeePassXC/PAM.",
        rules=(
            "Zero hardcoded secrets, tokens, or default passwords; hold ephemeral live credentials in volatile `/run` and never copy live credentials to installed targets.",
            "Enforce `0700` config directories and `0600` secret/state files on Unix; reject symlinks on sensitive reads/writes.",
            "Fail closed on authentication, permission, TLS/crypto, or policy parsing errors; default to `nftables`/`ufw` inbound deny.",
            "Sanitize all untrusted inputs and redact secrets from logs and error messages.",
            "Ship debug/verbose modes opt-in only — production defaults have debugging disabled and no debug endpoints exposed.",
            "Scope credentials for personal databases and cloud storage to the minimum required resource; never embed account-wide or wildcard keys.",
            "Validate and fail closed on credential-bearing inputs; never log or echo secrets, tokens, or connection strings.",
        ),
        gaps_checklist=(
            "Add deterministic negative tests for unauthorized access, malformed tokens, and symlink rejection.",
            "Audit dependencies and GitHub Actions for supply-chain pinning.",
            "Document threat model and security defaults in `wiki/`.",
        ),
    ),
    "network_ipc": DomainSpec(
        name="Networking, IPC & Protocols",
        benchmarks="NetworkManager, systemd-networkd, iproute2, OpenBSD pf, WireGuard, Redox scheme IPC, D-Bus.",
        rules=(
            "Bound all buffers, timeouts, and retry backoffs; never block event loops on unbounded I/O.",
            "Validate hostnames, IPv4/IPv6 literals, ports, and URLs strictly before socket or config operations.",
            "Use explicit typed errors and structured diagnostics without leaking credentials in connection strings.",
            "Ensure protocol parsers handle truncated, malformed, and adversarial payloads safely.",
        ),
        gaps_checklist=(
            "Cover protocol/config parsing and timeout/malformed-packet failure paths with offline unit tests.",
            "Verify `--json` status output and deterministic exit codes.",
            "Document swappable network/firewall backend contracts.",
        ),
    ),
    "storage_fs": DomainSpec(
        name="Storage, Filesystems & Snapshots",
        benchmarks="Btrfs/ZFS snapshots, Snapper/Timeshift, Nix store immutability, Linux VFS/io_uring.",
        rules=(
            "Use atomic writes (temp file + sync + rename) and transactional rollback for metadata/snapshot operations.",
            "Guard against path traversal, symlink races, and partial-write corruption.",
            "Validate mount points, filesystem types, and free-space/quota preconditions fail-fast.",
            "Support dry-run inspection before destructive disk or snapshot operations.",
        ),
        gaps_checklist=(
            "Add AAA tests for snapshot metadata, rollback recovery, and corrupt-state handling.",
            "Verify integration with `90-sigmaos-snapshot.hook` and bootloader recovery entries.",
        ),
    ),
    "desktop_ui": DomainSpec(
        name="Desktop Environment, Wayland, Display & Theming",
        benchmarks="Omarchy Hyprland UX, Sway/River, KDE Plasma, Linux Mint Cinnamon, GTK/Qt/Kvantum theming, greetd/SDDM.",
        rules=(
            "Keep themes, keybindings, bars, and menus declarative and swappable without hardcoding user home paths.",
            "Separate compositor/window-manager policy from rendering/IPC mechanism.",
            "Ensure accessible defaults, keyboard-first navigation, and clean HiDPI/multi-monitor handling.",
            "Avoid external network/CDN fetches for fonts, icons, or theme assets.",
        ),
        gaps_checklist=(
            "Verify config schema validation and theme-swap dry-run tests.",
            "Ensure GTK/Qt/icon/font/cursor parity across SigmaOS distro personas.",
        ),
    ),
    "web_suite": DomainSpec(
        name="Offline-First Web Suite (Office, BI, Craft, Data, Apps)",
        benchmarks="Offline-first PWAs (LibreOffice/OnlyOffice/Diagrams/Grafana/DuckDB/Blender/Wine/Bottles parity).",
        rules=(
            "100% offline-first and zero-CDN: embed all HTML/CSS/JS/SVG/WASM assets locally; never fetch external CDNs or fonts.",
            "Include `manifest.webmanifest`, cache-first `sw.js`, debounced local persistence, and JSON backup/restore.",
            "Never use unsafe `innerHTML` with untrusted input; enforce `X-Content-Type-Options: nosniff` and strict CSP.",
            "Provide unified Command Palette (`Ctrl+K`), Light/Dark theme, and print-to-PDF stylesheets.",
        ),
        gaps_checklist=(
            "Verify offline asset bundling and zero external URL references in shipped UI.",
            "Add automated tests for state persistence, export/import, and server/API validation.",
        ),
    ),
    "containers_virt": DomainSpec(
        name="Virtualization, Containers & App Environments",
        benchmarks="Docker/Podman OCI, QEMU/KVM, Wine/Proton/Bottles, WASI/Wasmtime sandboxing, FreeBSD jails.",
        rules=(
            "Enforce unprivileged execution, namespace/cgroup isolation, and least-privilege capability dropping by default.",
            "Validate image/manifest digests and mount paths; reject host-root bind mounts unless explicitly requested.",
            "Ensure deterministic cleanup of temporary namespaces, sockets, and overlay mounts on failure.",
        ),
        gaps_checklist=(
            "Add unit/integration tests for manifest validation, sandbox flags, and error-path cleanup.",
            "Document OCI/VM/Wine bridge compatibility in `wiki/`.",
        ),
    ),
    "iso_installer": DomainSpec(
        name="Live Image, Installer, Preseed & First-Run Polish",
        benchmarks="Debian debian-installer/live-build/mmdebstrap, LMDE/Linux Mint welcome/mintstick/mintlocale, Ubuntu/Pop!_OS HWE & PipeWire, Tails ephemeral /run credentials, MX Linux live persistence.",
        rules=(
            "Pin named suites (`trixie`, never floating `stable`), record `SOURCE_DATE_EPOCH`, and validate image contents offline before ISO assembly.",
            "Default destructive disk/partition/flash operations to `--dry-run`; require explicit confirmation (`--destructive --confirm-disk DEV`).",
            "Support UEFI + BIOS dual-mode boot, LUKS2 encryption, and declarative unattended preseed (`PreseedConfig`) without copying live credentials to installed targets.",
            "Hold per-boot live credentials in volatile `/run` only, disable SSH password auth, and ship PipeWire + WirePlumber audio defaults.",
        ),
        gaps_checklist=(
            "Verify `--dry-run`, `--json`, and preseed/partition validation tests (including malformed inputs).",
            "Confirm `make debian-audit` and `SigmaOS-ISO` hygiene checks pass.",
            "Document QEMU UEFI/BIOS boot-to-install verification evidence in `STATUS.md` and `wiki/`.",
        ),
    ),
    "cli_devtools": DomainSpec(
        name="CLI Utilities, Coreutils, Developer Tools & Libraries",
        benchmarks="GNU/BSD coreutils, GNU Coding Standards (gcc/binutils/make/gettext/diffutils/findutils/gawk/sed/grep/tar/autotools/bison/flex/m4), LLVM/Clang, Meson/Ninja/pkgconf, zlib/zstd/lz4/bzip2/pcre2/file, ripgrep/fd, git/Jujutsu, POSIX/SUSv4.",
        rules=(
            "Follow GNU/POSIX CLI conventions: `-h`/`--help` and `-V`/`--version` print to stdout and exit 0, `--` ends options, `-` reads stdin, and usage errors exit 2 on stderr.",
            "Provide fast startup, deterministic exit codes, clean stdin/stdout/stderr separation, `SIGPIPE`/locale awareness, and `--json` output where applicable.",
            "Stream large inputs incrementally without unbounded memory allocation.",
            "Keep library logic (`src/lib.rs`) decoupled from CLI argument parsing (`src/main.rs`).",
            "Test valid flags, invalid arguments, stdin/stdout pipes, and non-zero failure paths using AAA + FIRST.",
        ),
        gaps_checklist=(
            "Ensure `tests/` CLI integration tests cover `--help`, invalid flags, and edge cases.",
            "Keep `README.md`, `STATUS.md`, and `wiki/` aligned with implemented flags only.",
        ),
    ),
}


def _kw(text: str, keys: tuple) -> bool:
    def _match(k: str) -> bool:
        tail = "" if k.endswith("-") else r"(?![a-z0-9])"
        return re.search(r"(?<![a-z0-9])" + re.escape(k) + tail, text) is not None

    return any(_match(k) for k in keys)


def classify_domain(name: str, category: str, desc: str) -> DomainSpec:
    text = f"{name} {category} {desc}".lower()
    if _kw(text, ("iso", "installer", "preseed", "live-build", "mmdebstrap", "debootstrap", "calamares", "welcome", "mintstick", "mintlocale", "mint-drivers")):
        return DOMAINS["iso_installer"]
    if _kw(text, ("kernel", "boot", "grub", "refind", "limine", "initramfs", "mkinitcpio", "dracut", "acpi", "ucode", "firmware", "driver", "udev", "coreboot", "openfirmware", "kbd", "kmod", "bootscripts")):
        return DOMAINS["kernel_boot"]
    if _kw(text, ("apt", "dpkg", "pacman", "dnf", "zypper", "xbps", "emerge", "pkgsrc", "aur", "yay", "paru", "pkg", "rpm", "flatpak", "ostree", "package")):
        return DOMAINS["package_mgmt"]
    if _kw(text, ("init", "systemd", "openrc", "runit", "s6", "sysvinit", "daemon", "service", "cron", "timer")):
        return DOMAINS["init_services"]
    if _kw(text, ("security", "auth", "pam", "polkit", "keyring", "gpg", "ssh", "sudo", "shadow", "libxcrypt", "libcap", "openssl", "gnutls", "selinux", "apparmor", "secret", "crypt", "keepass", "firewall", "nftables", "iptables", "ufw", "pf-", "sandbox", "seccomp", "landlock", "firejail", "bubblewrap")):
        return DOMAINS["security_auth"]
    if _kw(text, ("office", "betteroffice", "genoffice", "ilovepdf", "craft", "bi-", "analytics", "notebook", "jupyter", "duckdb", "superset", "metabase", "grafana", "pwa", "web-suite", "browser", "email")):
        return DOMAINS["web_suite"]
    if _kw(text, ("network", "networkmanager", "systemd-networkd", "inetutils", "iproute2", "dhcp", "dns", "wifi", "bluetooth", "http", "curl", "tls", "vpn", "wireguard", "socket", "ipc", "dbus")):
        return DOMAINS["network_ipc"]
    if _kw(text, ("btrfs", "zfs", "e2fsprogs", "attr", "acl", "snapshot", "timeshift", "snapper", "storage", "disk", "fs", "mount", "lvm", "raid", "rsync", "backup")):
        return DOMAINS["storage_fs"]
    if _kw(text, ("desktop", "hyprland", "sway", "river", "wayland", "x11", "xorg", "mesa", "pipewire", "pulseaudio", "theme", "waybar", "greetd", "sddm", "plymouth", "font", "icon", "cursor", "gtk", "qt", "kvantum", "display", "ui")):
        return DOMAINS["desktop_ui"]
    if _kw(text, ("docker", "podman", "container", "qemu", "kvm", "vm", "wine", "proton", "bottles", "virtual", "wasm", "wasi", "sandbox")):
        return DOMAINS["containers_virt"]
    return DOMAINS["cli_devtools"]


def count_code_metrics(repo: Path) -> tuple[str, int, int, int, bool]:
    """Return (language_label, src_files, loc, test_files, has_forbid_unsafe)."""
    rs_files = list((repo / "src").rglob("*.rs")) if (repo / "src").is_dir() else []
    sh_files = [p for p in repo.rglob("*.sh") if ".git" not in p.parts and "target" not in p.parts]
    py_files = [p for p in repo.rglob("*.py") if ".git" not in p.parts and "target" not in p.parts]

    if rs_files or (repo / "Cargo.toml").is_file():
        lang = "Rust"
        files = rs_files
    elif py_files:
        lang = "Python"
        files = py_files
    elif sh_files:
        lang = "Shell"
        files = sh_files
    else:
        lang = "Config / Docs"
        files = []

    loc = 0
    forbid_unsafe = False
    for f in files:
        try:
            text = f.read_text(encoding="utf-8", errors="ignore")
        except OSError:
            continue
        loc += sum(1 for line in text.splitlines() if line.strip())
        if "forbid(unsafe_code)" in text:
            forbid_unsafe = True

    test_files = 0
    if (repo / "tests").is_dir():
        test_files = sum(1 for p in (repo / "tests").rglob("*") if p.is_file())
    return lang, len(files), loc, test_files, forbid_unsafe


def load_component_meta(repo: Path) -> dict:
    comp_path = repo / "COMPONENT.toml"
    if not comp_path.is_file():
        return {}
    try:
        return tomllib.loads(comp_path.read_text(encoding="utf-8"))
    except Exception:
        return {}


def as_dict(val: object) -> dict:
    return val if isinstance(val, dict) else {}


def as_list(val: object) -> list:
    return val if isinstance(val, list) else ([val] if isinstance(val, str) and val else [])


def verification_commands(lang: str) -> str:
    if lang == "Rust":
        return """```sh
cargo fmt --all -- --check
cargo clippy --all-targets --all-features -- -D warnings
cargo build
cargo test
```"""
    if lang == "Shell":
        return """```sh
bash -n *.sh 2>/dev/null || true
```"""
    if lang == "Python":
        return """```sh
python3 -m py_compile *.py
```"""
    return """```sh
bash -n tools-sigmaos.sh 2>/dev/null || true
```"""


DEBIAN_MINT_DOMAIN_RULES: dict[str, tuple[str, str, str]] = {
    "Kernel, Bootloader & Hardware Abstraction": (
        "Debian `linux-image` / `initramfs-tools` / GRUB2 `trixie` packaging & `usrmerge` layout",
        "Arch `mkinitcpio`/UKI, CachyOS BORE/LTO scheduler tuning, Mint `mintdrivers`, Pop!_OS `kernelstub`/`system76-power`, and Gentoo `dist-kernel`",
        "Validate partition UUIDs, kernel cmdlines, and initramfs hooks fail-fast; support swappable boot entries and power/GPU/scheduler profiles.",
    ),
    "Init System & Service Supervision": (
        "Debian `systemd` / `sysvinit` / Devuan `openrc`/`runit` unit separation and `policy-rc.d` discipline",
        "Linux Mint desktop session service readiness, non-blocking startup, and clear service diagnostics",
        "Keep unit mechanism separate from policy; avoid PID-1 lock-in and test cyclic dependency rejection.",
    ),
    "Package Management & Distro Parity": (
        "Debian `trixie` `dpkg`, `apt` 3.0 EDSP, `deb822` `.sources` with `signed-by=`, `sbuild`, `piuparts`, `autopkgtest`, and `SOURCE_DATE_EPOCH`",
        "Arch `pacman`/`libalpm`, Mint `mintupdate`/`apt-mint`, Fedora `dnf5`/`rpm-ostree`, Gentoo `portage`/`USE` flags, and CachyOS `x86-64-v3` repo tuning",
        "Never use `apt-key` or floating `stable`; reject path traversal (`..`), enforce checksum/signature verification, and use atomic state updates.",
    ),
    "Security, Sandboxing & Identity": (
        "Debian Hardening (`-fPIE`, `_FORTIFY_SOURCE=3`, AppArmor/Landlock) and Tails/Parrot ephemeral `/run` live hardening",
        "Fedora SELinux enforcing, Kali forensic/audit isolation (`kali-tweaks`, non-root capture), Qubes `qrexec`, and Mint `ufw` defaults",
        "Enforce `0700`/`0600` secret file modes, zero hardcoded credentials, opt-in debug modes, and fail-closed auth.",
    ),
    "Networking, IPC & Protocols": (
        "Debian `NetworkManager` / `systemd-networkd` / `iproute2` / `nftables` clean separation",
        "Linux Mint zero-config Wi-Fi/Bluetooth tray UX and Kali unprivileged/bounded packet-capture & network-audit diagnostics",
        "Bound timeouts and buffers; validate IPv4/IPv6/URLs strictly and redact credentials from logs.",
    ),
    "Storage, Filesystems & Snapshots": (
        "Debian `btrfs-progs` / `e2fsprogs` / `cryptsetup` LUKS2 FHS & initramfs integration",
        "Linux Mint `timeshift` Btrfs/rsync pre-upgrade snapshot policy and `mintstick` safe USB flashing",
        "Default destructive disk operations to `--dry-run`; use temp-file + fsync + rename for metadata.",
    ),
    "Desktop Environment, Wayland, Display & Theming": (
        "Debian Desktop Tasks (`tasksel`), XDG Base Directory compliance, and PipeWire + WirePlumber audio",
        "Mint Cinnamon/XApp, Pop!_OS `COSMIC`/`pop-shell`/`hidpi-daemon`, elementary Pantheon HIG, and Bodhi `Moksha`/low-RAM ergonomics",
        "Keep themes/keybindings declarative and swappable; bundle assets offline without external CDNs.",
    ),
    "Offline-First Web Suite (Office, BI, Craft, Data, Apps)": (
        "Debian DFSG-free offline packaging (`reproducible-builds`) and strict local MIME/CSP handling",
        "Linux Mint `webapp-manager` isolated web-app sandboxing and consistent desktop launcher integration",
        "Ship 100% offline-first HTML/CSS/JS/WASM with `manifest.webmanifest`, `sw.js`, and zero external CDN fetches.",
    ),
    "Virtualization, Containers & App Environments": (
        "Debian unprivileged user namespaces, `qemu-system`/`libvirt`, and OCI container isolation",
        "Qubes OS compartment/disposable-VM isolation (`sys-net`/`sys-firewall`/`qrexec`), Fedora Toolbox/Podman, and Mint sandboxed app-runner ergonomics",
        "Drop capabilities by default, validate image digests/paths, and clean up overlay/namespace state on failure.",
    ),
    "Live Image, Installer, Preseed & First-Run Polish": (
        "Debian `live-build`, `mmdebstrap`, `debian-installer` `preseed.cfg`, and `trixie` suite pinning",
        "Mint `live-installer`/`mintstick`, Pop!_OS `popsicle`/recovery refresh, Bodhi minimal low-RAM, and Kali read-only forensic boot",
        "Pin `trixie`, hold live credentials only in volatile `/run`, support UEFI+BIOS dual boot, and default disk writes to `--dry-run`.",
    ),
    "CLI Utilities, Coreutils, Developer Tools & Libraries": (
        "Debian `coreutils` / `util-linux` / `debianutils` and GNU (`gitGNU`) `binutils`/`gcc`/`gdb`/`make`/`autotools` POSIX/SUSv4 flag, exit-code, and manpage discipline",
        "Linux Mint clear human-readable diagnostics, `--help`/`--json` consistency, and safe defaults",
        "Stream large inputs with bounded memory, decouple `lib.rs` from `main.rs`, and test invalid flags/pipes.",
    ),
}


def render_skill(repo: Path, meta: dict, domain: DomainSpec, metrics: tuple[str, int, int, int, bool]) -> tuple[str, str]:
    name = repo.name
    skill_name = f"{name.lower()}-maintenance"
    comp = as_dict(meta.get("component"))
    cmeta = as_dict(comp.get("metadata"))
    contract = as_dict(meta.get("contract"))
    raw_maturity = meta.get("maturity")
    maturity = as_dict(raw_maturity)

    desc = comp.get("description") or f"Maintain {name} implementation, tests, security, and SigmaOS fleet parity."
    version = comp.get("version", "0.1.0")
    category = cmeta.get("category") or comp.get("kind") or "system"
    mat_status = maturity.get("status", raw_maturity if isinstance(raw_maturity, str) else "Unspecified")
    test_ev = maturity.get("test_evidence", "See STATUS.md and local cargo/shell checks")
    next_ms = maturity.get("next_milestone", "Maintain test parity and close open competitor gaps")
    provides = as_list(contract.get("provides"))
    depends_on = as_list(contract.get("depends_on"))

    lang, src_count, loc, test_count, forbid_unsafe = metrics
    checks = verification_commands(lang)

    src_list = []
    if (repo / "src").is_dir():
        src_list = sorted(str(p.relative_to(repo)) for p in (repo / "src").rglob("*") if p.is_file())[:12]

    lines = [
        "---",
        f"name: {skill_name}",
        f"description: Maintain {name} ({category}): {desc}",
        "---",
        "",
        f"# {name} Maintenance & Parity Skill",
        "",
        f"Use this skill whenever modifying `{name}` code, manifests, tests, or documentation.",
        "",
        "## 1. Current Component Status (Observed)",
        "",
        f"- **Component:** `{name}` · **Version:** `{version}` · **Category:** `{category}` · **Maturity:** `{mat_status}`",
        f"- **Primary Language:** `{lang}` · **Source Files:** {src_count} ({loc} non-empty LOC) · **Dedicated Test Files:** {test_count}",
        f"- **Rust Safety Guard (`#![forbid(unsafe_code)]`):** {'Yes' if forbid_unsafe else ('N/A' if lang != 'Rust' else 'Missing — enforce in crate root')}",
        f"- **Provides:** {', '.join(f'`{x}`' for x in provides) if provides else 'None declared'}",
        f"- **Depends On:** {', '.join(f'`{x}`' for x in depends_on) if depends_on else 'None declared'}",
        f"- **Test Evidence:** {test_ev}",
        f"- **Next Milestone:** {next_ms}",
        "",
        "## 2. Source of Truth",
        "",
        "- `COMPONENT.toml`: component contract (`provides`, `depends_on`), version, and maturity.",
        "- `STATUS.md` & `wiki/`: current working status, connections, and dated roadmap.",
        "- `wiki/Development-Plan.md`: per-component phased roadmap and open-source OS parity targets.",
        "- `tools-sigmaos.sh`: fleet interconnect hook.",
    ]
    if src_list:
        lines.append(f"- Key source files: {', '.join(f'`{s}`' for s in src_list)}")

    lines += [
        "",
        f"## 3. Domain Rules & Open-Source OS Parity ({domain.name})",
        "",
        f"- **Competitor Parity Benchmarks (Internal Reference Only):** {domain.benchmarks}",
        "- **SigmaOS Core Mandates:**",
        "  - **No Demo & No Stub:** ship real, tested code; never leave `todo!()` or dummy outputs.",
        "  - **SigmaOS Identity Only:** never leak upstream/external project names into shipped code, comments, or UI. Maintain `GPL-3.0-or-later`.",
        "  - **SOLID, GRASP & Systems Discipline:** Single Responsibility, Interface Segregation, Separation of Mechanism & Policy, Fail-Fast, Secure Defaults, DRY/KISS/YAGNI.",
        "  - **Git & Security Hygiene:** single `main` branch (feature branches only for isolated tests, merged after passing), zero hardcoded secrets, no stale tags/releases.",
        "- **Domain-Specific Rules:**",
    ]
    for r in domain.rules:
        lines.append(f"  - {r}")

    lines += [
        "",
        "## 4. Known Gaps & Competitor Parity Checklist",
        "",
    ]
    for g in domain.gaps_checklist:
        lines.append(f"- [ ] {g}")
    if lang == "Rust" and not forbid_unsafe:
        lines.append("- [ ] Add `#![forbid(unsafe_code)]` to crate root (`src/lib.rs` / `src/main.rs`).")
    if test_count == 0 and lang == "Rust":
        lines.append("- [ ] Add `tests/` integration tests using Arrange-Act-Assert (AAA) and FIRST principles.")

    lines += [
        "",
        "## 5. Mandatory Verification Gate",
        "",
        "Run these checks before committing or marking any change done (never report a check as passing unless run on the final tree):",
        "",
        checks,
        "",
        "When `[contract]` (`provides` or `depends_on`) changes, also run `make verify` in `SigmaOS`.",
        "",
    ]
    return skill_name, "\n".join(lines)


def render_supplementary_skills(
    repo: Path,
    meta: dict,
    domain: DomainSpec,
    metrics: tuple[str, int, int, int, bool],
) -> list[tuple[str, str]]:
    """Return repo-tailored (skill_dir_name, markdown) pairs for Debian/Mint parity, QA, and docs/security."""
    name = repo.name
    comp = as_dict(meta.get("component"))
    cmeta = as_dict(comp.get("metadata"))
    contract = as_dict(meta.get("contract"))
    category = str(cmeta.get("category") or comp.get("kind") or "system")
    provides = as_list(contract.get("provides"))
    depends_on = as_list(contract.get("depends_on"))
    lang, src_count, loc, test_count, forbid_unsafe = metrics
    checks = verification_commands(lang)

    deb_ref, mint_ref, dom_rule = DEBIAN_MINT_DOMAIN_RULES.get(
        domain.name,
        DEBIAN_MINT_DOMAIN_RULES["CLI Utilities, Coreutils, Developer Tools & Libraries"],
    )

    parity_md = "\n".join([
        "---",
        "name: sigmaos-debian-mint-parity",
        f"description: Debian trixie and Linux Mint parity rules for {name} ({category}, {lang}).",
        "---",
        "",
        f"# {name} — Debian & Linux Mint Parity Skill",
        "",
        f"Apply this skill when aligning `{name}` (`{domain.name}`) with Debian `trixie` and Linux Mint (`LMDE`/`Wilma`) engineering quality while preserving strict SigmaOS identity.",
        "",
        "## 1. Domain Parity Benchmarks (Internal Reference Only)",
        "",
        f"- **Debian Benchmark:** {deb_ref}",
        f"- **Linux Mint Benchmark:** {mint_ref}",
        f"- **Contract:** `provides`: {', '.join(f'`{x}`' for x in provides) if provides else 'none'} · `depends_on`: {', '.join(f'`{x}`' for x in depends_on) if depends_on else 'none'}",
        "",
        "## 2. Debian-Derived Engineering Practices",
        "",
        "- **Debian Policy & `debhelper` sequencing:** keep build/install steps ordered and idempotent — configure → build → check → install → binary — so any stage can be re-run safely (inspired by `dh` sequencer guarantees).",
        "- **`debian/rules`-style fail-fast:** validate inputs (package names, versions, paths, architectures) before any mutation; reject `..` traversal, absolute-path escapes, and malformed version strings up front.",
        "- **Maintainer-script safety:** any install/remove/upgrade hook logic must be idempotent, tolerate re-entry, and never leave the system half-configured — model `postinst`/`prerm`/`postrm` failure semantics (`set -e`, explicit `exit 0` on missing state).",
        "- **`dpkg` field semantics:** honor `Depends`/`Pre-Depends`/`Recommends`/`Suggests`/`Enhances` distinctions and `Provides`/`Replaces`/`Breaks`/`Conflicts`/`Essential` semantics when declaring component relationships in `COMPONENT.toml` `[contract]`.",
        "- **Epoch & version discipline:** compare versions with epoch:upstream-revision semantics; never treat `1.0-1` and `1.0` as equal; reject non-debian-policy version strings.",
        "- **`watch`/`uscan` upstream tracking:** record upstream project + version-check URL in the manifest/wiki so point-release parity sweeps are repeatable.",
        "- **Quilt-style patch hygiene:** keep local changes as minimal, reviewable, revertible patches with clear rationale — never vendor silently diverged upstream code without attribution notes.",
        "- **`lintian`-class static checks:** run the repo's linter/formatter/clippy-equivalent and treat warnings as release blockers, matching `lintian`'s zero-warning release gate (`--pedantic`-class strictness for release candidates).",
        "- **Diversion & conffile awareness:** respect admin-edited config files (conffiles, diversions) — tools must merge/prompt rather than clobber local modifications.",
        "- **Reproducible builds:** honor `SOURCE_DATE_EPOCH`; normalize timestamps, ownership, and file ordering in any generated artifact (debian `reproducible-builds` + `.buildinfo`/diffoscope conventions).",
        "- **`debootstrap`/`mmdebstrap` bootstrap discipline:** any image/rootfs assembly must start from a pinned, signed base and verify checksums/signatures before layering components — never assemble from unverified tarballs.",
        "- **Local archive hygiene (`apt-ftparchive`/`reprepro`/`dpkg-scanpackages`):** generated package indexes must be deterministic, sorted, and regenerated after every artifact change; never hand-edit `Packages`/`Release` indices.",
        "- **`debconf` preseeding:** noninteractive installs must accept `DEBIAN_FRONTEND=noninteractive` + debconf-set-selections-style defaults; never block on interactive prompts in automation paths.",
        "- **`ucf`/`dpkg-divert`/`dpkg-statoverride` semantics:** when a component ships files that may be admin-modified or shadowed, model the conffile/diversion/statoverride lifecycle explicitly instead of blind overwrite.",
        "- **`deborphan`/`debfoster` dependency hygiene:** declared dependencies must be minimal and justified; document why each `depends_on` entry is required (Depends vs Recommends vs Suggests).",
        "- **`apt-listchanges`/`apt-listbugs` upgrade-review discipline:** user-visible behavior changes must be summarized in `CHANGELOG.md`/`NEWS` before release, matching Debian's changelog-driven upgrade review flow.",
        "- **`debdiff`/`dpkg-vendor` point-release review:** when tracking an upstream reference, diff point releases and record intentional deviations; silent drift is a defect.",
        "- **`debhelper` compat-level pinning:** build/packaging glue must declare an explicit compat level and use only the `dh_*` sequence commands appropriate to it — no implicit latest-compat assumptions.",
        "- **`dpkg-architecture` multiarch discipline:** parameterize host/build/target triplets (`x86_64-linux-gnu`, `aarch64-linux-gnu`) and install paths (`/usr/lib/<triplet>`) cleanly instead of hardcoding `amd64` or `/usr/lib64`.",
        "- **`policy-rc.d` & `deb-systemd-helper` init-freedom:** decouple service enablement/policy from PID-1 mechanism; honor `policy-rc.d` and support `systemd`, `OpenRC`, `runit`, and `s6` contracts.",
        "- **`dpkg-trigger` deferred hook batching:** coalesce repeated post-install updates (icon caches, MIME DB, initramfs, ldconfig) into idempotent triggers rather than running N times per transaction.",
        "- **`apt-pinning` & `needrestart` upgrade safety:** honor explicit suite/pocket priorities (`trixie` vs `trixie-sigmaos`) and signal reboot-required / service-restart state atomically after upgrades.",
        "- **`debsums` & `dpkg-statoverride` integrity:** verify installed file checksums and preserve explicit admin permission overrides across upgrades.",
        "- **`DEBIAN-GAPS.md` & `verify-deb-policy.sh` gap tracking:** maintain `DEBIAN-GAPS.md` (via `SigmaOS/scripts/generate_debian_gaps_md.py`) and verify built `.deb` packages against `SigmaOS-pkgs-deb/tests/verify-deb-policy.sh` (control fields, DEP-5 `copyright`, compressed changelogs/manpages, and `DEBIAN/conffiles`).",
        "",
        "## 3. Packaging, FHS & Identity Rules",
        "",
        f"- {dom_rule}",
        "- Follow Debian Policy / `usrmerge` FHS paths (`/usr/bin`, `/usr/lib`, `/etc/sigmaos`) and support `SOURCE_DATE_EPOCH` for reproducible builds.",
        "- Use `deb822` `.sources` with `signed-by=` keyrings (never `apt-key`) and pin `trixie` (never floating `stable`).",
        "- **Overlay `.deb` contract:** components that ship binaries must provide `debian/changelog` + `debian/copyright` (DEP-5) + `scripts/build-deb.sh` (`--output=DIR`, `--debug`; version from first `debian/changelog` stanza; payload under `/usr/bin` + `/usr/share/doc/<pkg>/`; `Depends: libc6` minimum) and register in `SigmaOS-pkgs-deb/tests/smoke-debs.sh`. Payload binaries MUST be `sigmaos-`-prefixed — never the upstream tool name (file-collision with real Debian packages; precedent: `sigmaos-devscripts` rename). Full contract: `sigmaos-pkgs-deb-maintenance` skill.",
        "- **SigmaOS Identity Only:** Never emit external distro or upstream project names in shipped code, CLI `--help`/`--version`, UI, `README.md`, `STATUS.md`, or `wiki/Home.md` (internal parity docs/skills may reference benchmarks).",
        "- Keep `COMPONENT.toml` and `tools-sigmaos.sh` synchronized with `SigmaOS/COMPONENTS.toml`.",
        "",
        "## 4. Programming Principles → Concrete Checks",
        "",
        "- **SRP/Modularity:** one module = one reason to change; split parsing, policy, and I/O into separate units.",
        "- **Fail-fast:** return typed errors (`thiserror`/`Result`) at boundaries; never swallow errors or `unwrap()` in library paths.",
        "- **Secure defaults & least privilege:** default-deny, minimal file modes (0600/0640), no world-writable state.",
        "- **Atomic ops:** write temp-file + fsync + rename for state mutations; no partial writes on crash.",
        "- **Race-free/deadlock-free:** avoid shared mutable state; document lock ordering where locks are unavoidable.",
        "- **Defensive programming:** validate all external input; assume malformed data, missing files, and hostile paths.",
        "- **Reproducibility:** deterministic output for identical input + `SOURCE_DATE_EPOCH`; no wall-clock or hashmap-order leakage.",
        "- **SemVer discipline:** `COMPONENT.toml` version moves only on contract-visible change; document breaking changes.",
        "- **GRASP & Coupling:** assign responsibilities to the Information Expert/Creator/Controller; enforce Low Coupling, High Cohesion, and Law of Demeter (no train-wreck chaining across internals).",
        "- **Mechanism vs. Policy & CQS:** separate mechanism (execution/I/O) from policy (config/rules), and keep Queries side-effect-free (CQS/CQRS).",
        "- **Systems & Power of Ten:** bound all loops, queues, and allocations; check every return value; prefer Zero-Copy slicing, Locality of Reference, Mechanical Sympathy, and Priority Inversion Avoidance.",
        "- **Evolution & Simplicity:** apply Gall's Law (grow complex systems from working simple ones), Rule of Three (extract on 3rd duplication), and Composition over Configuration.",
        "",
        "## 5. GNU & Linux Standards",
        "",
        "- **GNU CLI & streaming discipline:** support `--help`, `--version`, and `--` end-of-options; avoid arbitrary line-length or buffer limits; keep streaming I/O binary-safe (`OsStr`/byte slices) with O(1) memory where possible.",
        "- **POSIX & GNU parity:** honor `POSIXLY_CORRECT`, `LC_ALL`/`LANG` (`C`/`POSIX` vs UTF-8), exact exit-status conventions (e.g., `0`/`1`/`2`/`125`/`126`/`127`), and clean `SIGPIPE` / `EPIPE` handling.",
        "- **Linux kernel & `/proc`/`/sys` hygiene:** probe `/proc` and `/sys` non-blockingly, handle missing optional kernel interfaces gracefully, and prefer namespaces/`seccomp`/AppArmor/`nftables` least-privilege confinement.",
        "",
    ])

    testing_md = "\n".join([
        "---",
        "name: sigmaos-testing-and-verification",
        f"description: Isolated autopkgtest-style verification, AAA tests, and safety checks for {name} ({lang}).",
        "---",
        "",
        f"# {name} — Testing & Verification Skill",
        "",
        f"Apply this skill before finalizing any code, config, or script change in `{name}` (inspired by Debian `autopkgtest`, `piuparts`, and `sbuild` clean-room gates).",
        "",
        "## 1. Observed Baseline",
        "",
        f"- **Language:** `{lang}` · **Source Files:** {src_count} ({loc} LOC) · **Dedicated Test Files:** {test_count}",
        f"- **Rust `#![forbid(unsafe_code)]`:** {'Enabled' if forbid_unsafe else ('N/A' if lang != 'Rust' else 'Required — add to crate root')}",
        "",
        "## 2. Test Design Standards (AAA + FIRST)",
        "",
        "- Structure every test with explicit **Arrange / Act / Assert** phases and keep tests Fast, Isolated, Repeatable, Self-validating, and Timely (offline, no network).",
        "- **Temp-fixture isolation:** tests run in parallel threads sharing one process — every filesystem fixture must get a unique path per test (test-name arg, atomic counter, or timestamp), never a shared `temp_dir()/name-{pid}` path; shared pid-only dirs race and flake only on faster CI runners.",
        "- Test both happy paths and negative/failure paths: malformed inputs, invalid CLI flags, missing files, permission errors, and boundary values.",
        "- Never add `todo!()`, `unimplemented!()`, or placeholder assertions; every check must execute real implementation code.",
        "",
        "## 3. Debian-Derived Verification Gates",
        "",
        "- **`autopkgtest`-style isolation:** tests must run against the built artifact in a clean environment — no reliance on dev-machine state, installed peers, or network access.",
        "- **`sbuild` clean-room principle:** the verification gate must pass on a pristine checkout; never depend on uncommitted files, generated caches, or local config.",
        "- **`piuparts` install/test/remove lifecycle:** where the component produces installable artifacts, cover install → configure → remove → purge transitions and re-install over existing state.",
        "- **Differential parity testing:** for tools with an upstream reference, compare stdout/stderr/exit-code and generated artifacts byte-for-byte against the reference implementation on identical fixtures.",
        "- **`debcov`/`lintian` coverage mindset:** every public function, CLI flag, config key, and error path should be exercised; track uncovered surfaces explicitly in `STATUS.md`.",
        "- **Determinism:** pin `SOURCE_DATE_EPOCH` and any time/RNG inputs in tests; assert stable output ordering (sorted keys, no hashmap iteration leakage).",
        "- **Failure injection:** simulate crash-mid-write, truncated state files, corrupt input, and permission-denied paths; verify atomic-rename recovery and fail-fast errors.",
        "- **`autopkgtest` test-kind coverage:** where the component ships an installable artifact, cover `autopkgtest-pkg`-style smoke (install → run → remove) in addition to source-tree unit tests.",
        "- **`piuparts` upgrade-path coverage:** when a package format exists, test upgrade over a previous version (conffile prompts, maintainer-script transitions), not just fresh installs.",
        "- **`sbuild` arch/repro matrix mindset:** record which architectures/feature-flags the verification covers; flag untested combinations honestly in `STATUS.md` rather than implying full coverage.",
        "- **`debci`-style regression gating:** a change that breaks a previously-green check must fail loudly in CI with the failing command and fixture named — no silent skips.",
        "- **GNU coreutils differential & signal checks:** test `SIGPIPE`/`EPIPE` clean exits, `--` end-of-options, binary/non-UTF-8 paths, and `LC_ALL=C` vs `UTF-8` locale behavior.",
        "- **Linux namespace & sandbox isolation:** verify tools degrade gracefully without root, respect `XDG_*` / `NO_COLOR` / `TMPDIR`, and leave no stray temp files.",
        "",
        "## 4. Programming Principles → Testable Checks",
        "",
        "- **SRP:** unit-test each module boundary independently; integration tests only for real cross-module contracts.",
        "- **Dependency inversion:** inject clocks, RNG, and I/O behind traits so tests stay deterministic and offline.",
        "- **Fail-fast:** assert typed error variants and messages, not panics; `catch_unwind`/panic paths are bugs, not tests.",
        "- **Idempotence:** run mutating operations twice; the second run must be a safe no-op or a clean, documented error.",
        "- **Boundary values:** empty input, max sizes, unicode/UTF-8 edges, `u64::MAX`, off-by-one indices, and malformed encodings.",
        "",
        "## 5. Mandatory Verification Gate",
        "",
        "Run on the final tree before committing or reporting pass:",
        "",
        checks,
        "",
    ])

    docs_files = [f for f in ("README.md", "STATUS.md", "wiki/Home.md", "COMPONENT.toml", "AGENTS.md", "LICENSE", "CHANGELOG.md", "tools-sigmaos.sh") if (repo / f).exists()]
    docs_md = "\n".join([
        "---",
        "name: sigmaos-docs-wiki-and-security",
        f"description: Documentation, GitHub Wiki sync, and lintian-style security hygiene for {name}.",
        "---",
        "",
        f"# {name} — Docs, Wiki & Security Hygiene Skill",
        "",
        f"Apply this skill when updating documentation, manifests, or CI/workflow files in `{name}` (inspired by Debian Policy, `lintian`, and `debsums`).",
        "",
        "## 1. Present Repo Surfaces",
        "",
        f"- **Tracked Docs & Manifests:** {', '.join(f'`{f}`' for f in docs_files) if docs_files else 'Check root directory'}",
        "",
        "## 2. Documentation & Wiki Sync",
        "",
        "- Keep `README.md`, `STATUS.md`, and `wiki/Home.md` factual and aligned with actual implemented features and test counts — man-page-style accuracy: document what the code does, not what it intends to do.",
        "- Maintain `GPL-3.0-or-later` in `LICENSE`, `COMPONENT.toml`, and `Cargo.toml` (where present).",
        "- Document cross-repo connections (`tools-sigmaos.sh` and `COMPONENT.toml` `[contract]`) and keep `SigmaOS.wiki` consistent.",
        "- **Debian `changelog`/`NEWS.Debian` discipline:** every user-visible change gets a `CHANGELOG.md` entry; describe behavior changes, not commit mechanics.",
        "- **DEP-5-style copyright hygiene:** `LICENSE` must match the manifest; third-party code carries its own notices — never strip attribution.",
        "- **`README` synopsis contract:** document synopsis, options, exit codes, and environment variables exactly as implemented; flag experimental surfaces honestly.",
        "- **DEP-5 `copyright` machine-readability:** where a `copyright`/`NOTICE` file exists, keep it parseable (Machine-readable `Copyright:`/`License:` stanzas) — humans and tools both consume it.",
        "- **`doc-base`-style registration:** if the component ships end-user docs, register them under a stable doc-base ID so help systems/man pages can locate them.",
        "- **`changelog.gz` ship discipline:** generated release artifacts include a compressed changelog entry; docs and shipped metadata must agree on version and date.",
        "",
        "## 3. Security & Git Hygiene",
        "",
        "- **Zero Hardcoded Secrets:** never commit API keys, tokens, passwords, or private endpoints; read from environment variables or `SigmaOS-secret-manager`.",
        "- **Secure defaults:** default-deny permissions, minimal file modes (0600/0640), no world-writable state, signature/checksum verification on by default.",
        "- **Input hardening:** all external input (CLI args, files, network, IPC) is validated and length-bounded; no `eval`-style dynamic execution of untrusted data.",
        "- **Single `main` Branch:** commit directly to `main` (or merge & delete feature branches after tests pass); rolling-release model (no stale tags/releases).",
        "- **Origin-Leak Audit:** ensure `README.md`, `STATUS.md`, and `wiki/Home.md` contain SigmaOS-native descriptions only; upstream project names may appear only in internal parity/benchmark docs.",
        "- **Supply-chain awareness:** pin dependency versions, prefer versions published >7 days, and record provenance for vendored/generated artifacts.",
        "- **Linux & BSD least-privilege posture:** drop unnecessary capabilities, prefer `nftables` default-deny + AppArmor/seccomp confinement, and document any required privileges in `README.md` and `DEBIAN-GAPS.md`.",
        "",
        "## 4. Foundational Upstream Stack Standards",
        "",
        "- **Kernel, Boot & Firmware (Linux Kernel, GRUB, coreboot, OpenFirmware):** enforce clean hardware/policy separation, verified boot (`shim`/UKI/measured boot), ACPI/devicetree bounds checking, and atomic A/B boot-slot updates.",
        "- **Toolchain, Build & VCS (GCC, LLVM/Clang, GNU Binutils, GNU Make, Git, Rust):** build with `-Wall -Werror`/sanitizers (`ASan`/`UBSan`) or `#![forbid(unsafe_code)]`, deterministic `SOURCE_DATE_EPOCH` outputs, clean DAG build rules, and atomic Git hygiene.",
        "- **Core Userspace & IPC (glibc, D-Bus, systemd, GNU Coreutils, util-linux, GNU Bash):** honor locale/NSS/ABI boundaries, typed D-Bus interfaces, unit readiness/socket activation, POSIX/GNU streaming CLI parity, and `set -euo pipefail` shell safety.",
        "- **Auth & Cryptography (sudo, PAM, OpenSSL, GnuTLS, OpenSSH):** least-privilege escalation, constant-time crypto primitives, TLS 1.3 + certificate pinning/revocation, zeroized key buffers, and no hardcoded credentials.",
        "- **Networking & Compression (NetworkManager, systemd-networkd, nftables, iptables, WireGuard, cURL, zlib):** declarative netlink/DNS/VPN state, default-deny `nftables` rulesets, bounded HTTP/TLS timeouts & redirects, and zip-slip/zlib-bomb size limits.",
        "- **Graphics, Audio & UI (Mesa3D, Wayland, X.Org Server, PipeWire, PulseAudio, GTK, Qt):** Wayland-first compositor/protocol hygiene with clean XWayland fallback, low-latency PipeWire graph routing, HiDPI/accessibility (`AT-SPI`) support, and non-blocking UI loops.",
        "- **LFS & GNU Base System (GMP/MPFR/MPC, Meson/Ninja/Autotools/pkgconf/Bison/Flex/M4, Python/Perl/Tcl/Gawk/Sed/Grep/Diffutils/Findutils, Tar/Bzip2/XZ/Zstd/LZ4/file/PCRE2, e2fsprogs/kmod/procps-ng/psmisc/shadow/libxcrypt/libcap/attr/acl, ncurses/readline/iproute2/inetutils/sysvinit/sysklogd/man-db/kbd/vim/iana-etc):** maintain ABI/CLI parity, deterministic build-system outputs, bounded decompression/regex limits, xattr/ACL/capability preservation, and FHS `/etc/protocols` + `/etc/services` + man-db indexing.",
        "",
        "## 5. Programming Principles → Review Checklist",
        "",
        "- **KISS/YAGNI:** no speculative abstractions or unused options; delete dead code rather than deprecating silently.",
        "- **DRY:** shared parsing/formatting/validation lives in one place; duplicated logic across modules is a defect.",
        "- **Interface segregation:** small focused traits/APIs; consumers depend only on what they use.",
        "- **Open/closed & Liskov:** extend via new variants/modules, not by editing settled contracts; subtypes honor base contracts.",
        "- **Composition over inheritance:** prefer composed structs/traits over deep class hierarchies.",
        "- **Information hiding:** private fields + narrow public API; no pub-everything modules.",
        "- **Optimize for deletion:** every module should be removable without breaking the rest of the fleet contract.",
        "",
    ])

    return [
        ("sigmaos-debian-mint-parity", parity_md),
        ("sigmaos-testing-and-verification", testing_md),
        ("sigmaos-docs-wiki-and-security", docs_md),
    ]


def ensure_agents_md(repo: Path, skill_name: str, dry_run: bool) -> bool:
    agents_path = repo / "AGENTS.md"
    directive = f"- Read `.agents/skills/{skill_name}/SKILL.md` before changing code, tests, manifests, or documentation."
    multi_directive = "- Also load `.agents/skills/sigmaos-debian-mint-parity/SKILL.md`, `.agents/skills/sigmaos-testing-and-verification/SKILL.md`, and `.agents/skills/sigmaos-docs-wiki-and-security/SKILL.md`."
    global_directive = "- Global standards: `~/.agents/skills/sigmaos-opensource-feature-absorption/SKILL.md`, `~/.agents/skills/sigmaos-lightweight-debian-distro/SKILL.md`, and `~/.agents/skills/sigmaos-security-stability-audit/SKILL.md`."
    if agents_path.is_file():
        content = agents_path.read_text(encoding="utf-8", errors="ignore")
        updated = content
        changed = False
        if f".agents/skills/{skill_name}/SKILL.md" not in updated:
            sep = "" if updated.endswith("\n") else "\n"
            updated = f"{updated}{sep}\n## Repository Skill\n\n{directive}\n"
            changed = True
        if "sigmaos-debian-mint-parity" not in updated:
            sep = "" if updated.endswith("\n") else "\n"
            updated = f"{updated}{sep}{multi_directive}\n"
            changed = True
        if changed and not dry_run:
            agents_path.write_text(updated, encoding="utf-8")
        return changed
    else:
        if not dry_run:
            agents_path.write_text(
                f"# AGENTS — {repo.name}\n\n"
                f"{directive}\n"
                f"{multi_directive}\n"
                f"{global_directive}\n"
                "- Maintain `#![forbid(unsafe_code)]`, `GPL-3.0-or-later`, SigmaOS identity only, single `main` branch, and zero hardcoded secrets.\n"
                "- Run `cargo fmt --check`, `cargo clippy -- -D warnings`, `cargo build`, and `cargo test` (or `bash -n` for shell scripts) before committing.\n",
                encoding="utf-8",
            )
        return True


def ensure_status_md(repo: Path, meta: dict, domain: DomainSpec, metrics: tuple[str, int, int, int, bool], dry_run: bool) -> bool:
    status_path = repo / "STATUS.md"
    if status_path.is_file():
        return False
    comp = as_dict(meta.get("component"))
    cmeta = as_dict(comp.get("metadata"))
    contract = as_dict(meta.get("contract"))
    raw_maturity = meta.get("maturity")
    maturity = as_dict(raw_maturity)
    lang, src_count, loc, test_count, forbid_unsafe = metrics
    desc = comp.get("description", f"{repo.name} — SigmaOS component")
    category = cmeta.get("category") or comp.get("kind") or "system"
    mat_status = maturity.get("status", raw_maturity if isinstance(raw_maturity, str) else "Unspecified")
    provides = as_list(contract.get("provides"))
    depends_on = as_list(contract.get("depends_on"))

    text = f"""# {repo.name} — Status, Connections & AI Agent Rules

> **Last Inspected:** {TODAY} · **License:** `GPL-3.0-or-later` · **Maturity:** `{mat_status}`

## 1. Current Working Status

- **Description:** {desc}
- **Category / Domain:** `{category}` ({domain.name})
- **Primary Language:** `{lang}` · **Source Files:** {src_count} ({loc} non-empty LOC) · **Dedicated Test Files:** {test_count}
- **Rust Safety Guard (`#![forbid(unsafe_code)]`):** {'Yes' if forbid_unsafe else ('N/A' if lang != 'Rust' else 'Pending')}

## 2. Connections

- **Provides:** {', '.join(f'`{x}`' for x in provides) if provides else 'None declared'}
- **Depends On:** {', '.join(f'`{x}`' for x in depends_on) if depends_on else 'None declared'}

## 3. AI Agent Rules & Competitor Parity

- Read `.agents/skills/{repo.name.lower()}-maintenance/SKILL.md` before making changes.
- **Comparable Open-Source OS Benchmarks:** {domain.benchmarks}
- Follow SigmaOS engineering standards: no stubs, SigmaOS identity only, single `main` branch, zero hardcoded secrets, AAA + FIRST tests.
"""
    if not dry_run:
        status_path.write_text(text, encoding="utf-8")
    return True


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--force", action="store_true", help="Overwrite existing SKILL.md for targeted repos")
    parser.add_argument("--force-supp", action="store_true", help="Overwrite only the supplementary (parity/testing/docs) skills, preserving curated maintenance skills")
    parser.add_argument("--upgrade-generic", action="store_true", help="Replace generic component-maintenance stubs with repo-tailored <repo>-maintenance/SKILL.md")
    parser.add_argument("--limit", type=int, default=0)
    parser.add_argument("--fleet-dir", type=Path, default=None)
    parser.add_argument("repos", nargs="*")
    args = parser.parse_args()

    fleet = args.fleet_dir if args.fleet_dir is not None else Path(__file__).resolve().parents[2]
    if args.repos:
        targets = [fleet / r for r in args.repos if (fleet / r / ".git").exists()]
    else:
        targets = sorted(
            p for p in fleet.iterdir()
            if p.is_dir() and p.name.startswith("SigmaOS-") and (p / ".git").exists()
        )
    if args.limit > 0:
        targets = targets[:args.limit]

    skills_created = 0
    skills_preserved = 0
    supp_skills_written = 0
    skills_mirrored = 0
    agents_updated = 0
    status_created = 0

    for repo in targets:
        existing_skills = list(repo.glob(".agents/skills/*-maintenance/SKILL.md")) or list(repo.glob(".agents/skills/*/SKILL.md"))
        meta = load_component_meta(repo)
        comp = as_dict(meta.get("component"))
        cmeta = as_dict(comp.get("metadata"))
        category = str(cmeta.get("category") or comp.get("kind") or "system")
        desc = str(comp.get("description") or "")
        domain = classify_domain(repo.name, category, desc)
        metrics = count_code_metrics(repo)

        is_generic_only = (
            len(existing_skills) == 1
            and existing_skills[0].parent.name == "component-maintenance"
        )
        if existing_skills and not args.force and not (args.upgrade_generic and is_generic_only):
            skills_preserved += 1
            skill_name = existing_skills[0].parent.name
        else:
            skill_name, skill_md = render_skill(repo, meta, domain, metrics)
            skill_dir = repo / ".agents" / "skills" / skill_name
            if not args.dry_run:
                skill_dir.mkdir(parents=True, exist_ok=True)
                (skill_dir / "SKILL.md").write_text(skill_md, encoding="utf-8")
                if is_generic_only and skill_name != "component-maintenance":
                    import shutil
                    shutil.rmtree(repo / ".agents" / "skills" / "component-maintenance", ignore_errors=True)
                    shutil.rmtree(repo / "skills" / "component-maintenance", ignore_errors=True)
            skills_created += 1

        for supp_name, supp_md in render_supplementary_skills(repo, meta, domain, metrics):
            supp_path = repo / ".agents" / "skills" / supp_name / "SKILL.md"
            if args.force or args.force_supp or not supp_path.is_file():
                if not args.dry_run:
                    supp_path.parent.mkdir(parents=True, exist_ok=True)
                    supp_path.write_text(supp_md, encoding="utf-8")
                supp_skills_written += 1

        # Keep the root-level skills/ mirror in sync — tools that read
        # skills/<name>-maintenance/SKILL.md must see the canonical content.
        canonical = repo / ".agents" / "skills" / skill_name / "SKILL.md"
        mirror = repo / "skills" / skill_name / "SKILL.md"
        if canonical.is_file() and (args.force or not mirror.is_file() or mirror.read_text(encoding="utf-8") != canonical.read_text(encoding="utf-8")):
            if not args.dry_run:
                mirror.parent.mkdir(parents=True, exist_ok=True)
                mirror.write_text(canonical.read_text(encoding="utf-8"), encoding="utf-8")
            skills_mirrored += 1

        if ensure_agents_md(repo, skill_name, args.dry_run):
            agents_updated += 1
        if ensure_status_md(repo, meta, domain, metrics, args.dry_run):
            status_created += 1

    print(
        f"Targets: {len(targets)} | skills_created: {skills_created} | "
        f"skills_preserved: {skills_preserved} | supp_skills_written: {supp_skills_written} | skills_mirrored: {skills_mirrored} | "
        f"agents_updated: {agents_updated} | status_created: {status_created} | dry_run={args.dry_run}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
