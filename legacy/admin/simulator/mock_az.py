#!/usr/bin/env python3
"""A deliberately limited, offline Azure CLI substitute for the simulator."""

import json
import fcntl
import os
import re
import sys
import tempfile
import uuid
from contextlib import contextmanager
from pathlib import Path
from urllib.parse import parse_qs, urlsplit


ROOT = Path(__file__).resolve().parent.parent
STATE_DIR = Path(os.environ.get("IAM_SIMULATOR_STATE_DIR", ROOT / ".mock-state"))
STATE_FILE = STATE_DIR / "state.json"
EVENTS_FILE = STATE_DIR / "events.jsonl"


class SimulatorError(Exception):
    pass


@contextmanager
def state_lock():
    with (STATE_DIR / ".lock").open("a") as file:
        fcntl.flock(file, fcntl.LOCK_EX)
        try:
            yield
        finally:
            fcntl.flock(file, fcntl.LOCK_UN)


def fail(message):
    raise SimulatorError(message)


def load_state():
    if not STATE_FILE.is_file():
        fail("No simulator state. Run: python3 legacy/admin/simulator/simulator.py init")
    with STATE_FILE.open(encoding="utf-8") as file:
        return json.load(file)


def save_state(state):
    with tempfile.NamedTemporaryFile(
        mode="w", encoding="utf-8", dir=STATE_DIR, delete=False
    ) as file:
        temp = Path(file.name)
        try:
            json.dump(state, file, indent=2)
            file.write("\n")
        except Exception:
            temp.unlink(missing_ok=True)
            raise
    try:
        os.replace(temp, STATE_FILE)
    finally:
        temp.unlink(missing_ok=True)


def options(args):
    result = {}
    while args:
        key = args.pop(0)
        if not key.startswith("--") or not args or key in result:
            fail(f"Invalid option: {key}")
        result[key] = args.pop(0)
    return result


def option(opts, key):
    if key not in opts:
        fail(f"Missing {key}")
    return opts[key]


def check_options(opts, allowed):
    extra = set(opts) - set(allowed)
    if extra:
        fail(f"Unsupported option(s): {', '.join(sorted(extra))}")


def lookup(items, key, kind):
    if key not in items:
        fail(f"Unknown {kind}: {key}")
    return items[key]


def application(state, identifier):
    for client_id, app in state["applications"].items():
        if identifier in (client_id, app["objectId"]):
            return app
    fail(f"Unknown application: {identifier}")


def principal_exists(state, identifier, *, owner=False):
    valid = identifier in state["users"] or identifier in state["service_principals"]
    if not owner:
        valid = valid or identifier in state["groups"]
    if not valid:
        fail(f"Unknown or unsupported principal: {identifier}")


def change_list(items, value, operation):
    if operation == "add":
        if value in items:
            fail(f"Already present: {value}")
        items.append(value)
    elif operation == "remove":
        if value not in items:
            fail(f"Not present: {value}")
        items.remove(value)


def handle_ad(state, args):
    if len(args) < 3:
        fail("Incomplete ad command")
    kind, relation, operation = args[:3]
    opts = options(args[3:])

    if kind == "group" and relation in ("member", "owner") and operation in ("list", "add", "remove"):
        check_options(opts, ["--group", "--member-id", "--owner-object-id", "--query", "--output"])
        group = lookup(state["groups"], option(opts, "--group"), "group")
        items = group["members" if relation == "member" else "owners"]
        if operation == "list":
            query = option(opts, "--query")
            if query == "[].id":
                return "\n".join(items), False
            match = re.fullmatch(r"\[\?id=='([^']+)'\]\.id", query)
            if not match:
                fail(f"Unsupported group query: {query}")
            return match.group(1) if match.group(1) in items else "", False
        value = option(opts, "--member-id" if relation == "member" else "--owner-object-id")
        principal_exists(state, value, owner=relation == "owner")
        change_list(items, value, operation)
        return "", True

    if kind == "app" and relation == "owner" and operation in ("list", "add", "remove"):
        check_options(opts, ["--id", "--owner-object-id", "--query", "--output"])
        app = application(state, option(opts, "--id"))
        if operation == "list":
            if option(opts, "--query") != "[].id":
                fail("Unsupported application owner query")
            return "\n".join(app["owners"]), False
        value = option(opts, "--owner-object-id")
        principal_exists(state, value, owner=True)
        change_list(app["owners"], value, operation)
        return "", True

    if kind == "sp" and relation == "show":
        fail("Unexpected argument to sp show")
    fail(f"Unsupported ad command: {' '.join(args[:3])}")


