#!/usr/bin/env bash
# Merge explicitly selected, open PRs targeting main through GitHub CLI.
# GitHub's required reviews and status checks remain in force.
set -euo pipefail

if (($# < 2)); then
  echo "Usage: $0 OWNER/REPOSITORY PR_NUMBER [PR_NUMBER ...]" >&2
  exit 2
fi

repository="$1"
shift

for pr in "$@"; do
  if [[ ! "$pr" =~ ^[0-9]+$ ]]; then
    echo "Invalid pull request number: $pr" >&2
    exit 2
  fi

  details="$(gh pr view "$pr" --repo "$repository" --json state,baseRefName,isDraft)"
  state="$(jq -r '.state' <<<"$details")"
  base="$(jq -r '.baseRefName' <<<"$details")"
  draft="$(jq -r '.isDraft' <<<"$details")"

  if [[ "$state" != OPEN || "$base" != main || "$draft" == true ]]; then
    echo "Refusing PR #$pr: state=$state base=$base draft=$draft" >&2
    exit 1
  fi

  gh pr merge "$pr" --repo "$repository" --squash --delete-branch
done
