#!/usr/bin/env bash

set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")"
source ./mock_az.sh

source ./variables/users.sh
source ./variables/service_principals_object_ids.sh

service_principal_object_ids=("$sp_dev_portal" "$sp_prod_portal" "$sp_dev_automation")
service_principal_owner_object_ids=("$user_alex" "$user_blair")
failed_service_principal_ids=()

for sp_id in "${service_principal_object_ids[@]}"; do
  uri="https://graph.microsoft.com/v1.0/servicePrincipals/$sp_id/owners"
  if ! current=$(az rest --method get --uri "$uri" --query 'value[].id' --output tsv); then
    failed_service_principal_ids+=("$sp_id")
    continue
  fi
  for owner_id in "${service_principal_owner_object_ids[@]}"; do
    if ! grep -Fxq "$owner_id" <<< "$current"; then
      az rest --method post --uri "$uri/\$ref" \
        --body "{\"@odata.id\":\"https://graph.microsoft.com/v1.0/directoryObjects/$owner_id\"}" \
        || failed_service_principal_ids+=("$sp_id")
    fi
  done
  for owner_id in $current; do
    if ! printf '%s\n' "${service_principal_owner_object_ids[@]}" | grep -Fxq "$owner_id"; then
      az rest --method delete --uri "$uri/$owner_id/\$ref" || failed_service_principal_ids+=("$sp_id")
    fi
  done
done

if ((${#failed_service_principal_ids[@]})); then
  printf 'Failed service principals: %s\n' "${failed_service_principal_ids[@]}" >&2
  exit 1
fi
