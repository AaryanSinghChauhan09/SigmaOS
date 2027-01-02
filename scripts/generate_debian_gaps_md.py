#!/usr/bin/env python3
"""generate_debian_gaps_md.py — generate a factual DEBIAN-GAPS.md in every
SigmaOS* repository under --fleet-dir detailing the concrete gaps between
its current state and a production Debian Linux derivative component.

Usage: generate_debian_gaps_md.py [--fleet-dir DIR] [--dry-run]
"""
from __future__ import annotations

import argparse
import tomllib
from pathlib import Path

FLEET_DEFAULT = Path(__file__).resolve().parent.parent.parent


def load_packaged_components(fleet: Path) -> set[str]:
    clist = fleet / "SigmaOS-pkgs-deb" / "tests" / "components.list"
    out: set[str] = set()
    if clist.is_file():
        for line in clist.read_text(encoding="utf-8", errors="replace").splitlines():
            line = line.strip()
            if not line or line.startswith("#") or "|" not in line:
                continue
            _, builder = line.split("|", 1)
            repo = builder.split("/", 1)[0].strip()
            if repo:
                out.add(repo)
    return out


def read_component_toml(repo_dir: Path) -> dict:
    ct = repo_dir / "COMPONENT.toml"
    if not ct.is_file():
        return {}
    try:
        return tomllib.loads(ct.read_text(encoding="utf-8", errors="replace"))
    except Exception:
        return {}


def inspect_rust(repo_dir: Path) -> dict:
    has_cargo = (repo_dir / "Cargo.toml").is_file()
    if not has_cargo:
        return {"is_rust": False}
    src_dir = repo_dir / "src"
    rs_files = list(src_dir.rglob("*.rs")) if src_dir.is_dir() else []
    texts = [f.read_text(encoding="utf-8", errors="replace") for f in rs_files]
    has_forbid = any("forbid(unsafe_code)" in t for t in texts)
    has_unsafe = any("unsafe " in t or "unsafe{" in t for t in texts)
    tests_dir = repo_dir / "tests"
    has_tests = (tests_dir.is_dir() and any(tests_dir.glob("*.rs"))) or any(
        "#[test]" in t for t in texts
    )
    return {
        "is_rust": True,
        "has_forbid": has_forbid,
        "has_unsafe": has_unsafe,
        "has_tests": has_tests,
    }


