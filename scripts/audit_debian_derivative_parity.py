#!/usr/bin/env python3
"""Audit Debian & Debian-derivative parity, safety, and hygiene across SigmaOS.

Checks:
  1. SigmaOS-ISO Debian live profile pinning (`trixie`, no floating `stable`),
     `signed-by=` keyring discipline (no `apt-key`), PipeWire audio parity, and
     ephemeral `/run` live-credential service presence.
  2. Canonical Debian & derivative-inspired SigmaOS components for
     `COMPONENT.toml`, `STATUS.md`, `AGENTS.md`, `.agents/skills/*/SKILL.md`,
     `GPL-3.0-or-later`, `#![forbid(unsafe_code)]` (Rust), and `tests/`.
  3. Presence of Debian & derivative skills in `SigmaOS/skills/`.

Usage:
  python3 scripts/audit_debian_derivative_parity.py [--json] [--fleet-root PATH]
"""

from __future__ import annotations

import argparse
import json
import sys
import tomllib
from dataclasses import asdict, dataclass
from pathlib import Path

CANONICAL_DEBIAN_COMPONENTS: tuple[str, ...] = (
    "SigmaOS-dpkg",
    "SigmaOS-dpkg-deb",
    "SigmaOS-dpkg-buildflags",
    "SigmaOS-dpkg-buildpackage",
    "SigmaOS-dpkg-dev",
    "SigmaOS-dpkg-divert",
    "SigmaOS-dpkg-maintscript-helper",
    "SigmaOS-dpkg-mergechangelogs",
    "SigmaOS-dpkg-parsechangelog",
    "SigmaOS-dpkg-repack",
    "SigmaOS-dpkg-scan",
    "SigmaOS-dpkg-source",
    "SigmaOS-apt",
    "SigmaOS-apt-cacher-ng",
    "SigmaOS-apt-cdrom",
    "SigmaOS-apt-extracttemplates",
    "SigmaOS-apt-file",
    "SigmaOS-apt-ftparchive",
    "SigmaOS-apt-key",
    "SigmaOS-apt-listbugs",
    "SigmaOS-apt-listchanges",
    "SigmaOS-apt-mark",
    "SigmaOS-apt-mint",
    "SigmaOS-apt-show-source",
    "SigmaOS-apt-transport-https",
    "SigmaOS-apt-transport-tor",
    "SigmaOS-apt-utils",
    "SigmaOS-aptdaemon",
    "SigmaOS-aptitude",
    "SigmaOS-apparmor",
    "SigmaOS-aptkit",
    "SigmaOS-autopkgtest",
    "SigmaOS-daemon-apt",
    "SigmaOS-deb-to-pkg",
    "SigmaOS-debc",
    "SigmaOS-debconf",
    "SigmaOS-debdiff",
    "SigmaOS-debhelper",
    "SigmaOS-debian-app-runner",
    "SigmaOS-debian-compat",
    "SigmaOS-debian-installer",
    "SigmaOS-debootstrap",
    "SigmaOS-debsums",
    "SigmaOS-debtags",
    "SigmaOS-devscripts",
    "SigmaOS-mmdebstrap",
    "SigmaOS-needrestart",
    "SigmaOS-piuparts",
    "SigmaOS-pkgs-deb",
    "SigmaOS-preseed",
    "SigmaOS-quilt",
    "SigmaOS-repoman",
    "SigmaOS-reprepro",
    "SigmaOS-sbuild",
    "SigmaOS-tasksel",
    "SigmaOS-ufw",
    "SigmaOS-unattended-upgrades",
    "SigmaOS-update-alternatives",
    "SigmaOS-alsa-subsystem",
    "SigmaOS-audio-manager",
    "SigmaOS-automated-installation",
    "SigmaOS-betteroffice",
    "SigmaOS-blueman",
    "SigmaOS-bluetooth-manager",
    "SigmaOS-bluetoothd",
    "SigmaOS-bootloader-installation",
    "SigmaOS-bootloader-theme",
    "SigmaOS-btrfs",
    "SigmaOS-bubblewrap",
    "SigmaOS-calamares",
    "SigmaOS-checkmate",
    "SigmaOS-chrony",
    "SigmaOS-cloud-init",
    "SigmaOS-cinnamon",
    "SigmaOS-cinnamon-control-center",
    "SigmaOS-cinnamon-desktop",
    "SigmaOS-cinnamon-menus",
    "SigmaOS-cinnamon-screensaver",
    "SigmaOS-cinnamon-settings-daemon",
    "SigmaOS-cinnamon-themes",
    "SigmaOS-craft",
    "SigmaOS-cron",
    "SigmaOS-cups-filters",
    "SigmaOS-dbus",
    "SigmaOS-default-application-manager",
    "SigmaOS-dhcp-client",
    "SigmaOS-dhcp-relay",
    "SigmaOS-display-manager",
    "SigmaOS-dns-over-tls",
    "SigmaOS-dnssec-validation",
    "SigmaOS-dracut",
    "SigmaOS-file-manager-system",
    "SigmaOS-firejail",
    "SigmaOS-firmware-manager",
    "SigmaOS-firewall",
    "SigmaOS-flatpak-builder",
    "SigmaOS-flatpak-manager2",
    "SigmaOS-flatpak-portals",
    "SigmaOS-flatpak-sandbox-management",
    "SigmaOS-fwupd",
    "SigmaOS-genoffice",
    "SigmaOS-grub",
    "SigmaOS-grub-configurator",
    "SigmaOS-hidpi-daemon",
    "SigmaOS-ilovepdf",
    "SigmaOS-init",
    "SigmaOS-init-openrc",
    "SigmaOS-init-runit",
    "SigmaOS-init-systemd",
    "SigmaOS-initramfs",
    "SigmaOS-initramfs-tools",
    "SigmaOS-kernel-debian",
    "SigmaOS-kernel-mint",
    "SigmaOS-kernelstub",
    "SigmaOS-debtap",
    "SigmaOS-declarative-operating-system-configuration",
    "SigmaOS-nixos-configuration",
    "SigmaOS-libudev0-shim",
    "SigmaOS-lightdm",
    "SigmaOS-lightdm-settings",
    "SigmaOS-lintian",
    "SigmaOS-linux-debian",
    "SigmaOS-linux-mint",
    "SigmaOS-list-unreleased",
    "SigmaOS-live-build",
    "SigmaOS-live-environment",
    "SigmaOS-live-installer",
    "SigmaOS-live-iso",
    "SigmaOS-live-media",
    "SigmaOS-live-usb-builder",
    "SigmaOS-logrotate",
    "SigmaOS-lxc",
    "SigmaOS-macchanger",
    "SigmaOS-man-db",
    "SigmaOS-mangohud",
    "SigmaOS-mint",
    "SigmaOS-mint-drawing",
    "SigmaOS-mint-drivers",
    "SigmaOS-mint-editor",
    "SigmaOS-mint-encryption-tool",
    "SigmaOS-mintbackup",
    "SigmaOS-mintinstall",
    "SigmaOS-mintlocale",
    "SigmaOS-mintnanny",
    "SigmaOS-mintsources",
    "SigmaOS-mintstick",
    "SigmaOS-mintupdate",
    "SigmaOS-mx-tools",
    "SigmaOS-netplan",
    "SigmaOS-nvidia-settings",
    "SigmaOS-polkit",
    "SigmaOS-popsicle",
    "SigmaOS-pve-manager",
    "SigmaOS-session-manager2",
    "SigmaOS-startup-manager",
    "SigmaOS-subiquity",
    "SigmaOS-system-tools",
    "SigmaOS-system76-power",
    "SigmaOS-timeshift",
    "SigmaOS-tor",
    "SigmaOS-webapp-manager",
    "SigmaOS-systemd",
    "SigmaOS-systemd-automount",
    "SigmaOS-systemd-boot",
    "SigmaOS-systemd-coredump",
    "SigmaOS-systemd-cryptsetup",
    "SigmaOS-systemd-dependency-graph",
    "SigmaOS-systemd-firstboot",
    "SigmaOS-systemd-fsck",
    "SigmaOS-systemd-generator",
    "SigmaOS-systemd-homed",
    "SigmaOS-systemd-importd",
    "SigmaOS-systemd-machined",
    "SigmaOS-systemd-mount",
    "SigmaOS-systemd-notifications",
    "SigmaOS-systemd-nspawn",
    "SigmaOS-systemd-oomd",
    "SigmaOS-systemd-path",
    "SigmaOS-systemd-repart",
    "SigmaOS-systemd-resource-control",
    "SigmaOS-systemd-sockets",
    "SigmaOS-systemd-startup-ordering",
    "SigmaOS-systemd-sysctl",
    "SigmaOS-systemd-sysusers",
    "SigmaOS-systemd-targets",
    "SigmaOS-systemd-timers",
    "SigmaOS-systemd-tmpfiles",
    "SigmaOS-systemd-transient",
    "SigmaOS-systemd-watchdog",
    "SigmaOS-udev",
    "SigmaOS-udev-rules",
    "SigmaOS-udevd",
    "SigmaOS-changelog",
    "SigmaOS-doctor",
    "SigmaOS-welcome",
)


