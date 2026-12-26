#!/usr/bin/env python3
"""
Generate per-repo SKILL.md files for every SigmaOS-* component repository.

Reads COMPONENT.toml from each repo and COMPONENTS-ACTIVE.toml from the
SigmaOS connector hub, then produces a SKILL.md at
<repo>/.agents/skills/<component>-maintenance/SKILL.md (and also at
<repo>/skills/<component>-maintenance/SKILL.md) containing:
- Repo identity (name, description, category, language, tier, provides, depends_on)
- Current status (from STATUS.md if present)
- Rules & guidelines (universal + domain-specific)
- Competitor gap analysis (per category)
- Verification gate (per language)
- Fleet sync requirements

Usage:
    python3 scripts/generate_repo_skills.py [--repo SigmaOS-foo] [--all]
"""

from __future__ import annotations

import re
import sys
import tomllib
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent  # sigmaos-work/SigmaOS
WORK = ROOT.parent  # sigmaos-work

# ---------------------------------------------------------------------------
# Category -> competitor gap matrix
# ---------------------------------------------------------------------------

COMPETITOR_GAPS: dict[str, list[dict[str, str]]] = {
    "Platform": [
        {
            "competitor": "Arch Linux (archiso, mkinitcpio)",
            "feature": "Live ISO build & installer",
            "sigmaos_status": "SigmaOS-ISO exists",
            "gap": "Verify BIOS + UEFI boot, QEMU verification",
            "action": "Add QEMU boot verification to CI",
        },
        {
            "competitor": "Debian (live-build, mmdebstrap)",
            "feature": "Debian live image build",
            "sigmaos_status": "Partial",
            "gap": "Cross-arch QEMU staging, reproducible builds",
            "action": "Complete ISO-build integration",
        },
        {
            "competitor": "NixOS (nixos-rebuild, flakes)",
            "feature": "Atomic generation rollback",
            "sigmaos_status": "SigmaOS-generations partial",
            "gap": "Complete bootloader hook",
            "action": "Add bootloader rollback integration",
        },
    ],
    "System Services": [
        {
            "competitor": "systemd",
            "feature": "Unit management, dependency ordering",
            "sigmaos_status": "SigmaOS-systemd exists",
            "gap": "Full systemd unit parity",
            "action": "Verify dependency ordering & enablement links",
        },
        {
            "competitor": "OpenRC / runit / s6",
            "feature": "Swappable init contracts",
            "sigmaos_status": "Planned",
            "gap": "No init abstraction layer",
            "action": "Add swappable init contracts in COMPONENT.toml",
        },
    ],
    "Network": [
        {
            "competitor": "NetworkManager",
            "feature": "Interface & connection management",
            "sigmaos_status": "SigmaOS-network exists",
            "gap": "TLS, mDNS discovery parity",
            "action": "Add mDNS resolver & DNS-over-TLS",
        },
        {
            "competitor": "iwd / systemd-networkd",
            "feature": "Wi-Fi & network config",
            "sigmaos_status": "Planned",
            "gap": "No Wi-Fi management stack",
            "action": "Add iwd-compatible Wi-Fi backend",
        },
    ],
    "Security": [
        {
            "competitor": "SELinux / AppArmor",
            "feature": "Mandatory access control",
            "sigmaos_status": "SigmaOS-security exists",
            "gap": "LSM hooks, CVE auditor",
            "action": "Add CVE vulnerability auditing to CI",
        },
        {
            "competitor": "GnuPG / OpenSSH",
            "feature": "Key management, secret storage",
            "sigmaos_status": "Partial",
            "gap": "No SigmaOS-secret-manager integration",
            "action": "Integrate secret manager across all repos",
        },
    ],
    "Desktop": [
        {
            "competitor": "GNOME / KDE Plasma",
            "feature": "Desktop shell, compositor",
            "sigmaos_status": "SigmaOS-desktop exists",
            "gap": "Wayland compositor parity",
            "action": "Verify Hyprland-based live desktop configs",
        },
        {
            "competitor": "Hyprland / Sway",
            "feature": "Wayland compositor",
            "sigmaos_status": "SigmaOS-desktop exists",
            "gap": "Theme hot-swap, `.theme` standard",
            "action": "Add `.theme` standard for hot-swap",
        },
    ],
    "Package Management": [
        {
            "competitor": "dpkg 1.22 / apt 2.x (Debian trixie)",
            "feature": "deb822 sources, .deb archive handling, package database",
            "sigmaos_status": "SigmaOS-dpkg, SigmaOS-apt exist",
            "gap": "Differential test parity with dpkg 1.22 / apt 2.x",
            "action": "Maintain per-release dpkg/apt differential test parity",
        },
        {
            "competitor": "debconf (Debian)",
            "feature": "Frontend/backend wire protocol, selections store, question database",
            "sigmaos_status": "SigmaOS-debconf exists",
            "gap": "template expansion + gettext integration",
            "action": "Complete debconf template expansion and gettext support",
        },
        {
            "competitor": "mmdebstrap (Debian)",
            "feature": "Debian-compatible rootfs bootstrap, cross-arch QEMU staging",
            "sigmaos_status": "SigmaOS-mmdebstrap exists",
            "gap": "Live package installation in isolated disposable environment",
            "action": "Verify live package installation in disposable environment",
        },
        {
            "competitor": "debian-installer / d-i (Debian)",
            "feature": "Preseed unattended install, UEFI+BIOS, LUKS2 encryption",
            "sigmaos_status": "SigmaOS-live-installer exists",
            "gap": "Full debian-installer parity for preseed and partitioning",
            "action": "Add LUKS2, UEFI+BIOS, and full preseed support",
        },
        {
            "competitor": "live-build (Debian)",
            "feature": "Reproducible live ISO build with SOURCE_DATE_EPOCH",
            "sigmaos_status": "SigmaOS-ISO exists",
            "gap": "Deterministic squashfs/xorriso output, snapshot.debian.org pinning",
            "action": "Enforce reproducible builds with pinned timestamps",
        },
        {
            "competitor": "pacman/libalpm (Arch)",
            "feature": "Package install/remove, dependency resolution",
            "sigmaos_status": "SigmaOS-packages exists",
            "gap": "Deterministic dependency planning",
            "action": "Complete dependency solver",
        },
        {
            "competitor": "nix/nixpkgs",
            "feature": "Declarative package manifests",
            "sigmaos_status": "Planned",
            "gap": "No locked-input reproducible builds",
            "action": "Enforce locked inputs",
        },
    ],
    "Developer Tools": [
        {
            "competitor": "git / cargo / make",
            "feature": "Developer toolchain helpers",
            "sigmaos_status": "SigmaOS-dev-tools exists",
            "gap": "Shell completions, man pages",
            "action": "Add clap_complete & clap_mangen",
        },
        {
            "competitor": "ripgrep / fd",
            "feature": "Parallel traversal, zero-alloc streaming",
            "sigmaos_status": "Partial",
            "gap": "Streaming I/O for large directories",
            "action": "Add incremental streaming without unbounded buffers",
        },
    ],
    "storage": [
        {
            "competitor": "Btrfs / ZFS",
            "feature": "Snapshots, volume management",
            "sigmaos_status": "SigmaOS-btrfs-subvols exists",
            "gap": "Snapper-compatible snapshot naming",
            "action": "Integrate snapper-compatible naming",
        },
        {
            "competitor": "ext4 / dm-crypt/LUKS",
            "feature": "Filesystem & encryption",
            "sigmaos_status": "Partial",
            "gap": "LUKS2 encryption in installer",
            "action": "Add LUKS2 to live-installer",
        },
    ],
    "Graphics": [
        {
            "competitor": "Mesa / libGL",
            "feature": "Graphics drivers, VA-API",
            "sigmaos_status": "SigmaOS-mesa3D planned",
            "gap": "No GPU build pipeline",
            "action": "Add Mesa 3D build & VA-API support",
        },
    ],
    "kernel": [
        {
            "competitor": "Linux kernel (Arch stock, hardened, LTS)",
            "feature": "Scheduler, VFS, syscall gate, memory",
            "sigmaos_status": "SigmaOS-kernel exists",
            "gap": "Hardened kernel variants",
            "action": "Add hardened & LTS kernel tracks",
        },
        {
            "competitor": "FreeBSD / OpenBSD kernel",
            "feature": "BSD base system",
            "sigmaos_status": "Planned",
            "gap": "No BSD kernel track",
            "action": "Add BSD kernel variants (roadmap)",
        },
    ],
    "hardware": [
        {
            "competitor": "udev / libinput",
            "feature": "Device detection & input management",
            "sigmaos_status": "Partial",
            "gap": "DKMS/firmware driver matching",
            "action": "Add modalias/PCI/USB/DKMS driver matching",
        },
        {
            "competitor": "firmware-linux",
            "feature": "Out-of-the-box firmware",
            "sigmaos_status": "Partial",
            "gap": "No firmware bundle",
            "action": "Add firmware-linux, firmware-sof-signed",
        },
    ],
    "Creative": [
        {
            "competitor": "LibreOffice / OnlyOffice",
            "feature": "Office suite",
            "sigmaos_status": "SigmaOS-office exists",
            "gap": "Full office app parity",
            "action": "Extend with Docs, Sheets, Slides parity",
        },
        {
            "competitor": "Blender / GIMP",
            "feature": "Creative tools",
            "sigmaos_status": "Partial",
            "gap": "No vector/photo/video pipeline",
            "action": "Add craft-vector, craft-photo, craft-film",
        },
    ],
    "Documentation": [
        {
            "competitor": "Arch Wiki",
            "feature": "Comprehensive documentation",
            "sigmaos_status": "SigmaOS.wiki exists",
            "gap": "Many `$comp` placeholders in wiki/",
            "action": "Replace all placeholders before wiki sync",
        },
    ],
    "Utilities": [
        {
            "competitor": "GNU coreutils",
            "feature": "CLI utilities",
            "sigmaos_status": "Multiple repos exist",
            "gap": "`--json` output, deterministic exit codes",
            "action": "Add `--json` to all CLI tools",
        },
    ],
    "Office": [
        {
            "competitor": "LibreOffice / OnlyOffice",
            "feature": "Documents, spreadsheets, presentations",
            "sigmaos_status": "SigmaOS-office exists",
            "gap": "Full suite parity",
            "action": "Add document, sheet, slide, form tools",
        },
    ],
    "Display": [
        {
            "competitor": "Wayland / X11",
            "feature": "Display server & output management",
            "sigmaos_status": "SigmaOS-display exists",
            "gap": "Modesetting, connector state",
            "action": "Add display hotplug & EDID handling",
        },
    ],
    "monitoring": [
        {
            "competitor": "Prometheus / node-exporter",
            "feature": "Metrics collection & observability",
            "sigmaos_status": "SigmaOS-monitoring2 exists",
            "gap": "PromQL query language, alerting rules",
            "action": "Add Prometheus-compatible metrics endpoint",
        },
    ],
    "Office": [
        {
            "competitor": "LibreOffice / OnlyOffice",
            "feature": "Documents, spreadsheets, presentations",
            "sigmaos_status": "SigmaOS-office exists",
            "gap": "Full suite parity",
            "action": "Add document, sheet, slide, form tools",
        },
    ],
}

