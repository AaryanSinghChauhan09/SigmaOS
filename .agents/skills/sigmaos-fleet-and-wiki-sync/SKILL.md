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

## 3. Wiki branch topology (critical)

The `SigmaOS.wiki.git` remote has **two divergent branches** and the live wiki
serves `HEAD -> master`:

- `master` — what GitHub actually renders. Keep it fast-forwarded to `main`.
- `main` — where `generate_component_wiki.py --write` commits land.

After every wiki regeneration/push, run `git push origin main:master` (or merge
`origin/master` into `main` first if master has unique commits) — pushing only
`main` leaves the public wiki stale. When merging master→main, component pages
may conflict; the newer full regen on `main` wins (`git checkout --ours`).

Publication status in generated pages is driven by `--published-list` (verified
`gh repo list` output), NOT by local checkouts — local clones are routinely
deleted after publish, so never key "pending publication" off the filesystem.

## 4. Registry source-of-truth trap (critical)

Two `COMPONENTS.toml` files exist and have **diverged on purpose**:

- `SigmaOS-meta/COMPONENTS.toml` — the **canonical wiki-generation source**
  (richer: real `provides`/`note`/`inspirations`/`visibility` coverage).
  `SigmaOS-meta/scripts/generate_component_wiki.py` reads it.
- `SigmaOS/COMPONENTS.toml` — the connector/lean copy (newer descriptions
  for recently verified work, sparser metadata).

Always regenerate `Component-*` wiki pages with **SigmaOS-meta's** script +
registry, e.g.:

```sh
cd SigmaOS-meta
python3 scripts/generate_component_wiki.py --wiki-dir ../SigmaOS.wiki \
    --write --published-list /tmp/published.txt   # gh repo list output
# and mirror into the repo's own wiki/ staging copy:
python3 scripts/generate_component_wiki.py --wiki-dir wiki --write \
    --published-list /tmp/published.txt
```

Regenerating from `SigmaOS/COMPONENTS.toml` silently drops provides/notes —
verify `git diff` on a known-rich page (e.g. `Component-SigmaOS-apt-cache.md`)
before committing.

Registry divergence rule (from SigmaOS-meta AGENTS.md): update each registry
in place; port field-level improvements (better `description`, new `provides`)
by component name — never wholesale-copy one file over the other.

## 5. Flat `SigmaOS-*.md` page regen hazards

The ~2,000 flat `SigmaOS-<name>.md` pages are NOT all machine-template:

- ~1,450 match the stub template (`> Part of [SigmaOS]` + `## Overview` +
  `## Build & Test` cargo block + See Also nav).
- ~578 are curated pages with real content (e.g. `SigmaOS-apt.md`,
  `SigmaOS-ISO.md`).
- Some template pages carry **curated Overview/Build&Test overrides** that
  are better than registry values (e.g. `SigmaOS-xinput.md`).

Never blanket-rewrite Overview or Build & Test sections — diff first and only
normalize pages whose content exactly matches the known-stale template output.
The `cargo build/test` block is also wrong for the ~340 non-Rust template
pages; leave it rather than guessing per-language commands.

## 6. Sub-wiki dirs (`SigmaOS-<name>/`)

Central-wiki subdirectories mirror each repo's `wiki/*.md`. Local checkouts
are sparse, so sync what exists: copy `SigmaOS-<repo>/wiki/*.md` →
`SigmaOS.wiki/SigmaOS-<repo>/`, but skip `SigmaOS-meta/wiki/` (it holds the
generated `Component-*` fleet index, already synced at top level).
