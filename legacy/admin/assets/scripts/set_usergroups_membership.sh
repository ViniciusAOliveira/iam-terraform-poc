#!/usr/bin/env bash

set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")"
source ./mock_az.sh

source ./variables/users.sh
source ./variables/usergroups.sh

declare -A usergroups_members=(
  [$group_platform]="$user_alex $user_blair"
  [$group_developers]="$user_casey $user_drew"
  [$group_viewers]="$group_developers $user_blair"
  [$group_dev_app_users]="$user_casey"
  [$group_prod_app_users]="$user_drew"
)

for group_id in "${!usergroups_members[@]}"; do
  for member_id in ${usergroups_members[$group_id]}; do
    exists=$(az ad group member list --group "$group_id" \
      --query "[?id=='$member_id'].id" --output tsv)
    if [ -z "$exists" ]; then
      az ad group member add --group "$group_id" --member-id "$member_id"
    fi
  done

  current=$(az ad group member list --group "$group_id" --query '[].id' --output tsv)
  for member_id in $current; do
    if [[ " ${usergroups_members[$group_id]} " != *" $member_id "* ]]; then
      az ad group member remove --group "$group_id" --member-id "$member_id"
    fi
  done
done
