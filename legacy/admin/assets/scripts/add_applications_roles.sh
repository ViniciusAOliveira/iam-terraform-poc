#!/usr/bin/env bash

set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")"
source ./mock_az.sh
app_object_id="60000000-0000-4000-8000-000000000001"
roles=$(az ad app show --id "$app_object_id" --query appRoles --output json |
  python3 -c 'import json,sys
roles = json.load(sys.stdin)
role = {"allowedMemberTypes":["User"], "description":"Audit the portal", "displayName":"Portal auditor", "id":"70000000-0000-4000-8000-000000000004", "isEnabled":True, "value":"portal.auditor"}
if not any(item["value"] == role["value"] for item in roles):
    roles.append(role)
print(json.dumps(roles))')
az ad app update --id "$app_object_id" --app-roles "$roles"