DEFAULT_GAPS = [
    {
        "competitor": "Open-source OS equivalent",
        "feature": "Core functionality",
        "sigmaos_status": "See STATUS.md",
        "gap": "No competitor gap analysis recorded",
        "action": "Complete gap analysis for this component",
    },
]


def category_gaps(category: str) -> list[dict[str, str]]:
    return COMPETITOR_GAPS.get(category, DEFAULT_GAPS)


# ---------------------------------------------------------------------------
# Language -> verification gate
# ---------------------------------------------------------------------------

VERIFICATION_GATES: dict[str, str] = {
    "rust": """```sh
cargo fmt --all -- --check
cargo clippy --all-targets --all-features -- -D warnings
cargo build
cargo test
```""",
    "shell": """```sh
bash -n <script.sh>
./tools-sigmaos.sh check
```""",
    "python": """```sh
python3 -m py_compile <script.py>
pytest
```""",
    "unknown": """```sh
./tools-sigmaos.sh check
```""",
}


def verification_gate(language: str) -> str:
    return VERIFICATION_GATES.get(language, VERIFICATION_GATES["unknown"])


# ---------------------------------------------------------------------------
# Domain-specific rules (matched by category keyword)
# ---------------------------------------------------------------------------

DOMAIN_RULES: dict[str, str] = {
    "kernel": """### Kernel-Specific Rules
- **Memory Safety:** `#![forbid(unsafe_code)]` at crate root. Exceptions only for arch-specific code with explicit, justified `unsafe` blocks.
- **Syscall Interface:** Stable syscall numbers; never break userspace ABI.
- **Boot Verification:** QEMU boot test in CI for every kernel change.
- **Module Isolation:** Each subsystem (scheduler, VFS, network, security) is a separate module with clear boundaries.""",
    "shell": """### Shell-Specific Rules
- **POSIX Compliance:** Use `#!/usr/bin/env bash` or `#!/bin/sh`; avoid bashisms unless required.
- **Syntax Check:** `bash -n` on every script before commit.
- **Exit Codes:** Deterministic non-zero exit codes on failure; `set -euo pipefail`.
- **No Secrets:** Never embed credentials in scripts; use environment variables.""",
    "python": """### Python-Specific Rules
- **Type Hints:** All public functions must have type annotations.
- **Testing:** `pytest` with AAA pattern; failure-path tests required.
- **Linting:** `ruff` or `flake8` with zero warnings.
- **No Secrets:** Use `python-dotenv` or environment variables; never commit `.env`.""",
    "storage": """### Storage-Specific Rules
- **Atomic Writes:** Temp file + `fsync` + `rename` pattern for all metadata mutations.
- **Checksums:** SHA-256 verification for all on-disk structures.
- **Recovery:** Journaling or WAL for crash consistency; never lose acknowledged writes.""",
    "security": """### Security-Specific Rules
- **Fail-Closed:** Deny by default; explicit allow-lists only.
- **Audit Logging:** All security decisions logged to immutable audit trail.
- **Supply Chain:** Pin GitHub Actions to full commit SHAs; verify dependency provenance.
- **Key Management:** Hardware-backed key storage where available; never log keys.""",
    "desktop": """### Desktop-Specific Rules
- **Wayland-First:** All compositor code targets Wayland; X11 only via XWayland compatibility.
- **Theme Hot-Swap:** `.theme` files must support live reload without restart.
- **Accessibility:** All UI components must support screen readers and keyboard navigation.
- **Performance:** Frame-pacing and vsync; no dropped frames in idle state.""",
    "package": """### Package Manager-Specific Rules
- **Transaction Safety:** All install/remove/upgrade operations are atomic or rollback-safe.
- **Backend Isolation:** APT, pacman-compatible, and memory adapters isolated behind `PackageBackend`.
- **Argument Vectors:** Invoke system tools with argument vectors; never build shell commands from package names.
- **Validation:** Validate package selectors before process execution; insert `--` option terminator before user-controlled args.""",
    "documentation": """### Documentation-Specific Rules
- **No Placeholders:** Replace all `$comp` template placeholders before commit.
- **Wiki Sync:** `wiki/` content synced to GitHub Wiki (`SigmaOS.wiki.git`) after verification.
- **README Length:** ≤ 100 lines; one-pager with what/install/quick-start.
- **AGENTS.md:** Machine-readable build/test/skills instructions.""",
    "system": """### System Services Rules
- **Init Agnostic:** Support swappable init backends (systemd, OpenRC, runit, s6) via COMPONENT.toml contracts.
- **Service Isolation:** Each service runs in its own process group with least-privilege defaults.
- **Dependency Ordering:** Declare service start/stop ordering explicitly; no implicit coupling.
- **Health Checks:** Every service exposes a status/health endpoint for the supervisor.""",
    "install": """### Installer-Specific Rules
- **Dry-Run Default:** Every destructive disk/package operation requires `--dry-run` planning first and explicit confirmation (`--destructive` + `--confirm-disk <DEV>` or equivalent) to execute.
- **Preseed Parity:** Unattended-install answers must map 1:1 onto the `SigmaOS-installer-config` schema and the d-i `preseed.cfg` in `SigmaOS-ISO`; keep field names stable once shipped.
- **Firmware Coverage:** Detect UEFI vs BIOS automatically; support both ESP and BIOS boot paths; never overwrite an existing bootloader without confirmation.
- **Encryption:** Offer LUKS2 full-disk encryption on Debian targets; never store passphrases in config files — env/secret manager only.
- **Package Authority:** Debian targets install via apt/dpkg only; Arch targets via pacman — never mix package managers in one code path.
- **Recovery & Safety:** Refuse to run against the live/installer environment or mounted target disks; every failure path must exit deterministically for CI.""",
    "debian": """### Debian-Specific Rules
- **deb822 Compliance:** Preserve field ordering and continuation-line folding (space/tab) in `.sources` and control files; synthesize MD5sum/SHA1/SHA256/Size checksums cleanly.
- **dpkg Parity:** Maintain differential test parity with dpkg 1.22 / apt 2.x; never use `SKIP` checksums in PKGBUILDs — replace with real `sha256sums`.
- **Reproducible Builds:** Record SOURCE_DATE_EPOCH, snapshot.debian.org timestamps, and dpkg-query/apt-cache policy manifests; eliminate timestamp nondeterminism in ar/tar/squashfs/xorriso outputs.
- **Rootfs Bootstrap:** Support cross-architecture rootfs bootstrapping via qemu-*-static user-mode staging when host != target architecture.
- **debconf Protocol:** Implement frontend/backend wire protocol, selections store, question database; support template expansion and gettext.
- **Clean-Room Packaging:** Build .deb packages in clean chroots (sbuild/pbuilder/mmdebstrap); mandatory lintian, piuparts, autopkgtest gates.
- **Signed Archives:** Use signed-by keyrings; never use deprecated apt-key; manage trixie-sigmaos via reprepro/aptly with GPG-signed InRelease.
- **Installer Parity:** Support declarative unattended preseed, automatic UEFI+BIOS detection, LUKS2 encryption, guided/manual partitioning; destructive ops default to --dry-run.""",
}


