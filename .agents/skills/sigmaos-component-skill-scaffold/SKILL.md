---
name: sigmaos-component-skill-scaffold
description: Template and standard for creating per-repo SigmaOS component maintenance skills. Every SigmaOS-* component repository must have its own SKILL.md at .agents/skills/<component>-maintenance/SKILL.md (or skills/<component>-maintenance/SKILL.md) containing repo-specific rules, current status, competitor gap analysis, and verification gates.
---

# SigmaOS Component Skill Scaffold

This scaffold defines the standard structure for per-repo SigmaOS component maintenance skills. Every `SigmaOS-*` component repository carries a 4-skill set in `.agents/skills/*/SKILL.md` (generated/maintained by `SigmaOS/scripts/generate_fleet_skills.py`):
- `<repo>-maintenance/SKILL.md` — component status, `COMPONENT.toml` contract, domain rules, competitor gaps, verification gate.
- `sigmaos-debian-mint-parity/SKILL.md` — multi-distro parity rules (Arch, Bodhi, CachyOS, Debian `trixie`, elementary OS, Fedora, Gentoo, Kali, Mint, Pop!_OS, Qubes OS).
- `sigmaos-testing-and-verification/SKILL.md` — `autopkgtest`/`piuparts`-style clean-room verification, AAA + FIRST tests, `#![forbid(unsafe_code)]`.
- `sigmaos-docs-wiki-and-security/SKILL.md` — `README.md`/`STATUS.md`/`wiki/Home.md`/`SigmaOS.wiki` sync, `GPL-3.0-or-later`, zero secrets, origin-leak audit.

For creating missing components or upgrading existing ones end-to-end, also load `sigmaos-missing-component-development`. Every primary `<repo>-maintenance/SKILL.md` must contain:

1. **Repo identity** — name, description, language, category, tier
2. **Current status** — working state, maturity, test evidence, next milestone
3. **Rules & guidelines** — repo-specific development and maintenance rules
4. **Competitor gap analysis** — how this component compares to open-source OS equivalents
5. **Verification gate** — commands that must pass before any change is complete
6. **Fleet sync** — COMPONENT.toml, AGENTS.md, tools-sigmaos.sh, wiki/ synchronization

---

## 1. Skill Header (YAML front matter)

```yaml
---
name: sigmaos-<component>-maintenance
description: <one-line description of this component's maintenance rules>
---
```

Replace `<component>` with the kebab-case component name (e.g., `sigmaos-kernel`, `sigmaos-package-manager`, `sigmaos-desktop`).

---

## 2. Component Identity

| Field | Source | Example |
|-------|--------|---------|
| Component name | `COMPONENT.toml` `[component].name` | `SigmaOS-kernel` |
| Description | `COMPONENT.toml` `[component].description` | `SigmaOS kernel core` |
| Category | `COMPONENT.toml` category / COMPONENTS-ACTIVE.toml | `Platform` |
| Language | `COMPONENT.toml` / build system | `rust`, `shell`, `python` |
| Tier | COMPONENTS-ACTIVE.toml tier (0-5) | `0` |
| Provides | `COMPONENT.toml` `[contract].provides` | `["kernel", "scheduler", "vfs"]` |
| Depends on | `COMPONENT.toml` `[contract].depends_on` | `[]` |
| License | `COMPONENT.toml` license | `GPL-3.0-or-later` |
| Repo URL | `COMPONENT.toml` / COMPONENTS-ACTIVE.toml | `https://github.com/AaryanSinghChauhan09/SigmaOS-kernel` |

---

## 3. Current Status (populate from STATUS.md and git)

- **Working State:** Implemented / Planned / Experimental
- **Maturity:** Implemented / In Development / Planned
- **Test Evidence:** What `cargo test` / equivalent proves
- **Next Milestone:** Next concrete deliverable
- **CI Workflows:** `ci.yml`, `component-ci.yml` presence
- **Git State:** Branch, remote, last commit, dirty paths

---

## 4. Repo-Specific Rules & Guidelines

### 4.1 Non-Negotiable Directives (all SigmaOS repos)

- **SigmaOS Identity Only:** No upstream distro names, trademarks, or project references in shipped code, CLI output, comments, or UI strings.
- **No Demo, No Stub:** Every scaffold, `todo!()`, `unimplemented!()`, or dummy output must be real, tested code.
- **No Unsafe Code:** Rust crates enforce `#![forbid(unsafe_code)]`.
- **GPL-3.0-or-later:** All components carry this license.
- **Zero Hardcoded Secrets:** No API keys, tokens, passwords in source. Use env vars or `SigmaOS-secret-manager`.

### 4.2 Component-Specific Rules

<Add rules specific to this component's domain — e.g., kernel memory-safety rules, package-manager transaction rules, desktop compositor frame-pacing rules, etc.>

### 4.3 Build & Test Commands

<Specify commands for this component — e.g. `cargo build`, `cargo test`, `bash -n`, `make verify`, etc.>

---

## 5. Competitor Gap Analysis

Compare this component against open-source operating system equivalents:

| Competitor OS | Equivalent Feature | SigmaOS Status | Gap | Action |
|--------------|-------------------|----------------|-----|--------|
| Arch Linux | pacman, makepkg, arch-audit | | | |
| Debian | dpkg, apt, debconf | | | |
| NixOS | declarative config, flakes, rollback | | | |
| Omarchy | Hyprland + WezTerm, minimal base | | | |
| openSUSE Slowroll | staged rolling, YaST, Btrfs+Snapper | | | |
| RHEL / Rocky | SELinux, systemd, cockpit | | | |
| FreeBSD | base system, ports, jails | | | |
| Ubuntu | snap, netplan, cloud-init | | | |

Never surface competitor names in shipped code or UI — use them only in internal skills, gap matrices, and wiki benchmarks.

---

## 6. Verification Gate (before any commit)

```sh
# Rust components
cargo fmt --all -- --check
cargo clippy --all-targets --all-features -- -D warnings
cargo build
cargo test

# Shell-only components
bash -n <script.sh>

# Contract changes
make verify   # in sigmaos-work/SigmaOS/
```

---

## 7. Fleet Sync Requirements

- Keep `COMPONENT.toml` truthful (description, provides, depends_on, maturity).
- Keep `AGENTS.md` current — must reference this skill and build/test commands.
- Keep `tools-sigmaos.sh` functional (`info`, `test`, `build`, `check`, `status` commands).
- Keep `wiki/` free of `$comp` placeholders; sync to GitHub Wiki.
- Keep `STATUS.md` dated and accurate.
- Run `make verify` in `sigmaos-work/SigmaOS/` when `[contract]` fields change.

---

## 8. How to Apply This Skill

AI agents must load this skill before modifying any SigmaOS-* component repository:

```
Load: ~/.agents/skills/sigmaos-universal-component-maintenance/SKILL.md
Load: ~/.agents/skills/sigmaos-engineering-principles-extended/SKILL.md
Load: .agents/skills/sigmaos-<component>-maintenance/SKILL.md   (per-repo)
Load: skills/sigmaos-<component>-maintenance/SKILL.md           (per-repo, alt path)
```

---

## Extension

For domain-specific rules (Debian packaging, kernel development, desktop GUI, network protocols, security/auth, storage/filesystem), also load the matching domain skill from `~/.agents/skills/`.