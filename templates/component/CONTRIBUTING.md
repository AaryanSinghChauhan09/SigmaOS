# Contributing to SigmaOS

See `COMPONENT.toml` for the component manifest, `AGENTS.md` for automated agent rules, and `.agents/skills/` for repository-scoped maintenance skills.

- GPL-3.0-or-later; SigmaOS identity only.
- Single `main` branch; feature branches only for work needing isolated tests, merged after passing.
- No `unsafe` code (`#![forbid(unsafe_code)]`), no hardcoded secrets, and Arrange-Act-Assert (AAA) tests.