def domain_rules(category: str, component_name: str = "") -> str:
    cat_lower = category.lower()
    name_lower = component_name.lower()
    # Match Debian-related repos by component name keywords (most specific)
    debian_keywords = ("dpkg", "apt", "debconf", "mmdebstrap", "debootstrap",
                       "live-installer", "debian", "iso", "preseed", "trixie",
                       "reprepro", "live-build", "installer-config", "dget",
                       "debhelper", "uscan", "piuparts", "lintian", "sbuild",
                       "pbuilder", "aptly")
    if any(re.search(r"(?<![a-z])" + re.escape(k) + r"(?![a-z])", name_lower)
           for k in debian_keywords):
        return DOMAIN_RULES["debian"]
    # Exact key match first (by category)
    for key in DOMAIN_RULES:
        if key == cat_lower:
            return DOMAIN_RULES[key]
    # Substring match by component name
    for key in DOMAIN_RULES:
        if key in name_lower:
            return DOMAIN_RULES[key]
    # Substring match by category
    for key in DOMAIN_RULES:
        if key in cat_lower:
            return DOMAIN_RULES[key]
    return """### Component-Specific Rules
- Keep `COMPONENT.toml` truthful (`description`, `provides`, `depends_on`) and run `make verify` in `sigmaos-work/SigmaOS/` when `[contract]` fields change.
- Load the domain skill matching this component's area (see §7) and treat the gates in `STATUS.md` §4.1/§4.1a as the definition of done.
- On the Debian edition, prefer apt/dpkg semantics, `--dry-run`-first destructive ops, UEFI+BIOS coverage, and preseed parity; on the Arch track, pacman/libalpm equivalents.
"""


