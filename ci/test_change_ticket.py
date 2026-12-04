import unittest

from ci.change_ticket import extract


class ChangeTicketTests(unittest.TestCase):
    def test_extracts_ticket_from_commit_or_merge_message(self):
        self.assertEqual(extract("JIRA-00001 Add access"), "JIRA-00001")
        self.assertEqual(extract("Merge pull request #4\n\nJIRA-00001 Add access"), "JIRA-00001")
        self.assertEqual(extract("JIRA-00001\n\nRefs JIRA-00001"), "JIRA-00001")

    def test_rejects_missing_or_ambiguous_tickets(self):
        for message in ("Add access", "jira-123", "JIRA-1 and JIRA-2", "prefixJIRA-1"):
            with self.subTest(message=message):
                with self.assertRaises(ValueError):
                    extract(message)
