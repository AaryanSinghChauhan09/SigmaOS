---
name: pkgbuild-craft
description: Author, review, bump and verify SigmaOS-pkgs PKGBUILDs — makepkg/makepkg-lint workflow inspired by Arch devtools (namcap, pkgctl) and Debian lintian.
---

# PKGBUILD Craft

Use when creating or changing a recipe in `SigmaOS-pkgs/pkgbuilds/<name>/`. Modeled on Arch's packaging workflow (`makepkg` + `devtools`: `namcap`, `pkgctl repo-check`, `repo-add`, clean chroot builds) plus Debian's `lintian` static-analysis pass.

## The distro pattern being copied

| Distro practice | SigmaOS equivalent |
|---|---|
| Arch `makepkg --cleanbuild` in isolated chroot | build must not depend on host state; verify in clean root/container |
| `namcap`: lint installed package for missing/extra deps | audit `depends` vs actual linked libs (`ldd`, `namcap` if available) |
| Debian `lintian`: policy checks on binary packages | checklist below — every recipe passes before merge |
| Debian `debian/watch` + `uscan`: upstream version tracking | `upstream-watch` skill — bump `pkgver`/`pkgrel` deliberately |
| Arch `[extra]` rule: split `-debug`/`-docs`, minimal `depends` | `depends` runtime-only, `makedepends` build-only, `checkdepends` test-only |
| Debian conffile handling (`conffiles`, `.dpkg-dist`) | `backup=` array in `.PKGINFO` → `.pacnew`/`.pacsave` |
| Fedora `%autosetup` + lookaside: pristine sources, no VCS at build | `source=()` pinned tarballs + sha256 (+ vendored PGP keys) |

## Recipe rules (SigmaOS-pkgs contract)

- **pkgname/pkgbase/arch/provides/replaces changes need `release/owners.json` update** via `bin/release-owners <package>` — never hand-edit directory lines. `approved` lines are maintainer-only.
- **Signing keys are vendored**: every `validpgpkeys` fingerprint ships as `pkgbuilds/<package>/keys/pgp/<FINGERPRINT>.asc`. `tests/pgp-keys-vendored.sh` fails otherwise. Never fetch keys at build time (the 2026-11-11 keyserver outage rule).
- **No network at build for keys**: `build/`, `bin/build`, `helpers/`, workflows, PKGBUILDs never run `gpg --recv-keys`/`--receive-keys`/key downloads.
- **A recipe change doesn't rebuild without `pkgver`/`pkgrel` bump.**
- **`.install` scriptlets** use the `_srcpath` resolver for renamed payload paths; they run under `set -e`-safe pacman hooks semantics.

## Authoring checklist

1. `pkgname`, `pkgver`, `pkgrel=1`, `pkgdesc`, `arch`, `url`, `license`, `install=` (if scriptlet).
2. `depends` — runtime libs only, no build tools, no `-git`/`-svn` in depends.
3. `makedepends` — compilers, cmake/autotools, `pkgconf`, headers-adding `-dev` packages.
4. `checkdepends` — test frameworks (`check`/`makepkg --check` runs them).
5. `source` — pinned upstream tarball(s); `sha256sums`/`b2sums` for every file; `validpgpkeys` + vendored key when upstream signs.
6. `backup=(...)` for real conffiles under `/etc` — pacman then does `.pacnew`/`.pacsave`.
7. `build()`/`check()`/`package()` — `check()` holds the test suite; empty `check()` is fine, missing tests are not hidden.
8. `# Maintainer:` line normalized to the SigmaOS convention used by sibling recipes.

## Verification before merge

```sh
bash -n <scriptlets>
makepkg -f --noconfirm          # or the repo's bin/build --package <name>
# install into a clean root and run:
pacman -U --root /tmp/pkgroot --dbpath /tmp/pkgroot/var/lib/pacman <pkg>.pkg.tar.zst
ldd /tmp/pkgroot/usr/bin/<bin>  # unsatisfied libs => missing depends
namcap <pkg>.pkg.tar.zst        # if available
```

Run the repo's own gates: `tests/pgp-keys-vendored.sh`, `self-tests`, lifecycle tests (`passwordless-package-lifecycle.py`).

## Anti-patterns (lintian-equivalent rejects)

- `depends` containing build-only tools; `makedepends` containing runtime libs
- `source` pointing at git branches / unpinned URLs / `|| true` fetches
- Fetching PGP keys or tarballs at build time
- `.install` writing outside its package's owned paths
- `pkgver` with `-git`/`-rc` suffixes on release builds; epoch without reason
- Copying another distro's packaging metadata verbatim — adapt to pacman semantics
