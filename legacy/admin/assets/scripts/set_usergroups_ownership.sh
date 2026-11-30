#!/usr/bin/env bash

set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")"
source ./mock_az.sh

source ./variables/users.sh
source ./variables/usergroups.sh

declare -A usergroups_owners=(
  [$group_platform]="$user_alex $user_blair"
  [$group_developers]="$user_alex $user_casey"
  [$group_viewers]="$user_alex $user_blair"
  [$group_dev_app_users]="$user_blair $user_casey"
  [$group_prod_app_users]="$user_alex $user_blair"
)

for group_id in "${!usergroups_owners[@]}"; do
  for owner_id in ${usergroups_owners[$group_id]}; do
    exists=$(az ad group owner list --group "$group_id" \
      --query "[?id=='$owner_id'].id" --output tsv)
    if [ -z "$exists" ]; then
      az ad group owner add --group "$group_id" --owner-object-id "$owner_id"
    fi
  done

  current=$(az ad group owner list --group "$group_id" --query '[].id' --output tsv)
  for owner_id in $current; do
    if [[ " ${usergroups_owners[$group_id]} " != *" $owner_id "* ]]; then
      az ad group owner remove --group "$group_id" --owner-object-id "$owner_id"
    fi
  done
done
