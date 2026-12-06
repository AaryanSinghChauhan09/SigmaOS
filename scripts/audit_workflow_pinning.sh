#!/usr/bin/env bash
# audit_workflow_pinning.sh — flag GitHub Actions `uses:` references that are
# not pinned to a full commit SHA (supply-chain best practice).
#
# Usage: audit_workflow_pinning.sh [repo-dir ...]
#   No args: scan every */.github/workflows/*.yml under the current directory
#   (run from sigmaos-work/ to cover the whole fleet).
#
# Local/path/docker uses (./..., docker://...) are skipped. Exit 0 always
# (report-only). Prints one line per unpinned use:
#   <repo>::<workflow>::<uses-ref>
set -uo pipefail

roots=()
if [[ $# -gt 0 ]]; then
    roots=("$@")
else
    for d in */; do
        [[ -d "$d/.github/workflows" ]] && roots+=("$d")
    done
fi

found=0
for root in "${roots[@]}"; do
    for wf in "$root".github/workflows/*.yml "$root".github/workflows/*.yaml; do
        [[ -f "$wf" ]] || continue
        while IFS= read -r ref; do
            # Only remote actions with an explicit @ref are in scope.
            [[ "$ref" == *@* ]] || continue
            sha="${ref##*@}"
            [[ "$sha" =~ ^[0-9a-f]{40}$ ]] && continue
            printf '%s::%s::%s\n' "${root%/}" "$(basename "$wf")" "$ref"
            found=$((found + 1))
        done < <(grep -hoE '^[[:space:]]*uses:[[:space:]]*[^[:space:]#]+' "$wf" | sed 's/^[[:space:]]*uses:[[:space:]]*//' || true)
    done
done

echo "---"
echo "unpinned uses: $found"
exit 0
