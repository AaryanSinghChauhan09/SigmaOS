# Changelog

All notable user-visible SigmaOS fleet changes. Entries follow the
component repositories; each item links the repo that shipped it.

## Unreleased

### Debian-distribution parity

- 2027-01-02 — `SigmaOS-wireshark`: the last registry-only Debian/Kali-track
  network-analysis component is implemented locally — bounded single-pass pcap
  and pcapng parsing, total link/network/transport dissection (Ethernet/VLAN,
  Linux cooked, loopback, raw-IP; ARP, IPv4, IPv6, ICMP/ICMPv6, TCP, UDP), and
  a `sigmaos-wireshark` CLI (`info`/`list`/`conversations`/`protocols`/
  `validate`) with `--json`, filters, and exit codes 0/1/2. Evidence: 21 library
  + 9 CLI tests green; DEP-8 smoke green offline; byte-identical double `.deb`
  builds under pinned `SOURCE_DATE_EPOCH`; `verify-deb-policy.sh` compliant;
  overlay registration committed in `SigmaOS-pkgs-deb` (`tests/components.list`
  plus desktop-suite recommends).
- 2027-01-02 — init-freedom adapter family completed: `SigmaOS-init-systemd`
  (hardened unit normalization plus `.wants` enable-state), `SigmaOS-init-openrc`
  (`openrc-run` service scripts plus runlevel membership links), and
  `SigmaOS-init-runit` (service directories plus supervision links) now match
  the landed `SigmaOS-init-s6` contract — zero-dependency offline Rust library
  + CLI, AAA library/CLI tests (9/7, 9/6, 9/6, 8/5 respectively), DEP-8
  smoke metadata, and reproducible `.deb` + `.buildinfo` packaging.
- 2027-01-02 — hub `make init-freedom-matrix` (`scripts/init_freedom_matrix.sh`):
  clean-room matrix gate that re-runs every adapter's fmt/clippy/build/test/
  DEP-8/reproducible-deb gates and exercises one shared maintainer-script
  contract (convert, dry-run, is-enabled-before-enable, enable, is-enabled,
  disable) across the systemd/OpenRC/runit/s6 release binaries; all twelve
  checks pass locally. Published-runner wiring committed as
  `.github/workflows/init-freedom-matrix.yml`.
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
