# Changelog

All notable user-visible SigmaOS fleet changes. Entries follow the
component repositories; each item links the repo that shipped it.

## Unreleased

### Debian-distribution parity

- 2027-01-02 — `SigmaOS-init-s6`: new init-freedom adapter component —
  systemd-style unit parsing translated into s6 service directories plus an
  atomic enable-state ledger for maintainer scripts; ships DEP-8 smoke,
  reproducible `.deb` + `.buildinfo` packaging, and a zero-dependency
  offline Rust gate set (8 library and 5 CLI tests).

- 2027-01-02 — `SigmaOS-piuparts`: DEP-8 autopkgtest metadata
  (`debian/tests/control` + offline `debian/tests/smoke`), deterministic
  `.deb` builds derived from the changelog-pinned `SOURCE_DATE_EPOCH`, and a
  `.buildinfo` record per build; CI now runs the shipped smoke and a
  byte-identical double-build gate.
- 2027-01-02 — `SigmaOS-pkgs-deb`: reproducible overlay builds — metapackage
  and keyring builders clamp staged mtimes and emit `.buildinfo` records,
  `publish-deb.sh` archives them under `repo/buildinfo/<suite>/` and fails
  closed on checksum mismatches, and `tests/reproducibility-report.sh`
  proves byte-identical double builds in CI; the publish workflow's amd64
  component loop is now driven by `tests/components.list` like the arm64
  loop, removing silent-omission drift for newly registered components.
- 2027-01-02 — fleet checkout parity: the last two registry-only Debian-track
  components (`SigmaOS-ilovepdf`, `SigmaOS-live-iso`) are checked out
  locally, bringing `scripts/audit_debian_derivative_parity.py` to 206/206
  passing checks.

### Added

- 2027-01-02 — hub `CHANGELOG.md` (this file), closing the tracked
  Debian-parity documentation gap for the fleet registry repository.

### Changed

- 2026-12-26 — hub registry deduplicated to 4,375 component entries with
  consolidation mappings recorded in `CONSOLIDATION.toml`.
