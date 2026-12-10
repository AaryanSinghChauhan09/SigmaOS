#!/usr/bin/env python3
"""Read-only audit of branch and open-PR state across SigmaOS GitHub repos.

The audit never fetches or modifies git checkouts and never deletes a branch.
Branches other than the canonical `main` are listed for separate ancestry and
ownership review before any cleanup.
"""

from __future__ import annotations

import json
import subprocess
import sys


REPOSITORY_NAMES_QUERY = """query($login:String!, $endCursor:String) {
  user(login:$login) {
    repositories(first:100, after:$endCursor, affiliations:OWNER, orderBy:{field:NAME,direction:ASC}) {
      nodes { name }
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


def fetch_sigmaos_repository_names(owner: str) -> list[str]:
    rows = gh(
        "api", "--paginate", "graphql", "-f",
        f"query={REPOSITORY_NAMES_QUERY}", "-f", f"login={owner}",
        "--jq", ".data.user.repositories.nodes[].name",
    ).splitlines()
    return sorted(name for name in rows if name == "SigmaOS" or name.startswith("SigmaOS-"))


def fetch_repository_details(owner: str, names: list[str]) -> list[tuple[str, str, list[str], bool, int]]:
    repositories: list[tuple[str, str, list[str], bool, int]] = []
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
    return repositories


def main() -> int:
    try:
        owner = gh("api", "user", "--jq", ".login").strip()
        names = fetch_sigmaos_repository_names(owner)
        repositories = fetch_repository_details(owner, names)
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
    print(f"Repositories needing review: {len(needs_review)}")
    for name, default_branch, branches, truncated, open_prs in needs_review:
        print(
            f"{name}: default={default_branch or '(none)'}; branches={','.join(branches) or '(none)'}; "
            f"branch_list_truncated={truncated}; open_prs={open_prs}"
        )
    print("No branches were changed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
