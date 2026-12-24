"""Exercise the same scheduler entry point that managers use."""

import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]


class ScheduleTests(unittest.TestCase):
    def setUp(self):
        self.queue = json.loads((ROOT / "examples/queue.json").read_text(encoding="utf-8"))
        self.export, self.empty, self.round_trip = self.queue["items"]

    def invoke(self, snapshot):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "queue.json"
            path.write_text(snapshot, encoding="utf-8")
            result = subprocess.run(
                [sys.executable, str(ROOT / "schedule.py"), str(path)],
                text=True, capture_output=True, cwd=folder,
            )
            self.assertEqual(path.read_text(encoding="utf-8"), snapshot)
            return result

    def wave(self):
        result = self.invoke(json.dumps(self.queue))
        self.assertEqual(result.returncode, 0, result.stderr)
        return result.stdout.splitlines()

    def reject(self, snapshot):
        result = self.invoke(snapshot)
        self.assertEqual(result.returncode, 2, result.stderr)
        self.assertEqual(result.stdout, "")
        self.assertNotIn("Traceback", result.stderr)

    def test_expense_example(self):
        self.assertEqual(self.wave(), [
            "START export", "START empty-list", "WAIT round-trip (needs export)",
        ])
        self.export["state"] = "landed"
        self.empty["state"] = "active"
        self.assertEqual(self.wave(), ["LANDED export", "ACTIVE empty-list", "START round-trip"])

    def test_all_dependencies_needed(self):
        self.export["state"] = "landed"
        self.empty["state"] = "held"
        self.round_trip["needs"].append("empty-list")
        self.assertEqual(self.wave(), [
            "LANDED export", "WAIT empty-list (on hold)", "WAIT round-trip (needs empty-list)",
        ])

    def test_active_session_reserves_first_even_when_listed_last(self):
        self.queue["capacity"] = 1
        self.empty["state"] = "active"
        self.assertEqual(self.wave()[0], "WAIT export (capacity)")
        self.empty["paths"] = ["src/export/csv.py"]
        self.assertEqual(self.wave()[0], "WAIT export (empty-list reserves src/export/csv.py)")

    def test_paths_overlap_by_component(self):
        for path in ("src/export", "src", "SRC/export/nested/file", "."):
            with self.subTest(path=path):
                self.empty["paths"] = [path]
                self.assertEqual(self.wave()[1], "WAIT empty-list (export reserves src/export)")
        self.empty["paths"] = ["src/exporter"]
        self.assertEqual(self.wave()[1], "START empty-list")

    def test_conflict_on_contract_without_dependency(self):
        self.round_trip["needs"] = []
        self.queue["capacity"] = 3
        self.assertEqual(self.wave()[2], "WAIT round-trip (export reserves contract:expense-csv)")

    def test_invalid_snapshots_produce_no_recommendations(self):
        baseline = json.dumps(self.queue)
        for raw in ("{", "[]", '{"capacity": 3,' + baseline[1:]):
            self.reject(raw)
        for capacity in (0, True, 1.5, "2"):
            self.reject(json.dumps(dict(self.queue, capacity=capacity)))
        for change in (
            {"id": "empty-list"}, {"state": "done"}, {"needs": ["missing"]},
            {"needs": ["round-trip"]}, {"needs": ["export"]}, {"paths": [], "resources": []},
            {"resources": [""]}, {"needs": None}, {"extra": "unknown"},
            *({"paths": [p]} for p in ("", "/", "..", "./src", "src/*", "a/../b", "a\\b")),
        ):
            with self.subTest(change=change):
                rows = [dict(self.export, **change), self.empty, self.round_trip]
                self.reject(json.dumps(dict(self.queue, items=rows)))

    def test_contradictory_state(self):
        self.round_trip["state"] = "active"
        self.reject(json.dumps(self.queue))
        self.round_trip["state"] = "queued"
        self.export["state"] = self.empty["state"] = "active"
        self.queue["capacity"] = 1
        self.reject(json.dumps(self.queue))
        self.queue["capacity"] = 2
        self.empty["resources"] = self.export["resources"]
        self.reject(json.dumps(self.queue))


if __name__ == "__main__":
    unittest.main()
