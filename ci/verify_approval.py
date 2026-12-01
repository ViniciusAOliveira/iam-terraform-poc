#!/usr/bin/env python3
"""Require a current merged PR for this PoC."""

import json
import os
import subprocess
import sys


def api(path):
    result = subprocess.run(
        ["gh", "api", "--paginate", "--slurp", path],
        check=True, text=True, capture_output=True,
    )
    return [item for page in json.loads(result.stdout) for item in page]


def approved(pull, reviews, commit):
    if (pull.get("merged_at") is None or pull.get("merge_commit_sha") != commit
            or pull.get("base", {}).get("ref") != "main"):
        return False
    return True


def main():
    repo = os.environ["GITHUB_REPOSITORY"]
    commit = os.environ["GITHUB_SHA"]
    pulls = api(f"repos/{repo}/commits/{commit}/pulls")
    for pull in pulls:
        if pull.get("merged_at") is None or pull.get("merge_commit_sha") != commit:
            continue
        if approved(pull, [], commit):
            print(f"Verified merged pull request #{pull['number']}.")
            return
    raise ValueError("No matching merged PR for the current main commit")


if __name__ == "__main__":
    try:
        main()
    except (OSError, KeyError, ValueError, subprocess.CalledProcessError) as error:
        print(f"Merged-PR verification failed: {error}", file=sys.stderr)
        if isinstance(error, subprocess.CalledProcessError) and error.stderr:
            print(error.stderr, file=sys.stderr)
        sys.exit(1)
