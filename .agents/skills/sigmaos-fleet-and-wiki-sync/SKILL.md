---
name: sigmaos-fleet-and-wiki-sync
description: Multi-repo fleet interconnectivity, COMPONENT.toml/COMPONENTS.toml registry maintenance, and GitHub Wiki synchronization for SigmaOS.
---

# SigmaOS Fleet & GitHub Wiki Synchronization

## 1. Multi-Repo Modularity & Interconnect
- Every component lives in its own `SigmaOS-<name>` repository with `COMPONENT.toml`, `AGENTS.md`, `README.md`, `tools-sigmaos.sh`, `.github/workflows/ci.yml`, and `wiki/`.
- Use `sigmaos-work/SigmaOS/scripts/sigma_hub.sh` (`make hub-*`) and `make verify` (`registry-audit`, `consolidation-audit`, `lint`, `doctor`) to keep `COMPONENTS.toml` and `CONSOLIDATION.toml` accurate.
- When improving one repo, check its `[contract] depends_on` and sibling suite repos so cross-repo interconnectivity improves together.

## 2. GitHub Wiki Consolidation & Sync
- Keep per-component `wiki/Home.md` and `wiki/<name>_Wiki.md` free of `$comp` template placeholders.
- Maintain the central **SigmaOS GitHub Wiki** (`https://github.com/AaryanSinghChauhan09/SigmaOS.wiki.git`) with:
  - Architecture & Swappable Stack Overview
  - Fleet & Consolidation Status
  - Competitor Parity & Gap Matrix (Arch, Omarchy, NixOS, Debian, Mint, openSUSE Slowroll, RHEL, Rocky, Ubuntu, BSD)
  - Future Development Plan & Logging/Error-Tracking Guidelines
- Sync both code (`git push origin main`) and wiki (`git push` to `.wiki.git`) after verification passes.

## 3. Debian-Derived Registry & Sync Practices

- **`debian/control`-style registry fidelity:** `COMPONENTS.toml` is the source of truth — field ordering, quoting, and continuation style must stay machine-stable so `make verify` diffs are meaningful.
- **Changelog discipline:** registry status changes (planned → implemented → published → archived/consolidated) get a dated note with evidence (test counts, CI run IDs), mirroring `changelog` entries.
- **Conffile/diversion awareness:** never overwrite maintainer-curated wiki pages or registry notes blindly — merge semantics, preserve human edits, and record old→new mappings for consolidations.
- **Reproducible wiki generation:** wiki trees must regenerate deterministically from registry + published-list; commit generated output only when the diff is explainable.
- **Atomic sync:** push code and wiki only after local verification passes; a half-synced fleet (code pushed, registry stale) is a release blocker.
