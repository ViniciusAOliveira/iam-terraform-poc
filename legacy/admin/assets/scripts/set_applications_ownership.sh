#!/usr/bin/env bash

set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")"
source ./mock_az.sh

source ./variables/users.sh
source ./variables/service_principals_object_ids.sh
source ./variables/applications_client_ids.sh

application_client_ids=("$app_dev_portal" "$app_prod_portal" "$app_dev_automation")
application_owner_object_ids=("$user_alex" "$user_blair" "$sp_dev_automation")
failed_application_ids=()

for app_id in "${application_client_ids[@]}"; do
  if ! current=$(az ad app owner list --id "$app_id" --query '[].id' --output tsv); then
    failed_application_ids+=("$app_id")
    continue
  fi
  for owner_id in "${application_owner_object_ids[@]}"; do
    if ! grep -Fxq "$owner_id" <<< "$current"; then
      az ad app owner add --id "$app_id" --owner-object-id "$owner_id" || failed_application_ids+=("$app_id")
    fi
  done
  for owner_id in $current; do
    if ! printf '%s\n' "${application_owner_object_ids[@]}" | grep -Fxq "$owner_id"; then
      az ad app owner remove --id "$app_id" --owner-object-id "$owner_id" || failed_application_ids+=("$app_id")
    fi
  done
done

if ((${#failed_application_ids[@]})); then
  printf 'Failed applications: %s\n' "${failed_application_ids[@]}" >&2
  exit 1
fi
