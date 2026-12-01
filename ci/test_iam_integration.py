import json
import os
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

import iam_snapshot


ROOT = Path(__file__).resolve().parents[1]


@unittest.skipUnless(os.environ.get("RUN_IAM_INTEGRATION_TESTS"),
                     "Set RUN_IAM_INTEGRATION_TESTS=1 to build the provider and run Terraform")
class SnapshotIntegrationTests(unittest.TestCase):
    def test_apply_and_restore_on_fresh_runner(self):
        with tempfile.TemporaryDirectory() as temp:
            base = Path(temp)
            source = base / "source"
            shutil.copytree(ROOT / "legacy/admin/simulator", source / "legacy/admin/simulator",
                            ignore=shutil.ignore_patterns("__pycache__"))
            dev = source / "terraform/environments/dev"
            dev.mkdir(parents=True)
            dev.joinpath("users.tf").write_text(
                'resource "localiam_user" "jordan" {\n'
                '  name = "Jordan"\n  upn = "jordan@example.invalid"\n}\n'
                'resource "localiam_group_membership" "jordan_dev_app_users" {\n'
                '  group_object_id = "20000000-0000-4000-8000-000000000004"\n'
                '  user_object_id = localiam_user.jordan.id\n}\n', encoding="utf-8"
            )
            for environment, target in (
                ("dev", "30000000-0000-4000-8000-000000000001"),
                ("prod", "30000000-0000-4000-8000-000000000002"),
            ):
                root = source / "terraform/environments" / environment
                root.mkdir(parents=True, exist_ok=True)
                root.joinpath("providers.tf").write_text(
                    'terraform {\n  required_providers {\n    localiam = {\n'
                    '      source = "local/localiam"\n      version = "0.1.0"\n    }\n  }\n}\n'
                    'provider "localiam" {\n'
                    '  simulator_path = abspath("../../../legacy/admin/simulator/provider_api.py")\n'
                    f'  allowed_resource_object_ids = ["{target}"]\n'
                    '  allowed_group_object_ids = ["20000000-0000-4000-8000-000000000004"]\n'
                    '}\n', encoding="utf-8"
                )
            simulator = base / "simulator"
            snapshot = base / "snapshot"
            snapshot.mkdir()
            provider = base / "provider"
            provider.mkdir()
            build = subprocess.run(
                ["go", "-C", str(ROOT / "providers/local-iam"), "build", "-o",
                 str(provider / "terraform-provider-localiam"), "."],
                text=True, capture_output=True,
            )
            self.assertEqual(build.returncode, 0, build.stdout + build.stderr)
            config = base / "terraform.rc"
            config.write_text(
                'provider_installation {\n'
                f'  dev_overrides {{ "local/localiam" = "{provider}" }}\n'
                '  direct {}\n}\n', encoding="utf-8"
            )
            env = os.environ.copy()
            env.update({"IAM_LAB_STATE_DIR": str(simulator), "TF_CLI_CONFIG_FILE": str(config),
                        "TF_IN_AUTOMATION": "1", "TF_INPUT": "0"})
            env.pop("TF_VAR_simulator_path", None)

            def run(*command, expected=0, input=None):
                result = subprocess.run(command, cwd=source, env=env, input=input, text=True, capture_output=True)
                self.assertEqual(result.returncode, expected, result.stdout + result.stderr)
                return result

            run("python3", str(source / "legacy/admin/simulator/lab.py"), "init")
            iam_snapshot.save(snapshot, source, simulator)
            for environment in ("dev", "prod"):
                root = f"terraform/environments/{environment}"
                run("terraform", f"-chdir={root}", "get")
                run("terraform", f"-chdir={root}", "apply", "-no-color", "-auto-approve")
            state = json.loads((simulator / "state.json").read_text(encoding="utf-8"))
            jordan = next(user_id for user_id, user in state["users"].items()
                          if user["upn"] == "jordan@example.invalid")
            group_id = "20000000-0000-4000-8000-000000000004"
            self.assertIn(jordan, state["groups"][group_id]["members"])
            api = str(source / "legacy/admin/simulator/provider_api.py")
            duplicate = run("python3", api, input=json.dumps({
                "kind": "user", "operation": "create", "name": "Duplicate", "upn": "JORDAN@example.invalid",
            }), expected=1)
            self.assertIn("already exists", duplicate.stderr)
            guarded = run("python3", api, input=json.dumps({
                "kind": "user", "operation": "delete", "user_id": jordan,
            }), expected=1)
            self.assertIn("still referenced", guarded.stderr)
            iam_snapshot.save(snapshot, source, simulator)

            next_source = base / "next-source"
            shutil.copytree(source, next_source,
                            ignore=shutil.ignore_patterns(".terraform", "*.tfstate", "*.tfstate.*"))
            next_simulator = base / "next-simulator"
            iam_snapshot.restore(snapshot, next_source, next_simulator)
            source = next_source
            env["IAM_LAB_STATE_DIR"] = str(next_simulator)
            for environment in ("dev", "prod"):
                root = f"terraform/environments/{environment}"
                run("terraform", f"-chdir={root}", "get")
                run("terraform", f"-chdir={root}", "plan", "-no-color", "-detailed-exitcode")

            state_path = next_simulator / "state.json"
            state = json.loads(state_path.read_text(encoding="utf-8"))
            state["groups"][group_id]["members"].remove(jordan)
            state_path.write_text(json.dumps(state), encoding="utf-8")
            root = "terraform/environments/dev"
            run("terraform", f"-chdir={root}", "plan", "-no-color", "-detailed-exitcode", expected=2)
            run("terraform", f"-chdir={root}", "apply", "-no-color", "-auto-approve")
            state = json.loads(state_path.read_text(encoding="utf-8"))
            self.assertIn(jordan, state["groups"][group_id]["members"])

            users = source / root / "users.tf"
            users.write_text(users.read_text(encoding="utf-8").replace('"Jordan"', '"Jordan Updated"'),
                             encoding="utf-8")
            run("terraform", f"-chdir={root}", "apply", "-no-color", "-auto-approve")
            state = json.loads(state_path.read_text(encoding="utf-8"))
            replacement = next(user_id for user_id, user in state["users"].items()
                               if user["upn"] == "jordan@example.invalid")
            self.assertNotEqual(jordan, replacement)
            self.assertNotIn(jordan, state["groups"][group_id]["members"])
            self.assertIn(replacement, state["groups"][group_id]["members"])
            jordan = replacement

            forbidden = source / root / "forbidden.tf"
            forbidden.write_text(
                'resource "localiam_group_membership" "forbidden" {\n'
                '  group_object_id = "20000000-0000-4000-8000-000000000005"\n'
                f'  user_object_id = "{jordan}"\n'
                '}\n', encoding="utf-8"
            )
            result = run("terraform", f"-chdir={root}", "plan", "-no-color", expected=1)
            self.assertIn("outside the configured group allowlist", " ".join((result.stdout + result.stderr).split()))
            forbidden.unlink()

            run("terraform", f"-chdir={root}", "destroy", "-no-color", "-auto-approve")
            state = json.loads(state_path.read_text(encoding="utf-8"))
            self.assertNotIn(jordan, state["users"])
            self.assertNotIn(jordan, state["groups"][group_id]["members"])
            self.assertIn("10000000-0000-4000-8000-000000000004", state["users"])


if __name__ == "__main__":
    unittest.main()
