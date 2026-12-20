# SigmaOS

Central sovereign operating system umbrella repository linking all ecosystem components

## Overview

`SigmaOS` is a SigmaOS component repository. It follows the fleet-wide
engineering principles: single responsibility, fail-fast errors, secure
defaults, AAA-tested code, and SigmaOS identity only.

SigmaOS ships on two base tracks: Arch-derived (pacman/libalpm) and
Debian-derived (trixie via live-build + d-i preseed + `trixie-sigmaos`
apt overlay). The Debian-edition release gate lives in `STATUS.md`
("Debian-edition readiness"); per-component gates are in each repo's
`STATUS.md` §4.1a.

## Component Contract

See `COMPONENT.toml` for the machine-readable contract (`provides`,
`depends_on`, maturity). See `AGENTS.md` for agent/contributor rules.

## See Also

- [SigmaOS](https://github.com/AaryanSinghChauhan09/SigmaOS) — fleet connector and registry
- [Fleet Development Program](Fleet-Development-Program) — component, wiki, consolidation, and parity work plan
