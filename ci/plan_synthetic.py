#!/usr/bin/env python3
"""Plan or apply a saved plan against a fictional, ephemeral IAM simulator."""

import argparse
import hashlib
import json
import os
import shutil
import subprocess
import tarfile
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlsplit


ROOT = Path(__file__).resolve().parents[1]
STATE = json.dumps({
    "version": 4,
    "terraform_version": "1.17.2",
    "serial": 0,
    "lineage": "90000000-0000-4000-8000-000000000001",
    "outputs": {},
    "resources": [],
}).encode()
PORT = 19090


class StateHandler(BaseHTTPRequestHandler):
    state = STATE
    state_reads = 0
    state_writes = 0
    locks = 0
    unlocks = 0
    lock_id = None
    allow_write = False

    def respond(self, status, body=b""):
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def raw_payload(self):
        return self.rfile.read(int(self.headers["Content-Length"]))

    def do_GET(self):
        if self.path != "/state":
            self.respond(404)
            return
        type(self).state_reads += 1
        self.respond(200, type(self).state)

    def do_LOCK(self):
        if self.path != "/lock":
            self.respond(404)
            return
        lock = json.loads(self.raw_payload())
        if type(self).lock_id is not None:
            self.respond(423, json.dumps({"ID": type(self).lock_id}).encode())
            return
        type(self).lock_id = lock["ID"]
        type(self).locks += 1
        self.respond(200)

    def do_UNLOCK(self):
        if self.path != "/lock":
            self.respond(404)
            return
        lock = json.loads(self.raw_payload())
        if type(self).lock_id != lock["ID"]:
            self.respond(409)
            return
        type(self).lock_id = None
        type(self).unlocks += 1
        self.respond(200)

    def do_POST(self):
        request = urlsplit(self.path)
        lock = parse_qs(request.query).get("ID", [])
        if (not type(self).allow_write or request.path != "/state" or
                not type(self).lock_id or lock != [type(self).lock_id]):
            self.respond(405)
            return
        state = self.raw_payload()
        if json.loads(state).get("version") != 4:
            self.respond(400)
            return
        type(self).state = state
        type(self).state_writes += 1
        self.respond(200)

    def log_message(self, format, *args):
        pass


def run(command, *, env):
    print("+", " ".join(map(str, command)), flush=True)
    subprocess.run(command, cwd=ROOT, env=env, check=True)


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def terraform_env(runtime):
    env = os.environ.copy()
    env["IAM_SIMULATOR_STATE_DIR"] = str(runtime / "simulator")
    env["TF_CLI_CONFIG_FILE"] = str(runtime / "terraform.rc")
    env["TF_IN_AUTOMATION"] = "1"
    env["TF_INPUT"] = "0"
    return env


