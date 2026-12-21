#!/usr/bin/env bash
# sigma_hub.sh — SigmaOS component-repository hub.
#
# The SigmaOS integration repo is the connector for the component fleet:
# it owns the registry (COMPONENTS-ACTIVE.toml for the active component fleet),
# the scaffold template, and this shell interface used to inventory,
# connect, create, upgrade, sync, and publish component repositories.
#
# Following: INTERCONNECTIVITY OF MULTIPLE REPOSITORY FOR MODULARITY,
# CONNECT VARIOUS SIGMAOS-RELATED REPOS WITH EACH OTHER, SHELL HUB
#
# Usage:
#   sigma_hub.sh list [--category C] [--local] [--remote] [--missing]
#   sigma_hub.sh status [name]
#   sigma_hub.sh audit [--github]
#   sigma_hub.sh connect <name> [--submodule]
#   sigma_hub.sh create <name> [--desc D] [--category C] [--tier N]
#                         [--provides a,b] [--depends-on x,y] [--dry-run]
#   sigma_hub.sh upgrade <name|--all> [--dry-run]
#   sigma_hub.sh sync [--pull|--push] [name ...]
#   sigma_hub.sh push [name|--all]
#   sigma_hub.sh search <regex>        # pacman -Ss / apt search
#   sigma_hub.sh info <name>           # apt show / pacman -Qi
#   sigma_hub.sh depends <name>        # apt-cache depends
#   sigma_hub.sh families              # scaffold-fleet consolidation analyzer
#   sigma_hub.sh consolidate [family]  # dry-run merge plan
#   sigma_hub.sh test [name ...]       # cargo test across the fleet (CI)
#   sigma_hub.sh health                # fleet-health summary
#   sigma_hub.sh dupes                 # X/X2 variant-pair analyzer
#   sigma_hub.sh graph [name]          # dependency graph visualization
#   sigma_hub.sh verify                # verify interconnections between repos
#   sigma_hub.sh wire [--apply]        # propagate depends_on edges + WIRING.toml
#   sigma_hub.sh swap <category> [variant] [--list|--apply|--dry-run]
#                                    # swap component variant within a category
#   sigma_hub.sh batch <command>       # run command across all repos
#
# PRINCIPLES: MODULARITY, SINGLE RESPONSIBILITY, DRY, KISS, SEPARATION OF
# CONCERNS, UNIFORM INFORMATION, OPEN/CLOSED, DEFENSIVE PROGRAMMING,
# INTERCONNECTIVITY, CONNECT VARIOUS SIGMAOS-RELATED REPOS.

set -euo pipefail

HUB_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
# shellcheck source=lib/component.sh
source "${HUB_DIR}/lib/component.sh"

DRY_RUN=0
SUBMODULE=0
ONLY_LOCAL=0
ONLY_REMOTE=0
ONLY_MISSING=0
CATEGORY_FILTER=""
DO_PULL=1
DO_PUSH=0
# create-specific options
OPT_DESC="" OPT_CAT="" OPT_TIER="" OPT_PROVIDES="" OPT_DEPENDS="" OPT_ENGINE=""
OPT_SWAP_LIST=0 OPT_SWAP_APPLY=0
APPLY_WIRE=0
TARGETS=()

# --- arg parsing -------------------------------------------------------------
parse_common() {
    while [[ $# -gt 0 ]]; do
        case "$1" in
            --dry-run) DRY_RUN=1; shift ;;
            --submodule) SUBMODULE=1; shift ;;
            --local) ONLY_LOCAL=1; shift ;;
            --remote) ONLY_REMOTE=1; shift ;;
            --missing) ONLY_MISSING=1; shift ;;
            --category|--cat) CATEGORY_FILTER="${2:-}"; shift 2 ;;
            --desc) OPT_DESC="${2:-}"; shift 2 ;;
            --cat) OPT_CAT="${2:-}"; shift 2 ;;
            --tier) OPT_TIER="${2:-}"; shift 2 ;;
            --provides) OPT_PROVIDES="${2:-}"; shift 2 ;;
            --depends-on) OPT_DEPENDS="${2:-}"; shift 2 ;;
            --engine) OPT_ENGINE="${2:-}"; shift 2 ;;
            --swap-list) OPT_SWAP_LIST=1; shift ;;
            --swap-apply) OPT_SWAP_APPLY=1; shift ;;
            --apply) APPLY_WIRE=1; shift ;;
            --pull) DO_PULL=1; DO_PUSH=0; shift ;;
            --push) DO_PUSH=1; DO_PULL=0; shift ;;
            -h|--help) usage; exit 0 ;;
            *) TARGETS+=("$1"); shift ;;
        esac
    done
}

usage() {
    sed -n '2,22p' "${BASH_SOURCE[0]}" | sed 's/^# \{0,1\}//'
}

# --- helpers -----------------------------------------------------------------
# Iterate declared components, honoring filters. Calls: emit <name> <repo> <cat> <lang>
iter_components() {
    components_all | while IFS=$'\t' read -r name repo engine cat lang vis deps; do
        [[ -z "$name" ]] && continue
        if [[ -n "$CATEGORY_FILTER" && "$cat" != "$CATEGORY_FILTER" ]]; then continue; fi
        if [[ $ONLY_LOCAL -eq 1 ]]; then
            component_local_exists "$name" || continue
        fi
        if [[ $ONLY_MISSING -eq 1 ]]; then
            component_local_exists "$name" && continue
        fi
        printf '%s\t%s\t%s\t%s\n' "$name" "$repo" "$cat" "$lang"
    done
}

local_status() {  # name -> one-word state
    local name="$1"
    if ! component_local_exists "$name"; then echo "absent"; return; fi
    if ! component_local_clean "$name"; then echo "dirty"; return; fi
    local up; up="$(component_unpushed "$name")"
    if [[ "$up" == "0" ]]; then echo "clean"; else echo "ahead+$up"; fi
}

# --- subcommands -------------------------------------------------------------
cmd_list() {
    require_cmd python3
    printf '%-38s %-14s %-22s %s\n' "COMPONENT" "CATEGORY" "REPO" "LOCAL"
    iter_components | while IFS=$'\t' read -r name repo cat lang; do
        local st="-"
        component_local_exists "$name" && st="$(local_status "$name")"
        printf '%-38s %-14s %-22s %s\n' "$name" "$cat" "$(basename "$repo" .git)" "$st"
    done
}

