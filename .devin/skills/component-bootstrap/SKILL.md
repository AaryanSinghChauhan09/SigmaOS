---
name: component-bootstrap
description: Take a SigmaOS-* component from scaffold to shipped — contract, implementation, tests, registry, CI. Inspired by Debian's new-package (ITP) process and BSD ports tree addition.
---

# Component Bootstrap

Use when creating a new `SigmaOS-<name>` repo or upgrading a scaffold repo to a real component. Modeled on how distributions onboard new packages: Debian's ITP → packaging → archive cycle, the BSD ports tree's one-directory-per-port layout, and Arch's [extra]/[community] inclusion rules.

## The distro pattern being copied

| Distro practice | SigmaOS equivalent |
|---|---|
| Debian ITP: declare intent, justify uniqueness before packaging | `sigma_hub.sh create` + registry entry before code |
| `debian/control`: declared metadata is the contract | `COMPONENT.toml` `[contract] provides/depends_on` |
| Debian `debian/rules`: build must work from pristine upstream | pristine upstream sources + minimal fork delta (`SIGMAOS_FORK.md`) |
| BSD ports: one port dir, `pkg-descr`, `distinfo`, `patches/` | one repo per component, `COMPONENT.toml`, patches documented |
| Debian NEW queue: nothing reaches users unbuilt and unpacked | `make verify` green + CI green before "done" |
| Arch [extra] inclusion: must build in clean chroot | component must build/test in CI from clean checkout |

## Procedure

1. **Check it should exist.** Run `sigma_hub.sh search <name>`, `families`, `dupes`. If a component already provides the capability, extend it instead (CONSOLIDATE over CREATE). If it's a variant of an existing component, it belongs as a `provides` capability or a suite constituent, not a new repo.
2. **Declare the contract first.** Write `COMPONENT.toml` before code: `[component]` name/tier/stability/language, `[contract] provides`/`depends_on` (honest — only what it actually exposes), `[maturity]` status. Spec-driven: the contract is the spec.
3. **Scaffold via the hub, not by hand.** `sigma_hub.sh create NAME=<name>` (dry-run first) copies `templates/component/` and registers the repo. Never hand-roll a repo layout.
4. **Implement for real.** NO DEMO & NO STUB: working code, real error handling, secure defaults. Delete before you add — the smallest design that satisfies the contract.
5. **Test in AAA pattern.** Every behavior has a test that fails without the change. Language-appropriate harness (see `qa-gates` skill): `cargo test`, `bash` test scripts, `pytest`, `ctest`.
6. **Docs minimal in-repo.** `README.md` (user-facing), `AGENTS.md` (agent rules), `COMPONENT.toml`, `tools-sigmaos.sh`. Long-form docs go to the GitHub Wiki, not `main`.
7. **Register and verify.** Registry `COMPONENTS.toml` entry must match reality (name, repo URL, description). `make verify` in the connector repo must be green.
8. **Wire CI.** `.github/workflows/` runs the component's real build+test on push/PR. Actions pinned to commit SHAs.
9. **Interconnect.** `tools-sigmaos.sh` works (`info`, `test`, `deps`, `peers`). If the component consumes others, declare `depends_on`; if others consume it, verify the contract names match what callers invoke.

## Maturity ladder (update `COMPONENT.toml` honestly)

`Scaffold` → `Implemented` (real code + tests pass) → higher only with evidence (`test_evidence` field must name actual commands run). Never claim `Implemented` for placeholder logic.

## Anti-patterns

- Creating a repo for something a `provides` capability token already covers
- `COMPONENT.toml` describing aspirations instead of actual interfaces
- Scaffold repos left at `status = "Scaffold"` forever — either implement or consolidate/archive
- Docs in `main` that belong in the Wiki
- Registering before the repo exists on GitHub (phantom entries — registry must stay truthful)
