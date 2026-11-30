#!/usr/bin/env bash

set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")"
source ./mock_az.sh

source ./variables/users.sh
source ./variables/usergroups.sh
source ./variables/service_principals_object_ids.sh
source ./variables/spn_members/portal_dev.sh
source ./variables/spn_members/portal_prod.sh

declare -A service_principals_members=(
  [$sp_dev_portal]="dev_portal_roles"
  [$sp_prod_portal]="prod_portal_roles"
)

for sp_id in "${!service_principals_members[@]}"; do
  declare -n roles="${service_principals_members[$sp_id]}"
  app_id=$(az ad sp show --id "$sp_id" --query appId --output tsv)
  role_data=$(az ad app show --id "$app_id" \
    --query 'appRoles[].{Id:id, Value:value, IsEnabled:isEnabled, AllowedMemberTypes:join(`,`, allowedMemberTypes)}' --output tsv)

  for role_value in "${!roles[@]}"; do
    matched_role=false
    while IFS=$'\t' read -r role_id value enabled member_types; do
      if [[ "$enabled" == "True" && "$value" == "$role_value" && "$member_types" == *User* ]]; then
        matched_role=true
        uri="https://graph.microsoft.com/v1.0/servicePrincipals/$sp_id/appRoleAssignedTo"
        next_link="$uri"
        current=""
        while [ -n "$next_link" ]; do
          response=$(az rest --method get --uri "$next_link" --output json)
          current+=$(python3 -c 'import json,sys; [print("\t".join((v["id"],v["appRoleId"],v["principalId"]))) for v in json.load(sys.stdin)["value"]]' <<< "$response")$'\n'
          next_link=$(python3 -c 'import json,sys; print(json.load(sys.stdin).get("@odata.nextLink", ""))' <<< "$response")
        done

        for member_id in ${roles[$role_value]}; do
          if ! awk -F '\t' -v role="$role_id" -v member="$member_id" \
            '$2 == role && $3 == member { found=1 } END { exit !found }' <<< "$current"; then
            az rest --method post --uri "https://graph.microsoft.com/v1.0/servicePrincipals/$sp_id/appRoleAssignments" \
              --body "{\"principalId\":\"$member_id\",\"resourceId\":\"$sp_id\",\"appRoleId\":\"$role_id\"}"
          fi
        done
        while IFS=$'\t' read -r assignment_id assigned_role_id member_id; do
          if [[ "$assigned_role_id" == "$role_id" && " ${roles[$role_value]} " != *" $member_id "* ]]; then
            az rest --method delete --uri "https://graph.microsoft.com/v1.0/servicePrincipals/$sp_id/appRoleAssignments/$assignment_id"
          fi
        done <<< "$current"
      fi
    done <<< "$role_data"
    if [[ "$matched_role" != true ]]; then
      echo "ERROR: enabled user role '$role_value' not found for $sp_id" >&2
      exit 1
    fi
  done
  unset -n roles
done
