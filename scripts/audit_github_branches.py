#!/usr/bin/env python3
"""Read-only audit of branch and open-PR state across SigmaOS GitHub repos.

The audit never fetches or modifies git checkouts and never deletes a branch.
Branches other than the canonical `main` are listed for separate ancestry and
ownership review before any cleanup.
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys


REPOSITORY_NAMES_QUERY = """query($login:String!, $endCursor:String) {
  user(login:$login) {
    repositories(first:100, after:$endCursor, affiliations:OWNER, orderBy:{field:NAME,direction:ASC}) {
      nodes { name hasWikiEnabled }
      pageInfo { hasNextPage endCursor }
    }
  }
}"""


def gh(*args: str) -> str:
    result = subprocess.run(("gh", *args), text=True, capture_output=True, check=False)
    if result.returncode:
        detail = result.stderr.strip() or result.stdout.strip()
        raise RuntimeError(detail)
    return result.stdout


def fetch_sigmaos_repositories(owner: str) -> dict[str, bool]:
    rows = gh(
        "api", "--paginate", "graphql", "-f",
        f"query={REPOSITORY_NAMES_QUERY}", "-f", f"login={owner}",
        "--jq", "[.data.user.repositories.nodes[] | [.name, (.hasWikiEnabled|tostring)] | @tsv] | .[]",
    ).splitlines()
    repositories: dict[str, bool] = {}
    for row in rows:
        name, enabled = row.split("\t", maxsplit=1)
        if name == "SigmaOS" or name.startswith("SigmaOS-"):
            repositories[name] = enabled == "true"
    return dict(sorted(repositories.items()))


def fetch_repository_details(
    owner: str, names: list[str]
) -> tuple[list[tuple[str, str, list[str], bool, int]], list[str]]:
    repositories: list[tuple[str, str, list[str], bool, int]] = []
    unavailable: list[str] = []
    # Small alias batches avoid expensive nested refs/PR queries timing out.
    batch_size = 5
    for start in range(0, len(names), batch_size):
        batch = names[start : start + batch_size]
        fields = []
        for index, name in enumerate(batch):
            fields.append(
                f"r{index}: repository(owner:{json.dumps(owner)}, name:{json.dumps(name)}) {{"
                "name defaultBranchRef{name} "
                "refs(refPrefix:\"refs/heads/\", first:100){nodes{name} pageInfo{hasNextPage}} "
                "pullRequests(states:OPEN, first:1){totalCount}}"
            )
        response = json.loads(gh("api", "graphql", "-f", "query={" + " ".join(fields) + "}"))
        if response.get("errors"):
            raise RuntimeError(json.dumps(response["errors"]))
        for index in range(len(batch)):
            item = response.get("data", {}).get(f"r{index}")
            if item is None:
                unavailable.append(batch[index])
                continue
            branches = item["refs"]["nodes"]
            repositories.append((
                item["name"],
                (item.get("defaultBranchRef") or {}).get("name", ""),
                [branch["name"] for branch in branches],
                item["refs"]["pageInfo"]["hasNextPage"],
                item["pullRequests"]["totalCount"],
            ))
        print(f"Audited {min(start + len(batch), len(names))}/{len(names)} SigmaOS repositories", file=sys.stderr, flush=True)
    return repositories, unavailable


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--wikis-only", action="store_true", help="report GitHub Wiki enabled state only")
    parser.add_argument("--json", action="store_true", help="emit Wiki enabled state as JSON with --wikis-only")
    args = parser.parse_args()
    try:
        owner = gh("api", "user", "--jq", ".login").strip()
        wiki_enabled = fetch_sigmaos_repositories(owner)
        if args.wikis_only:
            enabled = [name for name, value in wiki_enabled.items() if value]
            disabled = [name for name, value in wiki_enabled.items() if not value]
            if args.json:
                print(json.dumps({"repositories": len(wiki_enabled), "enabled": enabled, "disabled": disabled}))
                return 0
            print(f"SigmaOS repositories audited: {len(wiki_enabled)}")
            print(f"Repositories with Wiki enabled: {len(enabled)}")
            print(f"Repositories with Wiki disabled: {len(disabled)}")
            for name in disabled:
                print(f"Wiki disabled: {name}")
            return 0
        repositories, unavailable = fetch_repository_details(owner, list(wiki_enabled))
    except (FileNotFoundError, RuntimeError) as error:
        print(f"GitHub branch audit failed: {error}", file=sys.stderr)
        return 1

    needs_review = [
        item
        for item in repositories
        if item[1] != "main" or item[2] != ["main"] or item[3] or item[4]
    ]
    print(f"SigmaOS repositories audited: {len(repositories)}")
    print(f"Repositories with exactly one main branch and no open PRs: {len(repositories) - len(needs_review)}")
    print(f"Repositories needing branch/PR review: {len(needs_review)}")
    print(f"Repositories whose branch/PR details were unavailable: {len(unavailable)}")
    for name, default_branch, branches, truncated, open_prs in needs_review:
        print(
            f"{name}: default={default_branch or '(none)'}; branches={','.join(branches) or '(none)'}; "
            f"branch_list_truncated={truncated}; open_prs={open_prs}"
        )
    for name in unavailable:
        print(f"{name}: branch/PR details unavailable")
    print("No branches were changed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