cmd_status() {
    if [[ ${#TARGETS[@]} -eq 0 ]]; then
        # fleet summary — local-only (no per-repo network calls)
        local total=0 local_n=0 dirty_n=0 ahead_n=0 absent_meta=0
        while IFS=$'\t' read -r name repo cat lang; do
            total=$((total+1))
            if component_local_exists "$name"; then
                local_n=$((local_n+1))
                local st; st="$(local_status "$name")"
                [[ "$st" == "dirty"* || "$st" == "ahead+"* ]] && dirty_n=$((dirty_n+1))
                [[ "$st" == ahead+* ]] && ahead_n=$((ahead_n+1))
                [[ ! -f "$(component_local_path "$name")/COMPONENT.toml" ]] && absent_meta=$((absent_meta+1))
            fi
        done < <(iter_components)
        hub_ok "declared=$total local=$local_n unpushed_or_dirty=$dirty_n (ahead=$ahead_n) missing_COMPONENT.toml=$absent_meta"
        hub_info "fleet_dir=$SIGMA_FLEET_DIR  (pass a name for per-repo detail + github check)"
        return
    fi
    for name in "${TARGETS[@]}"; do
        local row; row="$(component_get "$name")"
        if [[ -z "$row" ]]; then hub_err "$name: not in COMPONENTS.toml"; continue; fi
        IFS=$'\t' read -r cname repo engine cat lang vis deps <<<"$row"
        local path; path="$(component_local_path "$name")"
        printf '\n%s\n' "$name"
        printf '  repo:    %s\n' "$repo"
        printf '  path:    %s\n' "$path"
        printf '  local:   %s\n' "$(component_local_exists "$name" && echo yes || echo no)"
        [[ -d "$path/.git" ]] && {
            printf '  branch:  %s\n' "$(git -C "$path" rev-parse --abbrev-ref HEAD 2>/dev/null)"
            printf '  status:  %s\n' "$(local_status "$name")"
            printf '  remote:  %s\n' "$(git -C "$path" remote get-url origin 2>/dev/null || echo none)"
        }
        printf '  github:  %s\n' "$(github_repo_exists "$(basename "$repo" .git)" && echo exists || echo missing)"
        printf '  meta:    %s\n' "$([[ -f "$path/COMPONENT.toml" ]] && echo COMPONENT.toml || echo MISSING)"
    done
}

cmd_audit() {
    require_cmd python3
    local total=0 with_meta=0 without_meta=0
    local arr=()
    while IFS=$'\t' read -r name repo cat lang; do
        total=$((total+1))
        local path; path="$(component_local_path "$name")"
        if [[ -f "$path/COMPONENT.toml" ]]; then with_meta=$((with_meta+1)); else without_meta=$((without_meta+1)); arr+=("$name"); fi
    done < <(iter_components)
    hub_ok "declared=$total with_COMPONENT.toml=$with_meta missing=$without_meta"
    if [[ ${#arr[@]} -gt 0 ]]; then
        hub_info "missing COMPONENT.toml (upgrade candidates):"
        printf '  %s\n' "${arr[@]:0:40}"
        [[ ${#arr[@]} -gt 40 ]] && hub_info "  ... and $(( ${#arr[@]} - 40 )) more"
    fi
}

cmd_connect() {
    local targets=("${TARGETS[@]}")
    if [[ ${#targets[@]} -eq 0 || "${targets[0]}" == "--all" ]]; then
        targets=()
        while IFS=$'\t' read -r name repo cat lang; do targets+=("$name"); done < <(iter_components)
    fi
    [[ ${#targets[@]} -eq 0 ]] && hub_die "connect requires a component name (or --all)"
    require_cmd git
    for name in "${targets[@]}"; do
        local row; row="$(component_get "$name")"
        [[ -z "$row" ]] && { hub_err "$name: not declared"; continue; }
        IFS=$'\t' read -r cname repo engine cat lang vis deps <<<"$row"
        local path; path="$(component_local_path "$name")"
        if component_local_exists "$name"; then
            hub_warn "$name already present at $path"
        else
            hub_info "cloning $repo -> $path"
            if [[ $DRY_RUN -eq 0 ]]; then
                git clone --quiet "$repo" "$path" || { hub_err "clone failed: $repo"; continue; }
                hub_ok "cloned $name"
            fi
        fi
        if [[ $SUBMODULE -eq 1 && $DRY_RUN -eq 0 && -d "$SIGMA_HUB_ROOT/.git" ]]; then
            local sub="src_modules/$name"
            mkdir -p "$SIGMA_HUB_ROOT/src_modules"
            if ! git -C "$SIGMA_HUB_ROOT" config -f .gitmodules "submodule.$sub.url" "$repo" 2>/dev/null; then
                git -C "$SIGMA_HUB_ROOT" submodule add "$repo" "$sub" || true
            fi
        fi
    done
}

# Render the component template into a directory.
render_template() {
    local dest="$1" name="$2" desc="$3" cat="$4" tier="$5" provides="$6" depends="$7" engine="$8"
    local crate_lib; crate_lib="$(printf '%s' "$name" | tr 'A-Z-' 'a-z_')"
    local year; year="$(date +%Y)"
    # TOML-quoted variants for the [contract] arrays.
    local provides_q depends_q
    provides_q="$(printf '%s' "$provides" | tr ',' '\n' | sed 's/^ *//;s/ *$//' | sed '/^$/d' | sed 's/.*/"&"/' | paste -sd', ' -)"
    depends_q="$(printf '%s' "$depends" | tr ',' '\n' | sed 's/^ *//;s/ *$//' | sed '/^$/d' | sed 's/.*/"&"/' | paste -sd', ' -)"
    [[ -z "$provides_q" ]] && provides_q='"component"'
    [[ -d "$SIGMA_TEMPLATE_DIR" ]] || hub_die "template dir missing: $SIGMA_TEMPLATE_DIR"
    # escape sed replacement metacharacters (&, /, \) in every substituted value
    local e_name e_desc e_cat e_tier e_prov e_dep e_eng e_provlist
    e_name="$(printf '%s' "$name" | sed 's/[&/\\]/\\&/g')"
    e_desc="$(printf '%s' "$desc" | sed 's/[&/\\]/\\&/g')"
    e_cat="$(printf '%s' "$cat" | sed 's/[&/\\]/\\&/g')"
    e_tier="$(printf '%s' "$tier" | sed 's/[&/\\]/\\&/g')"
    e_prov="$(printf '%s' "$provides_q" | sed 's/[&/\\]/\\&/g')"
    e_dep="$(printf '%s' "$depends_q" | sed 's/[&/\\]/\\&/g')"
    e_eng="$(printf '%s' "$engine" | sed 's/[&/\\]/\\&/g')"
    e_provlist="$(printf '%s' "$provides" | sed 's/[&/\\]/\\&/g')"
    ( cd "$SIGMA_TEMPLATE_DIR" && find . -type f ) | while read -r f; do
        local rel="${f#./}"
        local out="$dest/$rel"
        mkdir -p "$(dirname "$out")"
        sed -e "s/__COMPONENT_NAME__/$e_name/g" \
            -e "s/__COMPONENT_DESC__/$e_desc/g" \
            -e "s/__COMPONENT_CATEGORY__/$e_cat/g" \
            -e "s/__COMPONENT_TIER__/$e_tier/g" \
            -e "s/__COMPONENT_PROVIDES__/$e_prov/g" \
            -e "s/__COMPONENT_DEPENDS__/$e_dep/g" \
            -e "s/__COMPONENT_ENGINE__/$e_eng/g" \
            -e "s/__COMPONENT_PROVIDES_LIST__/$e_provlist/g" \
            -e "s/__COMPONENT_CRATE__/$crate_lib/g" \
            -e "s/__COMPONENT_CRATE_LIB__/${crate_lib}_lib/g" \
            -e "s/__GITHUB_ORG__/$SIGMA_GITHUB_ORG/g" \
            -e "s/__COMPONENT_YEAR__/$year/g" \
            "$SIGMA_TEMPLATE_DIR/$f" > "$out"
    done
}

# Append a [[component]] block to COMPONENTS.toml if absent.
registry_append() {
    local name="$1" desc="$2" cat="$3" lang="$4" engine="$5" repo="$6" provides="$7" depends="$8"
    python3 - "$SIGMA_COMPONENTS_TOML" "$name" "$desc" "$cat" "$lang" "$engine" "$repo" "$provides" "$depends" <<'PY'
import sys, re
toml, name, desc, cat, lang, engine, repo, provides, depends = sys.argv[1:10]
src = open(toml).read()
if re.search(rf'^name\s*=\s*"{re.escape(name)}"', src, re.M):
    print("exists"); sys.exit(0)
prov = ", ".join(f'"{p.strip()}"' for p in provides.split(",") if p.strip()) or '"component"'
dep  = ", ".join(f'"{p.strip()}"' for p in depends.split(",") if p.strip())
block = f'''
[[component]]
name = "{name}"
description = "{desc}"
repo = "{repo}"
engine = "{engine}"
category = "{cat}"
language = "{lang}"
inspirations = ["native"]
visibility = "private"
depends_on = [{dep}]
provides = [{prov}]
'''
open(toml, "a").write(block)
print("added")
PY
}

cmd_create() {
    [[ ${#TARGETS[@]} -eq 0 ]] && hub_die "create requires a component name"
    require_cmd python3 git sed date
    local name="${TARGETS[0]}"
    local desc="${OPT_DESC:-SigmaOS $name component}"
    local cat="${OPT_CAT:-${CATEGORY_FILTER:-System Services}}"
    local tier="${OPT_TIER:-2}"
    local provides="${OPT_PROVIDES:-component}"
    local depends="${OPT_DEPENDS:-}"
    local engine="${OPT_ENGINE:-${name#SigmaOS-}}"
    local repo="https://github.com/${SIGMA_GITHUB_ORG}/${name}.git"
    local path; path="$(component_local_path "$name")"

    if component_exists "$name"; then hub_warn "$name already declared in COMPONENTS.toml"; fi
    if component_local_exists "$name"; then hub_warn "$name already exists at $path"; fi

    hub_info "create $name (tier=$tier cat=$cat engine=$engine)"
    hub_info "  repo=$repo"
    hub_info "  path=$path"

    if [[ $DRY_RUN -eq 1 ]]; then
        hub_ok "dry-run: would scaffold template + register + init git"
        return
    fi

    mkdir -p "$path"
    render_template "$path" "$name" "$desc" "$cat" "$tier" "$provides" "$depends" "$engine"
    ( cd "$path" && git init -q -b main && git add -A && \
      git -c user.name="SigmaOS Bot" -c user.email="sigmaos@localhost" \
          commit -qm "chore: scaffold $name component" )
    git -C "$path" remote add origin "$repo" 2>/dev/null || git -C "$path" remote set-url origin "$repo"
    hub_ok "scaffolded $name at $path"

    local reg; reg="$(registry_append "$name" "$desc" "$cat" rust "$engine" "$repo" "$provides" "$depends")"
    [[ "$reg" == "added" ]] && hub_ok "registered $name in COMPONENTS.toml" || hub_info "$name already in COMPONENTS.toml"

    if github_auth_ok; then
        hub_info "creating GitHub repo ${SIGMA_GITHUB_ORG}/${name}"
        gh repo create "${SIGMA_GITHUB_ORG}/${name}" --private --source="$path" --remote=origin --push 2>/dev/null \
            && hub_ok "pushed $name to GitHub" || hub_warn "gh repo create failed (rate limit / perms) — push manually"
    else
        hub_warn "gh not authed — repo created locally; push with: git -C $path push -u origin main"
    fi
}

cmd_upgrade() {
    require_cmd python3 git sed date
    local targets=("${TARGETS[@]}")
    [[ ${#targets[@]} -eq 0 || "${targets[0]}" == "--all" ]] && {
        targets=()
        while IFS=$'\t' read -r name repo cat lang; do targets+=("$name"); done < <(iter_components)
    }
    local upgraded=0 skipped=0
    for name in "${targets[@]}"; do
        local path; path="$(component_local_path "$name")"
        [[ -d "$path" ]] || { hub_warn "$name: no local checkout, skip"; skipped=$((skipped+1)); continue; }
        # resolve declared language (registry) — fall back to repo contents
        local row lang="rust" cat="System Services"
        row="$(component_get "$name")"
        if [[ -n "$row" ]]; then IFS=$'\t' read -r _ _ _ cat lang _ _ <<<"$row"; fi
        local is_rust=0
        [[ "$lang" == "rust" || -f "$path/Cargo.toml" ]] && is_rust=1
        local missing=()
        [[ -f "$path/COMPONENT.toml" ]] || missing+=("COMPONENT.toml")
        [[ -f "$path/LICENSE" ]]      || missing+=("LICENSE")
        compgen -G "$path/.github/workflows/*.yml" >/dev/null || missing+=("CI")
        if [[ $is_rust -eq 1 ]]; then
            [[ -f "$path/Cargo.toml" ]] || missing+=("Cargo.toml")
            compgen -G "$path/tests/*.rs" >/dev/null || missing+=("tests")
        else
            [[ -d "$path/tests" || -d "$path/test" ]] || missing+=("tests")
        fi
        if [[ ${#missing[@]} -eq 0 ]]; then skipped=$((skipped+1)); continue; fi
        hub_info "$name ($lang): missing ${missing[*]}"
        if [[ $DRY_RUN -eq 1 ]]; then upgraded=$((upgraded+1)); continue; fi
        # scaffold only the missing pieces from the template (non-destructive)
        local desc engine tier provides depends
        desc="$(component_file_field "$path/COMPONENT.toml" component description 2>/dev/null)"; desc="${desc:-${name#SigmaOS-} component}"
        engine="$(component_file_field "$path/COMPONENT.toml" component name 2>/dev/null)"; engine="${engine:-${name#SigmaOS-}}"
        tier="$(component_file_field "$path/COMPONENT.toml" component tier 2>/dev/null)"; tier="${tier:-2}"
        provides="$(component_file_field "$path/COMPONENT.toml" contract provides 2>/dev/null)"; provides="${provides:-component}"
        depends="$(component_file_field "$path/COMPONENT.toml" contract depends_on 2>/dev/null)"
        # render full template to a temp dir then copy only missing files
        local tmp; tmp="$(mktemp -d)"
        render_template "$tmp" "$name" "$desc" "$cat" "$tier" "$provides" "$depends" "$engine"
        local files=(COMPONENT.toml LICENSE .github/workflows/component-ci.yml)
        [[ $is_rust -eq 1 ]] && files+=(.gitignore Cargo.toml src/lib.rs src/main.rs tests/integration_test.rs)
        for f in "${files[@]}"; do
            if [[ ! -e "$path/$f" && -e "$tmp/$f" ]]; then
                mkdir -p "$path/$(dirname "$f")"; cp "$tmp/$f" "$path/$f"
            fi
        done
        # non-rust components still get a generic tests/ dir marker
        if [[ $is_rust -eq 0 && ! -d "$path/tests" && ! -d "$path/test" ]]; then
            mkdir -p "$path/tests"; printf '// Integration tests for %s\n' "$name" > "$path/tests/integration_test.rs"
        fi
        rm -rf "$tmp"
        if [[ -d "$path/.git" ]]; then
            git -C "$path" add -A
            git -C "$path" -c user.name="SigmaOS Bot" -c user.email="sigmaos@localhost" \
                commit -qm "chore: upgrade $name to component standard" || true
        fi
        upgraded=$((upgraded+1)); hub_ok "$name upgraded"
    done
    hub_ok "upgrade complete: $upgraded upgraded, $skipped already-standard/absent"
}

# families — cluster local SigmaOS-* repos by name-prefix family and report
# scaffold vs real-code counts. Supports CONSOLIDATE-GITHUB-REPOS-OF-SIMILAR-
# COMPONENTS: identical-prefix scaffold fleets are consolidation candidates,
# not candidates for blind per-repo metadata upgrades.
cmd_families() {
    require_cmd python3
    python3 - "$SIGMA_FLEET_DIR" <<'PY'
import os, sys, re, collections
root = sys.argv[1]
fam = collections.defaultdict(lambda: [0,0])  # family -> [repos, with_real_code]
for d in os.listdir(root):
    if not d.startswith("SigmaOS-") or not os.path.isdir(os.path.join(root,d,".git")):
        continue
    rest = d[len("SigmaOS-"):]
    # family = leading alpha prefix up to first digit or '-' boundary groups
    m = re.match(r"^([a-zA-Z]+)", rest)
    key = (m.group(1).lower() if m else rest.split("-")[0].lower())
    # refine: keep known multi-word families
    for pref in ("archlinux","system-feature","sigmaos","mint","arch-"):
        if rest.lower().startswith(pref): key = pref.rstrip("-"); break
    src = os.path.join(root,d,"src")
    size = 0
    if os.path.isdir(src):
        for r,_,fs in os.walk(src):
            for f in fs:
                if f.endswith(".rs"): size += os.path.getsize(os.path.join(r,f))
    fam[key][0]+=1
    if size>20000: fam[key][1]+=1
print(f"{'FAMILY':<22} {'REPOS':>6} {'REALCODE':>8}")
for k,(n,real) in sorted(fam.items(), key=lambda x:-x[1][0]):
    print(f"{k:<22} {n:>6} {real:>8}")
print(f"\nTotal families={len(fam)} repos={sum(v[0] for v in fam.values())} realcode={sum(v[1] for v in fam.values())}")
PY
}

# consolidate [family ...] — dry-run merge plan for scaffold fleets.
# For each prefix family, picks the canonical parent (exact-name repo or the
# family root, e.g. SigmaOS-sigmaos) and lists scaffold members that would be
# merged into it. NON-DESTRUCTIVE: prints the plan only; apply with --apply.
cmd_consolidate() {
    require_cmd python3
    python3 - "$SIGMA_FLEET_DIR" "$@" <<'PY'
import os, sys, re, collections
root, args = sys.argv[1], sys.argv[2:]
want = set(a.lower() for a in args)
fam = collections.defaultdict(list)
for d in sorted(os.listdir(root)):
    if not d.startswith("SigmaOS-") or not os.path.isdir(os.path.join(root,d,".git")): continue
    rest = d[len("SigmaOS-"):]
    key=None
    for pref in ("archlinux","system-feature","sigmaos","mint","arch-"):
        if rest.lower().startswith(pref): key=pref.rstrip("-"); break
    if key is None:
        m=re.match(r"^([a-zA-Z]+)",rest); key=(m.group(1).lower() if m else rest.split("-")[0].lower())
    if want and key not in want: continue
    src=os.path.join(root,d,"src"); size=0
    if os.path.isdir(src):
        for r,_,fs in os.walk(src):
            for f in fs:
                if f.endswith(".rs"): size+=os.path.getsize(os.path.join(r,f))
    fam[key].append((d,size))
print("CONSOLIDATION PLAN (dry-run — nothing deleted)\n")
for key in sorted(fam, key=lambda k:-len(fam[k])):
    members=fam[key]
    if len(members)<3: continue
    # canonical = exact family-name repo if present else largest real-code repo
    canon=None
    for pref in (f"SigmaOS-{key}", f"SigmaOS-{key}-"):
        for d,s in members:
            if d==pref or d.startswith(pref) and s>20000: canon=(d,s); break
        if canon: break
    if not canon:
        canon=max(members,key=lambda x:x[1])
    scaffolds=[d for d,s in members if d!=canon[0]]
    print(f"[{key}] canonical={canon[0]} ({canon[1]}B)  merge {len(scaffolds)} scaffold(s):")
    for d in scaffolds[:8]: print(f"    <- {d}")
    if len(scaffolds)>8: print(f"    ... +{len(scaffolds)-8} more")
PY
}

# dupes — detect X / X2 / X3 variant pairs and classify real-vs-scaffold.
# Read-only consolidation analyzer: recommends which member is canonical.
cmd_dupes() {
    require_cmd python3
    python3 - "$SIGMA_FLEET_DIR" <<'PY'
import os, sys, re
root=sys.argv[1]
dirs=[d for d in os.listdir(root) if d.startswith("SigmaOS-") and os.path.isdir(os.path.join(root,d,".git"))]
def info(d):
    src=os.path.join(root,d,"src"); size=0
    if os.path.isdir(src):
        for r,_,fs in os.walk(src):
            for f in fs:
                if f.endswith(".rs"): size+=os.path.getsize(os.path.join(r,f))
    stab="?"
    ct=os.path.join(root,d,"COMPONENT.toml")
    if os.path.exists(ct):
        m=re.search(r'stability\s*=\s*"([^"]+)"',open(ct,errors="replace").read())
        if m: stab=m.group(1)
    return size,stab
groups={}
for d in dirs:
    rest=d[len("SigmaOS-"):]
    m=re.match(r"^(.*?)(\d+)$",rest)
    if m and m.group(1): groups.setdefault(m.group(1),[]).append(d)
pairs=[v for v in groups.values() if len(v)>1]
print(f"{'PAIR':<40} {'SIZES':<22} {'STABILITY':<28} VERDICT")
real=0
for g in sorted(pairs):
    infos={d:info(d) for d in g}
    canon=max(g,key=lambda d:infos[d][0])
    stabs=",".join(f"{d.split('SigmaOS-')[-1]}={infos[d][1]}" for d in sorted(g))
    szs=",".join(str(infos[d][0]) for d in sorted(g))
    verdict=f"keep {canon.split('SigmaOS-')[-1]} (largest src)"
    if any(infos[d][1]!="scaffold" for d in g): real+=1; verdict+=" [has-real]"
    print(f"{','.join(sorted(d.split('SigmaOS-')[-1] for d in g)):<40} {szs:<22} {stabs:<28} {verdict}")
print(f"\nvariant groups={len(pairs)}  groups-with-real-code={real}")
print("NOTE: verify each pair before archiving — *N suffix often marks the NEWER real impl.")
PY
}

# search <regex> — pacman -Ss / apt search over the component registry.
cmd_search() {
    [[ ${#TARGETS[@]} -eq 0 ]] && hub_die "search requires a pattern"
    local pat="${TARGETS[0]}"
    printf '%-38s %-22s %-10s %s\n' COMPONENT CATEGORY LANG DESCRIPTION
    components_all | while IFS=$'\t' read -r name repo engine cat lang vis dep desc; do
        [[ -z "$name" ]] && continue
        [[ -n "$CATEGORY_FILTER" && "$cat" != "$CATEGORY_FILTER" ]] && continue
        [[ "$name$desc$cat" =~ $pat ]] || continue
        printf '%-38s %-22s %-10s %s\n' "$name" "$cat" "$lang" "${desc:0:60}"
    done
}

# info <name> — apt show / pacman -Qi style full metadata for one component.
cmd_info() {
    [[ ${#TARGETS[@]} -eq 0 ]] && hub_die "info requires a component name"
    local name="${TARGETS[0]}" row
    row="$(component_get "$name")"
    [[ -z "$row" ]] && hub_die "$name not in COMPONENTS.toml"
    local repo engine cat lang vis dep desc
    IFS=$'\t' read -r _ repo engine cat lang vis dep desc <<<"$row"
    local path; path="$(component_local_path "$name")"
    echo "Name:        $name"
    echo "Repository:  $repo"
    echo "Engine:      $engine"
    echo "Category:    $cat"
    echo "Language:    $lang"
    echo "Visibility:  $vis"
    [[ "$dep" == "-" ]] && dep=""
    echo "Depends on:  ${dep:- (none)}"
    echo "Local path:  $path $([[ -d "$path" ]] && echo '[present]' || echo '[absent]')"
    [[ -n "$desc" ]] && echo "Description: $desc"
    if [[ -f "$path/COMPONENT.toml" ]]; then
        echo "--- COMPONENT.toml ---"
        cat "$path/COMPONENT.toml"
    fi
}

# depends <name> — apt-cache depends: show declared dependency closure (1 level + count).
cmd_depends() {
    [[ ${#TARGETS[@]} -eq 0 ]] && hub_die "depends requires a component name"
    local name="${TARGETS[0]}" row dep
    row="$(component_get "$name")"
    [[ -z "$row" ]] && hub_die "$name not in COMPONENTS.toml"
    IFS=$'\t' read -r _ _ _ _ _ _ dep _ <<<"$row"
    [[ "$dep" == "-" || -z "$dep" ]] && { echo "$name depends on: (none)"; return; }
    echo "$name depends on:"
    local d
    IFS=',' read -ra arr <<<"$dep"
    for d in "${arr[@]}"; do
        d="${d// /}"
        local st="?"; component_exists "$d" && st="ok"
        local p; p="$(component_local_path "$d")"; [[ -d "$p" ]] && st="$st+local"
        printf '  %-40s %s\n' "$d" "$st"
    done
}

# test [name ...] — run `cargo test` across local component repos (CI-inspired).
# Reports per-repo pass/fail and a fleet summary. Use --local to limit to
# locally-present checkouts; names restrict to specific components.
cmd_test() {
    require_cmd cargo
    local targets=("${TARGETS[@]}")
    [[ ${#targets[@]} -eq 0 ]] && {
        targets=()
        while IFS=$'\t' read -r name repo cat lang; do
            [[ "$lang" == "rust" ]] && targets+=("$name")
        done < <(iter_components)
    }
    local pass=0 fail=0 skip=0 failed=()
    for name in "${targets[@]}"; do
        local path; path="$(component_local_path "$name")"
        [[ -f "$path/Cargo.toml" ]] || { skip=$((skip+1)); continue; }
        if ( cd "$path" && timeout 120 cargo test --offline -q >/dev/null 2>&1 ); then
            pass=$((pass+1))
        else
            fail=$((fail+1)); failed+=("$name")
        fi
    done
    hub_ok "cargo test: pass=$pass fail=$fail skip=$skip"
    [[ ${#failed[@]} -gt 0 ]] && { hub_info "failed:"; printf '  %s\n' "${failed[@]:0:30}"; }
}

# health — one-shot fleet-health summary: registry coverage, local checkouts,
# COMPONENT.toml coverage, scaffold vs implemented ratio. Fast (no builds).
cmd_health() {
    local declared=0 local_n=0 manifest=0 scaffold=0 implemented=0
    local scaffold_fams=()
    while IFS=$'\t' read -r name repo cat lang; do
        [[ -z "$name" ]] && continue
        declared=$((declared+1))
        local path; path="$(component_local_path "$name")"
        [[ -d "$path/.git" ]] && local_n=$((local_n+1))
        if [[ -f "$path/COMPONENT.toml" ]]; then
            manifest=$((manifest+1))
            if grep -q 'stability = "scaffold"' "$path/COMPONENT.toml" 2>/dev/null; then
                scaffold=$((scaffold+1))
            else
                implemented=$((implemented+1))
            fi
        fi
    done < <(iter_components)
    echo "=== SigmaOS fleet health ==="
    printf '  declared components : %s\n' "$declared"
    printf '  local checkouts     : %s\n' "$local_n"
    printf '  COMPONENT.toml      : %s (%.0f%% of local)\n' "$manifest" "$(( local_n ? manifest*100/local_n : 0 ))"
    printf '  implemented         : %s\n' "$implemented"
    printf '  scaffold (placeholder): %s\n' "$scaffold"
    hub_info "scaffold repos are consolidation candidates (see: families / consolidate)"
}

cmd_sync() {
    require_cmd git
    local targets=("${TARGETS[@]}")
    [[ ${#targets[@]} -eq 0 ]] && {
        targets=()
        while IFS=$'\t' read -r name repo cat lang; do targets+=("$name"); done < <(iter_components)
    }
    local pulled=0 pushed=0 failed=0
    for name in "${targets[@]}"; do
        local path; path="$(component_local_path "$name")"
        [[ -d "$path/.git" ]] || continue
        if [[ $DO_PULL -eq 1 ]]; then
            if git -C "$path" pull --ff-only -q 2>/dev/null; then pulled=$((pulled+1)); else failed=$((failed+1)); fi
        fi
        if [[ $DO_PUSH -eq 1 ]]; then
            local up; up="$(component_unpushed "$name")"
            if [[ "$up" != "0" && "$up" != "-1" ]]; then
                git -C "$path" push -q 2>/dev/null && pushed=$((pushed+1)) || failed=$((failed+1))
            fi
        fi
    done
    hub_ok "sync done: pulled=$pulled pushed=$pushed failed=$failed"
}

# graph [name] — generate dependency graph visualization (dot format)
# Shows component dependencies and their relationships
cmd_graph() {
    require_cmd python3
    local name="${TARGETS[0]:-}"
    python3 - "$SIGMA_COMPONENTS_TOML" "$name" <<'PY'
import sys, re
toml, target = sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else None
print("digraph SigmaOS {")
print("  rankdir=LR;")
print("  node [shape=box];")
print("  compound=true;")
with open(toml) as f:
    data = f.read()
    # Parse component blocks
    for match in re.finditer(r'\[\[component\]\](.*?)(?=\[\[component\]|\Z)', data, re.DOTALL):
        block = match.group(1)
        m_name = re.search(r'name\s*=\s*"([^"]+)"', block)
        m_dep = re.search(r'depends_on\s*=\s*\[(.*?)\]', block, re.DOTALL)
        if not m_name: continue
        name = m_name.group(1)
        if target and name != target: continue
        deps = []
        if m_dep:
            deps = [d.strip().strip('"') for d in m_dep.group(1).split(',') if d.strip()]
        print(f'  "{name}" [label="{name}"];')
        for dep in deps:
            print(f'  "{dep}" -> "{name}";')
print("}")
PY
}

# verify — verify interconnections between component repositories
# Checks for broken dependencies, missing repos, and circular dependencies
cmd_verify() {
    require_cmd python3
    python3 - "$SIGMA_COMPONENTS_TOML" "$SIGMA_FLEET_DIR" <<'PY'
import sys, os, re
toml, fleet_dir = sys.argv[1], sys.argv[2]
print("=== SigmaOS Interconnection Verification ===\n")
# Parse all components
components = {}
with open(toml) as f:
    data = f.read()
    for match in re.finditer(r'\[\[component\]\](.*?)(?=\[\[component\]|\Z)', data, re.DOTALL):
        block = match.group(1)
        m_name = re.search(r'name\s*=\s*"([^"]+)"', block)
        m_dep = re.search(r'depends_on\s*=\s*\[(.*?)\]', block, re.DOTALL)
        if not m_name: continue
        name = m_name.group(1)
        deps = []
        if m_dep:
            deps = [d.strip().strip('"') for d in m_dep.group(1).split(',') if d.strip()]
        components[name] = deps

# Check for missing dependencies
missing_deps = 0
for name, deps in components.items():
    for dep in deps:
        if dep not in components:
            print(f"MISSING DEP: {name} depends on {dep} (not in registry)")
            missing_deps += 1

# Check for missing local checkouts
missing_local = 0
for name in components.keys():
    path = os.path.join(fleet_dir, name)
    if not os.path.isdir(path):
        print(f"MISSING LOCAL: {name} (not checked out)")
        missing_local += 1

# Check for circular dependencies (simple detection)
circular = []
visited = set()
def check_circular(name, path):
    if name in path:
        circular.append(path + [name])
        return
    if name in visited or name not in components:
        return
    visited.add(name)
    for dep in components[name]:
        check_circular(dep, path + [name])

for name in components:
    visited.clear()
    check_circular(name, [])

if circular:
    print("CIRCULAR DEPENDENCIES:")
    for cycle in circular:
        print(f"  {' -> '.join(cycle)}")

print(f"\nVerification complete:")
print(f"  Total components: {len(components)}")
print(f"  Missing dependencies: {missing_deps}")
print(f"  Missing local checkouts: {missing_local}")
print(f"  Circular dependencies: {len(circular)}")
PY
}

# wire [name ...] [--apply] — propagate registry depends_on edges into each
# local component's COMPONENT.toml [contract] section and regenerate
# components/WIRING.toml, the interconnection manifest for the fleet.
# Default is a dry-run drift report; --apply rewrites COMPONENT.toml files.
cmd_wire() {
    require_cmd python3
    local wiring="${SIGMA_HUB_ROOT}/components/WIRING.toml"
    python3 - "$SIGMA_COMPONENTS_TOML" "$SIGMA_FLEET_DIR" "$wiring" "$APPLY_WIRE" "${TARGETS[@]:-}" <<'PY'
import sys, os, re, tomllib

toml_path, fleet_dir, wiring_path, apply_wire = sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4] == "1"
wanted = set(t for t in sys.argv[5:] if t)

with open(toml_path, "rb") as f:
    reg = {c["name"]: [str(d) for d in c.get("depends_on", [])]
           for c in tomllib.load(f).get("component", [])}

def norm(deps):
    return sorted({d.strip() for d in deps if d and d.strip() != "-"})

def read_depends(path):
    try:
        with open(path, "rb") as f:
            c = tomllib.load(f).get("contract", {})
        return norm(c.get("depends_on", []))
    except Exception:
        return None

def rewrite_depends(path, deps):
    with open(path) as f:
        text = f.read()
    new = "depends_on = [" + ", ".join(f'"{d}"' for d in deps) + "]"
    # replace depends_on inside [contract] section only
    m = re.search(r'(\[contract\][\s\S]*?)depends_on\s*=\s*\[[^\]]*\]', text)
    if not m:
        return False
    text = text[:m.start(1)] + m.group(1) + new + text[m.end():]
    with open(path, "w") as f:
        f.write(text)
    return True

edges, drifted, missing_manifest, applied = [], [], [], []
for name, deps in sorted(reg.items()):
    if wanted and name not in wanted:
        continue
    edges.append((name, deps))
    cdir = os.path.join(fleet_dir, name)
    ctoml = os.path.join(cdir, "COMPONENT.toml")
    if not (os.path.isdir(cdir) and os.path.isfile(ctoml)):
        continue
    cur = read_depends(ctoml)
    if cur is None:
        missing_manifest.append(name)
        continue
    if cur != norm(deps):
        drifted.append((name, cur, norm(deps)))
        if apply_wire:
            if rewrite_depends(ctoml, norm(deps)):
                applied.append(name)
            else:
                print(f"SKIP {name}: could not locate depends_on in [contract]")

os.makedirs(os.path.dirname(wiring_path), exist_ok=True)
with open(wiring_path, "w") as f:
    f.write("# Generated by `sigma_hub.sh wire` — do not edit by hand.\n")
    f.write("# Interconnection manifest: registry depends_on edges per component.\n\n")
    for name, deps in edges:
        f.write("[[wire]]\n")
        f.write(f'name = "{name}"\n')
        f.write("depends_on = [" + ", ".join(f'"{d}"' for d in deps) + "]\n\n")

mode = "APPLY" if apply_wire else "DRY-RUN"
print(f"=== sigma_hub wire ({mode}) ===")
print(f"  components wired : {len(edges)}")
print(f"  drifted          : {len(drifted)}")
for name, cur, new in drifted[:30]:
    print(f"    {name}: {cur} -> {new}")
if apply_wire:
    print(f"  applied          : {len(applied)}")
if missing_manifest:
    print(f"  no COMPONENT.toml: {len(missing_manifest)} (skipped)")
print(f"  manifest         : {wiring_path}")
if not apply_wire and drifted:
    print("  re-run with --apply to rewrite COMPONENT.toml files")
PY
}

# swap <category> [variant] [--swap-list|--swap-apply|--dry-run]
# List, preview, or apply a component variant swap within a swap category.
# Reads SWAP.toml for category/variant definitions, updates COMPONENT.toml
# [swap] sections, and propagates dependency edges via WIRING.toml.
cmd_swap() {
    require_cmd python3
    local category="${TARGETS[0]:-}"
    local variant="${TARGETS[1]:-}"
    [[ -z "$category" ]] && hub_die "swap requires a category (e.g. kernel, init, display, package-manager, bootloader, init, window-manager, desktop-environment, configuration, software-packages)"
    python3 - "$SIGMA_HUB_ROOT/SWAP.toml" "$SIGMA_COMPONENTS_TOML" "$SIGMA_FLEET_DIR" "$category" "${TARGETS[1]:-}" "$OPT_SWAP_LIST" "$OPT_SWAP_APPLY" "$DRY_RUN" <<'PY'
import sys, os, re, tomllib

swap_path, reg_path, fleet_dir, category, variant, opt_list, opt_apply, dry_run = sys.argv[1:9]
opt_list = opt_list == "1"
opt_apply = opt_apply == "1"
dry_run = dry_run == "1"

with open(swap_path, "rb") as f:
    swap_data = tomllib.load(f)

# Find the swap category
categories = {c["name"]: c for c in swap_data.get("swap_category", [])}
if category not in categories:
    print(f"ERROR: Unknown swap category '{category}'")
    print(f"Available categories: {', '.join(sorted(categories.keys()))}")
    sys.exit(1)

cat = categories[category]
variants = cat.get("variant", [])
default_variant = cat.get("default", "")

print(f"=== Swap Category: {category} ===")
print(f"Description: {cat.get('description', 'N/A')}")
print(f"Contract: {cat.get('contract', 'N/A')}")
print(f"Default: {default_variant}")
print(f"Required: {cat.get('required', False)}")
print()

if opt_list or not variant:
    print(f"Available variants ({len(variants)}):")
    for v in variants:
        marker = " (default)" if v.get("default") else ""
        conflicts = v.get("conflicts", [])
        requires = v.get("requires", [])
        extra = ""
        if conflicts:
            extra += f" [conflicts: {', '.join(conflicts)}]"
        if requires:
            extra += f" [requires: {', '.join(requires)}]"
        print(f"  {v['component']}{marker}: {v.get('description', 'N/A')}{extra}")
    if not variant:
        sys.exit(0)

# Find the requested variant
selected = None
for v in variants:
    if v["component"] == variant:
        selected = v
        break
if not selected:
    print(f"ERROR: Variant '{variant}' not found in category '{category}'")
    sys.exit(1)

print(f"Selected variant: {variant}")
print(f"Description: {selected.get('description', 'N/A')}")

# Check conflicts
current_swap = {}
reg_dir = os.path.join(fleet_dir)
# Read current swap selections from COMPONENT.toml files
if os.path.isdir(reg_dir):
    for name in os.listdir(reg_dir):
        ctoml = os.path.join(reg_dir, name, "COMPONENT.toml")
        if os.path.isfile(ctoml):
            try:
                with open(ctoml, "rb") as f:
                    cdata = tomllib.load(f)
                swap_section = cdata.get("swap", {})
                if swap_section.get("category") == category:
                    current_swap[name] = swap_section.get("variant", name)
            except Exception:
                pass

# Check conflicts
for conflict in selected.get("conflicts", []):
    for name, cur_var in current_swap.items():
        if cur_var == conflict:
            print(f"ERROR: {variant} conflicts with currently selected {conflict} in category of {name}")
            sys.exit(1)

# Check requires
for req in selected.get("requires", []):
    req_cat, req_comp = req.split(":", 1)
    found = False
    for name, cur_var in current_swap.items():
        if cur_var == req_comp:
            found = True
            break
    if not found:
        print(f"WARNING: {variant} requires {req}, not currently selected")

# Find which components provide this category's contract
# Update their COMPONENT.toml [swap] section
print()
if opt_apply or dry_run:
    mode = "APPLY" if opt_apply else "DRY-RUN"
    print(f"=== {mode}: Applying swap {category} -> {variant} ===")
    # Find components that have this swap category
    updated = []
    for name in os.listdir(reg_dir):
        ctoml = os.path.join(reg_dir, name, "COMPONENT.toml")
        if not os.path.isfile(ctoml):
            continue
        try:
            with open(ctoml, "rb") as f:
                cdata = tomllib.load(f)
            swap_section = cdata.get("swap", {})
            if swap_section.get("category") == category:
                updated.append(name)
        except Exception:
            pass

    if not updated:
        print(f"No components found with swap category '{category}' in COMPONENT.toml")
        print("Add [swap] sections to component COMPONENT.toml files to enable swapping.")
    else:
        for name in updated:
            ctoml = os.path.join(reg_dir, name, "COMPONENT.toml")
            if opt_apply:
                with open(ctoml) as f:
                    text = f.read()
                # Update or add [swap] section
                new_swap = f'''\n[swap]\ncategory = "{category}"\nvariant = "{variant}"\n'''
                if "[swap]" in text:
                    # Replace existing [swap] section
                    text = re.sub(r'\[swap\][\s\S]*?(?=\n\[|\Z)', new_swap.strip() + "\n", text)
                else:
                    text += new_swap
                with open(ctoml, "w") as f:
                    f.write(text)
                print(f"  Updated {name}/COMPONENT.toml: swap.variant = {variant}")
            else:
                print(f"  Would update {name}/COMPONENT.toml: swap.variant = {variant}")
else:
    print("Preview only. Re-run with --swap-apply to apply changes, or --dry-run for simulation.")
PY
}

# batch <command> — run a shell command across all component repositories
# Useful for bulk operations like git status, git log, etc.
cmd_batch() {
    [[ ${#TARGETS[@]} -eq 0 ]] && hub_die "batch requires a command"
    local cmd="${TARGETS[*]}"
    local targets=()
    while IFS=$'\t' read -r name repo cat lang; do targets+=("$name"); done < <(iter_components)
    local success=0 failed=0
    for name in "${targets[@]}"; do
        local path; path="$(component_local_path "$name")"
        [[ -d "$path" ]] || continue
        printf "[%s] %s\n" "$name" "$cmd"
        if ( cd "$path" && eval "$cmd" ); then
            success=$((success+1))
        else
            failed=$((failed+1))
            printf "  (failed)\n"
        fi
    done
    hub_ok "batch complete: success=$success failed=$failed"
}

# --- main --------------------------------------------------------------------
cmd="${1:-help}"; shift || true
case "$cmd" in
    list|status|audit|connect|create|upgrade|sync|search|info|depends|families|consolidate|test|health|dupes|graph|verify|wire|batch|swap|consolidate-all)
        parse_common "$@"
        "cmd_${cmd}"
        ;;
    push)
        parse_common "$@"; cmd="sync"; DO_PULL=0; DO_PUSH=1; TARGETS=("${TARGETS[@]}"); cmd_sync ;;
    help|-h|--help) usage ;;
    *) hub_die "unknown command: $cmd (try 'sigma_hub.sh help')" ;;
esac