@dataclass
class CheckResult:
    name: str
    passed: bool
    detail: str


def check_iso_debian_profile(fleet_root: Path) -> list[CheckResult]:
    results: list[CheckResult] = []
    iso_dir = fleet_root / "SigmaOS-ISO"
    if not iso_dir.is_dir():
        results.append(CheckResult("SigmaOS-ISO checkout", False, f"missing {iso_dir}"))
        return results

    build_script = iso_dir / "scripts" / "build_debian_live.sh"
    auto_cfg = iso_dir / "iso" / "debian-live" / "auto" / "config"
    for label, path in (("build_debian_live.sh", build_script), ("auto/config", auto_cfg)):
        if not path.is_file():
            results.append(CheckResult(f"ISO {label} exists", False, f"missing {path}"))
            continue
        text = path.read_text(encoding="utf-8", errors="ignore")
        has_trixie = "trixie" in text
        has_floating_stable = "--distribution stable" in text or '--distribution "stable"' in text
        results.append(
            CheckResult(
                f"ISO {label} pins trixie",
                has_trixie and not has_floating_stable,
                "trixie pinned" if (has_trixie and not has_floating_stable) else "missing trixie or uses floating stable",
            )
        )

    debian_live_dir = iso_dir / "iso" / "debian-live"
    apt_key_hits: list[str] = []
    if debian_live_dir.is_dir():
        for p in debian_live_dir.rglob("*"):
            if p.is_file() and p.suffix in {".sh", ".chroot", ".binary", ".list", ""}:
                try:
                    content = p.read_text(encoding="utf-8", errors="ignore")
                except OSError:
                    continue
                if "apt-key" in content:
                    apt_key_hits.append(str(p.relative_to(iso_dir)))
    results.append(
        CheckResult(
            "ISO Debian profile avoids deprecated apt-key",
            len(apt_key_hits) == 0,
            "clean" if not apt_key_hits else f"found apt-key in {', '.join(apt_key_hits)}",
        )
    )

    pkg_lists = list((debian_live_dir / "config" / "package-lists").glob("*.list*")) if debian_live_dir.is_dir() else []
    pkg_text = "\n".join(p.read_text(encoding="utf-8", errors="ignore") for p in pkg_lists if p.is_file())
    has_pipewire = "pipewire" in pkg_text and "wireplumber" in pkg_text
    has_pulse = "pulseaudio" in pkg_text.splitlines()
    results.append(
        CheckResult(
            "ISO Debian profile uses PipeWire + WirePlumber",
            has_pipewire and not has_pulse,
            "pipewire + wireplumber present" if (has_pipewire and not has_pulse) else "check audio package list",
        )
    )

    cred_service = list(debian_live_dir.rglob("*sigmaos-live-credentials.service")) if debian_live_dir.is_dir() else []
    results.append(
        CheckResult(
            "ISO Debian profile has ephemeral live-credentials service",
            len(cred_service) > 0,
            str(cred_service[0].relative_to(iso_dir)) if cred_service else "missing sigmaos-live-credentials.service",
        )
    )

    deb822_sources = debian_live_dir / "config" / "includes.chroot" / "etc" / "apt" / "sources.list.d" / "sigmaos-debian-trixie.sources"
    deb822_ok = False
    if deb822_sources.is_file():
        stxt = deb822_sources.read_text(encoding="utf-8", errors="ignore")
        deb822_ok = "Suites: trixie trixie-updates" in stxt and "trixie-security" in stxt and "Signed-By:" in stxt
    results.append(
        CheckResult(
            "ISO Debian profile ships deb822 trixie + security sources",
            deb822_ok,
            str(deb822_sources.relative_to(iso_dir)) if deb822_ok else "missing or invalid deb822 trixie sources",
        )
    )

    unattended_cfg = debian_live_dir / "config" / "includes.chroot" / "etc" / "apt" / "apt.conf.d" / "50sigmaos-unattended-upgrades"
    unattended_ok = unattended_cfg.is_file() and 'Automatic-Reboot "false"' in unattended_cfg.read_text(encoding="utf-8", errors="ignore")
    results.append(
        CheckResult(
            "ISO Debian profile configures unattended security updates",
            unattended_ok,
            str(unattended_cfg.relative_to(iso_dir)) if unattended_ok else "missing 50sigmaos-unattended-upgrades",
        )
    )

    preseed_cfg = debian_live_dir / "config" / "includes.installer" / "preseed.cfg"
    preseed_ok = preseed_cfg.is_file() and "unattended-upgrades" in preseed_cfg.read_text(encoding="utf-8", errors="ignore")
    results.append(
        CheckResult(
            "ISO Debian profile ships installer preseed.cfg",
            preseed_ok,
            str(preseed_cfg.relative_to(iso_dir)) if preseed_ok else "missing includes.installer/preseed.cfg",
        )
    )

    pkgs_deb_dist = fleet_root / "SigmaOS-pkgs-deb" / "repo" / "conf" / "distributions.in"
    pkgs_deb_pkgs = fleet_root / "SigmaOS-pkgs-deb" / "packages"
    pkgs_overlay = fleet_root / "SigmaOS-pkgs" / "debian" / "sigmaos-meta" / "debian" / "control"
    pkgs_dist = fleet_root / "SigmaOS-pkgs" / "debian" / "conf" / "distributions"
    overlay_deb_ok = (
        pkgs_deb_dist.is_file()
        and pkgs_deb_pkgs.is_dir()
        and "Codename: trixie-sigmaos" in pkgs_deb_dist.read_text(encoding="utf-8", errors="ignore")
    )
    overlay_legacy_ok = (
        pkgs_overlay.is_file()
        and pkgs_dist.is_file()
        and "Codename: trixie-sigmaos" in pkgs_dist.read_text(encoding="utf-8", errors="ignore")
    )
    overlay_ok = overlay_deb_ok or overlay_legacy_ok
    results.append(
        CheckResult(
            "SigmaOS-pkgs-deb ships trixie-sigmaos deb overlay",
            overlay_ok,
            "SigmaOS-pkgs-deb/repo/conf/distributions.in + packages/" if overlay_deb_ok else (
                "SigmaOS-pkgs/debian/sigmaos-meta + conf/distributions" if overlay_legacy_ok else "missing trixie-sigmaos overlay"
            ),
        )
    )
    return results


