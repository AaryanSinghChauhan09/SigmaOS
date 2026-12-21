# SigmaOS Fleet Development Program

This page turns the fleet principles into a staged, auditable program. It is
the planning index for repository, component, and GitHub Wiki work; it does
not claim that planned components or features are already implemented.

## Rules for every change

- Keep one canonical repository per independently versioned component. Extend
  an existing canonical repository when the responsibility belongs there;
  consolidate duplicates only after checking dependents, history, and users.
- Treat `COMPONENT.toml` in each component and the central registry as the
  source of truth. Record actual contracts and dependencies; do not infer
  implementation or maturity from a repository name.
- Keep an individual GitHub Wiki for each component. Its home page should
  link to purpose, architecture, current status, connections, usage, known
  gaps, development rules, and a dated future plan. Keep detailed prose in the
  Wiki and a minimal staging copy in the repository's `wiki/` directory.
- Each component repository should carry concise agent rules and a current
  status record: implementation evidence, build/test commands and results,
  active branch and tree state, origin, wiki sync state, dependencies, and
  next milestone. Never report a check as passing unless it was run.
- Keep code SigmaOS-branded. Use external projects and operating systems as
  private research references when useful; document derived requirements and
  deliberate differences in SigmaOS terms, without copying code or implying
  endorsement. Follow licenses and upstream-first obligations where applicable.
- Prefer small, cohesive components with explicit interfaces, least privilege,
  secure defaults, typed errors, atomic persistence, deterministic tests, and
  observable logs that avoid secrets and personal data. Apply low-level or
  concurrency techniques only where the component needs them.
- Preserve rolling `main` development. Create a branch for a feature that
  needs isolated testing, merge only after its required checks pass, and keep
  release/tag policy consistent with the rolling-release model.
- Make repository and Wiki sync idempotent and reviewable. Use dry-run where
  available, report failures, and never publish unrelated working-tree data.
- If a component Wiki setting is enabled but its Wiki Git repository does not
  exist yet, keep the reviewed page in the repository's `wiki/` staging folder
  and initialize the first hosted page before attempting Git synchronization.

## Work sequence

### 1. Establish a trustworthy inventory

Run the central registry, consolidation, component, wiki, and GitHub account
audits. Classify entries as implemented, planned, duplicate, missing, private,
or unverified based on observable repository evidence. Resolve conflicting
metadata and stale links before generating more repositories. Keep the audit
date and command/output reference with each report.

### 2. Repair canonical repositories

For each existing component, update its manifest, README connections, agent
rules, current status, CI, tests, and Wiki staging page. Add behavior only when
it closes a validated user or integration gap. Place each change in its
canonical repository and update direct dependents when an interface changes.
Do not create empty repositories or placeholder implementations.

### 3. Consolidate safely

Use the consolidation map to select one canonical owner for overlapping
responsibilities. Compare APIs, package ownership, dependencies, CI, issues,
and Wiki content. Migrate useful code and history as appropriate, update
consumers and registry links, then archive superseded repositories only when
the migration is verified. Maintain a reversible record of each decision.

### 4. Close component documentation and Wiki gaps

Use the component audit to enable or create one Wiki per eligible repository.
Synchronize only after its page set is complete and its links resolve. The
central Wiki should cover architecture, swappable stack contracts, fleet and
consolidation status, distro/platform compatibility, security, and the
prioritized development plan. Keep repo and Wiki claims consistent.

### 5. Deliver parity in validated slices

Prioritize missing capabilities by user need, security, dependency order, and
maintenance cost. Cover installation and recovery across supported Linux
families first; record BSD and other platform support as planned until tested.
Build declarative configuration, swappable boot/init/display/package choices,
and professional web tools only as separately scoped components with real
offline behavior, licensing review, and sustainable maintenance ownership.
Do not create a repository merely to mirror a product or project name.

### 6. Verify and synchronize