# ---------------------------------------------------------------------------
# Read STATUS.md for current status
# ---------------------------------------------------------------------------

def read_status(repo_path: Path) -> dict[str, str]:
    status_path = repo_path / "STATUS.md"
    info: dict[str, str] = {
        "working_state": "Not recorded",
        "maturity": "Not recorded",
        "test_evidence": "Not recorded",
        "next_milestone": "Not recorded",
        "ci_workflows": "Not recorded",
        "git_state": "Not recorded",
    }
    if not status_path.exists():
        return info
    text = status_path.read_text(encoding="utf-8", errors="replace")

    def field(label: str) -> str:
        m = re.search(rf"\*\*{re.escape(label)}\*\*:\s*([^\n]+)", text)
        return m.group(1).strip() if m else ""

    def pick(*labels: str) -> str:
        for label in labels:
            value = field(label)
            if value:
                return value
        return "Not recorded"

    info["working_state"] = pick("Working State")
    info["maturity"] = pick("Declared Maturity", "Maturity")
    info["test_evidence"] = pick("Test Evidence")
    info["next_milestone"] = pick("Next Milestone")
    info["ci_workflows"] = pick("CI Workflows")
    info["git_state"] = pick("Git State")
    return info


# ---------------------------------------------------------------------------
# Read COMPONENT.toml
# ---------------------------------------------------------------------------

