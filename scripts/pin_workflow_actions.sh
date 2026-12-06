#!/usr/bin/env bash
# pin_workflow_actions.sh — rewrite floating `uses:` refs in GitHub
# Actions workflows to pinned commit SHAs (supply-chain best practice).
#
# Dry-run by default; pass --apply to rewrite files in place.
#
# Usage:
#   pin_workflow_actions.sh [--apply] <repo-dir> [repo-dir ...]
#   pin_workflow_actions.sh [--apply]            # all */ with workflows
#
# Only refs present in PIN_MAP are rewritten; unknown floating refs are
# reported and left untouched (resolve their SHAs and extend the map).
set -uo pipefail

APPLY=0
ROOTS=()
for arg in "$@"; do
    case "$arg" in
        --apply) APPLY=1 ;;
        *) ROOTS+=("$arg") ;;
    esac
done

# ref -> commit SHA (major-tag resolution as of 2026-12-06, verified via
# GitHub git refs API). Update deliberately; do not auto-resolve.
PIN_MAP=$(cat <<'EOF'
actions/checkout@v3 a37ce9120846195fa4ece8f58b268e6043cb2f26 # v3
actions/checkout@v4 11d5960a326750d5838078e36cf38b85af677262 # v4
actions/checkout@v5 fbc6f3992d24b796d5a048ff273f7fcc4a7b6c09 # v5
actions/checkout@v6 d23441a48e516b6c34aea4fa41551a30e30af803 # v6
actions/checkout@v7 3d3c42e5aac5ba805825da76410c181273ba90b1 # v7
actions-rs/toolchain@v1 63eb9591781c46a70274cb3ebdf190fce92702e8 # v1
actions/setup-python@v4 7f4fc3e22c37d6ff65e88745f38bd3157c663f7c # v4
actions/setup-python@v5 a26af69be951a213d495a4c3e4e4022e16d87065 # v5
actions/setup-python@v7 6d4fd22b20465ccc0f7354476588e8df7c9ca0e0 # v7
actions/cache@v4 0057852bfaa89a56745cba8c7296529d2fc39830 # v4
actions/cache@v6 55cc8345863c7cc4c66a329aec7e433d2d1c52a9 # v6
actions/cache/save@v4 0057852bfaa89a56745cba8c7296529d2fc39830 # v4 (subpath of actions/cache)
actions/cache/restore@v4 0057852bfaa89a56745cba8c7296529d2fc39830 # v4 (subpath of actions/cache)
actions/upload-artifact@v3 ff15f0306b3f739f7b6fd43fb5d26cd321bd4de5 # v3
actions/upload-artifact@v4 ea165f8d65b6e75b540449e92b4886f43607fa02 # v4
actions/upload-artifact@v5 330a01c490aca151604b8cf639adc76d48f6c5d4 # v5
actions/upload-artifact@v6 b7c566a772e6b6bfb58ed0dc250532a479d7789f # v6
actions/upload-artifact@v7 cf430e030ddbb5b0abf93d22962f4752f3646cd9 # v7
actions/download-artifact@v4 d3f86a106a0bac45b974a628896c90dbdf5c8093 # v4
actions/download-artifact@v7 37930b1c2abaa49bbe596cd826c3c89aef350131 # v7
actions/download-artifact@v8 9000827ccba6bdab643e8b6fd33ac0654aef8333 # v8
actions/setup-go@v6 924ae3a1cded613372ab5595356fb5720e22ba16 # v6
ruby/setup-ruby@v1 7eaac3fe3108dfb746bef3a3c1a21344d57923c7 # v1
actions/setup-node@v4 49933ea5288caeca8642d1e84afbd3f7d6820020 # v4
actions/setup-node@v5 a0853c24544627f65ddf259abe73b1d18a591444 # v5
actions/setup-node@v7 8fccf151e3ba8038c300f83b40c8fd1e94f9c5ce # v7
pnpm/action-setup@v6 f53f5227a9e83886ab598c617f3c170fab62f0d3 # v6
softprops/action-gh-release@v2 3bb12739c298aeb8a4eeaf626c5b8d85266b0e65 # v2
Swatinem/rust-cache@v2 e9d7b9f1e587218970671bac74e5511ed9506e6a # v2
nicknovitski/nix-develop@v1 9be7cfb4b10451d3390a75dc18ad0465bed4932a # v1
github/codeql-action/init@v3 945b7d9e1ef2ede408e4a42d45f0579c33fc53ec # v3
github/codeql-action/analyze@v3 945b7d9e1ef2ede408e4a42d45f0579c33fc53ec # v3
github/codeql-action/upload-sarif@v3 945b7d9e1ef2ede408e4a42d45f0579c33fc53ec # v3
github/codeql-action/init@v4 bf58c2ac1f8060aa73f1225f461c80391348076a # v4
github/codeql-action/analyze@v4 bf58c2ac1f8060aa73f1225f461c80391348076a # v4
github/codeql-action/upload-sarif@v4 bf58c2ac1f8060aa73f1225f461c80391348076a # v4
dtolnay/rust-toolchain@stable 39008827e6b4319a349e9a42dfc90579dd25f1ca # stable
dtolnay/rust-toolchain@master df2a88e9fe4098bad09cb42c3dec7187f15861fc # master
returntocorp/semgrep-action@v1 713efdd345f3035192eaa63f56867b88e63e4e5d # v1
actions/github-script@v7 f28e40c7f34bde8b3046d885e986cb6290c5673b # v7
actions/github-script@v9 373c709c69115d41ff229c7e5df9f8788daa9553 # v9
aquasecurity/trivy-action@master a9c7b0f06e461e9d4b4d1711f154ee024b8d7ab8 # v0.36.0
trufflesecurity/trufflehog@main 4ef51f69ca6347aaa76a5e64a87eac9c0c909f71 # v3.100.1
actions/upload-pages-artifact@v2 a753861a5debcf57bf8b404356158c8e1e33150c # v2
actions/upload-pages-artifact@v3 56afc609e74202658d3ffba0e8f6dda462b719fa # v3
actions/upload-pages-artifact@v5 fc324d3547104276b827a68afc52ff2a11cc49c9 # v5
actions/setup-java@v4 cf277c60eb25467037889841efdb72551f06f6c3 # v4
actions/deploy-pages@v2 de14547edc9944350dc0481aa5b7afb08e75f254 # v2
actions/deploy-pages@v5 368f82528645a54fb793d4d04e342629a3f51346 # v5
actions/configure-pages@v6 45bfe0192ca1faeb007ade9deae92b16b8254a0d # v6
cachix/install-nix-action@v26 8887e596b4ee1134dae06b98d573bd674693f47c # v26
cachix/install-nix-action@v27 ba0dd844c9180cbf77aa72a116d6fbc515d0e87b # v27
DeterminateSystems/nix-installer-action@main 2559b44fed7d4fc978e8dd0e379661afb8b73590 # main
DeterminateSystems/magic-nix-cache-action@main 8941f279e15828abcd2fc8fbb7cd282ab00972a7 # main
docker/setup-buildx-action@v3 8d2750c68a42422c14e847fe6c8ac0403b4cbd6f # v3
docker/setup-qemu-action@v3 c7c53464625b32c7a7e944ae62b3e17d2b600130 # v3
EOF
)