def prepare(runtime, env):
    root = runtime / "terraform" / "environments" / "dev"
    root.mkdir(parents=True)
    for source in (ROOT / "terraform" / "environments" / "dev").glob("*.tf"):
        shutil.copy2(source, root / source.name)
    for module_name in ("app-role-memberships", "group-memberships", "users"):
        module = runtime / "terraform" / "modules" / module_name
        shutil.copytree(ROOT / "terraform" / "modules" / module_name, module)
    (root / "backend.tf").write_text('terraform {\n  backend "http" {}\n}\n', encoding="utf-8")
    mirror = runtime / "provider-mirror"
    provider_dir = mirror / "registry.terraform.io" / "local" / "localiam" / "0.1.0" / "linux_amd64"
    provider_dir.mkdir(parents=True)
    run(["go", "-C", str(ROOT / "providers" / "local-iam"), "build", "-o",
         str(provider_dir / "terraform-provider-localiam_v0.1.0"), "."], env=env)
    (runtime / "terraform.rc").write_text(
        'provider_installation {\n'
        f'  filesystem_mirror {{ path = {json.dumps(str(mirror))} include = ["local/localiam"] }}\n'
        '  direct { exclude = ["local/localiam"] }\n'
        '}\n',
        encoding="utf-8",
    )
    run(["python3", str(ROOT / "legacy" / "admin" / "simulator" / "simulator.py"), "init"], env=env)
    address = f"http://127.0.0.1:{PORT}"
    run([
        "terraform", f"-chdir={root}", "init", "-input=false", "-no-color",
        f"-backend-config=address={address}/state",
        f"-backend-config=lock_address={address}/lock",
        f"-backend-config=unlock_address={address}/lock",
        "-backend-config=lock_method=LOCK",
        "-backend-config=unlock_method=UNLOCK",
    ], env=env)
    run(["terraform", f"-chdir={root}", "validate", "-no-color"], env=env)
    return root


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("operation", choices=("plan", "apply"))
    parser.add_argument("--runtime", required=True, type=Path)
    parser.add_argument("--bundle", required=True, type=Path)
    parser.add_argument("--expected-commit")
    parser.add_argument("--ticket-vars", type=Path)
    args = parser.parse_args()
    if args.operation == "apply" and args.ticket_vars:
        parser.error("--ticket-vars is only supported when creating a plan")
    runtime = args.runtime.resolve()
    bundle = args.bundle.resolve()
    if runtime.exists():
        raise FileExistsError(f"Refusing to overwrite runtime directory: {runtime}")
    if args.operation == "plan" and bundle.exists():
        raise FileExistsError(f"Refusing to overwrite plan bundle: {bundle}")
    if (runtime == ROOT or runtime.is_relative_to(ROOT) or ROOT.is_relative_to(runtime)
            or bundle.is_relative_to(ROOT) or bundle.is_relative_to(runtime)):
        raise ValueError("Runtime and plan bundle must be dedicated paths outside the checkout")

    runtime.mkdir(parents=True)
    env = terraform_env(runtime)
    StateHandler.state = STATE
    StateHandler.state_reads = StateHandler.state_writes = 0
    StateHandler.locks = StateHandler.unlocks = 0
    StateHandler.lock_id = None
    StateHandler.allow_write = args.operation == "apply"
    server = None
    thread = None
    try:
        if args.operation == "apply":
            with tarfile.open(bundle, "r:gz") as archive:
                archive.extractall(runtime, filter="data")
            metadata = json.loads((runtime / "manifest.json").read_text(encoding="utf-8"))
            if metadata["runtime"] != str(runtime) or metadata["source"] != str(ROOT):
                raise ValueError("Saved plan requires the same runtime and checkout paths")
            expected_commit = args.expected_commit
            if expected_commit is None:
                expected_commit = os.environ.get("GITHUB_SHA", "")
            if metadata["commit"] != expected_commit:
                raise ValueError("Saved plan commit does not match the current checkout")
            if metadata["plan_sha256"] != digest(runtime / "tfplan"):
                raise ValueError("Saved plan checksum mismatch")

        server = ThreadingHTTPServer(("127.0.0.1", PORT), StateHandler)
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        if args.operation == "plan":
            root = prepare(runtime, env)
            command = [
                "terraform", f"-chdir={root}", "plan", "-input=false", "-no-color",
                f"-out={runtime / 'tfplan'}",
                f"-var=simulator_path={ROOT / 'legacy' / 'admin' / 'simulator' / 'provider_api.py'}",
            ]
            if args.ticket_vars:
                command.append(f"-var-file={args.ticket_vars.resolve()}")
            run(command, env=env)
            shown = subprocess.run(
                ["terraform", f"-chdir={root}", "show", "-no-color", str(runtime / "tfplan")],
                cwd=ROOT, env=env, check=True, text=True, capture_output=True,
            ).stdout
            bundle.parent.mkdir(parents=True, exist_ok=True)
            bundle.with_suffix(".txt").write_text(shown, encoding="utf-8")
            metadata = {
                "runtime": str(runtime),
                "source": str(ROOT),
                "commit": os.environ.get("GITHUB_SHA", ""),
                "plan_sha256": digest(runtime / "tfplan"),
            }
            (runtime / "manifest.json").write_text(json.dumps(metadata, indent=2) + "\n", encoding="utf-8")
            with tarfile.open(bundle, "x:gz", dereference=True) as archive:
                archive.add(runtime, arcname=".")
            if StateHandler.state_writes:
                raise RuntimeError("The plan unexpectedly wrote simulator state")
            print(f"Saved synthetic plan SHA-256: {metadata['plan_sha256']}")
        else:
            root = runtime / "terraform" / "environments" / "dev"
            run(["terraform", f"-chdir={root}", "apply", "-input=false", "-no-color",
                 str(runtime / "tfplan")], env=env)
            if not StateHandler.state_writes:
                raise RuntimeError("The simulated backend did not receive the applied state")
            print(f"Applied only to the temporary simulator; state writes: {StateHandler.state_writes}.")

        if not StateHandler.state_reads or not StateHandler.locks or not StateHandler.unlocks or StateHandler.lock_id:
            raise RuntimeError("The simulated backend was not read and unlocked after locking")
    finally:
        if server is not None:
            server.shutdown()
            thread.join()
            server.server_close()
        shutil.rmtree(runtime)


if __name__ == "__main__":
    main()
