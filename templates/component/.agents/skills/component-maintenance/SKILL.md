---
name: component-maintenance
description: Maintain this SigmaOS component's implementation, tests, security defaults, and fleet contract.
---

# SigmaOS Component Maintenance Skill

- Read `COMPONENT.toml`, `STATUS.md`, and `wiki/` before editing.
- Follow SigmaOS engineering principles: `#![forbid(unsafe_code)]`, no stubs, SigmaOS identity only, `GPL-3.0-or-later`, single `main` branch, zero hardcoded secrets, and AAA + FIRST tests.
- Run `cargo fmt --all -- --check`, `cargo clippy --all-targets --all-features -- -D warnings`, `cargo build`, and `cargo test` before committing.
