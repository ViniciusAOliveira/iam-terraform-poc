import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

from ci.manual_approval import approved, main, wait_for_approval


def comment(login, body, user_type="User"):
    return {"user": {"login": login, "type": user_type}, "body": body}


class ManualApprovalTests(unittest.TestCase):
    def test_only_exact_ticket_from_owner_approves(self):
        self.assertTrue(approved([comment("Owner", "JIRA-00001\n")], "owner", "JIRA-00001"))
        for value in (
            comment("other", "JIRA-00001"),
            comment("owner", "JIRA-00002"),
            comment("owner", "approve JIRA-00001"),
            comment("owner", "JIRA-00001", "Bot"),
        ):
            with self.subTest(comment=value):
                self.assertFalse(approved([value], "owner", "JIRA-00001"))

    def test_wait_checks_all_comment_pages(self):
        github = Mock()
        github.request.side_effect = [
            {"state": "open"},
            [comment("other", "JIRA-00001")] * 100,
            [comment("owner", "JIRA-00001")],
        ]
        wait_for_approval(github, 42, "owner", "JIRA-00001")
        self.assertIn("page=2", github.request.call_args.args[1])

    def test_closed_issue_and_timeout_do_not_approve(self):
        github = Mock()
        github.request.return_value = {"state": "closed"}
        with self.assertRaises(RuntimeError):
            wait_for_approval(github, 42, "owner", "JIRA-00001")
        with patch("ci.manual_approval.time.monotonic", side_effect=[0, 3600]):
            with self.assertRaises(TimeoutError):
                wait_for_approval(github, 42, "owner", "JIRA-00001")

    def test_request_waits_for_owner_then_closes_issue(self):
        with tempfile.TemporaryDirectory() as directory:
            summary = Path(directory) / "summary"
            env = {
                "GITHUB_API_URL": "https://api.example.invalid",
                "GITHUB_SERVER_URL": "https://example.invalid",
                "GITHUB_REPOSITORY": "owner/repo",
                "GITHUB_REPOSITORY_OWNER": "owner",
                "GITHUB_RUN_ID": "123",
                "GITHUB_RUN_ATTEMPT": "1",
                "GITHUB_STEP_SUMMARY": str(summary),
                "GH_TOKEN": "synthetic-token",
                "TICKET_NUMBER": "JIRA-00001",
            }
            github = Mock()
            github.request.side_effect = [
                {"number": 42, "html_url": "https://example.invalid/issue/42"},
                {"state": "open"},
                [comment("owner", "JIRA-00001")],
                {"state": "closed"},
            ]
            with patch.dict(os.environ, env), patch("ci.manual_approval.GitHub", return_value=github):
                main()
            self.assertIn("https://example.invalid/issue/42", summary.read_text(encoding="utf-8"))
            self.assertEqual(github.request.call_args.args, ("PATCH", "/issues/42", {"state": "closed"}))
