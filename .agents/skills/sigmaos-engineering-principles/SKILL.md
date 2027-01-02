---
name: sigmaos-engineering-principles
description: Core SigmaOS software architecture, systems engineering, testing, security, fleet, and identity rules. Always apply when writing, reviewing, or refactoring any SigmaOS component repository.
---

# SigmaOS Engineering & Architecture Principles

## 1. Non-Negotiable Directives
- **NO DEMO & NO STUB — ONLY ACTUAL WORKING CODE.** Upgrade scaffolds to real, tested implementations.
- **TALK IS CHEAP, SHOW ME THE CODE.** Every change must compile, pass linters, and pass tests.
- **SIGMAOS IDENTITY ONLY.** Remove any hint, name, or reference to upstream or external projects in shipped code, comments, or UI.
- **NO UNSAFE CODE.** Rust crates enforce `#![forbid(unsafe_code)]` (exceptions only for kernel/driver/FFI crates with explicit, justified, reviewed `unsafe` blocks).
- **GPL-3.0-or-later & PRISTINE SOURCES.** Uphold open licensing, attribution, and reproducible builds (`SOURCE_DATE_EPOCH`).

## 2. Design & Architecture Principles
- **SOLID & GRASP**: Single Responsibility, Open/Closed, Liskov Substitution, Interface Segregation, Dependency Inversion, Information Expert, Creator, Controller, Low Coupling, High Cohesion.
- **Modularity & Abstraction**: Booch Method, Blackbox Interfaces, Separation of Concerns, Separation of Mechanism & Policy, Layered Design, Component Isolation, Information Hiding, Encapsulation, Law of Demeter, Uniform Access, Code Reusability & Common Libraries.
- **Simplicity & Pragmatism**: KISS, YAGNI, DRY, Rule of Three, Worse Is Better, Zen of Python, Gall's Law (complex systems evolve from working simple systems), Deutsch Limit, Zero-One-Infinity, Ninety-Ninety Rule, Least Astonishment, Boy Scout Rule, Optimize for Deletion.
- **Composition & Paradigms**: Composition over Inheritance, Composition over Configuration, Inversion of Control, CQS / CQRS, Procedure-Oriented / Object-Oriented / Modularized Code as appropriate.
- **Performance & Systems Discipline**: Zero-Copy where possible, Cache-Conscious Design, Locality of Reference, Mechanical Sympathy, Atomic Operations, Deadlock Avoidance, Priority Inversion Avoidance, Race-Free Design, Asynchronous I/O & Event Loops, Efficient Scheduling, Power of Ten, Memory Safety & Discipline.
- **OS & Hardware Discipline**: Virtual Memory Abstraction, TLB Consistency, Interrupt Handling Discipline, Memory Barriers, Direct Device Control, Dynamically Loadable Modules, Plug-and-Play Driver Model, Process/Memory/Device/Filesystem/Network/Syscall Management, Cross-Compilation & Multi-Arch Build Targets (`x86-64`, `ARM64`, `RISC-V`, `Raspberry Pi`).
- **Error Handling**: Fail-Fast on invalid configuration or state; Defensive Programming at untrusted boundaries; Offensive Programming (assert internal invariants loudly); explicit typed errors.

## 3. Fleet, Interconnectivity, Wiki & Security Hygiene
- **Swappable Stack & Declarative Config**: NixOS-like declarative configuration supporting swappable Kernel, Init, Display Server, Desktop Environment, Window Manager, Package Manager, Bootloader, and Dotfiles, with fallback compatibility across Debian, Linux Mint, openSUSE Slowroll, RHEL, Rocky Linux, and Ubuntu.
- **Cross-Repo Interconnectivity**: Avoid fragmentation and consolidate duplicate repos; when improving one repo, update connected sibling `SigmaOS-*` repos and `COMPONENT.toml` contracts.
- **Observability & GitHub Wiki**: Log everything via a structured logging system; maintain `README.md`, `STATUS.md`, `AI-AGENT-STATUS.md`, `CHANGELOG.md`, `AGENTS.md`, `.agents/skills/*/SKILL.md`, and `wiki/` + `SigmaOS.wiki` (including a Future Development Plan and competitor gap analysis) for every component.
- **Git, Rolling Release & Quotas**: Single `main` branch (branch only for complex features requiring isolated tests, then merge & delete), rolling-release model (no stale tags/releases), push all verified work to GitHub, turn private repos public when quota refills, and record new future plans if repo-creation quota is exhausted.
- **Security & Environments**: Zero hardcoded secrets, passwords, tokens, or default debug mode (use env vars or `SigmaOS-secret-manager`); pin exact dependency versions in lockfiles / dedicated virtual environments (`Cargo.lock`, `.venv/`).

## 4. Testing & Verification (FIRST + AAA)
- All tests follow **Arrange-Act-Assert (AAA)** and **FIRST** (Fast, Isolated, Repeatable, Self-Validating, Timely).
- Include deterministic failure-path tests ("test failure on purpose") and CI/CD verification.
- Gate every Rust repo with:
  - `cargo fmt --all -- --check`
  - `cargo clippy --all-targets --all-features -- -D warnings`
  - `cargo build`
  - `cargo test`
- Gate every shell script with `bash -n`.
