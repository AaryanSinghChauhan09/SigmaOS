# AGENTS.md — SigmaOS Connector

- Read `.agents/skills/sigmaos-connector-maintenance/SKILL.md` and `skills/sigmaos-debian-derivative-development/SKILL.md` before changing registry, scripts, templates, or documentation.
- No unsafe code. GPL-3.0-or-later. SigmaOS identity only.
- AAA tests. Rolling release (`main` only, no stale tags/releases). No secrets in code.
- Run `make verify` (and `make debian-audit` for Debian/derivative changes) before committing or pushing.
