#!/usr/bin/env bash

declare -A dev_portal_roles=(
  ["portal.reader"]="$group_viewers $group_dev_app_users"
  ["portal.editor"]="$group_developers $user_casey"
  ["portal.admin"]="$group_platform"
)
