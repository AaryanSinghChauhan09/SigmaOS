# AGENTS.md

- Read `.agents/skills/` maintenance skill before changing code, manifests, tests, or documentation.
- Enforce `#![forbid(unsafe_code)]`, `GPL-3.0-or-later`, SigmaOS identity only, single `main` branch, and zero hardcoded secrets.
- Run `cargo fmt --all -- --check`, `cargo clippy --all-targets --all-features -- -D warnings`, `cargo build`, and `cargo test` before committing.
