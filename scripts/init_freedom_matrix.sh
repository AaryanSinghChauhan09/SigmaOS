#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-3.0-or-later
# init_freedom_matrix.sh — clean-room init-freedom matrix gate.
#
# Runs the full offline verification gate for every init-freedom adapter
# checkout (systemd, OpenRC, runit, s6), then exercises one shared
# maintainer-script contract against each adapter binary: translate the same
# canonical unit, keep enable-state queries side-effect free until enabled,
# and honour --dry-run for state mutations.
#
# Usage: init_freedom_matrix.sh [--repos DIR]
#   --repos DIR   fleet checkout root holding the SigmaOS-init-* repos
#                 (default: sibling directory of this hub checkout)
# Environment: SIGMAOS_FLEET_ROOT overrides the default fleet root.
set -euo pipefail

HUB_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
FLEET_ROOT="${SIGMAOS_FLEET_ROOT:-$(dirname "$HUB_ROOT")}"

usage() {
    echo "usage: init_freedom_matrix.sh [--repos DIR]"
}

while [[ $# -gt 0 ]]; do
    case "$1" in
        --repos) shift; FLEET_ROOT="${1:?--repos requires a directory}" ;;
        --repos=*) FLEET_ROOT="${1#--repos=}" ;;
        -h|--help) usage; exit 0 ;;
        *) echo "init-freedom-matrix: unknown option: $1" >&2; usage >&2; exit 2 ;;
    esac
    shift
done

ADAPTERS=(
    SigmaOS-init-systemd
    SigmaOS-init-openrc
    SigmaOS-init-runit
    SigmaOS-init-s6
)

CANONICAL_UNIT='[Unit]
Description=SigmaOS matrix probe

[Service]
ExecStart=/usr/bin/sigmaos-matrix-probe --foreground
Restart=always

[Install]
WantedBy=multi-user.target
'

failures=0
declare -a summary=()

note() { printf 'init-freedom-matrix: %s\n' "$1"; }

for repo in "${ADAPTERS[@]}"; do
    dir="${FLEET_ROOT}/${repo}"
    if [[ ! -d "${dir}" ]]; then
        note "FAIL missing checkout ${repo} at ${dir}"
        failures=$((failures + 1))
        continue
    fi
    note "gate ${repo}"
    if ( cd "${dir}" && \
         cargo fmt --all -- --check && \
         cargo clippy --offline --all-targets --all-features -- -D warnings && \
         cargo build --offline && \
         cargo test --offline && \
         cargo build --release --offline && \
         bash -n scripts/build-deb.sh debian/tests/smoke tests/dep8_smoke.sh tests/reproducible-deb.sh && \
         bash tests/dep8_smoke.sh && \
         bash tests/reproducible-deb.sh ); then
        summary+=("${repo}: fmt/clippy/build/test/DEP-8/reproducible-deb PASS")
    else
        summary+=("${repo}: gate FAILED")
        failures=$((failures + 1))
    fi
done

WORK="$(mktemp -d)"
trap 'rm -rf "$WORK"' EXIT
probe="${WORK}/sigma-agent.service"
printf '%s\n' "$CANONICAL_UNIT" > "$probe"

run_contract() {
    local repo="$1"
    local short="${repo#SigmaOS-init-}"
    local bin="${FLEET_ROOT}/${repo}/target/release/sigmaos-init-${short}"
    local state="${WORK}/state-${repo}"
    local out="${WORK}/convert-${repo}"
    local target_args=()
    case "${repo}" in
        SigmaOS-init-runit) ;;
        *) target_args=(--target multi-user.target) ;;
    esac

    "${bin}" --help >/dev/null
    "${bin}" --version >/dev/null
    if "${bin}" no-such-command >/dev/null 2>&1; then
        return 1
    fi

    "${bin}" convert --unit "${probe}" --out "${out}" >/dev/null
    case "${repo}" in
        SigmaOS-init-systemd)
            [[ -f "${out}/sigma-agent.service" ]] || return 1 ;;
        SigmaOS-init-openrc)
            [[ -f "${out}/init.d/sigma-agent" ]] || return 1 ;;
        SigmaOS-init-runit|SigmaOS-init-s6)
            [[ -f "${out}/sigma-agent/run" ]] || return 1 ;;
    esac

    "${bin}" convert --unit "${probe}" --out "${out}-dry" --dry-run >/dev/null
    case "${repo}" in
        SigmaOS-init-systemd)
            [[ ! -f "${out}-dry/sigma-agent.service" ]] || return 1 ;;
        SigmaOS-init-openrc)
            [[ ! -f "${out}-dry/init.d/sigma-agent" ]] || return 1 ;;
        SigmaOS-init-runit|SigmaOS-init-s6)
            [[ ! -f "${out}-dry/sigma-agent/run" ]] || return 1 ;;
    esac

    if "${bin}" is-enabled --unit sigma-agent.service "${target_args[@]}" --state "${state}" >/dev/null 2>&1; then
        return 1
    fi
    "${bin}" enable --unit sigma-agent.service "${target_args[@]}" --state "${state}" >/dev/null
    "${bin}" is-enabled --unit sigma-agent.service "${target_args[@]}" --state "${state}" >/dev/null
    "${bin}" disable --unit sigma-agent.service "${target_args[@]}" --state "${state}" >/dev/null
    if "${bin}" is-enabled --unit sigma-agent.service "${target_args[@]}" --state "${state}" >/dev/null 2>&1; then
        return 1
    fi
}

for repo in "${ADAPTERS[@]}"; do
    dir="${FLEET_ROOT}/${repo}"
    [[ -d "${dir}" ]] || continue
    note "contract ${repo}"
    if run_contract "${repo}"; then
        summary+=("${repo}: cross-adapter convert/enable-state contract PASS")
    else
        summary+=("${repo}: cross-adapter contract FAILED")
        failures=$((failures + 1))
    fi
done

for line in "${summary[@]}"; do
    note "${line}"
done

if [[ "${failures}" -ne 0 ]]; then
    note "FAIL ${failures} adapter gate(s) failed"
    exit 1
fi
note "PASS all init-freedom adapters verified across the matrix"
