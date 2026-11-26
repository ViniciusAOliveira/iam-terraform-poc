#!/usr/bin/env bash
set -euo pipefail

# Synthetic local-only IAM script. It does not call cloud or Kubernetes APIs.
ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
STATE_DIR="${ROOT_DIR}/.mock-state"
POC_ENVIRONMENT="${POC_ENVIRONMENT:-environment-a}"
POC_PROJECT="${POC_PROJECT:-demo-platform}"

validate_name() {
  local name="$1"
  local variable="$2"
  if [[ ! "$name" =~ ^[a-z][a-z0-9-]{0,30}$ ]]; then
    printf 'ERROR: %s must start with a lowercase letter and contain only lowercase letters, digits, or hyphens (max 31 characters).\n' "$variable" >&2
    exit 2
  fi
}

write_json() {
  local file="$1"
  local content="$2"
  mkdir -p "$STATE_DIR"
  printf '%s\n' "$content" > "$STATE_DIR/$file"
  printf 'updated %s\n' "$STATE_DIR/$file"
}

apply() {
  validate_name "$POC_ENVIRONMENT" "POC_ENVIRONMENT"
  validate_name "$POC_PROJECT" "POC_PROJECT"
  write_json "users.json" "{\"environment\":\"$POC_ENVIRONMENT\",\"users\":[\"platform-admin\",\"auditor\"]}"
  write_json "groups.json" "{\"environment\":\"$POC_ENVIRONMENT\",\"groups\":[\"platform-engineers\",\"read-only\"]}"
  write_json "roles.json" "{\"environment\":\"$POC_ENVIRONMENT\",\"roles\":[\"$POC_PROJECT-deployer\",\"$POC_PROJECT-reader\"]}"
  write_json "policies.json" "{\"environment\":\"$POC_ENVIRONMENT\",\"policies\":[\"deploy-policy\",\"read-policy\"]}"
  write_json "service-accounts.json" "{\"environment\":\"$POC_ENVIRONMENT\",\"serviceAccounts\":[\"demo-api\"]}"
  echo "Synthetic IAM state applied locally for $POC_ENVIRONMENT."
}

show() {
  if [[ ! -d "$STATE_DIR" ]]; then
    echo "No mock state exists. Run: $0 apply"
    exit 0
  fi
  for file in "$STATE_DIR"/*.json; do
    printf '\n== %s ==\n' "$(basename "$file")"
    cat "$file"
  done
}

destroy() {
  rm -rf "$STATE_DIR"
  echo "Local mock state removed."
}

case "${1:-}" in
  apply) apply ;;
  show) show ;;
  destroy) destroy ;;
  *) echo "Usage: $0 {apply|show|destroy}" >&2; exit 2 ;;
esac