lookup() {
    # $1 = "owner/repo@ref" -> prints "sha # comment" or nothing
    local key="$1"
    while read -r ref sha comment; do
        [ "$ref" = "$key" ] && { echo "$sha $comment"; return 0; }
    done <<< "$PIN_MAP"
    return 1
}

if [[ ${#ROOTS[@]} -eq 0 ]]; then
    for d in */; do
        [[ -d "$d/.github/workflows" ]] && ROOTS+=("$d")
    done
fi

changed=0; skipped=0
for root in "${ROOTS[@]}"; do
    root="${root%/}"
    for wf in "$root"/.github/workflows/*.yml "$root"/.github/workflows/*.yaml; do
        [[ -f "$wf" ]] || continue
        tmp="$(mktemp)"
        dirty=0
        while IFS= read -r line; do
            if [[ "$line" =~ ^([[:space:]]*-[[:space:]]*|[[:space:]]*)uses:[[:space:]]*([^[:space:]#]+)(.*)$ ]]; then
                prefix="${BASH_REMATCH[1]}uses: "; ref="${BASH_REMATCH[2]}"; suffix="${BASH_REMATCH[3]}"
                if [[ "$ref" == *@* && ! "${ref##*@}" =~ ^[0-9a-f]{40}$ ]]; then
                    if hit="$(lookup "$ref")"; then
                        newline="${prefix}${ref%@*}@${hit}${suffix}"
                        printf '%s\n' "$newline" >> "$tmp"; dirty=1; changed=$((changed+1))
                    else
                        echo "SKIP unmapped: $root$(basename "$wf") :: $ref" >&2
                        skipped=$((skipped+1))
                        printf '%s\n' "$line" >> "$tmp"
                    fi
                    continue
                fi
            fi
            printf '%s\n' "$line" >> "$tmp"
        done < "$wf"
        if [[ $dirty -eq 1 ]]; then
            if [[ $APPLY -eq 1 ]]; then mv "$tmp" "$wf"; else rm -f "$tmp"; fi
            echo "PINNED: $wf"
        else
            rm -f "$tmp"
        fi
    done
done

echo "---"
echo "refs rewritten: $changed | unmapped skipped: $skipped | mode: $([[ $APPLY -eq 1 ]] && echo apply || echo dry-run)"
[[ $APPLY -eq 1 ]] || echo "re-run with --apply to write changes"
