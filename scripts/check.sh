#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

for script in "$ROOT"/legacy/admin/assets/scripts/*.sh; do
  bash -n "$script"
done

echo "OK: legacy IAM Bash syntax"

# Fail if runtime placeholders appear outside approved templates and docs.
if grep -R --line-number \
  --exclude-dir='.git' \
  --exclude-dir='.terraform' \
  --exclude-dir='__pycache__' \
  --exclude='*.template' \
  --exclude='README.md' \
  --exclude='02-decision-log.md' \
  --exclude='check.sh' \
  'REPLACE_WITH_' "$ROOT"; then
  echo "ERROR: unresolved runtime placeholder found outside a template/document" >&2
  exit 1
fi

echo "OK: placeholder placement"

required=(
  README.md
  docs/00-validated-scope.md
  docs/02-decision-log.md
  ci/README.md
  ci/plan_synthetic.py
  terraform/LOCAL-IAM.md
  terraform/environments/dev/moved.tf
  terraform/modules/users/main.tf
)
for item in "${required[@]}"; do
  [[ -f "$ROOT/$item" ]] || { echo "ERROR: missing $item" >&2; exit 1; }
done

echo "OK: required files"

python3 -m unittest ci.test_plan_synthetic -v

echo "All IAM migration checks passed."
