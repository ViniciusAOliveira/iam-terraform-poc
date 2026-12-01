#!/usr/bin/env python3
"""Transfer the fictional IAM lab's state to and from a Git snapshot."""

import argparse
import hashlib
import json
import shutil
import sys
from pathlib import Path


FILES = {
    "simulator/state.json": "simulator",
    "terraform/dev.tfstate": "dev",
    "terraform/prod.tfstate": "prod",
}


def paths(root, simulator):
    return {
        "simulator": simulator / "state.json",
        "dev": root / "terraform" / "environments" / "dev" / "terraform.tfstate",
        "prod": root / "terraform" / "environments" / "prod" / "terraform.tfstate",
    }


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read_manifest(snapshot):
    manifest = json.loads((snapshot / "manifest.json").read_text(encoding="utf-8"))
    if manifest.get("version") != 1 or set(manifest.get("files", {})) != set(FILES):
        raise ValueError("Invalid snapshot manifest")
    for name, checksum in manifest["files"].items():
        file = snapshot / name
        if checksum is None:
            if name == "simulator/state.json" or file.exists():
                raise ValueError(f"Invalid missing-state entry: {name}")
        elif not isinstance(checksum, str) or not file.is_file() or digest(file) != checksum:
            raise ValueError(f"Missing or modified snapshot file: {name}")
    return manifest


def restore(snapshot, root, simulator):
    manifest = read_manifest(snapshot)
    targets = paths(root, simulator)
    for name, key in FILES.items():
        target = targets[key]
        if target.exists():
            raise ValueError(f"Refusing to overwrite existing state: {target}")
        if manifest["files"][name] is not None:
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(snapshot / name, target)


def save(snapshot, root, simulator):
    targets = paths(root, simulator)
    if not targets["simulator"].is_file():
        raise ValueError("Simulator state is missing")
    previous = read_manifest(snapshot) if (snapshot / "manifest.json").exists() else None
    files = {}
    for name, key in FILES.items():
        source = targets[key]
        destination = snapshot / name
        if not source.is_file():
            if previous and previous["files"][name] is not None:
                raise ValueError(f"Previously saved state is missing: {source}")
            files[name] = None
            continue
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source, destination)
        files[name] = digest(destination)
    (snapshot / "manifest.json").write_text(
        json.dumps({"version": 1, "files": files}, indent=2) + "\n", encoding="utf-8"
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("restore", "save"))
    parser.add_argument("--snapshot", type=Path, required=True)
    parser.add_argument("--root", type=Path, required=True)
    parser.add_argument("--simulator", type=Path, required=True)
    args = parser.parse_args()
    if args.command == "restore":
        restore(args.snapshot, args.root, args.simulator)
    else:
        save(args.snapshot, args.root, args.simulator)


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, KeyError, TypeError) as error:
        print(f"IAM snapshot error: {error}", file=sys.stderr)
        sys.exit(1)
