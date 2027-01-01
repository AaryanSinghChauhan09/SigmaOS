---
name: sigmaos-debian-parity-and-packaging
description: Standards for Debian stable parity, dpkg/apt/debconf/rootfs tooling, deb822 formats, and multi-repo packaging integration in SigmaOS.
---

# SigmaOS Debian Stable Parity & Packaging Standards

## 1. Core Engineering & Safety Mandates
- **No Demo, No Stub, No Unsafe**: Rust crates MUST enforce `#![forbid(unsafe_code)]`, `#![deny(clippy::all)]`, and ship real, tested implementations (`talk is cheap, show me the code`).
- **SigmaOS Identity Only**: Never reference upstream/external project names in shipped code, comments, or UI. Maintain `GPL-3.0-or-later` licensing.
- **SOLID, GRASP & Systems Discipline**: Apply Single Responsibility, Open/Closed, Liskov Substitution, Interface Segregation, Dependency Inversion, Separation of Mechanism & Policy, Law of Demeter, CQS/CQRS, Composition over Inheritance, DRY, KISS, YAGNI, Gall's Law, Power of Ten, Deutsch Limit, Rule of Three, and Boy Scout Rule.
- **Zero-Copy & Defensive Fail-Fast**: Validate all paths (reject `/` and `..` traversal, reject symlinks where fresh directories are required), validate architectures/suites/mirrors, use RAII rollback guards for partial filesystem mutations, prefer streaming zero-copy I/O, and return explicit typed errors.

## 2. Debian Tooling & Format Parity
- **deb822 & Archive Formats**: Preserve field ordering, continuation-line folding (` ` / `\t`), and synthesize checksums (`MD5sum`, `SHA1`, `SHA256`, `Size`) cleanly without external shell pipelines where pure Rust (`ar`, `tar`, `flate2`, `xz2`, `zstd`) suffices.
- **CLI Flag & Behavior Parity**:
  - Support standard Debian flags (`-a`/`-A`/`--arch`, `-m`/`--multiversion`, `--dry-run`, `--json`, `--variant`, `[override-file [path-prefix]]`, `-h`/`-?`/`--help`, `-V`/`--version`).
  - Support Debian override files (`<package> <priority> <section> [<maintainer>]`, including `old => new` maintainer rewrites).
  - Support cross-architecture rootfs bootstrapping and QEMU validation (`amd64`, `arm64`, `armhf`, `riscv64`) via `qemu-*-static` user-mode emulator staging when host != target architecture.
- **Fallback Stack Integration**: Keep Debian/Mint/Ubuntu compatibility layers interoperable with `SigmaOS-apt`, `SigmaOS-dpkg`, `SigmaOS-debconf`, `SigmaOS-mmdebstrap`, and swappable with Arch/Omarchy/NixOS/Slowroll/RHEL/Rocky/BSD layers via `COMPONENT.toml` contracts and `tools-sigmaos.sh`.

## 3. Verification, Repo Hygiene & Wiki Sync
- **FIRST + AAA Testing**: Every repo must have unit tests and `tests/` CLI integration tests following Arrange-Act-Assert (including deterministic failure-path tests).
- **Mandatory Gate**:
  - `cargo fmt --all -- --check`
  - `cargo clippy --all-targets --all-features -- -D warnings`
  - `cargo test`
  - `bash -n` on all shell scripts; `make verify` in `SigmaOS`.
- **Single `main` Branch & Rolling Release**: Work on `main` (feature branches only for isolated tests, merged back after passing), remove stale tags/releases, keep secrets out of git, update `STATUS.md` / `COMPONENT.toml` / `Development-Log.md`, and sync both code repos and `SigmaOS.wiki.git`.
