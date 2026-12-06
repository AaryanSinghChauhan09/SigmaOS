---
name: release-engineering
description: Version, tag, changelog and publish SigmaOS components — Debian release-process discipline, BSD revision bumps, Fedora dist-git provenance.
---

# Release Engineering

Use when cutting a release, tagging a component, publishing packages or ISO images, or reasoning about version numbers anywhere in the fleet. Modeled on Debian's release-team process (debian/changelog, migrations, point releases), BSD ports' `PORTREVISION` discipline, and Fedora dist-git's tag+lookaside provenance.

## The distro pattern being copied

| Distro practice | SigmaOS equivalent |
|---|---|
| Debian `debian/changelog`: one entry per upload, never rewritten | `CHANGELOG.md` append-only; git history is the changelog of record |
| Debian point releases: stable updates are minimal diffs | patch releases touch only what changed; no drive-by refactors in a release commit |
| BSD `PORTREVISION`: bump revision when only packaging changes | `pkgrel` bump for recipe-only changes; `pkgver` bump for upstream changes |
| Fedora dist-git: every build traces to a tag + lookaside sources | releases trace to a git tag; sources pinned by checksum in the recipe |
| Debian `debhelper` compat levels / `debian/NEWS` | `next_milestone`/`test_evidence` in `COMPONENT.toml [maturity]` |
| Debian snapshot/archive: old releases stay installable | GitHub releases kept; ISO/pkg repos keep prior versions where feasible |
| Release-team freeze: RC period before final | `stable`/`rc`/`edge` channel discipline — promote deliberately, not by accident |

## Versioning rules

- **Semantic versioning** for components (`MAJOR.MINOR.PATCH`); `MAJOR` for contract breaks (`provides`/`depends_on` changes), `MINOR` for features, `PATCH` for fixes.
- **The git tag is the version.** Where a build derives its version (`git describe`, tag archives), do not hardcode a second copy in the tree — one source of truth (CMake `GIT_TAG` fallback patterns exist in the fleet; follow the repo's own convention).
- **CalVer where the project already uses it** — match the repo's existing scheme; never mix schemes in one repo.
- **`pkgrel` vs `pkgver`** (Arch rule): upstream version change → `pkgver` bump + `pkgrel=1`; packaging-only change → `pkgrel` increment. Epoch only for real downgrades.

## Release checklist

1. **Freeze scope.** List what ships; everything else stays on `main`/next. One concern per release commit.
2. **Changelog entry.** User-facing changes only, newest first, version header. No internal refactor noise.
3. **Tests green at the tag.** `make verify` (connector), component test suites, `bash -n`/`cargo test`/`ctest` as applicable — run on the exact commit being tagged, not a later one.
4. **Tag.** Annotated tag `vX.Y.Z` on `main` (or the repo's tag convention). Push tag and `main` together.
5. **GitHub release.** `gh release create vX.Y.Z --generate-notes`, then edit notes to the short user-facing list. Attach built artifacts the repo's workflow produces.
6. **Downstream pickup.** If a pkg repo consumes the release (e.g., SigmaOS-pkg-core sync bumps `pkgver`/checksum), verify the sync ran or open the bump PR yourself.
7. **Registry/maturity.** Update `COMPONENT.toml [maturity]` `status`/`test_evidence`/`next_milestone` if the release changes them; keep `COMPONENTS.toml` truthful.
8. **Channel promotion.** Move `stable`/`rc`/`edge` pointers only through the channel mechanism (`sigmaos-channel-set`, mirrorlists), never by editing files on user machines.

## Provenance & integrity

- Sources in recipes are pinned (tarball URL + checksum + vendored PGP key where upstream signs).
- Release artifacts are built by CI from the tag, not uploaded from a laptop.
- Signing/notarization is a maintainer-authority step — agents prepare everything up to the signing boundary and stop (see mac-installer/mac-vm authorization rules).

## Anti-patterns

- Version numbers duplicated in source AND tag AND changelog that can drift
- Releases cut from dirty worktrees or unpushed commits
- Changelog entries that are commit-message dumps
- Tagging before tests pass "to save time"
- Rewriting published changelog/history (Debian rule: changelog is append-only)
- Promoting a channel by hand-editing mirrorlists instead of the channel tool
