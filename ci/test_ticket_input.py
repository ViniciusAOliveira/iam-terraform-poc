import copy
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from ci.ticket_input import convert


ROOT = Path(__file__).resolve().parents[1]
FIXTURE = ROOT / "ci" / "tickets.json"


class TicketInputTests(unittest.TestCase):
    def setUp(self):
        self.tickets = json.loads(FIXTURE.read_text(encoding="utf-8"))

    def test_fixture_generates_ten_users_and_memberships(self):
        result = convert(self.tickets)
        self.assertEqual(len(result["ticket_users"]), 10)
        self.assertEqual(len(result["ticket_group_memberships"]), 10)
        user = result["ticket_users"]["recipient-user001"]
        self.assertEqual(user["upn"], "recipient-user001@example.invalid")
        self.assertEqual(result, convert(list(reversed(self.tickets))))

    def test_multiple_tickets_for_same_relationship_are_deduplicated(self):
        duplicate = copy.deepcopy(self.tickets[0])
        duplicate["ticket"] = "RITM999"
        result = convert([self.tickets[0], duplicate])
        self.assertEqual(len(result["ticket_group_memberships"]), 1)

    def test_rejects_invalid_tickets(self):
        for field, value in (
            ("ticket", "invalid"),
            ("recipient", "real-user"),
            ("request_type", "Remove"),
            ("validity_period", "One year"),
            ("selection_2", "Unknown"),
        ):
            with self.subTest(field=field):
                tickets = copy.deepcopy(self.tickets)
                tickets[0][field] = value
                with self.assertRaises(ValueError):
                    convert(tickets)
        with self.assertRaises(ValueError):
            convert([self.tickets[0], self.tickets[0]])
        with self.assertRaises(ValueError):
            convert([])

    def test_invalid_input_fails_without_writing_output(self):
        with tempfile.TemporaryDirectory() as directory:
            input_path = Path(directory) / "tickets.json"
            output_path = Path(directory) / "output.tfvars.json"
            input_path.write_text('[{"ticket":"RITM1","ticket":"RITM2"}]', encoding="utf-8")
            result = subprocess.run(
                [sys.executable, str(ROOT / "ci" / "ticket_input.py"),
                 "--tickets", str(input_path), "--output", str(output_path)],
                capture_output=True, text=True,
            )
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("Duplicate JSON field", result.stderr)
            self.assertFalse(output_path.exists())


if __name__ == "__main__":
    unittest.main()
