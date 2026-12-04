#!/usr/bin/env python3
"""Convert the synthetic ticket snapshot into simulator Terraform inputs."""

import argparse
import json
import re
import sys
from pathlib import Path


GROUP = "20000000-0000-4000-8000-000000000006"
# POC mappings intentionally target a fictional dev group, not real entitlements.
MAPPINGS = {
    ("AUDI AD Loop Data Lake (UDE S&E)", "Datapool-EU-prd", "Data Supplier"): GROUP,
    ("Example Analytics", "Analytics-dev", "Reader"): GROUP,
    ("Example Reporting", "Reporting-dev", "Reader"): GROUP,
    ("Example Catalog", "Catalog-dev", "Contributor"): GROUP,
    ("Example Warehouse", "Warehouse-dev", "Reader"): GROUP,
    ("Example Portal", "Portal-dev", "Reader"): GROUP,
    ("Example Dashboard", "Dashboard-dev", "Reader"): GROUP,
    ("Example Integration", "Integration-dev", "Contributor"): GROUP,
    ("Example Search", "Search-dev", "Reader"): GROUP,
    ("Example Archive", "Archive-dev", "Reader"): GROUP,
}
FIELDS = {
    "ticket", "requester", "recipient", "request_type", "validity_period",
    "key_user", "oe_manager", "application", "selection_1", "selection_2",
}
IDENTITIES = {
    "requester": r"requester-user[0-9]{3}",
    "recipient": r"recipient-user[0-9]{3}",
    "key_user": r"key-user[0-9]{3}",
    "oe_manager": r"oe-manager[0-9]{3}",
}


def convert(tickets):
    if not isinstance(tickets, list) or not tickets:
        raise ValueError("Tickets must be a non-empty JSON array")
    users, memberships, ticket_ids = {}, {}, set()
    for index, ticket in enumerate(tickets, 1):
        if not isinstance(ticket, dict) or set(ticket) != FIELDS:
            raise ValueError(f"Ticket {index}: expected exactly {sorted(FIELDS)}")
        if any(not isinstance(value, str) or not value.strip() for value in ticket.values()):
            raise ValueError(f"Ticket {index}: all fields must be non-empty strings")
        ticket_id = ticket["ticket"]
        if not re.fullmatch(r"RITM[0-9]+", ticket_id) or ticket_id in ticket_ids:
            raise ValueError(f"Ticket {index}: invalid or duplicate ticket ID")
        ticket_ids.add(ticket_id)
        for field, pattern in IDENTITIES.items():
            if not re.fullmatch(pattern, ticket[field]):
                raise ValueError(f"{ticket_id}: {field} must be a synthetic identity")
        if ticket["request_type"] != "New" or ticket["validity_period"] != "Unlimited":
            raise ValueError(f"{ticket_id}: only New, Unlimited requests are supported")
        mapping = (ticket["application"], ticket["selection_1"], ticket["selection_2"])
        if mapping not in MAPPINGS:
            raise ValueError(f"{ticket_id}: unknown application and selections")
        group_id = MAPPINGS[mapping]
        user_key = ticket["recipient"]
        users[user_key] = {"name": user_key, "upn": f"{user_key}@example.invalid"}
        membership_key = f"{group_id}_{user_key}"
        memberships[membership_key] = {"group_object_id": group_id, "user_key": user_key}
    return {"ticket_users": users, "ticket_group_memberships": memberships}


def unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"Duplicate JSON field: {key}")
        result[key] = value
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--tickets", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--confirmation-ticket")
    args = parser.parse_args()
    try:
        tickets = json.loads(args.tickets.read_text(encoding="utf-8"), object_pairs_hook=unique_object)
        result = convert(tickets)
        if args.confirmation_ticket is not None and not any(
                ticket["ticket"] == args.confirmation_ticket for ticket in tickets):
            raise ValueError("Confirmation ticket is not in the synthetic snapshot")
        if args.output.resolve() == args.tickets.resolve():
            raise ValueError("Output must not overwrite the ticket input")
        args.output.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    except (OSError, ValueError) as error:
        print(f"Ticket input failed: {error}", file=sys.stderr)
        return 1
    print(f"Converted {len(tickets)} tickets into {len(result['ticket_group_memberships'])} synthetic memberships")
    return 0


if __name__ == "__main__":
    sys.exit(main())
