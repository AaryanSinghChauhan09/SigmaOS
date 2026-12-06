---
name: qa-gates
description: Per-language build/test/lint gates every SigmaOS change must pass — Debian buildd/autopkgtest and BSD portlint discipline applied to the fleet.
---

# QA Gates

Use before declaring any change done, when writing tests, or when a repo lacks a verification path. Modeled on Debian's buildd + autopkgtest + lintian pipeline and BSD ports' `portlint` + `make test`/`make package` gates.

## The distro pattern being copied

| Distro practice | SigmaOS equivalent |
|---|---|
| Debian buildd: every upload builds in a clean chroot | CI builds from clean checkout; no dependence on developer machine state |
| `autopkgtest`: install the built package and exercise it | integration tests that run the real artifact (installed binary, staged root), not just unit tests |
| `lintian`: static policy checks on the package | the mechanical checks below (syntax, manifest, links, secrets) |
| BSD `portlint`: ports must pass mechanical checks | `bash -n`, `cargo fmt --check`, `clippy -D warnings`, YAML parse — no exceptions without reason |
| BSD `make test` before `make package` | tests green before commit/push; a change isn't done until its gate passes |
| Debian reproducible-builds: same input → same output | pinned deps, vendored keys, no timestamps/randomness in artifacts where avoidable |

## Gates by language

**Shell (`.sh`, bash scripts, `bin/` commands):**
```sh
bash -n <file>            # every touched script — non-negotiable
shellcheck <file>         # if the repo uses it
```
Polyglot scripts (embedded python/lua) may false-positive on `bash -n` — verify with the file's own test instead.

**Rust:**
```sh
cargo build
cargo test                # or cargo test --offline for no_std/kernel crates
cargo clippy -- -D warnings
cargo fmt --check
```
`#![forbid(unsafe_code)]` where the crate requires it.

**Python:**
```sh
python3 -m py_compile <file>
pytest                  # or the repo's test runner
```

**C/C++/CMake:**
```sh
cmake -S . -B build && cmake --build build
ctest --test-dir build
```

**Qt/QML apps:** build + `ctest` offscreen (`QT_QPA_PLATFORM=offscreen`); GUI changes additionally need visual verification in the running session (SigmaOS-userland `visual-verification` skill).

**YAML/workflows:** parse-check every touched workflow (`python3 -c "import yaml; yaml.safe_load(...)"`); actions pinned to commit SHAs.

**TOML/manifests:** `COMPONENT.toml` parses; `[contract]` matches reality; registry entry matches repo.

## Test-writing rules (fleet-wide, from sigmaos-principles)

- **AAA pattern** — Arrange, Act, Assert; one behavior per test.
- **A test must fail without the change.** Revert mentally: if it stays green, it guards nothing — don't add it.
- **Don't test your own stub.** Fixtures must exercise real code paths.
- **No change-detectors** — no snapshots of file lists/counts that break on unrelated additions.
- **Extend the area's existing test file** rather than adding `*-test.sh` files; follow the repo's test conventions (`test/all`, `test/cli`, `test/shell.d/` in userland).
- **Integration over mocks** where feasible — a fake that provides the behavior under test tests nothing.
- **Deterministic** — no network, no wall-clock dependence, no host state; stage fixtures in tmpdirs.

## The "done" definition

1. The change's own gate passes (build + focused tests).
2. Shared-code changes run the broader suite once at the end (`./test/all` or equivalent).
3. `git diff --check` clean; commit message says what changed for the user.
4. Pushed to GitHub — work only counts once pushed.
5. For user-visible behavior: documented in the right place (wiki/manual/README) in the same change.

## When verification is impossible

- Say so explicitly in the commit/PR: what was run, what couldn't run and why (missing tool, needs macOS/QEMU/credentials).
- Never claim a pass you didn't observe; "untested" is an honest status, "probably works" is not.
- Pre-existing failures: verify they fail on the base commit too before declaring them unrelated.

## Anti-patterns

- `|| true`, empty catches, skipped tests committed as "passing"
- Tests that only assert the code you just wrote exists (change-detectors)
- Running the full suite repeatedly instead of the focused files for the area changed
- Committing with failing clippy/fmt "to fix later"
- Claiming CI passed when the job failed before reaching tests (a skipped test is not a pass)
