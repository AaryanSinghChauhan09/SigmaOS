---
name: upstream-watch
description: Track upstream projects, manage fork deltas and patches — Debian watch/uscan/quilt model applied to SigmaOS forks.
---

# Upstream Watch

Use when a `SigmaOS-*` repo is a fork of an upstream project (Omarchy, omacom/*, or any third-party source), when syncing upstream changes, or when deciding whether a fix belongs upstream or in the fork. Modeled on Debian's `debian/watch` + `uscan` + `quilt` patch series, BSD ports' `DISTINFO`/`patches/`/`MOVED` files, and Fedora's `%autosetup` + lookaside model.

## The distro pattern being copied

| Distro practice | SigmaOS equivalent |
|---|---|
| `debian/watch`: machine-readable upstream URL+version regex | `docs/SIGMAOS_FORK.md`: records upstream repo, fork point, license, what changed |
| `uscan`: report upstream updates without applying them | scheduled/manual upstream diff review; bump deliberately, not on a timer blindly |
| `quilt push/pop` + `debian/patches/series`: ordered, named, documented patches | fork delta kept minimal and identifiable; patches carry a reason and upstream link |
| Debian `repack`/`watch` filenaming: upstream tarball → debian orig tarball | pristine upstream sources; never commit generated/vendor blobs without provenance |
| BSD `MOVED`: when a port moves trees, record old→new | repo renames recorded in registry history, not silent moves |
| Fedora `lookaside`: sources cached by checksum, builds reproducible | pinned `source=` + checksums in recipes; no VCS checkout at build time |
| Debian rule: fix bugs upstream first | upstream-first policy — report/PR upstream before carrying a permanent patch |

## Fork discipline (the SigmaOS-specific part)

- **`SIGMAOS_FORK.md` is the watch file.** Every fork documents: upstream URL, fork point commit/tag, license, the reason for the fork, and the intended end-state (full rebrand? permanent divergence? track-forever?).
- **Minimal delta.** The fork exists for SigmaOS identity and integration, not to fork-and-freeze. Every local change should be either (a) mechanical rebrand, (b) SigmaOS integration, or (c) a fix that upstream should also get.
- **Upstream-first for real fixes.** A bug fix that upstream would want goes upstream as a PR/issue FIRST (reference `omacom/omarchy#NNNNN` style in commit/PR). Only carry a permanent patch when upstream can't or won't take it — and write the reason next to the code.
- **Live upstream infra stays upstream.** `pkgs.omarchy.org`, `omarchy.org` mirrors, `geo.omarchy.org`, signing-key WKD — SigmaOS consumes these until SigmaOS runs its own equivalents (sigmaos.org is parked). Don't "fix" working upstream URLs to dead SigmaOS ones.
- **Deployed-contract names stay stable.** Signature namespaces, enrolled-device record formats, released artifact names (e.g., `omarchy-m-test-report`, `omarchy-mac-*` images) are wire contracts — renaming breaks installed machines. Schema/docs must describe what code actually uses.

## Sync procedure

1. **Diff upstream.** Fetch upstream default branch; `git log HEAD..upstream/main --oneline` and `git diff` the files the fork actually touches (ignore pure rebrand churn).
2. **Classify each upstream change:** rebrand-irrelevant (skip), mechanical (re-apply rename), semantic (port carefully), conflicting (resolve by intent, not by text).
3. **Apply in small commits** — one upstream change or one logical group per commit, message says what changed for the user.
4. **Re-run the full test suite** after sync; a clean merge is not a verified merge.
5. **Update `SIGMAOS_FORK.md`** fork-point and last-sync notes.

## Patch organization

- Keep fork deltas reviewable: prefer config/declarative overrides over scattered code edits.
- A patch that exists because "upstream does X wrong" must name the upstream issue/PR and the condition for removing it.
- Never carry a patch that reverts an upstream security fix without a documented, reviewed reason.

## Anti-patterns

- Silent drift: fork falls hundreds of commits behind with no sync record
- "Fixing" live upstream infra URLs to nonexistent SigmaOS domains
- Renaming wire-contract strings (signature namespaces, artifact names, on-disk formats) without a migration path
- Carrying patches upstream already fixed (check before re-applying)
- `SIGMAOS_FORK.md` missing or stale — every fork must have one
