#!/usr/bin/env python3
"""Structured local-only interface for the Terraform provider."""

import json
import re
import sys
import uuid

from mock_az import (
    EVENTS_FILE,
    SimulatorError,
    dispatch,
    load_state,
    lookup,
    save_state,
    state_lock,
)


def run(request):
    operation = request["operation"]
    kind = request.get("kind", "assignment")
    if kind == "user":
        return run_user(request)
    if kind == "group_membership":
        return run_group_membership(request)
    if kind != "assignment":
        raise SimulatorError(f"Unknown resource kind: {kind}")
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
        raise SimulatorError(f"Unknown operation: {operation}")
    assignment_id = request["assignment_id"]
    assignment = next((a for a in sp["assignments"] if a["id"] == assignment_id), None)
    if operation == "delete" and assignment is not None:
        dispatch(state, ["rest", "--method", "delete", "--uri",
                         f"https://graph.microsoft.com/v1.0/servicePrincipals/{service_id}/appRoleAssignments/{assignment_id}"])
        save_state(state)
        return {"found": True}, True
    return {"found": assignment is not None, "assignment": assignment}, False


def run_user(request):
    state = load_state()
    operation = request["operation"]
    if operation == "create":
        name, upn = request["name"], request["upn"]
        if not isinstance(name, str) or not name.strip():
            raise SimulatorError("User name must not be empty")
        if not isinstance(upn, str) or not re.fullmatch(r"[^@\s]+@[^@\s]+\.invalid", upn, re.IGNORECASE):
            raise SimulatorError("User UPN must use a fictional .invalid domain")
        if any(user["upn"].lower() == upn.lower() for user in state["users"].values()):
            raise SimulatorError(f"User UPN already exists: {upn}")
        user_id = str(uuid.uuid4())
        user = {"name": name, "upn": upn}
        state["users"][user_id] = user
        save_state(state)
        return {"found": True, "user": {"id": user_id, **user}}, True
    if operation not in ("read", "delete"):
        raise SimulatorError(f"Unknown user operation: {operation}")
    user_id = request["user_id"]
    user = state["users"].get(user_id)
    if operation == "delete" and user is not None:
        referenced = (
            any(user_id in group["members"] or user_id in group["owners"]
                for group in state["groups"].values())
            or any(user_id in app["owners"] for app in state["applications"].values())
            or any(user_id in sp["owners"] or any(a["principalId"] == user_id for a in sp["assignments"])
                   for sp in state["service_principals"].values())
        )
        if referenced:
            raise SimulatorError(f"User is still referenced by an IAM relationship: {user_id}")
        del state["users"][user_id]
        save_state(state)
        return {"found": True}, True
    return {"found": user is not None, "user": {"id": user_id, **user} if user else None}, False


def run_group_membership(request):
    state = load_state()
    operation = request["operation"]
    if operation not in ("create", "read", "delete"):
        raise SimulatorError(f"Unknown group membership operation: {operation}")
    group_id, user_id = request["group_id"], request["user_id"]
    group = state["groups"].get(group_id)
    if group is None:
        if operation == "create":
            raise SimulatorError(f"Unknown group: {group_id}")
        return {"found": False}, False
    present = user_id in group["members"]
    if operation == "create":
        lookup(state["users"], user_id, "user")
        dispatch(state, ["ad", "group", "member", "add", "--group", group_id, "--member-id", user_id])
        save_state(state)
        return {"found": True}, True
    if operation == "delete" and present:
        group["members"].remove(user_id)
        save_state(state)
        return {"found": True}, True
    return {"found": present}, False


def main():
    request = json.load(sys.stdin)
    with state_lock():
        try:
            response, changed = run(request)
        except (SimulatorError, ValueError, KeyError, TypeError) as error:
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
    except (SimulatorError, OSError, ValueError, KeyError, TypeError) as error:
        print(f"PROVIDER API ERROR: {error}", file=sys.stderr)
        sys.exit(1)