def check_component_repo(repo_dir: Path) -> CheckResult:
    name = repo_dir.name
    if not (repo_dir / ".git").exists():
        return CheckResult(name, False, "not checked out locally")

    missing: list[str] = []
    for req in ("COMPONENT.toml", "STATUS.md", "AGENTS.md", "LICENSE"):
        if not (repo_dir / req).is_file():
            missing.append(req)
    if not list(repo_dir.glob(".agents/skills/*/SKILL.md")):
        missing.append(".agents/skills/*/SKILL.md")

    comp_toml = repo_dir / "COMPONENT.toml"
    cargo_toml = repo_dir / "Cargo.toml"
    lic = ""
    if comp_toml.is_file():
        try:
            data = tomllib.loads(comp_toml.read_text(encoding="utf-8"))
            comp = data.get("component", {})
            lic = comp.get("license", "") or comp.get("metadata", {}).get("license", "")
        except Exception as exc:
            missing.append(f"invalid COMPONENT.toml ({exc})")
    if not lic and cargo_toml.is_file():
        try:
            cdata = tomllib.loads(cargo_toml.read_text(encoding="utf-8"))
            lic = cdata.get("package", {}).get("license", "")
        except Exception:
            pass
    if lic and lic != "GPL-3.0-or-later":
        missing.append(f"license={lic!r}")
    elif not lic:
        missing.append("missing GPL-3.0-or-later license")

    if (repo_dir / "Cargo.toml").is_file():
        rs_files = list((repo_dir / "src").rglob("*.rs")) if (repo_dir / "src").is_dir() else []
        has_forbid_unsafe = any("forbid(unsafe_code)" in p.read_text(encoding="utf-8", errors="ignore") for p in rs_files)
        if not has_forbid_unsafe:
            missing.append("#![forbid(unsafe_code)]")
        if not (repo_dir / "tests").is_dir() or not any((repo_dir / "tests").iterdir()):
            missing.append("tests/")

    origin_hints = ("inspired by linux mint", "linux mint timeshift", "linux mint repos", "ubuntu/mint-family")
    for doc in ("COMPONENT.toml", "README.md", "STATUS.md", "wiki/Home.md"):
        p = repo_dir / doc
        if p.is_file():
            low = p.read_text(encoding="utf-8", errors="ignore").lower()
            for hint in origin_hints:
                if hint in low:
                    missing.append(f"origin hint {hint!r} in {doc}")

    if missing:
        return CheckResult(name, False, f"missing/invalid: {', '.join(missing)}")
    return CheckResult(name, True, "compliant")


