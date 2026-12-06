---
name: fleet-hygiene
description: Audit and clean the SigmaOS-* fleet — registry truth, dead code, committed artifacts, unpushed work. Inspired by Debian archive maintenance and BSD ports MOVED/portlint sweeps.
---

# Fleet Hygiene

Use for periodic fleet-wide audits: finding dead commands, committed binaries, stale references, registry drift, unpushed commits, or deciding what to consolidate. Modeled on Debian's archive maintenance (bucket brigade, REMOVE bugs), BSD ports' `MOVED`/`portlint` sweeps, and Arch's repo-cleanup passes.

## The distro pattern being copied

| Distro practice | SigmaOS equivalent |
|---|---|
| Debian archive REMOVE bugs: packages leaving the archive with notice | repo archival is reversible-preferred: archive, don't delete; verify uniqueness first |
| `MOVED` file: every rename has a recorded old→new path | registry history + `SIGMAOS_FORK.md` record renames; never silent moves |
| `portlint`: mechanical checks every port must pass | the scan checklist below — run fleet-wide, fix per-repo |
| Debian `lintian` archive-wide: same policy everywhere | `sigmaos-principles` rules apply identically to every repo |
| Bucket brigade: one team owns the transition | one commit per repo per concern; uniform commit style across the fleet |
| Debian `debian/watch` mass-bump days | coordinated sweeps (e.g., SHA-pinning, rebrand passes) with per-repo commits |

## Standard sweeps (run in this order)

1. **Git state.** Every repo: clean worktree, `main` only, no unpushed commits (`git status`, `git log @{u}..HEAD`). Push stranded work; investigate dirty trees before touching them — a peer session may be mid-task.
2. **Registry truth.** `make verify` in `SigmaOS/` — registry parses, no dupes, `COMPONENT.toml` coverage, origin URLs match registry, no phantom entries.
3. **Dead commands.** Scan for launchers exec'ing paths that don't exist (`$ROOT_DIR/scripts/*`, `$SCRIPT_DIR/*` targets), commands referenced by menus/dispatchers but absent, `.desktop` `Exec=`/`Icon=` pointing at unshipped names.
4. **Committed artifacts.** ELF/binaries, `__pycache__`, build outputs, `.pyc`, large blobs tracked in git — should be gitignored, not committed.
5. **Branding residue.** `omarchy`/`omacom` references that are NOT intentional (live upstream infra, upstream attribution, wire-contract names, archive/legacy dirs). Classify before editing — see `upstream-watch`.
6. **Manifest honesty.** `COMPONENT.toml [maturity]` status vs reality; `provides`/`depends_on` vs actual interfaces; stale `next_milestone`.
7. **Workflow integrity.** CI YAML parses; action SHAs pinned; fetch URLs resolve (the `pkgbuilds/` 404 class of bug); secrets never in workflows.

## Sweep discipline

- **One concern per commit, one repo per commit.** Never batch unrelated repos into one commit; never mix a branding fix with a functional fix in the same commit.
- **Verify before mass-editing.** Sample-check each repo class before scripting a sweep; a pattern that fits 95% may be intentional in the other 5%.
- **Peer-session awareness.** Multiple agents may work the fleet concurrently. Re-check `git status` immediately before committing; use pathspec-limited commits (`git commit -- <path>`) so staged work from others isn't swept in; expect push races and retry/fetch rather than force.
- **Log everything.** Keep a sweep log (OK/FAIL per repo); failures get investigated, not silently skipped.
- **Don't save locally, push to GitHub** — work only counts once pushed (fleet rule).

## Consolidation rules (archive, don't delete)

- Verify each group isn't unique work before archiving (compare `src/`, tests, docs — byte-identical clones with only branding diffs are safe; divergent implementations are not).
- `provides` capability collisions are legitimate when they name real alternate implementations; duplicates of the SAME implementation are not.
- Remote archival is reversible-preferred; local checkouts can be removed after remote archive is confirmed.
- Record the consolidation decision (which kept, which archived, why) in the connector's `CONSOLIDATION.toml` or wiki.

## Anti-patterns

- Deleting repos instead of archiving
- "Fixing" intentional upstream references (infra URLs, attribution, wire contracts)
- Mass sed sweeps without per-class verification
- Committing over a dirty worktree or another agent's staged changes
- Leaving the sweep log unreviewed — every FAIL needs an explanation
