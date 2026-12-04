#!/usr/bin/env python3
"""Extract a single change ticket from a commit message."""

import re
import sys


TICKET = re.compile(r"(?<![A-Za-z0-9_-])[A-Z][A-Z0-9]+-[0-9]+(?![A-Za-z0-9_-])")


def extract(message):
    tickets = set(TICKET.findall(message))
    if len(tickets) != 1:
        raise ValueError("Commit message must contain exactly one JIRA-style ticket, e.g. JIRA-00001")
    return tickets.pop()


if __name__ == "__main__":
    try:
        print(f"ticket={extract(sys.stdin.read())}")
    except ValueError as error:
        print(error, file=sys.stderr)
        sys.exit(1)
