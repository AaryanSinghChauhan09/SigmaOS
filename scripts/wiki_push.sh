#!/usr/bin/env bash
# wiki_push.sh — push a Home wiki page to every SigmaOS-* component repo.
#
# GitHub materialises <repo>.wiki.git lazily; repos whose Wiki is not available
# are skipped. This script never changes repository visibility or Wiki settings.
# It preserves existing Wiki pages, updates Home.md from available metadata, and
# pushes only to an existing Wiki `main` branch.
#
# Usage: scripts/wiki_push.sh [--apply] [repo ...]   (default: dry-run all siblings)
set -u
OWNER="AaryanSinghChauhan09"
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
FLEET="$(dirname "$ROOT")"
TMP="$(mktemp -d)"
trap 'rm -rf "$TMP"' EXIT

if ! python3 "$ROOT/scripts/audit_github_branches.py" --wikis-only --json >"$TMP/wiki-state.json"; then
  echo "FAIL unable to read component Wiki settings from GitHub" >&2
  exit 1
fi
declare -A WIKI_ENABLED=()
while IFS= read -r name; do WIKI_ENABLED["$name"]=1; done < <(
  python3 -c 'import json,sys; print("\n".join(json.load(open(sys.argv[1]))["enabled"]))' "$TMP/wiki-state.json"
)

APPLY=0
REPOS=()
for arg in "$@"; do
  if [ "$arg" = "--apply" ]; then APPLY=1; else REPOS+=("$arg"); fi
done

if [ "${#REPOS[@]}" -gt 0 ]; then
  :
else
  mapfile -t REPOS < <(cd "$FLEET" && printf '%s\n' SigmaOS-*/ | sed 's#/$##')
fi

ok=0; skip=0; fail=0; available=0; scanned=0
for r in "${REPOS[@]}"; do
  [ -d "$FLEET/$r/.git" ] || continue
  scanned=$((scanned+1))
  if (( scanned % 50 == 0 )); then echo "Checked $scanned local component repositories" >&2; fi
  [[ "${WIKI_ENABLED[$r]:-0}" == 1 ]] || { [ "$APPLY" -eq 1 ] && echo "SKIP $r (Wiki disabled)"; skip=$((skip+1)); continue; }

  wiki_url="https://github.com/$OWNER/$r.wiki.git"
  if ! git ls-remote --heads "$wiki_url" refs/heads/main 2>/dev/null | grep -q .; then
    [ "$APPLY" -eq 1 ] && echo "SKIP $r (Wiki main branch unavailable; migrate its Wiki separately)"
    skip=$((skip+1)); continue
  fi
  default_branch=main
  available=$((available+1))
  if [ "$APPLY" -ne 1 ]; then
    continue
  fi

  w="$TMP/$r"; mkdir -p "$w"; cd "$w" || continue
  if ! git clone -q --branch "$default_branch" "$wiki_url" . 2>/dev/null; then
    echo "SKIP $r (wiki repo not materialised — open the wiki tab once in the web UI)"
    skip=$((skip+1)); continue
  fi
  git checkout -q -B master 2>/dev/null || git checkout -q -B main 2>/dev/null

  desc=$(grep -A3 "name = \"$r\"" "$ROOT/COMPONENTS.toml" | grep 'description' | head -1 | sed 's/.*description = "//; s/"$//')
  [ -z "$desc" ] && desc="$r — SigmaOS component"
  mods=$(ls "$FLEET/$r/src/"*.rs 2>/dev/null | xargs -n1 basename 2>/dev/null | sed 's/\.rs$//' | grep -vx 'lib\|main' | tr '\n' ' ')
  cat > Home.md <<MD
# $r

$desc

## Modules

$mods

## Contract

See \`COMPONENT.toml\` in the repository root for \`provides\`/\`depends_on\`.
MD
  git add -A >/dev/null 2>&1
  if git diff --cached --quiet; then
    echo "SKIP $r (Wiki Home is already current)"
    skip=$((skip+1)); continue
  fi
  git -c user.name="$OWNER" -c user.email="$OWNER@users.noreply.github.com" \
      commit -qm "Wiki: Home" >/dev/null 2>&1
  if git push -q origin "HEAD:$default_branch"; then
    ok=$((ok+1))
  else
    echo "FAIL $r"; fail=$((fail+1))
  fi
done
if [ "$APPLY" -eq 1 ]; then
  echo "wiki_push: $ok pushed, $skip skipped, $fail failed ($scanned local repos checked)"
else
  echo "wiki_push dry-run: $available ready, $skip skipped, $fail metadata failures; $scanned local repos checked; no changes pushed"
fi
