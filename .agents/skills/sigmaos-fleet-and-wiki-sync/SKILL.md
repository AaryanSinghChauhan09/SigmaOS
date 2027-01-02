---
name: sigmaos-fleet-and-wiki-sync
description: Multi-repo fleet interconnectivity, COMPONENT.toml/COMPONENTS.toml registry maintenance, and GitHub Wiki synchronization for SigmaOS.
---

# SigmaOS Fleet & GitHub Wiki Synchronization

## 1. Multi-Repo Modularity & Interconnect
- Every component lives in its own `SigmaOS-<name>` repository with `COMPONENT.toml`, `AGENTS.md`, `README.md`, `STATUS.md`, `CHANGELOG.md`, `tools-sigmaos.sh`, `.github/workflows/*.yml`, `.agents/skills/*/SKILL.md`, and `wiki/`.
- Use `sigmaos-work/SigmaOS/scripts/sigma_hub.sh` (`make hub-*`) and `make verify` (`registry-audit`, `consolidation-audit`, `lint`, `doctor`) to keep `COMPONENTS.toml` and `CONSOLIDATION.toml` accurate.
- When improving one repo, check its `[contract] depends_on` and sibling suite repos so cross-repo interconnectivity improves together.

## 2. Per-Component `wiki/` Standard
Every `SigmaOS-*` repository must carry a complete, SigmaOS-branded `wiki/` directory (free of `$comp` template placeholders and upstream origin leaks):
- `wiki/Home.md`: Component overview, `COMPONENT.toml` contract (`provides`/`depends_on`), CLI/API usage, and verification status.
- `wiki/Development-Plan.md`: Scope, roadmap & parity milestones, structured logging/error-tracking plan, swappable-stack & `.deb` packaging integration, and verification gate.
- `wiki/_Sidebar.md`: Standard navigation linking `Home.md`, `Development-Plan.md`, `SigmaOS`, `SigmaOS-meta`, and `SigmaOS-ISO`.
- `wiki/_Footer.md`: Component repository link, Issues link, and `SigmaOS/wiki` link.

Enrich stub or missing per-component wikis fleet-wide with:
```sh
python3 /home/aaryansinghchauhan/sigmaos-work/SigmaOS-meta/scripts/enrich_local_wikis.py
```

## 3. Central GitHub Wiki Consolidation & Sync
Maintain `SigmaOS/wiki/` and the central **SigmaOS GitHub Wiki** (`https://github.com/AaryanSinghChauhan09/SigmaOS.wiki.git`) with:
- `Home.md` (accurate `COMPONENTS.toml` counts and plan index)
- Architecture & Swappable Stack Overview (`OS-Layer-Architecture-Mapping.md`)
- Fleet & Consolidation Status (`Fleet-Status.md`, `Consolidation-Plan.md`)
- Competitor Parity & Gap Matrices (`Competitor-Parity-And-Gap-Matrix.md`, `Future-Plan-Linux-and-BSD-Parity.md`, `LFS-Core-Linux-GNU-Stack-Plan.md`, `Full-Fledged-Debian-OS-Plan.md`, `Missing-Linux-Distro-Components-Plan.md`)
- Per-component generated wiki pages (`SigmaOS-meta/scripts/generate_component_wiki.py`)

Sync both code (`git push origin main`) and wiki (`git push` to `SigmaOS.wiki`) after `make -C /home/aaryansinghchauhan/sigmaos-work/SigmaOS verify` passes.