def check_connector_skills(sigma_root: Path) -> list[CheckResult]:
    results: list[CheckResult] = []
    for skill in ("sigmaos-debian-derivative-development", "sigmaos-debian-parity-and-packaging"):
        path = sigma_root / "skills" / skill / "SKILL.md"
        results.append(
            CheckResult(
                f"Skill {skill}",
                path.is_file() and path.stat().st_size > 200,
                str(path.relative_to(sigma_root)) if path.is_file() else "missing",
            )
        )
    return results


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--json", action="store_true", help="Emit JSON report")
    parser.add_argument("--fleet-root", type=Path, default=None, help="Override fleet root directory")
    args = parser.parse_args()

    sigma_root = Path(__file__).resolve().parents[1]
    fleet_root = args.fleet_root.resolve() if args.fleet_root else sigma_root.parent

    results: list[CheckResult] = []
    results.extend(check_connector_skills(sigma_root))
    results.extend(check_iso_debian_profile(fleet_root))
    for comp in CANONICAL_DEBIAN_COMPONENTS:
        results.append(check_component_repo(fleet_root / comp))

    passed = sum(1 for r in results if r.passed)
    failed = len(results) - passed

    if args.json:
        print(
            json.dumps(
                {
                    "total": len(results),
                    "passed": passed,
                    "failed": failed,
                    "checks": [asdict(r) for r in results],
                },
                indent=2,
            )
        )
    else:
        print("=== SigmaOS Debian & Derivative Parity Audit ===")
        for r in results:
            badge = "PASS" if r.passed else "FAIL"
            print(f"  [{badge}] {r.name}: {r.detail}")
        print(f"Summary: {passed}/{len(results)} passed, {failed} failed")

    return 0 if failed == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
