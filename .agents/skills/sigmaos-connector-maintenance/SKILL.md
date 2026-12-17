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

## 2. Rules & Open-Source OS Parity

- **No Demo & No Stub:** all fleet scripts must be real, idempotent, support `--dry-run`, and pass `bash -n` with `set -euo pipefail`.
- **SigmaOS Identity Only:** maintain `GPL-3.0-or-later` and SigmaOS branding; keep external distro comparisons as internal engineering benchmarks.
- **Registry Truthfulness:** never invent unverified maturity, dependencies, or test claims. Run `make verify` after any registry or script change.
- **Security & Git Hygiene:** single `main` branch, zero hardcoded secrets, no stale tags/releases.

## 3. Mandatory Verification Gate

```sh
make verify
```
