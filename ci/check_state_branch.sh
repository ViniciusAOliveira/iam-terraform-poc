#!/usr/bin/env bash
set -euo pipefail

set +e
git ls-remote --exit-code --heads origin "$STATE_BRANCH" >/dev/null
status=$?
set -e

if [ "$status" -eq 0 ]; then
  echo "exists=true" >> "$GITHUB_OUTPUT"
  exit 0
fi
if [ "$status" -ne 2 ]; then
  echo "::error::Could not check the state branch (git exit $status)." >&2
  exit "$status"
fi

git fetch --no-tags --depth=1 origin +refs/heads/main:refs/remotes/origin/main
if [ -n "$(git ls-tree --name-only refs/remotes/origin/main -- .github/workflows/iam-poc.yml)" ]; then
  echo "::error::The initialized workflow is on main, but the state branch is missing. Initialize or recover it before planning." >&2
  exit 1
fi

echo "::warning::First installation only: planning against a temporary fictional seed, not persistent state."
echo "exists=false" >> "$GITHUB_OUTPUT"
