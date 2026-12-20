# SigmaOS

SigmaOS is a sovereign, modular operating system shipped on two base
tracks:

- **Arch-derived** — stock Arch Linux kernel/userspace, `pacman`/`libalpm`
  package authority, archiso live image (`SigmaOS-ISO/iso/archiso/`).
- **Debian-derived** — Debian trixie via live-build, d-i preseed
  installer, `trixie-sigmaos` signed apt overlay (`SigmaOS-ISO/iso/debian-live/`
  + `SigmaOS-pkgs-deb`).

SigmaOS adds a curated desktop (Hyprland/XFCE), installer, recovery and
first-boot utilities, and signed overlay repositories on top of both
bases. This repository is the **connector/control plane**: it owns the
component registry (`COMPONENTS.toml`), fleet hub scripts, canonical
templates, and project documentation index for the ~1,900 `SigmaOS-*`
component repositories under
[github.com/AaryanSinghChauhan09](https://github.com/AaryanSinghChauhan09).

## Try it

**Users:** download the rolling ISO from
[SigmaOS-ISO releases](https://github.com/AaryanSinghChauhan09/SigmaOS-ISO/releases)
or the
[download page](https://aaryansinghchauhan09.github.io/Sigma/download.html).
The Debian track installs unattended via the d-i preseed; the Arch track
installs via `sigmaos-install` (dry-run by default).

**Build the ISO:**

```bash
git clone https://github.com/AaryanSinghChauhan09/SigmaOS-ISO.git
cd SigmaOS-ISO
scripts/build_archiso.sh --validate-only   # profile check, any host
scripts/build_archiso.sh --docker          # full ISO via Docker
# or: scripts/build_debian_live.sh         # Debian trixie live image
```

## Repository map

| Repository | Responsibility |
|---|---|
| `SigmaOS-ISO` | Both ISO tracks, live images, installers, QEMU boot/install e2e, rolling releases |
| `SigmaOS-pkgs-deb` | Debian overlay: reprepro `trixie-sigmaos`/`-security` suites, metapackages, GPG `InRelease` |
| `SigmaOS-repo` | Signed `repo.sigmaos` pacman overlay (Arch track) |
| `SigmaOS-changelog` | Rolling-release changelog + `debian/changelog` emission |
| `SigmaOS-live-installer` | Installer state machine + preseed planner (dry-run) |
| `SigmaOS-live-*` family | Live session, media, USB, environment components |
| `SigmaOS-doctor` / `SigmaOS-welcome` | First-boot health check / cheatsheet (`.deb`s in the Debian image) |
| `SigmaOS-meta` | Fleet-level status, wiki-generation source registry, consolidation map |
| `SigmaOS-*` (rest) | Modular components registered in `COMPONENTS.toml` |

## Fleet ops (this repo)

```sh
./scripts/sigma_hub.sh list status     # fleet inventory
make verify                            # registry audits + lint + doctor
make debian-audit                      # Debian/derivative changes
python3 scripts/generate_repo_skills.py --repo SigmaOS-foo   # regen agent skill
```

Every component carries `COMPONENT.toml` (`[component]`, `[contract]
provides/depends_on`, `[maturity]`) — the registry is the source of truth.

## Release readiness (Debian/Mint-style gate)

The Debian edition ships when, in order: installer e2e is green on `main`
(unattended install → filesystem verify → installed-system boot under
QEMU), the `trixie-sigmaos` overlay is live and GPG-signed, component
`.deb`s are lintian-clean, the upgrade/point-release story is documented,
and per-component wiki docs reflect reality. Full gate list:
`SigmaOS-meta/STATUS.md` → "Debian-edition readiness".

## For AI agents

- `AGENTS.md` — mandatory engineering rules (no unsafe, GPL-3.0, SigmaOS
  identity only, AAA tests, fail-fast).
- `STATUS.md` — auto-generated per-component status; keep `COMPONENT.toml`
  truthful and run `make verify` after contract changes.
- `SigmaOS-meta/AGENTS.md` + `STATUS.md` — fleet-level agent guide and
  the Debian-edition release gate.
- Docs live in each repo's GitHub Wiki; `docs/` is minimal staging only.

## License

GPL-3.0-or-later.
