#!/usr/bin/env bash

declare -A prod_portal_roles=(
  ["portal.reader"]="$group_viewers $group_prod_app_users"
  ["portal.editor"]=""
  ["portal.admin"]="$group_platform"
)
