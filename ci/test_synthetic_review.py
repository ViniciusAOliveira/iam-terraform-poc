import copy
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from ci.verify_synthetic_review import main, verify


class SyntheticReviewTests(unittest.TestCase):
    def setUp(self):
        self.args = {
            "actor": "reviewer",
            "reviewers": ["Reviewer"],
            "run_id": "123",
            "attempt": "1",
            "repository": "owner/repo",
            "branch": "lab",
            "sha": "commit",
            "workflow_id": 1,
            "run": {
                "id": 123,
                "workflow_id": 1,
                "path": ".github/workflows/iam-poc.yml",
                "event": "workflow_dispatch",
                "status": "completed",
                "conclusion": "success",
                "run_attempt": 1,
                "head_repository": {"full_name": "owner/repo"},
                "head_branch": "lab",
                "head_sha": "commit",
            },
            "jobs": [{"name": "plan", "conclusion": "success"}],
            "artifacts": [{"name": "synthetic-plan-123-1", "expired": False}],
        }

    def test_allowed_reviewer_can_select_successful_plan(self):
        self.assertEqual(verify(**self.args), "synthetic-plan-123-1")

    def test_rejects_unlisted_reviewers_and_invalid_ids(self):
        for field, value in (("actor", "other"), ("run_id", "123\nother"), ("attempt", "0")):
            with self.subTest(field=field), self.assertRaises(ValueError):
                verify(**(self.args | {field: value}))

    def test_rejects_untrusted_or_changed_run(self):
        for field, value in (
            ("head_sha", "different"), ("head_branch", "other"),
            ("workflow_id", 2), ("event", "pull_request"),
            ("conclusion", "failure"), ("run_attempt", 2),
        ):
            args = copy.deepcopy(self.args)
            args["run"][field] = value
            with self.subTest(field=field), self.assertRaises(ValueError):
                verify(**args)

    def test_requires_successful_plan_and_unexpired_artifact(self):
        for field, value in (
            ("jobs", [{"name": "plan", "conclusion": "skipped"}]),
            ("artifacts", [{"name": "synthetic-plan-123-1", "expired": True}]),
        ):
            with self.subTest(field=field), self.assertRaises(ValueError):
                verify(**(self.args | {field: value}))

    def test_selected_attempt_must_match_its_artifact(self):
        args = copy.deepcopy(self.args)
        args["attempt"] = "2"
        args["run"]["run_attempt"] = 2
        with self.assertRaises(ValueError):
            verify(**args)
        args["artifacts"] = [{"name": "synthetic-plan-123-2", "expired": False}]
        self.assertEqual(verify(**args), "synthetic-plan-123-2")

    def test_main_fetches_the_selected_attempt_not_the_latest_run(self):
        prefix = "repos/owner/repo/actions"
        responses = {
            f"{prefix}/workflows/iam-poc.yml": {"id": 1},
            f"{prefix}/runs/123/attempts/1": self.args["run"],
            f"{prefix}/runs/123/attempts/1/jobs?per_page=100": {"jobs": self.args["jobs"]},
            f"{prefix}/runs/123/artifacts?per_page=100": {"artifacts": self.args["artifacts"]},
        }
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "output"
            env = {
                "PLAN_RUN_ID": "123",
                "PLAN_ATTEMPT": "1",
                "GITHUB_RUN_ATTEMPT": "1",
                "GITHUB_ACTOR": "ViniciusAOliveira",
                "GITHUB_REPOSITORY": "owner/repo",
                "GITHUB_REF_NAME": "lab",
                "GITHUB_SHA": "commit",
                "GITHUB_OUTPUT": str(output),
            }
            with patch.dict(os.environ, env), patch("ci.verify_synthetic_review.api", side_effect=responses.__getitem__):
                main()
            self.assertIn("artifact=synthetic-plan-123-1\n", output.read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