def read_component(repo_path: Path) -> dict[str, Any] | None:
    comp_path = repo_path / "COMPONENT.toml"
    if not comp_path.exists():
        return None
    with open(comp_path, "rb") as f:
        data = tomllib.load(f)
    return data


# ---------------------------------------------------------------------------
# Read COMPONENTS-ACTIVE.toml (rich hub metadata)
# ---------------------------------------------------------------------------

def read_active_registry(hub_path: Path) -> dict[str, dict[str, Any]]:
    """Parse COMPONENTS-ACTIVE.toml including tier section headers."""
    reg_path = hub_path / "COMPONENTS-ACTIVE.toml"
    if not reg_path.exists():
        return {}
    text = reg_path.read_text(encoding="utf-8", errors="replace")
    registry: dict[str, dict[str, Any]] = {}
    current_tier: str | None = None

    # Parse line by hand to capture tier section comments
    in_component = False
    comp_name = ""
    comp_fields: dict[str, Any] = {}

    for line in text.splitlines():
        stripped = line.strip()

        # Detect tier section headers
        tier_match = re.match(r"^#\s*──\s*Tier\s+(\d+)\s*:", stripped)
        if tier_match:
            current_tier = f"Tier {tier_match.group(1)}"
            continue

        # Detect connector section
        if re.match(r"^#\s*──\s*Connector", stripped):
            current_tier = "Connector / Control Plane"
            continue

        # Start of a component
        if stripped == "[[component]]":
            if comp_name and comp_fields:
                comp_fields["_tier"] = current_tier
                registry[comp_name] = comp_fields
            in_component = True
            comp_name = ""
            comp_fields = {}
            continue

        if not in_component:
            continue

        # Parse key = "value"
        m = re.match(r'^(\w+)\s*=\s*"([^"]*)"$', stripped)
        if m:
            key, val = m.group(1), m.group(2)
            if key == "name":
                comp_name = val
            else:
                comp_fields[key] = val
            continue

        # Parse depends_on = ["a", "b"] (single line)
        m = re.match(r'^depends_on\s*=\s*\[(.*)\]$', stripped)
        if m:
            items = [x.strip().strip('"') for x in m.group(1).split(",") if x.strip()]
            comp_fields["depends_on"] = items
            continue

        # Parse provides = ["a", "b"] (single line)
        m = re.match(r'^provides\s*=\s*\[(.*)\]$', stripped)
        if m:
            items = [x.strip().strip('"') for x in m.group(1).split(",") if x.strip()]
            comp_fields["provides"] = items
            continue

    # Last component
    if comp_name and comp_fields:
        comp_fields["_tier"] = current_tier
        registry[comp_name] = comp_fields

    return registry


