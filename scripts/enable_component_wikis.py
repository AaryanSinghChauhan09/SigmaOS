#!/usr/bin/env python3
"""Enable GitHub Wiki features for SigmaOS repositories, with dry-run by default."""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path


def run(*args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(args, capture_output=True, text=True, check=False)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--apply", action="store_true", help="enable Wiki features on listed repositories")
    args = parser.parse_args()

    root = Path(__file__).resolve().parents[1]
    audit = run(sys.executable, str(root / "scripts" / "audit_github_branches.py"), "--wikis-only", "--json")
    if audit.returncode:
        print(audit.stderr.strip() or "GitHub Wiki settings audit failed", file=sys.stderr)
        return 1

    account = run("gh", "api", "user", "--jq", ".login")
    if account.returncode or not account.stdout.strip():
        print(account.stderr.strip() or "Could not determine authenticated GitHub owner", file=sys.stderr)
        return 1
    owner = account.stdout.strip()

    state = json.loads(audit.stdout)
    disabled = state["disabled"]
    if not disabled:
        print(f"All {state['repositories']} SigmaOS repositories already have Wikis enabled.")
        return 0
    if not args.apply:
        print(f"Dry-run: {len(disabled)} of {state['repositories']} SigmaOS repositories need Wiki enabled.")
        print("Run with --apply to change only the Wiki feature setting.")
        return 0

    enabled = 0
    failed: list[tuple[str, str]] = []
    for index, name in enumerate(disabled, start=1):
        result = run("gh", "repo", "edit", f"{owner}/{name}", "--enable-wiki")
        if result.returncode:
            failed.append((name, result.stderr.strip() or result.stdout.strip()))
        else:
            enabled += 1
        if index % 25 == 0 or index == len(disabled):
            print(f"Processed {index}/{len(disabled)} Wiki settings", file=sys.stderr, flush=True)

    print(f"Wiki features enabled: {enabled}; failed: {len(failed)}")
    for name, detail in failed:
        print(f"{name}: {detail}", file=sys.stderr)
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
