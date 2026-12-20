# Security Policy

## Reporting a vulnerability

Do **not** open a public issue for security reports. Use GitHub Security
Advisories on this repository (private disclosure). Reports are
acknowledged within 72 hours and triaged within 7 days.

## Supported versions

SigmaOS is a rolling release — only `main` on each repository is
supported. See the project wiki for the fleet-wide security policy.

## Scope

This repository is the fleet connector/control plane. Security-relevant
surfaces:

- `COMPONENTS.toml` / `COMPONENTS-ACTIVE.toml` — component registry
  consumed by fleet tooling; a poisoned entry can misdirect builds
- `scripts/` — hub, audit, release, and signing helpers that run with
  developer credentials
- `templates/` — canonical scaffolds copied into every component repo
- `Makefile` targets (`verify`, `debian-audit`, hub ops)

Vulnerabilities in shipped OS components belong to those component
repositories (and ultimately `SigmaOS-ISO` release engineering); report
them there or here if the scope is unclear — triage will route them.

## Secret handling

- No secrets, tokens, or private keys are ever committed. All
  credentials come from environment variables or a secret manager.
- CI uses SHA-pinned actions and least-privilege `permissions:` blocks;
  signing keys live outside CI (`SIGMAOS_GPG_KEY_FILE`-style inputs).
