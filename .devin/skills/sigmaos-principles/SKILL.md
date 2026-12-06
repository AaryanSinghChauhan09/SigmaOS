---
name: sigmaos-principles
description: SigmaOS fleet engineering principles — the distilled, enforceable ruleset every component repo must follow. Invoke when writing, reviewing, or refactoring any SigmaOS-* code, docs, packaging, or CI.
---

# SigmaOS Engineering Principles

Canonical ruleset for all `SigmaOS-*` component repos. Distilled from the
fleet's AGENTS.md files, `SigmaOS/AGENTS.md`, and the project's design
charter. When rules conflict, the order below wins: **safety > correctness >
simplicity > everything else**.

## Prime directives (non-negotiable)

1. **NO DEMO & NO STUB** — only actual working, tested code. No placeholder
   logic, no `|| true` hiding failures, no `/dev/null` installs.
2. **TALK IS CHEAP, SHOW ME THE CODE** — every change builds and passes tests.
3. **TEST CODE USING CI/CD** — AAA pattern (Arrange-Act-Assert),
   deterministic tests, test-failure-on-purpose for critical paths.
4. **ONE COMPONENT PER REPO; ONE `main` BRANCH PER REPO** — merge after
   tests pass; branches only for work needing tests.
5. **CONSOLIDATE similar repos; CREATE only necessary components.**

## Design rules

- **Modularity & single responsibility** — one reason to change per unit.
- **DRY / Rule of Three** — deduplicate at the third occurrence, not the
  second; share via common libraries, not copy-paste.
- **KISS / YAGNI / Occam** — smallest design that works; delete before you
  add ("optimize for deletion").
- **Separation of concerns** — mechanism vs. policy; command vs. query
  (CQS/CQRS); interface segregation; dependency inversion.
- **SOLID** — SRP, OCP, LSP, ISP, DIP apply to every component boundary.
- **Composition over inheritance/configuration** — assemble small pieces;
  prefer declarative config over code paths.
- **Information hiding / encapsulation** — minimal public surface;
  `COMPONENT.toml` `[contract]` declares provides/depends honestly.
- **Loose coupling, high cohesion, locality of reference** — keep related
  logic together; depend on contracts, not implementations.
- **Fail-fast** — validate early, error loudly, no silent fallbacks that
  hide bugs. Fallback systems must be explicit and tested.
- **Least astonishment** — behavior must match the principle of least
  surprise for the target user.
- **Unix philosophy** — small tools, text streams, composition; zero-copy
  where it matters; efficient scheduling; cache-conscious design.

## Safety & reliability

- **Memory safety** — `unsafe` forbidden in Rust (`#![forbid(unsafe_code)]`);
  no raw pointer tricks in C/C++ components without documented necessity.
- **Concurrency** — race-free design, deadlock avoidance, priority
  inversion avoidance, safe concurrency primitives, atomic operations,
  memory barriers where required, async I/O on event loops (never block
  the UI/main thread).
- **Defensive programming** — validate all external input; assume callers
  and environments are hostile.
- **Process isolation** — components run sandboxed where feasible; least
  privilege always.
- **Interrupt handling discipline** — keep handlers minimal; defer work.

## Security

- **Secure defaults** — safe out of the box; hardening is opt-out, never
  opt-in.
- **No hardcoded secrets** — env vars or secret manager only; never commit
  keys, tokens, passwords, or debug flags. Audit before every push.
- **Least privilege** — minimal capabilities, minimal file/network access.
- **Reproducible builds / pristine sources** — pinned inputs, verifiable
  outputs, upstream-first policy.

## Identity & interoperability

- **SigmaOS identity only** — no references to other projects/distros in
  code, comments, package names, or docs. Normalize everything to SigmaOS.
- **GPL-3.0-or-later** — practical licensing awareness; upstream-first.
- **Open standards** — interoperate via standard protocols and formats.
- **Cross-platform/portable where required** — but SigmaOS/Hyprland/Wayland
  is the primary target; don't break the primary path for hypothetical
  portability (YAGNI).

## Process

- **Boy Scout Rule** — leave code cleaner than you found it, in scope only.
- **If it ain't broke, don't fix it** — no gratuitous refactors; refactor
  only with tests as a safety net.
- **GALL'S LAW** — systems that exist in production must keep working;
  evolution beats revolution for shipped components.
- **Continuous improvement & long-term sustainability** — every change
  should make the next change easier.
- **Collaboration & shared responsibility** — meritocracy, inclusivity,
  respect; governance by do-cracy (those who do, decide).
- **Spec-driven development** — `COMPONENT.toml` contract first, then code.
- **Logging & instrumentation** — log decisions and errors systematically
  so future bugs are diagnosable; prepare the future-dev plan in the wiki.
- **Don't save locally, push to GitHub** — work only counts once pushed.

## Fleet rules (connector repo only)

- Registry `COMPONENTS.toml` is the source of truth — keep it truthful.
- Use `scripts/sigma_hub.sh` for fleet ops; `--dry-run` first.
- Consolidation/archival is reversible-preferred (archive, don't delete)
  and requires per-group verification.
- Keep `main` free of `.md`/`.txt` docs — docs live in the GitHub Wiki.
- Verification: `make verify` green before declaring done.

## Anti-patterns (reject on sight)

Placeholder/stub code · swallowed errors (`|| true`, empty catch) ·
hardcoded secrets · `unsafe` without justification · blocking I/O on hot
paths · backward-compat shims nobody needs · docs that lie about behavior ·
commits of generated binaries or large blobs · foreign-project references ·
features without tests · changes without CI verification.
