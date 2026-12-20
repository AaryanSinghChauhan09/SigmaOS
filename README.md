# SigmaOS

SigmaOS component. License: GPL-3.0-or-later. Rolling release.

SigmaOS ships on two base tracks: **Arch-derived** (pacman/libalpm,
`SigmaOS-ISO` archiso profile) and **Debian-derived** (trixie via
live-build, d-i preseed installer, `trixie-sigmaos` apt overlay in
`SigmaOS-pkgs-deb`). See `STATUS.md` → "Debian-edition readiness" for the
current release gate and `SigmaOS-meta/STATUS.md` for the fleet-level
agent guide.

## Build
```sh
cargo build && cargo test
```

## Fleet ops
```sh
./scripts/sigma_hub.sh list status     # inventory
make verify                            # registry audits + lint + doctor
make debian-audit                      # Debian/derivative changes
python3 scripts/generate_repo_skills.py --repo SigmaOS-foo   # regen agent skill
```

## See Also
- [SigmaOS](https://github.com/AaryanSinghChauhan09/SigmaOS)
- [SigmaOS-ISO](https://github.com/AaryanSinghChauhan09/SigmaOS-ISO) — both ISO tracks + installer e2e
- [SigmaOS-pkgs-deb](https://github.com/AaryanSinghChauhan09/SigmaOS-pkgs-deb) — Debian apt overlay
