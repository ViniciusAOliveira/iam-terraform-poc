import importlib.util
import json
import tempfile
import unittest
from pathlib import Path


SPEC = importlib.util.spec_from_file_location("iam_snapshot", Path(__file__).with_name("iam_snapshot.py"))
snapshot = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(snapshot)


class SnapshotTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        base = Path(self.temp.name)
        self.snapshot = base / "snapshot"
        self.snapshot.mkdir()
        self.root = base / "source"
        self.simulator = base / "simulator"
        self.simulator.mkdir()
        (self.simulator / "state.json").write_text('{"fictional": true}\n', encoding="utf-8")

    def test_round_trip_and_missing_environment_state(self):
        dev = snapshot.paths(self.root, self.simulator)["dev"]
        dev.parent.mkdir(parents=True)
        dev.write_text('{"version": 4}\n', encoding="utf-8")
        snapshot.save(self.snapshot, self.root, self.simulator)
        manifest = json.loads((self.snapshot / "manifest.json").read_text(encoding="utf-8"))
        self.assertIsNone(manifest["files"]["terraform/prod.tfstate"])

        dev.unlink()
        (self.simulator / "state.json").unlink()
        snapshot.restore(self.snapshot, self.root, self.simulator)
        self.assertEqual(dev.read_text(encoding="utf-8"), '{"version": 4}\n')
        self.assertEqual((self.simulator / "state.json").read_text(encoding="utf-8"),
                         '{"fictional": true}\n')

    def test_corruption_and_overwrite_are_rejected(self):
        snapshot.save(self.snapshot, self.root, self.simulator)
        with self.assertRaisesRegex(ValueError, "overwrite"):
            snapshot.restore(self.snapshot, self.root, self.simulator)
        (self.snapshot / "simulator" / "state.json").write_text("changed", encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "modified"):
            snapshot.read_manifest(self.snapshot)

    def test_existing_terraform_state_cannot_disappear(self):
        dev = snapshot.paths(self.root, self.simulator)["dev"]
        dev.parent.mkdir(parents=True)
        dev.write_text("state", encoding="utf-8")
        snapshot.save(self.snapshot, self.root, self.simulator)
        dev.unlink()
        with self.assertRaisesRegex(ValueError, "Previously saved state is missing"):
            snapshot.save(self.snapshot, self.root, self.simulator)


if __name__ == "__main__":
    unittest.main()
