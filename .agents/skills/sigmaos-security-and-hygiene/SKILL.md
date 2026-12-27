---
name: sigmaos-security-and-hygiene
description: Security audit, secret management, branch policy, and rolling-release hygiene rules for all SigmaOS repositories.
---

# SigmaOS Security & Repository Hygiene

## 1. Security Audit Checklist (Mandatory Before Commit/Push)
- **Zero Hardcoded Secrets**: Never commit API keys, database passwords, access tokens, private keys, or default passwords. Use environment variables or a secret manager (`SigmaOS-secret-manager` / `.env` excluded by `.gitignore`).
- **Secure Defaults**: Disable debug mode in release/production configurations; enforce least privilege, process isolation, and input validation (e.g., path-traversal checks, `X-Content-Type-Options: nosniff`, no `innerHTML` XSS).
- **Supply-Chain Hardening**: Pin GitHub Actions to full commit SHAs in `.github/workflows/`.
- **Licensing**: GPL-3.0-or-later across SigmaOS components.

## 2. Branch, Release & Repo Hygiene
- **Single `main` Branch**: Work on `main`; create a feature branch only for new features requiring isolated testing, and merge back into `main` once all tests pass.
- **Rolling Release Model**: Do not accumulate stale tags or GitHub releases; SigmaOS ships continuously on `main`.
- **Clean `main` Tree**: Keep `main` free of stray `.md`/`.txt` planning docs (keep only `README.md`, `CHANGELOG.md`, `CONTRIBUTING.md`, `SECURITY.md`, `AGENTS.md`). Detailed documentation belongs in the GitHub Wiki (`wiki/`).
- **Reproducible Environments**: Pin dependency versions via lockfiles (`Cargo.lock`, virtual environments) and avoid untracked build artifacts (`target/` in `.gitignore`).

## 3. Debian-Derived Security Practices

- **Signature & integrity verification:** verify GPG signatures and checksums on all fetched artifacts before use — mirror `apt`'s `signed-by=`/`InRelease` validation; never trust unsigned or floating-`latest` sources.
- **`debsums`-style integrity audits:** periodically verify installed/tracked files against recorded checksums; treat checksum drift as a security signal, not noise.
- **Privilege separation:** split mechanism (privileged ops) from policy (unprivileged config); follow `sudo`-style minimal grant — never `NOPASSWD: ALL`.
- **AppArmor/SELinux-style confinement:** default-deny where the platform supports it; document required permissions explicitly per component.
- **Security tracker awareness:** map components to upstream CVE classes (OpenSSL, OpenSSH, kernel, web stack) and track fix status in `STATUS.md`/`Development-Log.md`.
- **Fuzzing & hostile input:** parsers (deb822, PKGBUILD, TOML, CLI args) must survive malformed/truncated/oversized input; add fuzz or property tests for boundary parsers.
- **Incident hygiene:** secrets found in history are burned — rotate, then purge; prefer `git filter-repo`-style rewrite over silent deletion.