def handle_ad_simple(state, args):
    if len(args) < 2:
        fail("Incomplete ad command")
    kind, operation = args[:2]
    opts = options(args[2:])
    check_options(opts, ["--id", "--query", "--output", "--app-roles", "--display-name", "--mail-nickname"])
    if kind == "group" and operation == "list":
        name = option(opts, "--display-name")
        if option(opts, "--query") != "[0].id":
            fail("Unsupported group list query")
        return next((key for key, group in state["groups"].items() if group["name"] == name), ""), False
    if kind == "group" and operation == "create":
        name = option(opts, "--display-name")
        option(opts, "--mail-nickname")
        if option(opts, "--query") != "id":
            fail("Unsupported group create query")
        if any(group["name"] == name for group in state["groups"].values()):
            fail(f"Group already exists: {name}")
        group_id = str(uuid.uuid4())
        state["groups"][group_id] = {"name": name, "members": [], "owners": []}
        return group_id, True
    identifier = option(opts, "--id")
    if kind == "user" and operation == "show":
        if option(opts, "--query") != "id":
            fail("Unsupported user query")
        user_id = next((key for key, user in state["users"].items() if identifier in (key, user["upn"])), None)
        if user_id is None:
            fail(f"Unknown user: {identifier}")
        return user_id, False
    if kind == "sp" and operation == "show":
        sp = lookup(state["service_principals"], identifier, "service principal")
        if option(opts, "--query") != "appId":
            fail("Unsupported service principal query")
        return sp["clientId"], False
    if kind == "app" and operation == "show":
        app = application(state, identifier)
        query = option(opts, "--query")
        if query == "appRoles":
            return json.dumps(app["roles"]), False
        if query == "appRoles[].{Id:id, Value:value, IsEnabled:isEnabled, AllowedMemberTypes:join(`,`, allowedMemberTypes)}":
            return "\n".join(
                "\t".join((role["id"], role["value"], str(role["isEnabled"]), ",".join(role["allowedMemberTypes"])))
                for role in app["roles"]
            ), False
        fail("Unsupported application query")
    if kind == "app" and operation == "update":
        app = application(state, identifier)
        roles = json.loads(option(opts, "--app-roles"))
        if not isinstance(roles, list) or any(
            not isinstance(role, dict) or not all(k in role for k in ("id", "value", "isEnabled", "allowedMemberTypes"))
            for role in roles
        ):
            fail("Invalid app roles")
        if len({role["id"] for role in roles}) != len(roles) or len({role["value"] for role in roles}) != len(roles):
            fail("Duplicate role IDs or values")
        changed = app["roles"] != roles
        app["roles"] = roles
        return "", changed
    fail(f"Unsupported ad command: {kind} {operation}")


