import json
import os
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
LAB = ROOT / "simulator" / "lab.py"
MOCK = ROOT / "simulator" / "mock_az.py"
SCRIPTS = ROOT / "assets" / "scripts"


class LabTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.directory = Path(self.temp.name)
        self.env = os.environ.copy()
        self.env["IAM_LAB_STATE_DIR"] = str(self.directory / "state")
        self.call("init")

    def command(self, *args, check=True, **kwargs):
        return subprocess.run(
            args, env=kwargs.get("env", self.env), text=True, capture_output=True, check=check
        )

    def call(self, *args, **kwargs):
        return self.command("python3", str(LAB), *args, **kwargs)

    def mock(self, *args, **kwargs):
        return self.command("python3", str(MOCK), *args, **kwargs)

    def state(self):
        return json.loads((self.directory / "state" / "state.json").read_text())

    def events(self):
        path = self.directory / "state" / "events.jsonl"
        return [json.loads(line) for line in path.read_text().splitlines()] if path.exists() else []

    def test_run_all_reconciles_drift_and_is_idempotent(self):
        self.call("run-all")
        state = self.state()
        groups = state["groups"]
        self.assertEqual(
            set(groups["20000000-0000-4000-8000-000000000001"]["members"]),
            {"10000000-0000-4000-8000-000000000001", "10000000-0000-4000-8000-000000000002"},
        )
        self.assertEqual(groups["20000000-0000-4000-8000-000000000005"]["members"], [])
        self.assertIn("20000000-0000-4000-8000-000000000002",
                      groups["20000000-0000-4000-8000-000000000003"]["members"])
        sp = state["service_principals"]["30000000-0000-4000-8000-000000000001"]
        assignments = {(a["appRoleId"], a["principalId"]) for a in sp["assignments"]}
        self.assertEqual(len(assignments), 5)
        self.assertNotIn(("70000000-0000-4000-8000-000000000001",
                          "10000000-0000-4000-8000-000000000004"), assignments)
        prod_assignments = state["service_principals"]["30000000-0000-4000-8000-000000000002"]["assignments"]
        self.assertFalse(any(a["appRoleId"] == "70000000-0000-4000-8000-000000000012"
                             for a in prod_assignments))
        self.assertTrue(any("page=2" in " ".join(event["args"]) for event in self.events()))
        before = len(self.events())
        self.call("run-all")
        self.assertEqual(state, self.state())
        self.assertFalse(any(event.get("changed") for event in self.events()[before:]))

    def test_failed_list_does_not_remove_existing_members(self):
        before = self.state()
        env = self.env | {"IAM_LAB_FAIL_ON": "ad.group.member.list"}
        result = self.command("bash", str(SCRIPTS / "set_usergroups_membership.sh"), check=False, env=env)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("Injected failure", result.stderr)
        self.assertEqual(before, self.state())
        self.assertEqual(self.events()[-1]["status"], "error")

    def test_ownership_failures_return_nonzero(self):
        env = self.env | {"IAM_LAB_FAIL_ON": "graph.owners.post"}
        result = self.command("bash", str(SCRIPTS / "set_service_principals_ownership.sh"), check=False, env=env)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("Failed service principals", result.stderr)
        self.assertTrue(any(event["status"] == "error" for event in self.events()))

    def test_unknown_commands_and_external_endpoints_fail_closed(self):
        before = self.state()
        for command in (
            ("account", "show"),
            ("rest", "--method", "get", "--uri", "https://example.invalid/v1.0/servicePrincipals/test/owners"),
        ):
            result = self.mock(*command, check=False)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("MOCK AZ ERROR", result.stderr)
        self.assertEqual(before, self.state())

    def test_missing_role_is_reported(self):
        state = self.state()
        state["applications"]["40000000-0000-4000-8000-000000000001"]["roles"] = []
        (self.directory / "state" / "state.json").write_text(json.dumps(state))
        result = self.command("bash", str(SCRIPTS / "set_service_principals_membership.sh"), check=False)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("enabled user role", result.stderr)

    def test_powershell_group_creation_is_idempotent(self):
        powershell = shutil.which("pwsh") or shutil.which("pwsh.exe")
        if not powershell:
            self.skipTest("PowerShell is not installed")
        script = str(SCRIPTS / "create_or_update_azure_ad_groups.ps1")
        env = self.env.copy()
        if powershell.endswith(".exe"):
            script = subprocess.check_output(["wslpath", "-w", script], text=True).strip()
            env["WSLENV"] = env.get("WSLENV", "") + ":IAM_LAB_STATE_DIR"
        self.command(powershell, "-NoProfile", "-File", script, env=env)
        state = self.state()
        groups = [group for group in state["groups"].values() if group["name"].startswith("lab_")]
        self.assertEqual(len(groups), 4)
        self.assertTrue(all(len(group["owners"]) == 2 for group in groups))
        before = len(self.events())
        self.command(powershell, "-NoProfile", "-File", script, env=env)
        self.assertEqual(state, self.state())
        self.assertFalse(any(event.get("changed") for event in self.events()[before:]))

    def test_no_fallback_to_installed_azure_cli(self):
        fake_bin = self.directory / "bin"
        fake_bin.mkdir()
        marker = self.directory / "called-real-az"
        fake_az = fake_bin / "az"
        fake_az.write_text(f"#!/bin/sh\ntouch '{marker}'\nexit 99\n")
        fake_az.chmod(0o755)
        env = self.env | {"PATH": f"{fake_bin}{os.pathsep}{self.env['PATH']}"}
        self.command("bash", str(SCRIPTS / "set_usergroups_membership.sh"), env=env)
        self.assertFalse(marker.exists())

    def test_reset_and_init_preserve_explicit_boundaries(self):
        self.call("run-all")
        self.assertNotEqual(self.call("init", check=False).returncode, 0)
        self.call("reset")
        seed = json.loads((ROOT / "simulator" / "seed.json").read_text())
        self.assertEqual(self.state(), seed)
        self.assertEqual(self.events(), [])


if __name__ == "__main__":
    unittest.main()
