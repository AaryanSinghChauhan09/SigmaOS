# Fleet Connector & Control Plane

Sovereign, modular operating system — two base tracks:

- **Arch-derived** — stock Arch kernel/userspace, `pacman`/`libalpm`
  package authority, Hyprland live ISO (`SigmaOS-ISO` archiso profile).
- **Debian-derived** — Debian trixie base via live-build, d-i preseed
  installer, signed `trixie-sigmaos` apt overlay (`SigmaOS-pkgs-deb`).

This repository is the **fleet connector/control plane**: the component
registry (`COMPONENTS.toml`), consolidation maps, templates, and the
`scripts/sigma_hub.sh` fleet-ops hub. Per-component source of truth for
registry metadata is `SigmaOS-meta/COMPONENTS.toml`.

## Try it

**Arch track (live ISO):**

```sh
git clone https://github.com/AaryanSinghChauhan09/SigmaOS-ISO.git
cd SigmaOS-ISO
scripts/build_archiso.sh --validate-only   # check the profile
scripts/build_archiso.sh --docker           # build on any Linux host
# or download the rolling ISO from SigmaOS-ISO releases
```

**Debian track (live + install):**

```sh
# download sigmaos-debian-rolling release assets (ISO .part files + sha256)
cat sigmaos-debian-amd64.hybrid.iso.*.part > sigmaos-debian-amd64.hybrid.iso
sha256sum -c sigmaos-debian-amd64.hybrid.iso.sha256
# boot in QEMU/firmware, or install unattended — the ISO ships a
# credential-free d-i preseed (guided LVM, trixie mirror, xfce-desktop)
```

Once installed, SigmaOS packages come from the signed `trixie-sigmaos`
apt overlay — see "Debian edition readiness" below for its current state.

## Repository map

| Repository | Responsibility |
|---|---|
| [SigmaOS](https://github.com/AaryanSinghChauhan09/SigmaOS) | Fleet connector: registry, templates, hub (this repo) |
| [SigmaOS-meta](https://github.com/AaryanSinghChauhan09/SigmaOS-meta) | Control plane: `COMPONENTS.toml` registry source of truth, `make verify` |
| [SigmaOS-ISO](https://github.com/AaryanSinghChauhan09/SigmaOS-ISO) | Archiso + Debian live-build profiles, installer payload/preseed, QEMU e2e, rolling releases |
| [SigmaOS-repo](https://github.com/AaryanSinghChauhan09/SigmaOS-repo) | Signed `repo.sigmaos` pacman overlay (Arch track) |
| [SigmaOS-pkgs-deb](https://github.com/AaryanSinghChauhan09/SigmaOS-pkgs-deb) | `trixie-sigmaos` reprepro overlay, metapackages, signed `InRelease` |
| `SigmaOS-*` components | 4,428 modular components registered in `SigmaOS-meta/COMPONENTS.toml` |

## Debian edition readiness (release gates)

Ordered like a Debian/Mint release checklist — each gate must be green
before the Debian track is "ready to use":

1. **Installer e2e green** — `SigmaOS-ISO` `debian-installer-e2e` QEMU job
   (unattended d-i install → filesystem verify → installed-system boot).
2. **Overlay repo live** — `SigmaOS-pkgs-deb` publishes `trixie-sigmaos` +
   `-security` with GPG-signed `InRelease`, served over HTTPS and
   referenced by `SIGMAOS_DEB_REPO_URL`.
3. **GPG custody** — release/signing keys held by maintainers; reproducible
   double-build SHA-256 match verified.
4. **Component `.deb` parity** — every `scripts/build-deb.sh` repo passes
   lintian clean (changelog, conffiles, stripped binaries, copyright
   `License-Reference`). Fleet sweep done 2026-12.
5. **Upgrade path** — snapshot pinning documented; `sigmaos-changelog`
   feeds `debian/changelog` for dpkg tooling.
6. **Docs truthful** — each packaged component's `STATUS.md` carries a
   "Debian-track readiness" section listing its open gates.

Component roles: `SigmaOS-ISO` (live-build, d-i preseed, e2e) ·
`SigmaOS-pkgs-deb` (reprepro overlay + metapackages) ·
`SigmaOS-changelog` (`debian/changelog` emission) ·
`SigmaOS-reprepro` (archive manager) · `SigmaOS-dpkg-*`/`SigmaOS-apt-*`
(Debian tool parity, all `.deb`-packaged).

## For AI agents

- **Registry is truth:** `COMPONENTS.toml` files declare every component's
  contract (`provides`/`depends_on`/maturity). Update in place; never
  cross-copy registry files between repos.
- **Per-repo rules:** each `SigmaOS-*` repo has `AGENTS.md` (build/test
  gates, no-unsafe, GPL-3.0, SigmaOS identity) and a maintenance skill
  under `.agents/skills/`.
- **Status:** each repo's `STATUS.md` records working status and — for
  packaged components — the "Debian-track readiness" gates still open.
  Keep it truthful as gates flip.
- **Verification:** `make verify` must stay green; Rust components gate on
  `cargo fmt`/`clippy -D warnings`/`test`; shell components on `bash -n`
  + their `tests/` suites.
- **Conventions:** single `main` branch per repo, no stubs/demo code,
  secrets via env/CI secrets only, docs staged in `wiki/` for the GitHub
  Wiki.
- **Fleet ops:** `./scripts/sigma_hub.sh list status|audit|health` for
  inventory; `make verify` / `make debian-audit` before committing.

## Component Contract

See `COMPONENT.toml` for the machine-readable contract (`provides`,
`depends_on`, maturity). See `AGENTS.md` for agent/contributor rules.

## See Also

- [Home](Home.md) — public-facing SigmaOS overview and documentation index
- [Components](Components.md) — generated index of all registered components
- [Fleet Development Program](Fleet-Development-Program.md) — component, wiki, consolidation, and parity work plan
- [SigmaOS-meta wiki](https://github.com/AaryanSinghChauhan09/SigmaOS-meta/wiki) — control-plane docs
- [SigmaOS-ISO releases](https://github.com/AaryanSinghChauhan09/SigmaOS-ISO/releases)