def inspect_repo(repo_dir: Path, packaged_repos: set[str]) -> str:
    name = repo_dir.name
    meta = read_component_toml(repo_dir)
    comp = meta.get("component", {})
    contract = meta.get("contract", {})
    maturity = meta.get("maturity", {})

    desc = comp.get("description") or f"{name} — SigmaOS component"
    lang = comp.get("language") or ("rust" if (repo_dir / "Cargo.toml").is_file() else "shell/config")
    status = maturity.get("status") or maturity.get("level") or "unspecified"
    next_ms = maturity.get("next_milestone") or "None declared"
    provides = contract.get("provides") or []
    depends = contract.get("depends_on") or []

    rust = inspect_rust(repo_dir)
    is_infra = name in ("SigmaOS", "SigmaOS-meta", "SigmaOS-ISO", "SigmaOS-pkgs-deb")
    has_build_deb = (repo_dir / "scripts" / "build-deb.sh").is_file() or (
        repo_dir / "debian" / "control"
    ).is_file()
    in_overlay = name in packaged_repos
    has_debian_dir = (repo_dir / "debian").is_dir()
    has_tests_dir = (
        (repo_dir / "tests").is_dir() and any((repo_dir / "tests").iterdir())
    ) or (
        name == "SigmaOS-ISO" and (repo_dir / "scripts" / "ci").is_dir()
    )
    has_ci = (repo_dir / ".github" / "workflows").is_dir() and any(
        (repo_dir / ".github" / "workflows").glob("*.yml")
    )
    has_changelog = (repo_dir / "CHANGELOG.md").is_file() or (
        repo_dir / "debian" / "changelog"
    ).is_file()
    has_license = (repo_dir / "LICENSE").is_file() or (
        repo_dir / "debian" / "copyright"
    ).is_file()
    has_wiki = (repo_dir / "wiki" / "Home.md").is_file()

    gaps: list[str] = []

    # 1. Packaging & APT overlay gaps (for component packages, not infra/umbrella repos)
    if not is_infra:
        if not has_build_deb:
            gaps.append(
                "- [ ] **Debian `.deb` builder missing:** Add `scripts/build-deb.sh` (or `debian/control` + `debian/rules`) with `Architecture`, `Depends`, `Description`, `conffiles`, `changelog.Debian.gz`, DEP-5 `copyright`, and compressed manpage(s)."
            )
        if not in_overlay:
            gaps.append(
                "- [ ] **Not registered in `trixie-sigmaos` APT overlay:** Register this component in `SigmaOS-pkgs-deb/tests/components.list` so it is built, lintian-checked, and published to `trixie-sigmaos`."
            )
        if not has_debian_dir:
            gaps.append(
                "- [ ] **Missing `debian/` metadata:** Add `debian/changelog` and DEP-5 `debian/copyright` for reproducible `.deb` packaging."
            )

    # 2. Memory safety & test coverage gaps
    if rust["is_rust"]:
        if rust["has_unsafe"]:
            gaps.append(
                "- [ ] **Eliminate `unsafe` FFI/raw-pointer usage:** Refactor `unsafe` blocks in `src/` to safe `std`/`rustix`/`nix` abstractions and enforce `#![forbid(unsafe_code)]` at crate roots."
            )
        elif not rust["has_forbid"]:
            gaps.append(
                "- [ ] **Enforce `#![forbid(unsafe_code)]`:** Add `#![forbid(unsafe_code)]` to `src/lib.rs` and `src/main.rs`."
            )
        if not rust["has_tests"] and not has_tests_dir:
            gaps.append(
                "- [ ] **Add AAA unit & integration tests:** Add `tests/*.rs` CLI/library tests covering normal paths, boundary values, and deterministic failure paths."
            )
    else:
        if not has_tests_dir:
            gaps.append(
                "- [ ] **Add automated test suite (`tests/`):** Add `bash -n`/smoke/integration tests covering CLI flags, exit codes, and error paths."
            )

    # 3. Clean-room Debian QA & Policy gaps
    gaps.append(
        "- [ ] **Clean-room `piuparts` & `autopkgtest` (DEP-8):** Verify install -> upgrade -> purge lifecycle in a clean `debian:trixie` chroot (`piuparts`) and add `debian/tests/control` smoke tests."
    )
    gaps.append(
        "- [ ] **Reproducible build & multiarch parity:** Verify deterministic output with pinned `SOURCE_DATE_EPOCH` and cross-build parity for both `amd64` and `arm64`."
    )

    if not has_ci:
        gaps.append(
            "- [ ] **CI workflow missing:** Add `.github/workflows/ci.yml` running build, lint, tests, and `.deb` validation."
        )
    if not has_changelog:
        gaps.append(
            "- [ ] **Changelog missing:** Add `CHANGELOG.md` / `debian/changelog` tracking user-visible changes."
        )
    if not has_license:
        gaps.append(
            "- [ ] **License/DEP-5 copyright missing:** Add `LICENSE` (`GPL-3.0-or-later`) and `debian/copyright`."
        )
    if not has_wiki:
        gaps.append(
            "- [ ] **Wiki staging missing:** Add `wiki/Home.md`, `wiki/_Sidebar.md`, and `wiki/_Footer.md` and sync to GitHub Wiki."
        )

    # 4. Repo-specific distro gaps
    if name == "SigmaOS-ISO":
        gaps += [
            "- [ ] **`arm64` installer & first-boot E2E:** Add `arm64` QEMU unattended `d-i` install -> serial boot -> `sigmaos-base` smoke gate matching `amd64` BIOS+UEFI.",
            "- [ ] **UEFI Secure Boot (`shim-signed`):** Complete signed `shim` + MOK/kernel signing chain for installed `trixie` targets.",
            "- [ ] **Recovery / refresh partition:** Add a `/home`-preserving refresh/recovery install option in the installer.",
            "- [ ] **Physical hardware certification:** Validate suspend/resume, hybrid GPU, HiDPI fractional scaling, Wi-Fi/Bluetooth, and PipeWire on real laptops/desktops.",
        ]
    elif name == "SigmaOS-pkgs-deb":
        gaps += [
            "- [ ] **Automated `piuparts` + `autopkgtest` CI gate:** Run full install/upgrade/purge `piuparts` and DEP-8 `autopkgtest` on every published `.deb` in CI.",
            "- [ ] **Offline primary-key custody & `.buildinfo`:** Complete offline signing-key custody audit and publish `.buildinfo` + `diffoscope` reproducibility reports.",
        ]
    elif name in ("SigmaOS", "SigmaOS-meta"):
        gaps += [
            "- [ ] **Fleet consolidation & checkout parity:** Consolidate or check out remaining registry-only `SigmaOS-*` entries so `audit_debian_derivative_parity.py` reaches 100%.",
            "- [ ] **Init-freedom CI matrix:** Test `policy-rc.d` / `deb-systemd-helper` and OpenRC/runit/s6 unit adapters end-to-end.",
        ]

    lines = [
        f"# {name} — Gaps to Become a Complete Debian Linux Distribution Component",
        "",
        f"> **Component:** `{name}` · **Language:** `{lang}` · **Declared Status:** `{status}`",
        f"> **Description:** {desc}",
        "",
        "## Current Debian-Track Readiness Snapshot",
        "",
    ]
    if not is_infra:
        lines += [
            f"- **`.deb` Builder (`scripts/build-deb.sh` / `debian/control`):** {'Present' if has_build_deb else 'Missing'}",
            f"- **Registered in `SigmaOS-pkgs-deb` (`trixie-sigmaos`):** {'Yes' if in_overlay else 'No'}",
            f"- **`debian/` Packaging Metadata:** {'Present' if has_debian_dir else 'Missing'}",
        ]
    lines += [
        f"- **Tests (`tests/` or inline):** {'Present' if (rust.get('has_tests') or has_tests_dir) else 'Missing'}",
        f"- **CI Workflows (`.github/workflows/`):** {'Present' if has_ci else 'Missing'}",
        f"- **Wiki Staging (`wiki/Home.md`):** {'Present' if has_wiki else 'Missing'}",
    ]
    if rust["is_rust"]:
        safety = (
            "Enforced (`#![forbid(unsafe_code)]`)"
            if rust["has_forbid"]
            else ("Contains `unsafe` blocks" if rust["has_unsafe"] else "Missing `#![forbid(unsafe_code)]`")
        )
        lines.append(f"- **Rust Memory Safety:** {safety}")
    if provides:
        lines.append(f"- **Contract Provides:** {', '.join(f'`{p}`' for p in provides)}")
    if depends:
        lines.append(f"- **Contract Depends On:** {', '.join(f'`{d}`' for d in depends)}")
    lines += [
        f"- **Next Declared Milestone:** {next_ms}",
        "",
        "## Gaps to Fill for Full Debian Distribution Parity",
        "",
        *gaps,
        "",
        "## References",
        "",
        "- [SigmaOS Debian Edition & Packaging Guide](https://github.com/AaryanSinghChauhan09/SigmaOS/wiki/Debian-Edition-And-Packaging-Guide)",
        "- [SigmaOS Debian & Derivatives Gap Analysis](https://github.com/AaryanSinghChauhan09/SigmaOS/wiki/Debian-And-Derivatives-Gap-Analysis)",
        "- [SigmaOS-pkgs-deb Overlay](https://github.com/AaryanSinghChauhan09/SigmaOS-pkgs-deb)",
        "- [SigmaOS-ISO Live & Installer](https://github.com/AaryanSinghChauhan09/SigmaOS-ISO)",
        "",
    ]
    return "\n".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--fleet-dir", type=Path, default=FLEET_DEFAULT)
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()

    fleet: Path = args.fleet_dir
    packaged = load_packaged_components(fleet)

    written = unchanged = 0
    for repo_dir in sorted(fleet.glob("SigmaOS*")):
        if not repo_dir.is_dir():
            continue
        if repo_dir.name in ("SigmaOS-ISO.out.bak", "SigmaOS.wiki", "SigmaOS-ISO-Wiki"):
            continue
        if not (repo_dir / ".git").exists():
            continue
        content = inspect_repo(repo_dir, packaged)
        out = repo_dir / "DEBIAN-GAPS.md"
        if out.is_file() and out.read_text(encoding="utf-8", errors="replace") == content:
            unchanged += 1
            continue
        if not args.dry_run:
            out.write_text(content, encoding="utf-8")
        written += 1

    print(
        f"generate_debian_gaps_md: {written} written, {unchanged} unchanged (packaged_set={len(packaged)}, dry_run={args.dry_run})"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
