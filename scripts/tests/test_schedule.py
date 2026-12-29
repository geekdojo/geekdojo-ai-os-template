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
        return result.stderr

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

    def test_paths_are_literal_names_without_route_or_pattern_matching(self):
        self.export["paths"] = [
            "app/api/customers/[id]/route.ts", "app/(docs)/[[...slug]]/page.tsx",
            "routes/$customerId/+page.svelte", "src/{id:int}/index.cs",
            "ui/@tools/検索 結果.vue", "fixtures/[ab].txt",
        ]
        self.empty["paths"] = ["app/api/customers/42/route.ts", "fixtures/a.txt"]
        self.assertEqual(self.wave()[:2], ["START export", "START empty-list"])
        self.empty["paths"] = ["app/api/customers/[id]/route.ts"]
        self.assertEqual(self.wave()[1], "WAIT empty-list (export reserves app/api/customers/[id]/route.ts)")

    def test_directory_conflicts_keep_the_original_spelling(self):
        self.export["paths"] = ["Views/Café/[ID]"]
        self.empty["paths"] = ["views/cafe\u0301/[id]/Details.cshtml"]
        self.assertEqual(self.wave()[1], "WAIT empty-list (export reserves Views/Café/[ID])")
        self.empty["paths"] = ["views/café/[id]-other"]
        self.assertEqual(self.wave()[1], "START empty-list")

    def test_invalid_path_identifies_item_and_offending_value_without_partial_starts(self):
        for value in ("C:/src/thing", "D:relative", "/customers/{id}", "app/[id]/../secret",
                      "src\\file", "src/./file", "src//file", "src/", "path\nSTART fake",
                      "app/*/page.ts", "data/?.json", "src/\0file"):
            with self.subTest(value=value):
                self.empty["paths"] = ["app/[id]", value]
                message = self.reject(json.dumps(self.queue))
                self.assertIn(f"empty-list: invalid path {value!r}", message)
        self.empty["paths"] = ["app/[id]", "app/[id]"]
        self.assertIn("empty-list: repeated path 'app/[id]'", self.reject(json.dumps(self.queue)))
        self.empty["paths"] = [{"note": "private"}]
        message = self.reject(json.dumps(self.queue))
        self.assertIn("empty-list: path at index 0 must be a string", message)
        self.assertNotIn("private", message)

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