# ---------------------------------------------------------------------------
# Generate SKILL.md content
# ---------------------------------------------------------------------------

def component_kebab(name: str) -> str:
    """Convert component name to kebab-case skill name."""
    raw = re.sub(r"^sigmaos[-]?", "", name, flags=re.IGNORECASE)
    raw = raw.lower()
    raw = re.sub(r"[^a-z0-9]+", "-", raw)
    return raw.strip("-")


def generate_skill(
    component_name: str,
    comp_data: dict[str, Any] | None,
    active_data: dict[str, Any] | None,
    status_info: dict[str, str],
) -> str:
    kebab = component_kebab(component_name)

    # Merge data: active registry overrides individual COMPONENT.toml
    comp_section: dict[str, Any] = {}
    contract: dict[str, Any] = {}
    maturity: dict[str, Any] = {}
    tier: str | None = None

    if comp_data:
        comp_section = comp_data.get("component", {})
        contract = comp_data.get("contract", {})
        maturity = comp_data.get("maturity", {})

    if isinstance(maturity, str):
        maturity = {"status": maturity}
    elif not isinstance(maturity, dict):
        maturity = {}

    if active_data:
        tier = active_data.get("_tier")
        # Active registry fields take precedence for description/category/language
        for key in ("description", "category", "language", "license", "version"):
            if key in active_data and active_data[key]:
                comp_section[key] = active_data[key]
        if "depends_on" in active_data:
            contract["depends_on"] = active_data["depends_on"]
        if "provides" in active_data:
            contract["provides"] = active_data["provides"]

    description = comp_section.get("description", "No description")
    language = comp_section.get("language", "unknown")
    license_str = comp_section.get("license", "GPL-3.0-or-later")
    version = comp_section.get("version", "0.1.0")
    kind = comp_section.get("kind", "component")
    category = comp_section.get("category", "")
    # Ignore meaningless category values
    if category in ("sigmaos", "", "None", "unknown"):
        category = ""
    # Fallback: check [component.metadata] for category
    if not category and comp_data:
        metadata = comp_data.get("component", {}).get("metadata", {})
        meta_cat = metadata.get("category", "")
        if meta_cat not in ("sigmaos", "", "None", "unknown"):
            category = meta_cat
    # Fallback: derive category from kind
    if not category:
        kind_cat_map = {
            "package_manager": "Package Management",
            "package-management": "Package Management",
            "kernel": "kernel",
            "desktop": "Desktop",
            "storage": "storage",
            "security": "Security",
            "network": "Network",
            "system": "system",
            "cli_tool": "Utilities",
            "system_tool": "Utilities",
            "component": "Utilities",
        }
        category = kind_cat_map.get(kind, "Utilities")
    # Final override: component name hints for package-related repos
    name_lower = component_name.lower()
    if any(k in name_lower for k in ("dpkg", "apt", "debconf", "mmdebstrap")):
        category = "Package Management"

    provides = contract.get("provides", [])
    depends_on = contract.get("depends_on", [])
    provides_str = ", ".join(f'"{p}"' for p in provides) if provides else "None declared"
    depends_str = ", ".join(f'"{d}"' for d in depends_on) if depends_on else "None declared"

    tier_line = f"| **Tier** | {tier if tier else 'Not recorded'} |"

    gaps = category_gaps(category)
    gap_rows = "\n".join(
        f"| {g['competitor']} | {g['feature']} | {g['sigmaos_status']} | {g['gap']} | {g['action']} |"
        for g in gaps
    )
    gap_header = "| Competitor OS | Equivalent Feature | SigmaOS Status | Gap | Action |\n|---------------|-------------------|----------------|-----|--------|"

    gate = verification_gate(language)
    rules = domain_rules(category, component_name)

    def fill(key: str, fallback: str) -> str:
        value = status_info.get(key, "Not recorded")
        return value if value != "Not recorded" else fallback

    maturity_status = str(maturity.get("status", "")).strip() or "Unspecified"
    status_working = fill("working_state", maturity_status)
    status_maturity = fill("maturity", maturity_status)
    status_evidence = fill("test_evidence", str(maturity.get("test_evidence", "")).strip() or "Run the verification gate before claiming done")
    status_milestone = fill("next_milestone", str(maturity.get("next_milestone", "")).strip() or "Not recorded")
    status_ci = fill("ci_workflows", "None detected")
    status_git = fill("git_state", "Run `git status` / `git log @{u}..HEAD`")

    return f"""---
name: sigmaos-{kebab}-maintenance
description: Maintenance rules, current status, competitor gap analysis, and verification gates for {component_name}.
---

# {component_name} — Component Maintenance Skill

Use this skill whenever modifying `{component_name}` code, tests, manifests, or documentation.

## 1. Component Identity

| Field | Value |
|-------|-------|
| **Name** | `{component_name}` |
| **Kebab** | `{kebab}` |
| **Description** | {description} |
| **Version** | {version} |
| **Kind** | {kind} |
| **Category** | {category} |
| **Language** | {language} |
| **License** | {license_str} |
{tier_line}
| **Provides** | {provides_str} |
| **Depends on** | {depends_str} |

## 2. Current Status

- **Working State:** {status_working}
- **Maturity:** {status_maturity}
- **Test Evidence:** {status_evidence}
- **Next Milestone:** {status_milestone}
- **CI Workflows:** {status_ci}
- **Git State:** {status_git}

## 3. Rules & Guidelines

### 3.1 Non-Negotiable Directives (all SigmaOS repos)

- **SigmaOS Identity Only:** No upstream distro names, trademarks, or project references in shipped code, CLI output, comments, or UI strings. Internal skills and gap matrices may name competitors for benchmarking only.
- **No Demo, No Stub:** Every scaffold, `todo!()`, `unimplemented!()`, or dummy output must be real, tested, production-ready code before the work is considered done.
- **No Unsafe Code:** Rust crates enforce `#![forbid(unsafe_code)]` at the crate root. Exceptions only for kernel/driver/FFI crates with explicit, justified, reviewed `unsafe` blocks.
- **GPL-3.0-or-later:** All SigmaOS components carry `GPL-3.0-or-later`. Never introduce an incompatible license or strip license headers.
- **Zero Hardcoded Secrets:** No API keys, tokens, passwords, or private keys in source, configuration files, or logs. Use environment variables or `SigmaOS-secret-manager`.

### 3.2 Component-Specific Rules

{rules}

### 3.3 Build & Test Commands

{gate}

## 4. Competitor Gap Analysis

Compare this component against open-source operating system equivalents. Never surface competitor names in shipped code or UI — use them only in internal skills, gap matrices, and wiki benchmarks.

{gap_header}
{gap_rows}

## 5. Verification Gate (before any commit)

{gate}

For `[contract]` (`provides` / `depends_on`) changes, also run:
```sh
make verify   # in sigmaos-work/SigmaOS/
```

## 6. Fleet Sync Requirements

- Keep `COMPONENT.toml` truthful: `description` must not be a placeholder, `provides` and `depends_on` must be accurate.
- Keep `AGENTS.md` current — must reference this skill and build/test commands.
- Keep `tools-sigmaos.sh` functional (`info`, `test`, `build`, `check`, `status` commands).
- Keep `wiki/` free of `$comp` placeholders; sync to GitHub Wiki (`SigmaOS.wiki.git`).
- Keep `STATUS.md` dated and accurate.
- Run `make verify` in `sigmaos-work/SigmaOS/` when `[contract]` fields change.

## 7. How to Apply This Skill

AI agents must load this skill before modifying `{component_name}`:

```
Load: ~/.agents/skills/sigmaos-universal-component-maintenance/SKILL.md
Load: ~/.agents/skills/sigmaos-engineering-principles-extended/SKILL.md
Load: .agents/skills/sigmaos-{kebab}-maintenance/SKILL.md
Load: skills/sigmaos-{kebab}-maintenance/SKILL.md   (alternate path)
```

For domain-specific rules (Debian packaging, kernel development, desktop GUI, network protocols, security/auth, storage/filesystem), also load the matching domain skill from `~/.agents/skills/`.
"""


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def find_repos(work_dir: Path, repo_name: str | None = None) -> list[Path]:
    if repo_name:
        p = work_dir / repo_name
        return [p] if p.is_dir() else []
    return sorted([d for d in work_dir.iterdir() if d.is_dir() and d.name.startswith("SigmaOS-")])


