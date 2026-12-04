#!/usr/bin/env python3
"""Initialize and inspect the offline IAM simulator."""

import argparse
import json
import subprocess
import sys
from pathlib import Path

from mock_az import (
    EVENTS_FILE,
    ROOT,
    STATE_DIR,
    STATE_FILE,
    SimulatorError,
    load_state,
    save_state,
    state_lock,
)


SCRIPTS = (
    "set_usergroups_membership.sh",
    "set_usergroups_ownership.sh",
    "set_service_principals_membership.sh",
    "set_service_principals_ownership.sh",
    "set_applications_ownership.sh",
    "add_applications_roles.sh",
)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("init", "reset", "show", "events", "run-all"))
    parser.add_argument("--changes", action="store_true", help="Show only mutations and failures (events)")
    args = parser.parse_args()
    if args.changes and args.command != "events":
        parser.error("--changes is only available with events")

    if args.command in ("init", "reset"):
        STATE_DIR.mkdir(parents=True, exist_ok=True)
        with state_lock():
            if args.command == "init" and STATE_FILE.exists():
                raise RuntimeError("Simulator already initialized; use reset to replace its state and event log.")
            with (ROOT / "simulator" / "seed.json").open(encoding="utf-8") as file:
                seed = json.load(file)
            save_state(seed)
            if args.command == "reset":
                EVENTS_FILE.write_text("", encoding="utf-8")
        print(f"Initialized fictional state: {STATE_FILE}")
    elif args.command == "show":
        with state_lock():
            print(json.dumps(load_state(), indent=2))
    elif args.command == "events":
        with state_lock():
            load_state()
            if not EVENTS_FILE.exists():
                print("No commands recorded.")
                return
            with EVENTS_FILE.open(encoding="utf-8") as file:
                for line in file:
                    event = json.loads(line)
                    if not args.changes or event.get("changed") or event["status"] == "error":
                        print(json.dumps(event))
    elif args.command == "run-all":
        with state_lock():
            load_state()
        for name in SCRIPTS:
            print(f"\n--- {name} ---", flush=True)
            subprocess.run(["bash", str(ROOT / "assets" / "scripts" / name)], check=True)
        print("\nOffline reconciliation finished. Inspect events and state with simulator.py.")


if __name__ == "__main__":
    try:
        main()
    except (SimulatorError, OSError, ValueError, RuntimeError, subprocess.CalledProcessError) as error:
        print(f"SIMULATOR ERROR: {error}", file=sys.stderr)
        sys.exit(1)
