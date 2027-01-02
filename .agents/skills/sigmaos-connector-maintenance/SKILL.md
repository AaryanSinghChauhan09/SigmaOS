---
name: sigmaos-connector-maintenance
description: Maintain the SigmaOS central connector, component registry (COMPONENTS.toml), consolidation map, fleet hub scripts, and GitHub Wiki sync.
---

# SigmaOS Connector Maintenance & Governance Skill

Use this skill whenever modifying `SigmaOS` (`COMPONENTS.toml`, `COMPONENTS-ACTIVE.toml`, `CONSOLIDATION.toml`, `scripts/`, `templates/`, or `wiki/`).

## 1. Source of Truth

- `COMPONENTS.toml`: central registry of all SigmaOS component repositories.
- `CONSOLIDATION.toml`: canonical suite mappings and archival targets.
- `scripts/sigma_hub.sh` & `Makefile`: fleet orchestration (`make verify`, `make sync-wiki`, `make hub-*`).
- `wiki/Fleet-Development-Program.md`: staged program and audit log.
- `SigmaOS.wiki/Future-Plan-Linux-and-BSD-Parity.md` & `SigmaOS.wiki/Competitor-Parity-And-Gap-Matrix.md`: cross-distro parity roadmap and gap matrix.

## 2. Rules & Open-Source OS Parity

- **No Demo & No Stub:** all fleet scripts must be real, idempotent, support `--dry-run`, and pass `bash -n` with `set -euo pipefail`.
- **SigmaOS Identity Only:** maintain `GPL-3.0-or-later` and SigmaOS branding; keep external distro comparisons as internal engineering benchmarks.
- **Registry Truthfulness:** never invent unverified maturity, dependencies, or test claims. Run `make verify` after any registry or script change.
- **Security & Git Hygiene:** single `main` branch, zero hardcoded secrets, no stale tags/releases.

## 3. Mandatory Verification Gate

```sh
make verify
```

## 4. Debian-Derived Governance Practices

- **`debian/rules`-style gate ordering:** run cheap static checks (TOML parse, `bash -n`, registry audit) before expensive ones (full builds); fail fast at the first red gate.
- **Changelog for the registry:** every `COMPONENTS.toml` semantic change ships with a dated `note`/commit explaining why — registry diffs are code review, not noise.
- **Maintainer-script idempotence:** `sigma_hub.sh` operations (`sync`, `upgrade`, `create`) must be safe to re-run and support `--dry-run` before any mutation.
- **Epoch/version discipline:** component versions follow SemVer; breaking contract changes bump major and update `depends_on` consumers in the same commit.
- **Diversion-safe edits:** when consolidating/archiving, preserve old→new name mappings in `CONSOLIDATION.toml` — never silently orphan dependents.