def handle_rest(state, args):
    opts = options(args)
    check_options(opts, ["--method", "--uri", "--query", "--output", "--body"])
    method = option(opts, "--method").lower()
    uri = option(opts, "--uri")
    parsed = urlsplit(uri)
    if parsed.scheme != "https" or parsed.netloc != "graph.microsoft.com" or parsed.fragment:
        fail("Only simulated Microsoft Graph URLs are accepted")
    match = re.fullmatch(r"/v1\.0/servicePrincipals/([^/]+)/(owners|appRoleAssignedTo|appRoleAssignments)(?:/([^/]+))?(?:/(\$ref))?", parsed.path)
    if not match:
        fail("Unsupported Graph path")
    sp_id, relation, item_id, ref = match.groups()
    sp = lookup(state["service_principals"], sp_id, "service principal")
    pages = parse_qs(parsed.query, strict_parsing=True)
    if pages and (relation != "appRoleAssignedTo" or set(pages) != {"page"} or len(pages["page"]) != 1):
        fail("Unsupported Graph query string")

    if relation == "owners":
        if method == "get" and not item_id and not pages:
            if option(opts, "--query") != "value[].id":
                fail("Unsupported owners query")
            return "\n".join(sp["owners"]), False
        if method == "post" and item_id == "$ref" and not ref:
            body = json.loads(option(opts, "--body"))
            prefix = "https://graph.microsoft.com/v1.0/directoryObjects/"
            owner_uri = body.get("@odata.id", "")
            if not owner_uri.startswith(prefix) or "/" in owner_uri[len(prefix):]:
                fail("Invalid owner reference")
            owner_id = owner_uri[len(prefix):]
            principal_exists(state, owner_id, owner=True)
            change_list(sp["owners"], owner_id, "add")
            return "", True
        if method == "delete" and item_id and ref == "$ref":
            change_list(sp["owners"], item_id, "remove")
            return "", True
    if relation == "appRoleAssignedTo" and method == "get" and not item_id:
        page = int(pages.get("page", ["1"])[0])
        if page < 1:
            fail("Invalid page")
        start = (page - 1) * 2
        result = {"value": sp["assignments"][start:start + 2]}
        if start + 2 < len(sp["assignments"]):
            result["@odata.nextLink"] = f"https://graph.microsoft.com/v1.0/servicePrincipals/{sp_id}/appRoleAssignedTo?page={page + 1}"
        return json.dumps(result), False
    if relation == "appRoleAssignments" and method == "post" and not item_id:
        body = json.loads(option(opts, "--body"))
        principal = body.get("principalId")
        role_id = body.get("appRoleId")
        principal_exists(state, principal)
        app = application(state, sp["clientId"])
        if body.get("resourceId") != sp_id or not any(
            role["id"] == role_id and role["isEnabled"] and "User" in role["allowedMemberTypes"]
            for role in app["roles"]
        ):
            fail("Invalid resource or app role")
        if any(a["principalId"] == principal and a["appRoleId"] == role_id for a in sp["assignments"]):
            fail("Assignment already exists")
        sp["assignments"].append({"id": str(uuid.uuid4()), "appRoleId": role_id, "principalId": principal})
        return "", True
    if relation == "appRoleAssignments" and method == "delete" and item_id and not ref:
        assignment = next((a for a in sp["assignments"] if a["id"] == item_id), None)
        if assignment is None:
            fail(f"Unknown assignment: {item_id}")
        sp["assignments"].remove(assignment)
        return "", True
    fail("Unsupported Graph operation")


def dispatch(state, args):
    if not args:
        fail("Missing command")
    if args[0] == "rest":
        return handle_rest(state, args[1:])
    if args[0] == "ad" and len(args) >= 3:
        if args[1] in ("group", "app") and args[2] in ("member", "owner"):
            return handle_ad(state, args[1:])
        return handle_ad_simple(state, args[1:])
    fail(f"Unsupported command: {' '.join(args)}")


def operation_name(args):
    if args and args[0] == "rest":
        opts = options(args[1:])
        path = urlsplit(option(opts, "--uri")).path
        relation = "owners" if "/owners" in path else "assignments"
        return f"graph.{relation}.{option(opts, '--method').lower()}"
    return ".".join(args[:4] if len(args) > 2 and args[2] in ("owner", "member") else args[:3])


def main():
    args = sys.argv[1:]
    with state_lock():
        run_command(args)


def run_command(args):
    state = load_state()
    name = "invalid"
    try:
        name = operation_name(args)
        if os.environ.get("IAM_SIMULATOR_FAIL_ON") == name:
            fail(f"Injected failure: {name}")
        result, changed = dispatch(state, args)
        if changed:
            save_state(state)
        event = {"operation": name, "args": args, "status": "ok", "changed": changed}
    except (SimulatorError, ValueError, KeyError, TypeError) as error:
        event = {"operation": name, "args": args, "status": "error", "error": str(error)}
        with EVENTS_FILE.open("a", encoding="utf-8") as file:
            file.write(json.dumps(event) + "\n")
        raise SimulatorError(str(error)) from error
    with EVENTS_FILE.open("a", encoding="utf-8") as file:
        file.write(json.dumps(event) + "\n")
    if result:
        print(result)


if __name__ == "__main__":
    try:
        main()
    except (SimulatorError, OSError, json.JSONDecodeError) as error:
        print(f"MOCK AZ ERROR: {error}", file=sys.stderr)
        sys.exit(1)