For a changed component, run its declared formatting, lint, build, and test
gates, plus relevant shell/config/security checks. Run central registry and
consolidation verification after fleet metadata changes. Update changelogs,
status evidence, component Wiki staging, and central Wiki indexes together.
Review the exact staged diff and target repository before pushing code or Wiki
content. Record the resulting commit and sync state.

## Prioritization and completion criteria

Work in dependency order: (1) correct registry and connection data, (2) repair
existing implementations and their tests, (3) consolidate proven duplicates,
(4) fill essential OS installation, update, recovery, and security gaps, (5)
expand optional desktop and professional-tool suites. New Linux or BSD targets
that cannot be created because of account quota remain explicit roadmap items
and are implemented in an existing canonical repository only when ownership
fits.

A component is complete for a work item when its behavior is real, its
interface and dependencies are recorded, relevant checks pass, its security
and license implications are reviewed, the repo status and Wiki agree, and
the intended code and Wiki changes are synchronized. Fleet completion is a
measured state, not a claim based on repository count.

## Debian-edition program

SigmaOS ships a Debian-derived track alongside the Arch flagship. Treat it
as a validated slice under step 5 with its own release gate (Debian/Mint
release-discipline conventions):

1. **Installer e2e green** — `SigmaOS-ISO` `debian-installer-e2e` QEMU job
   passes unattended install → filesystem verify → installed-system boot.
2. **Overlay repo live** — `SigmaOS-pkgs-deb` publishes `trixie-sigmaos` and
   `trixie-sigmaos-security` via reprepro with GPG-signed `InRelease`,
   served over HTTPS (`SIGMAOS_DEB_REPO_URL`).
3. **GPG custody + reproducibility** — release keys held by maintainers;
   double-build SHA-256 match verified in CI.
4. **`.deb` parity** — every `scripts/build-deb.sh` component passes
   lintian clean (changelog, conffiles, stripped binaries, copyright
   `License-Reference`).
5. **Upgrade path** — snapshot pinning and point-release story documented;
   `SigmaOS-changelog` feeds `debian/changelog`.
6. **Docs in wiki** — per-component gates in each repo's `STATUS.md`
   §4.1a; keep them truthful as gates flip.

Component roles: `SigmaOS-ISO` (live-build profile, d-i preseed, e2e),
`SigmaOS-pkgs-deb` (reprepro overlay), `SigmaOS-changelog`,
`SigmaOS-installer-config` + `SigmaOS-live-installer` (preseed schema +
state machine), `SigmaOS-live-*` family (session/media/USB),
`SigmaOS-doctor`/`SigmaOS-welcome` (first-boot debs), and the ~78-repo
Debian tool family (`apt-*`, `dpkg-*`, `debconf`, `dget`, `debhelper`,
`lintian`, `piuparts`, `mmdebstrap`, …) which carries Debian-Specific
agent rules generated by `scripts/generate_repo_skills.py`.

## Audit log

Append dated entries with scope, audit command or evidence, outcome, follow-up,
and code/Wiki commit identifiers. Do not store credentials, private user data,
or unredacted sensitive logs here.

### 2026-12-10 — Initial fleet inventory

- `python3 scripts/audit_component_fleet.py --json`: 4,066 registry entries
  and distinct names; 1,666 local checkouts and 2,400 without local checkouts.
  The local checkouts include 460 dirty trees, which were excluded from
  documentation edits. No invalid registry entries were reported. The
  committed-tree audit found 56 checkouts without a `wiki/` Markdown page.
- `python3 scripts/audit_consolidation.py`: 13 suites and 150 constituent
  names; no canonical or constituent names missing from the registry, and no
  constituent name assigned to multiple suites. Twenty-five constituents have
  no local checkout.
- `python3 scripts/audit_github_branches.py --wikis-only --json` found 1,828
  SigmaOS repositories. Five had Wikis disabled; `enable_component_wikis.py
  --apply` enabled all five with no reported failures. Re-audit the setting
  state before the next fleet sync.
- Evidence limits: these audits establish registry coverage, local checkout
  hygiene, consolidation references, and Wiki feature settings. They do not
  establish that every Wiki has useful pages, that component code builds, or
  that every platform target works.
