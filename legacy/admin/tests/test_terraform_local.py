import concurrent.futures
import fcntl
import json
import os
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[3]
ADMIN = ROOT / "legacy" / "admin"
API = ADMIN / "simulator" / "provider_api.py"
DEV = "30000000-0000-4000-8000-000000000001"
PROD = "30000000-0000-4000-8000-000000000002"
DEV_SEEDED = "80000000-0000-4000-8000-000000000001"
PROD_SEEDED = "80000000-0000-4000-8000-000000000004"


@unittest.skipUnless(os.environ.get("LOCAL_IAM_PROVIDER_BIN_DIR"),
                     "Set LOCAL_IAM_PROVIDER_BIN_DIR to the built provider directory")
class TerraformLocalTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.state_dir = self.root / "simulator"
        self.env = os.environ.copy()
        self.env.update({
            "IAM_LAB_STATE_DIR": str(self.state_dir),
            "TF_IN_AUTOMATION": "1",
        })
        self.env.pop("TF_VAR_simulator_path", None)
        config = self.root / "terraform.rc"
        config.write_text(
            'provider_installation {\n'
            f'  dev_overrides {{ "local/localiam" = "{os.environ["LOCAL_IAM_PROVIDER_BIN_DIR"]}" }}\n'
            '  direct {}\n}\n',
            encoding="utf-8",
        )
        self.env["TF_CLI_CONFIG_FILE"] = str(config)
        shutil.copytree(ADMIN / "simulator", self.root / "legacy" / "admin" / "simulator",
                        ignore=shutil.ignore_patterns("__pycache__"))
        shutil.copytree(ROOT / "terraform" / "modules" / "app-role-memberships",
                        self.root / "terraform" / "modules" / "app-role-memberships")
        for environment in ("dev", "prod"):
            shutil.copytree(ROOT / "terraform" / "environments" / environment,
                            self.root / "terraform" / "environments" / environment,
                            ignore=shutil.ignore_patterns(".terraform", "*.tfstate", "*.tfstate.*"))
        self.run_command(["python3", str(ADMIN / "simulator" / "lab.py"), "init"])
        for environment in ("dev", "prod"):
            self.terraform(environment, "get")

    def run_command(self, command, *, env=None, input=None, expected=0, cwd=None):
        result = subprocess.run(command, cwd=cwd, env=env or self.env, input=input,
                                text=True, capture_output=True)
        self.assertEqual(result.returncode, expected, result.stdout + result.stderr)
        return result

    def terraform(self, environment, *arguments, expected=0):
        env = self.env | {"TF_DATA_DIR": str(self.root / f"terraform-data-{environment}")}
        return self.run_command(["terraform", *arguments, "-no-color"],
                                cwd=self.root / "terraform" / "environments" / environment,
                                env=env, expected=expected)

    def state(self):
        return json.loads((self.state_dir / "state.json").read_text(encoding="utf-8"))

    def api(self, request, expected=0):
        result = self.run_command(["python3", str(API)], input=json.dumps(request), expected=expected)
        return json.loads(result.stdout) if result.returncode == 0 else result.stderr

    def test_assignment_lifecycle_import_and_allowlist(self):
        seed = self.state()
        self.terraform("dev", "apply", "-auto-approve", "-input=false")
        state = self.state()
        self.assertEqual(state["service_principals"][PROD], seed["service_principals"][PROD])
        self.assertEqual(len(state["service_principals"][DEV]["assignments"]),
                         len(seed["service_principals"][DEV]["assignments"]) + 4)
        users = {user["upn"]: user_id for user_id, user in state["users"].items()}
        expected_memberships = {
            "20000000-0000-4000-8000-000000000002": ("logan", "morgan"),
            "20000000-0000-4000-8000-000000000004": ("jordan", "kai"),
            "20000000-0000-4000-8000-000000000006": ("kai", "morgan"),
        }
        for group_id, names in expected_memberships.items():
            members = set(state["groups"][group_id]["members"])
            self.assertTrue(set(seed["groups"][group_id]["members"]).issubset(members))
            self.assertTrue({users[f"{name}@example.invalid"] for name in names}.issubset(members))
        self.terraform("dev", "plan", "-detailed-exitcode", "-input=false")
        self.terraform("prod", "plan", "-detailed-exitcode", "-input=false")

        state_file = self.state_dir / "state.json"
        backup = self.state_dir / "state.saved"
        state_file.rename(backup)
        try:
            result = self.terraform("dev", "plan", "-input=false", expected=1)
            self.assertIn("No lab state", " ".join(result.stderr.split()))
        finally:
            backup.rename(state_file)

        created = next(a for a in state["service_principals"][DEV]["assignments"]
                       if a["principalId"] == "20000000-0000-4000-8000-000000000003")
        self.api({"operation": "delete", "resource_object_id": DEV, "assignment_id": created["id"]})
        self.terraform("dev", "plan", "-detailed-exitcode", "-input=false", expected=2)
        self.terraform("dev", "apply", "-auto-approve", "-input=false")

        dev_dir = self.root / "terraform" / "environments" / "dev"
        imported = dev_dir / "imported.tf"
        imported.write_text(
            'resource "localiam_app_role_assignment" "seeded" {\n'
            f'  resource_object_id = "{DEV}"\n'
            '  app_role_id = "70000000-0000-4000-8000-000000000001"\n'
            '  principal_object_id = "10000000-0000-4000-8000-000000000004"\n}\n',
            encoding="utf-8",
        )
        before_import = self.state()
        self.terraform("dev", "import", "-input=false", "localiam_app_role_assignment.seeded",
                       f"{DEV}/{DEV_SEEDED}")
        self.assertEqual(self.state(), before_import)
        self.terraform("dev", "plan", "-detailed-exitcode", "-input=false")

        forbidden = dev_dir / "forbidden.tf"
        forbidden.write_text(
            'resource "localiam_app_role_assignment" "forbidden" {\n'
            f'  resource_object_id = "{PROD}"\n'
            '  app_role_id = "70000000-0000-4000-8000-000000000012"\n'
            '  principal_object_id = "10000000-0000-4000-8000-000000000004"\n}\n',
            encoding="utf-8",
        )
        result = self.terraform("dev", "import", "-input=false",
                                "localiam_app_role_assignment.forbidden",
                                f"{PROD}/{PROD_SEEDED}", expected=1)
        self.assertIn("outside the configured target allowlist", " ".join(result.stderr.split()))
        result = self.terraform("dev", "plan", "-input=false", expected=1)
        self.assertIn("outside the configured target allowlist", " ".join(result.stderr.split()))
        result = self.terraform("dev", "apply", "-auto-approve", "-input=false", expected=1)
        self.assertIn("outside the configured target allowlist", " ".join(result.stderr.split()))
        self.assertEqual(self.state(), before_import)
        forbidden.unlink()

        imported.unlink()
        self.terraform("dev", "apply", "-auto-approve", "-input=false")
        final = self.state()
        self.assertFalse(any(a["id"] == DEV_SEEDED for a in final["service_principals"][DEV]["assignments"]))
        self.assertEqual(final["service_principals"][PROD], seed["service_principals"][PROD])
        self.assertEqual(len(final["service_principals"][DEV]["assignments"]),
                         len(seed["service_principals"][DEV]["assignments"]) + 3)

    def test_concurrent_simulator_writes_and_failures(self):
        requests = [
            {"operation": "create", "resource_object_id": DEV,
             "app_role_id": "70000000-0000-4000-8000-000000000001",
             "principal_object_id": principal}
            for principal in ("20000000-0000-4000-8000-000000000003",
                              "20000000-0000-4000-8000-000000000004")
        ]
        with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:
            results = list(pool.map(self.api, requests))
        self.assertTrue(all(result["found"] for result in results))
        assignments = self.state()["service_principals"][DEV]["assignments"]
        self.assertTrue(all(any(a["id"] == result["assignment"]["id"] for a in assignments)
                            for result in results))
        self.assertIn("Assignment already exists", self.api(requests[0], expected=1))
        self.assertIn("Unknown service principal", self.api({
            "operation": "read", "resource_object_id": "unknown", "assignment_id": "unknown"
        }, expected=1))

    def test_provider_and_legacy_commands_share_the_lock(self):
        processes = []
        with (self.state_dir / ".lock").open("a") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX)
            try:
                provider = subprocess.Popen(
                    ["python3", str(API)], env=self.env, stdin=subprocess.PIPE,
                    stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
                )
                processes.append(provider)
                provider.stdin.write(json.dumps({
                    "operation": "read", "resource_object_id": DEV, "assignment_id": DEV_SEEDED
                }))
                provider.stdin.close()
                legacy = subprocess.Popen(
                    ["python3", str(ADMIN / "simulator" / "mock_az.py"), "ad", "group", "member",
                     "list", "--group", "20000000-0000-4000-8000-000000000003",
                     "--query", "[].id", "--output", "tsv"],
                    env=self.env, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
                )
                processes.append(legacy)
                for process in processes:
                    with self.assertRaises(subprocess.TimeoutExpired):
                        process.wait(timeout=0.5)
            finally:
                fcntl.flock(lock, fcntl.LOCK_UN)
                for process in processes:
                    try:
                        process.wait(timeout=10)
                    except subprocess.TimeoutExpired:
                        process.kill()
                        process.wait()
                    stdout = process.stdout.read()
                    stderr = process.stderr.read()
                    process.stdout.close()
                    process.stderr.close()
                    self.assertEqual(process.returncode, 0, stdout + stderr)


if __name__ == "__main__":
    unittest.main()
