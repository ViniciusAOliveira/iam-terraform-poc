#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"

bash -n "$ROOT/legacy/bash/manage_iam.sh"

echo "OK: Bash syntax"

command -v kubectl >/dev/null 2>&1 || {
  echo "ERROR: kubectl is required to render the Kustomize overlays" >&2
  exit 1
}

# Fail if known unresolved placeholders appear outside approved template/docs locations.
if grep -R --line-number \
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
  PROJECT_PROMPT.md
  docs/00-validated-scope.md
  docs/01-concepts.md
  docs/02-decision-log.md
  docs/03-learning-path.md
  gitops/apps/demo/base/kustomization.yaml
  gitops/argocd/projects/demo-environment-a.yaml.template
)
for item in "${required[@]}"; do
  [[ -f "$ROOT/$item" ]] || { echo "ERROR: missing $item" >&2; exit 1; }
done

echo "OK: required files"

for environment in environment-a environment-b; do
  kubectl kustomize "$ROOT/gitops/apps/demo/overlays/$environment" >/dev/null
  echo "OK: rendered $environment overlay"
done

echo "All initial checks passed."
