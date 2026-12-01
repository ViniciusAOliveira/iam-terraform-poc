import os
import subprocess
import tempfile
import unittest
from pathlib import Path


SCRIPT = Path(__file__).with_name("check_state_branch.sh")


class StateBranchTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        base = Path(self.temp.name)
        self.remote = base / "remote.git"
        self.repo = base / "repo"
        self.output = base / "output"
        self.git("init", "--bare", "--initial-branch=main", str(self.remote), cwd=base)
        self.git("clone", str(self.remote), str(self.repo), cwd=base)
        self.git("config", "user.name", "IAM test")
        self.git("config", "user.email", "iam-test@example.invalid")
        self.git("config", "commit.gpgsign", "false")
        (self.repo / "README").write_text("fictional\n", encoding="utf-8")
        self.git("add", "README")
        self.git("commit", "-m", "Initial")
        self.git("push", "origin", "main")

    def git(self, *args, cwd=None):
        return subprocess.run(["git", *args], cwd=cwd or self.repo, check=True,
                              text=True, capture_output=True)

    def check_branch(self):
        env = os.environ | {"STATE_BRANCH": "iam-poc-state", "GITHUB_OUTPUT": str(self.output),
                            "GIT_TERMINAL_PROMPT": "0"}
        return subprocess.run(["bash", str(SCRIPT)], cwd=self.repo, env=env,
                              text=True, capture_output=True)

    def test_initial_pr_uses_temporary_seed(self):
        result = self.check_branch()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("temporary fictional seed", result.stdout)
        self.assertEqual(self.output.read_text(encoding="utf-8"), "exists=false\n")

    def test_existing_state_is_used(self):
        self.git("push", "origin", "HEAD:refs/heads/iam-poc-state")
        result = self.check_branch()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(self.output.read_text(encoding="utf-8"), "exists=true\n")

    def test_missing_state_after_installation_fails(self):
        workflow = self.repo / ".github/workflows/iam-poc.yml"
        workflow.parent.mkdir(parents=True)
        workflow.write_text("name: test\n", encoding="utf-8")
        self.git("add", ".github/workflows/iam-poc.yml")
        self.git("commit", "-m", "Install workflow")
        self.git("push", "origin", "main")
        result = self.check_branch()
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("state branch is missing", result.stderr)

    def test_remote_errors_fail_instead_of_using_seed(self):
        self.git("remote", "set-url", "origin", str(self.remote.parent / "missing.git"))
        result = self.check_branch()
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("Could not check the state branch", result.stderr)


if __name__ == "__main__":
    unittest.main()
