import unittest

from verify_approval import approved


class ApprovalTests(unittest.TestCase):
    def setUp(self):
        self.pull = {
            "merged_at": "2026-01-01",
            "merge_commit_sha": "merged",
            "base": {"ref": "main"},
            "head": {"sha": "head"},
        }
        self.review = {"user": {"id": 1}, "state": "APPROVED", "commit_id": "head"}

    def test_approved_current_head(self):
        self.assertTrue(approved(self.pull, [self.review], "merged"))

    def test_stale_or_withdrawn_approval_is_rejected(self):
        stale = self.review | {"commit_id": "old"}
        self.assertFalse(approved(self.pull, [stale], "merged"))
        changes = self.review | {"state": "CHANGES_REQUESTED"}
        self.assertFalse(approved(self.pull, [self.review, changes], "merged"))

    def test_unmerged_or_unrelated_pr_is_rejected(self):
        self.assertFalse(approved(self.pull | {"merged_at": None}, [self.review], "merged"))
        self.assertFalse(approved(self.pull, [self.review], "another"))


if __name__ == "__main__":
    unittest.main()
