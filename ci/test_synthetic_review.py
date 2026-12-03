import copy
import unittest

from ci.verify_synthetic_review import verify


class SyntheticReviewTests(unittest.TestCase):
    def setUp(self):
        self.args = {
            "actor": "reviewer",
            "reviewers": ["Reviewer"],
            "run_id": "123",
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
        for field, value in (("actor", "other"), ("run_id", "123\nother")):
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


if __name__ == "__main__":
    unittest.main()
