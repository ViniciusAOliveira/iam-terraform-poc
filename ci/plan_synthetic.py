#!/usr/bin/env python3
"""Plan the fictional dev lab against an ephemeral, read-only HTTP state."""

import json
import os
import shutil
import subprocess
import tempfile
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
STATE = json.dumps({
    "version": 4,
    "terraform_version": "1.17.2",
    "serial": 0,
    "lineage": "90000000-0000-4000-8000-000000000001",
    "outputs": {},
    "resources": [],
}).encode()


class StateHandler(BaseHTTPRequestHandler):
    state_reads = 0
    locks = 0
    unlocks = 0
    lock_id = None

    def respond(self, status, body=b""):
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def payload(self):
        return json.loads(self.rfile.read(int(self.headers["Content-Length"])))

    def do_GET(self):
        if self.path != "/state":
            self.respond(404)
            return
        type(self).state_reads += 1
        self.respond(200, STATE)

    def do_LOCK(self):
        if self.path != "/lock":
            self.respond(404)
            return
        lock = self.payload()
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
        lock = self.payload()
        if type(self).lock_id != lock["ID"]:
            self.respond(409)
            return
        type(self).lock_id = None
        type(self).unlocks += 1
        self.respond(200)

    def do_POST(self):
        self.respond(405)

    def log_message(self, format, *args):
        pass


def run(command, *, env):
    print("+", " ".join(map(str, command)), flush=True)
    subprocess.run(command, cwd=ROOT, env=env, check=True)


def main():
    with tempfile.TemporaryDirectory(prefix="synthetic-iam-plan-") as directory:
        temp = Path(directory)
        root = temp / "terraform" / "environments" / "dev"
        root.mkdir(parents=True)
        for source in (ROOT / "terraform" / "environments" / "dev").glob("*.tf"):
            shutil.copy2(source, root / source.name)
        module = temp / "terraform" / "modules" / "app-role-memberships"
        shutil.copytree(ROOT / "terraform" / "modules" / "app-role-memberships", module)
        (root / "backend.tf").write_text('terraform {\n  backend "http" {}\n}\n', encoding="utf-8")

        mirror = temp / "provider-mirror"
        provider_dir = mirror / "registry.terraform.io" / "local" / "localiam" / "0.1.0" / "linux_amd64"
        provider_dir.mkdir(parents=True)
        env = os.environ.copy()
        env["IAM_LAB_STATE_DIR"] = str(temp / "simulator")
        env["TF_IN_AUTOMATION"] = "1"
        env["TF_INPUT"] = "0"
        run(["go", "-C", str(ROOT / "providers" / "local-iam"), "build", "-o",
             str(provider_dir / "terraform-provider-localiam_v0.1.0"), "."], env=env)
        config = temp / "terraform.rc"
        config.write_text(
            'provider_installation {\n'
            f'  filesystem_mirror {{ path = {json.dumps(str(mirror))} include = ["local/localiam"] }}\n'
            '  direct { exclude = ["local/localiam"] }\n'
            '}\n',
            encoding="utf-8",
        )
        env["TF_CLI_CONFIG_FILE"] = str(config)
        run(["python3", str(ROOT / "legacy" / "admin" / "simulator" / "lab.py"), "init"], env=env)

        server = ThreadingHTTPServer(("127.0.0.1", 0), StateHandler)
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            address = f"http://127.0.0.1:{server.server_port}"
            run([
                "terraform", f"-chdir={root}", "init", "-input=false", "-no-color",
                f"-backend-config=address={address}/state",
                f"-backend-config=lock_address={address}/lock",
                f"-backend-config=unlock_address={address}/lock",
                "-backend-config=lock_method=LOCK",
                "-backend-config=unlock_method=UNLOCK",
            ], env=env)
            run(["terraform", f"-chdir={root}", "validate", "-no-color"], env=env)
            run([
                "terraform", f"-chdir={root}", "plan", "-input=false", "-no-color",
                f"-var=simulator_path={ROOT / 'legacy' / 'admin' / 'simulator' / 'provider_api.py'}",
            ], env=env)
            if not StateHandler.state_reads or not StateHandler.locks or not StateHandler.unlocks or StateHandler.lock_id:
                raise RuntimeError("The simulated backend was not read and unlocked after locking")
            print(f"Simulated state reads: {StateHandler.state_reads}; locks: {StateHandler.locks}.")
            print("No state or plan was published.")
        finally:
            server.shutdown()
            thread.join()
            server.server_close()


if __name__ == "__main__":
    main()