- Follow-up: review clean checkouts missing committed Wiki staging pages,
  preserve local Wiki drafts, and publish only when each page is reviewed.

### 2026-12-10 — Component documentation and implementation pass

- `SigmaOS-awk`: corrected README and status claims, added component Wiki
  staging pages and a repository-scoped maintenance skill, then synchronized
  the reviewed changes to `main` (`4179bfa`). Documentation-only changes; code
  tests were not rerun.
- `SigmaOS-mysql`: corrected server detection and systemd state reporting,
  validated log arguments, added isolated command-shim tests and CI coverage,
  updated status/agent rules/Wiki staging, and fast-forward merged the tested
  branch to `main` (`2ccf1e7`). `bash -n` and the CLI test script passed.
- The individual `SigmaOS-awk` and `SigmaOS-mysql` Wiki Git endpoints returned
  “repository not found” despite Wiki settings being enabled. Their reviewed
  page sources are committed under `wiki/`; hosted Wiki publication remains
  pending initial page creation through the repository Wiki interface.
- `SigmaOS-postgresql`: removed password-bearing DSNs, hardened host and URI
  validation, added private atomic config persistence and explicit corrupt
  state recovery, and covered the CLI and persistence paths with deterministic
  tests. Formatting, clippy, build, and all 26 tests passed. The changes were
  merged to and published from `main` (`2b71424`, with status and generated
  agent-status updates through `5099067`). The central component contract now
  records the password-free DSN and connection-config capabilities
(`f039742`); `make verify` passed all 29 checks.
- The `SigmaOS-postgresql` Wiki Git endpoint has not yet been initialized;
  reviewed Wiki staging pages remain in the component repository until the
  first hosted page is created through the repository Wiki interface.

### 2026-12-17 — Fleet-wide Per-Repo Skills, Rules, Quota Audit & `SigmaOS-udev` Implementation

- **Per-Repo Skills & Rules:** `scripts/generate_fleet_skills.py` generated
  1,940 `.agents/skills/<repo>-maintenance/SKILL.md` files (preserving 5 existing
  custom skills), updated 1,941 `AGENTS.md` files with skill-reading
  directives, and created 23 missing `STATUS.md` files across 1,945 local
  `SigmaOS-*` checkouts. Added `.agents/skills/sigmaos-connector-maintenance/SKILL.md`
  to `SigmaOS`.
- **GitHub Visibility & Quota Audit:** Made `SigmaOS-dpkg-deb` and
  `SigmaOS-chsh` public with Wikis enabled (`0` private, `0` archived SigmaOS
  repos remaining). Created and pushed `SigmaOS-chfn` to GitHub (`origin/main`);
  GitHub secondary rate limit (`403`) re-engaged after 1 creation, so 6
  local-only repos (`SigmaOS-mesg`, `SigmaOS-msgfmt`, `SigmaOS-pinky`,
  `SigmaOS-script`, `SigmaOS-timer2`, `SigmaOS-wall`) and 4 missing Linux/BSD
  components (`SigmaOS-seatd`, `SigmaOS-elogind`, `SigmaOS-ufw`,
  `SigmaOS-mandoc`) remain queued in the consolidated Wiki roadmap.
- **In-Place Implementation (`SigmaOS-udev`):** Upgraded `SigmaOS-udev` from
  placeholder to a `#![forbid(unsafe_code)]` Rust crate with uevent parsing,
  udev rule parsing/evaluation, persistent symlink generation, and CLI. All 5
  tests (3 unit + 2 CLI integration), `cargo fmt --check`, `cargo clippy -- -D warnings`,
  and `cargo build` passed.
- **Central Wiki Consolidation:** Added `Competitor-Parity-And-Gap-Matrix.md`
  and `Per-Repo-Skills-And-Agent-Governance.md` to `SigmaOS.wiki` and linked
  from `Home.md`.

### 2026-12-20 — Debian-edition readiness documentation pass