def main() -> int:
    repo_filter = None
    generate_all = False

    args = sys.argv[1:]
    for i, arg in enumerate(args):
        if arg == "--all":
            generate_all = True
        elif arg == "--repo" and i + 1 < len(args):
            repo_filter = args[i + 1]

    if not generate_all and not repo_filter:
        print("Usage: generate_repo_skills.py --repo SigmaOS-foo | --all", file=sys.stderr)
        return 2

    repos = find_repos(WORK, repo_filter)
    if not repos:
        print(f"No repos found{f' matching {repo_filter}' if repo_filter else ''}", file=sys.stderr)
        return 1

    # Load rich hub metadata
    hub_path = ROOT
    active_registry = read_active_registry(hub_path)
    print(f"Loaded {len(active_registry)} entries from COMPONENTS-ACTIVE.toml")

    created = 0
    skipped = 0

    for repo_path in repos:
        comp_name = repo_path.name
        comp_data = read_component(repo_path)
        status_info = read_status(repo_path)
        if status_info.get("ci_workflows") == "Not recorded":
            wf_dir = repo_path / ".github" / "workflows"
            if wf_dir.is_dir():
                wfs = sorted(p.name for p in wf_dir.glob("*.yml")) + sorted(
                    p.name for p in wf_dir.glob("*.yaml")
                )
                status_info["ci_workflows"] = ", ".join(wfs) if wfs else "None detected"
        active_data = active_registry.get(comp_name)

        skill_content = generate_skill(comp_name, comp_data, active_data, status_info)

        kebab = component_kebab(comp_name)

        # Write to .agents/skills/<kebab>-maintenance/SKILL.md
        agents_skills_dir = repo_path / ".agents" / "skills" / f"sigmaos-{kebab}-maintenance"
        agents_skills_dir.mkdir(parents=True, exist_ok=True)
        (agents_skills_dir / "SKILL.md").write_text(skill_content, encoding="utf-8")

        # Also write to skills/<kebab>-maintenance/SKILL.md (alternate convention)
        skills_dir = repo_path / "skills" / f"sigmaos-{kebab}-maintenance"
        skills_dir.mkdir(parents=True, exist_ok=True)
        (skills_dir / "SKILL.md").write_text(skill_content, encoding="utf-8")

        created += 1
        if created % 100 == 0:
            print(f"  ... {created} skills created")

    print(f"\nGenerated {created} per-repo SKILL.md files (skipped {skipped})")
    print(f"Each repo has skill at: .agents/skills/sigmaos-<kebab>-maintenance/SKILL.md")
    print(f"And alternate: skills/sigmaos-<kebab>-maintenance/SKILL.md")
    return 0


if __name__ == "__main__":
    sys.exit(main())
