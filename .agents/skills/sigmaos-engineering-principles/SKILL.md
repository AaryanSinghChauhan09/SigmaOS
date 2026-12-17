---
name: sigmaos-engineering-principles
description: Core SigmaOS software architecture, code quality, testing, and identity rules. Always apply when writing, reviewing, or refactoring any SigmaOS component repository.
---

# SigmaOS Engineering & Architecture Principles

## 1. Non-Negotiable Directives
- **NO DEMO & NO STUB — ONLY ACTUAL WORKING CODE.** Upgrade scaffolds to real, tested implementations.
- **TALK IS CHEAP, SHOW ME THE CODE.** Every change must compile, pass linters, and pass tests.
- **SIGMAOS IDENTITY ONLY.** Remove any hint, name, or reference to upstream or external projects in shipped code, comments, or UI.
- **NO UNSAFE CODE.** Rust crates enforce `#![forbid(unsafe_code)]`.

## 2. Design & Architecture Principles
- **SOLID & GRASP**: Single Responsibility, Open/Closed, Liskov Substitution, Interface Segregation, Dependency Inversion, Information Expert, Creator, Controller, Low Coupling, High Cohesion.
- **Modularity & Separation**: Separation of Concerns, Separation of Mechanism & Policy, Layered Design, Component Isolation, Information Hiding, Encapsulation, Law of Demeter, Uniform Access.
- **Simplicity & Pragmatism**: KISS, YAGNI, DRY, Rule of Three, Worse Is Better, Gall's Law (complex systems evolve from working simple systems), Deutsch Limit, Optimize for Deletion.
- **Composition**: Composition over Inheritance, Composition over Configuration, Inversion of Control, CQS / CQRS.
- **Performance & Systems Discipline**: Zero-Copy where possible, Cache-Conscious Design, Locality of Reference, Mechanical Sympathy, Atomic Operations, Deadlock Avoidance, Priority Inversion Avoidance, Race-Free Design, Power of Ten, Memory Safety & Discipline.
- **Error Handling**: Fail-Fast on invalid configuration or state; Defensive Programming at system boundaries; explicit typed errors.

## 3. Testing & Verification (FIRST + AAA)
- All tests follow **Arrange-Act-Assert (AAA)** and **FIRST** (Fast, Isolated, Repeatable, Self-Validating, Timely).
- Include deterministic failure-path tests ("test failure on purpose").
- Gate every Rust repo with:
  - `cargo fmt --all -- --check`
  - `cargo clippy --all-targets --all-features -- -D warnings`
  - `cargo build`
  - `cargo test`
- Gate every shell script with `bash -n`.
