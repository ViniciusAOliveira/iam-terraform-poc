#!/usr/bin/env python3
"""Structured local-only interface for the Terraform provider."""

import json
import sys

from mock_az import (
    EVENTS_FILE,
    LabError,
    dispatch,
    load_state,
    lookup,
    save_state,
    state_lock,
)


def run(request):
    operation = request["operation"]
    service_id = request["resource_object_id"]
    state = load_state()
    sp = lookup(state["service_principals"], service_id, "service principal")

    if operation == "create":
        role_id = request["app_role_id"]
        principal_id = request["principal_object_id"]
        body = json.dumps({
            "resourceId": service_id,
            "appRoleId": role_id,
            "principalId": principal_id,
        })
        dispatch(state, ["rest", "--method", "post", "--uri",
                         f"https://graph.microsoft.com/v1.0/servicePrincipals/{service_id}/appRoleAssignments",
                         "--body", body])
        assignment = next(a for a in sp["assignments"]
                          if a["appRoleId"] == role_id and a["principalId"] == principal_id)
        save_state(state)
        return {"found": True, "assignment": assignment}, True

    if operation not in ("read", "delete"):
        raise LabError(f"Unknown operation: {operation}")
    assignment_id = request["assignment_id"]
    assignment = next((a for a in sp["assignments"] if a["id"] == assignment_id), None)
    if operation == "delete" and assignment is not None:
        dispatch(state, ["rest", "--method", "delete", "--uri",
                         f"https://graph.microsoft.com/v1.0/servicePrincipals/{service_id}/appRoleAssignments/{assignment_id}"])
        save_state(state)
        return {"found": True}, True
    return {"found": assignment is not None, "assignment": assignment}, False


def main():
    request = json.load(sys.stdin)
    with state_lock():
        try:
            response, changed = run(request)
        except (LabError, ValueError, KeyError, TypeError) as error:
            with EVENTS_FILE.open("a", encoding="utf-8") as file:
                file.write(json.dumps({"operation": "provider", "request": request,
                                       "status": "error", "error": str(error)}) + "\n")
            raise
        with EVENTS_FILE.open("a", encoding="utf-8") as file:
            file.write(json.dumps({"operation": "provider", "request": request,
                                   "status": "ok", "changed": changed}) + "\n")
    print(json.dumps(response))


if __name__ == "__main__":
    try:
        main()
    except (LabError, OSError, ValueError, KeyError, TypeError) as error:
        print(f"PROVIDER API ERROR: {error}", file=sys.stderr)
        sys.exit(1)
