# AGENTS.md — SigmaOS Connector

- Read `.agents/skills/sigmaos-connector-maintenance/SKILL.md` and `skills/sigmaos-debian-derivative-development/SKILL.md` before changing registry, scripts, templates, or documentation.
- No unsafe code. GPL-3.0-or-later. SigmaOS identity only.
- AAA tests. Rolling release (`main` only, no stale tags/releases). No secrets in code.
- Run `make verify` (and `make debian-audit` for Debian/derivative changes) before committing or pushing.

## Build & Test

```sh
cargo build
cargo test
cargo clippy -- -D warnings
cargo fmt --check
```

## Repository Skill

- Read `.agents/skills/sigmaos-connector-maintenance/SKILL.md` before changing code, tests, manifests, or documentation.
- Also load `~/.agents/skills/sigmaos-universal-component-maintenance/SKILL.md` (universal rules for all SigmaOS repos).
- Also load `~/.agents/skills/sigmaos-engineering-principles-extended/SKILL.md` (fleet state, competitor gap analysis, CI/CD).
- Also load `~/.agents/skills/sigmaos-fleet-and-wiki-sync/SKILL.md` (fleet registry and wiki synchronization).
- Also load `~/.agents/skills/sigmaos-security-auth-maintenance/SKILL.md` (security hygiene across the fleet).
- Also load `~/.agents/skills/sigmaos-security-stability-audit/SKILL.md` (policy-driven security & stability audit and remediation).
- Also load `~/.agents/skills/sigmaos-opensource-feature-absorption/SKILL.md` (clean-room absorption of open-source features into SigmaOS components, plus domain absorption skills).
- Also load `~/.agents/skills/sigmaos-lightweight-debian-distro/SKILL.md` (lightweight, fast Debian-based SigmaOS architecture and packaging standards).