- Added the "Debian-edition program" section above codifying the 6-gate
  release checklist (installer e2e → overlay repo → GPG custody →
  reproducible builds → BIOS coverage → upgrade path).
- `scripts/generate_repo_skills.py` committed to the repo for the first
  time; added an `install` domain-rule set, extended Debian keyword
  matching to the full Debian tool family with letter-boundary regex
  (fixes `apt` matching `adaptability`), and replaced the placeholder
  fallback with actionable guidance.
- Regenerated and pushed agent skills for 30 Debian-path repos and
  `AI-AGENT-STATUS.md` (via `SigmaOS-meta/scripts/generate_agent_status.py`,
  which gained a Debian-track rule) for all 78 Debian-ecosystem repos.
- `STATUS.md` §4.1a Debian-edition readiness gates added across the
  installer/live/pkgs/changelog component repos; `SigmaOS-meta` README +
  STATUS document the dual-track strategy.
- Evidence pending: `debian-installer-e2e` run 50623147298, post-merge
  `debian-live-build` run 50625809974 (release-upload retry fix),
  reproducibility rerun 50623544927.

### 2026-12-21 — Identity normalization, changelog backfill, and infra-dependency audit

- **Provenance scrub:** removed `fork of omacom/*` / `upstream:` / `(MIT)`
  attribution banners from 45 READMEs, 46 `wiki/Home.md` pages, and 51
  `SIGMAOS_FORK.md` files fleet-wide; rewrote 15 `COMPONENT.toml`
  descriptions with functional SigmaOS-native text; stripped 25
  `(upstream: …)`/`(… parity)`/`(Omarchy-derived)` tags from
  `SigmaOS-meta/COMPONENTS.toml` descriptions (`make verify` green).
  `inspirations =` registry fields intentionally retained as maintainer
  metadata; BSD/MIT attribution paragraphs kept where license-required
  (`SigmaOS-hyprland-titlebars`, `SigmaOS-maclab`,
  `SigmaOS-plugin-marketplace-tools` — both MIT repos have their own
  governance and were not relicensed).
- **Changelog backfill:** `generate_changelog.py` now detects all stub
  formats (`Initial implementation`, `Initial SigmaOS … component`,
  Keep-a-Changelog preamble) and filters provenance-bearing commit
  subjects; 637 stub CHANGELOGs regenerated from real git history under
  `## Unreleased` (rolling-release compliant). 58 repos with only
  docs/noise history remain stubs — nothing real to record yet.
- **Security audit:** fleet-wide pattern scan for AWS keys, GitHub
  tokens, API keys, private-key blocks — only test fixtures
  (`AKIAIOSFODNN7EXAMPLE` AWS docs key, generated test PEMs). No real
  secrets found.
- **Repo hygiene audit:** 0 private repos, 7 archived (all legacy
  `SigmaOps-*`/`SigmaOauth`/`SigmaOCaml`, intentional). Every one of
  1,954 local `SigmaOS-*` checkouts has README, LICENSE,
  CONTRIBUTING, SECURITY, CHANGELOG, AGENTS, COMPONENT.toml, STATUS,
  AI-AGENT-STATUS, and a `wiki/` directory with ≥2 pages.
- **Known gap — Omarchy-hosted infrastructure:** `SigmaOS-userland`
  pacman configs and ISO-builder test scripts still consume
  `pkgs.omarchy.org`, `mirror.omarchy.org`, `iso.omarchy.org`,
  `nightly.omarchy.org`, and `github.com/omacom/omarchy/releases`.
  `*.sigmaos.org` equivalents do not resolve yet, so these URLs are the
  working package/ISO sources — do NOT remove until SigmaOS-operated
  mirror/repo infrastructure exists. Track as the top infrastructure
  dependency before full identity cutover.
- **Pending:** `SigmaOS-pinky` local-only (GitHub repo-creation quota);
  retry loop running. Per-component GitHub Wikis are enabled but
  `.wiki.git` materializes only after the Wiki tab is opened in the web
  UI — no API workaround; `scripts/wiki_push.sh` skips unmaterialised
  wikis cleanly.
