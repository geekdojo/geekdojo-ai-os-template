"""Exercise release staging and publication checks entirely in a disposable directory."""

from contextlib import redirect_stdout, redirect_stderr
from datetime import date
from io import StringIO
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import calver


class CalVerTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name).resolve()
        self.version = "2028.02.9"
        (self.root / "VERSION").write_text(self.version + "\n", encoding="utf-8")
        for name in calver.MANIFESTS:
            path = self.root / name
            path.parent.mkdir(parents=True)
            path.write_text('{"name":"example","version":"2028.2.9","custom":true}', encoding="utf-8")
        self.folder = self.root / "releases" / self.version
        self.folder.mkdir(parents=True)
        self.notes = self.folder / calver.NOTES
        self.guide = self.folder / calver.GUIDE
        self.notes.write_text(f"# Release {self.version}\n\nUpdates the board viewer.\n\n"
                              f"[Upgrade]({calver.guide_url(self.version)})\n", encoding="utf-8")
        self.guide.write_text(f"# Upgrade {self.version}\n\n## Upgrade\n\nPreserve the team board.\n\n"
                              "## Verify\n\nRun the tests.\n\n## Rollback\n\nRestore the prior revision.\n",
                              encoding="utf-8")

    def snapshot(self):
        return {p.relative_to(self.root): p.read_bytes() for p in self.root.rglob("*") if p.is_file()}

    def test_months_zero_based_micro_and_numeric_comparison(self):
        self.assertEqual(calver.parse(self.version), (2028, 2, 9))
        self.assertGreater(calver.parse("2028.02.10"), calver.parse(self.version))
        self.assertEqual(calver.parse("2028.01.0"), (2028, 1, 0))
        self.assertEqual(calver.plugin_version("2028.01.0"), "2028.1.0")
        self.assertEqual(calver.plugin_version("2028.12.10"), "2028.12.10")
        for invalid in (None, 5, "2026.12.26.1", "2028.13.1", "2028.00.1", "2028.01.-1",
                        "2028.1.1", "2028.01.01", "v2028.01.1", "2028.01.1\n", "0000.01.0",
                        "2028.01.1-preview", "2028.01.1/../example", "2028.01.١"):
            with self.subTest(invalid=invalid), self.assertRaises(ValueError):
                calver.parse(invalid)

    def test_month_rollover_and_same_month_staging(self):
        self.assertEqual(calver.next_version("2026.12.0", date(2026, 12, 31)), "2026.12.1")
        self.assertEqual(calver.next_version("2026.12.12", date(2027, 1, 1)), "2027.01.0")
        self.assertEqual(calver.next_version("2026.11.5", date(2027, 2, 1)), "2027.02.0")
        for month in ("2026-00", "2026-01-01", "2026-13", "2026-1", "202612"):
            with self.subTest(month=month), redirect_stderr(StringIO()), self.assertRaises(SystemExit):
                calver.main(["stage", month])

    def test_ship_the_next_micro_any_day_of_its_utc_month(self):
        day = date(2028, 2, 29)
        first = "2028.02.0"
        for when in (date(2028, 2, 1), day):
            calver.release_check(first, first, when, [])
            calver.release_check(first, first, when, ["2027.12.11"])
            calver.release_check(self.version, self.version, when, ["2028.02.8", "2027.12.11", first])
        calver.release_check("2028.02.11", "2028.02.11", day, ["2028.02.10", self.version])
        for approved, when, published in (("2028.02.1", day, []), (self.version, date(2028, 3, 1), ["2028.02.8"]),
                                          (self.version, day, [self.version]), (self.version, day, ["2028.02.10"]),
                                          (self.version, day, ["invalid"]), (self.version, day, {}),
                                          (self.version, day, []), (self.version, day, ["2028.02.7"])):
            with self.subTest(published=published), self.assertRaises(ValueError):
                calver.release_check(self.version, approved, when, published)

    def test_stage_updates_both_manifests_and_preserves_previous_release(self):
        self.assertEqual(calver.check(self.root), self.version)
        self.assertEqual(calver.next_version(self.version, date(2028, 3, 1)), "2028.03.0")
        before = self.snapshot()
        with patch.object(calver, "ROOT", self.root), redirect_stdout(StringIO()):
            calver.main(["stage", "2028-02"])
        current = calver.current(self.root)
        self.assertEqual(current, "2028.02.10")
        for name in calver.MANIFESTS:
            data = json.loads((self.root / name).read_text(encoding="utf-8"))
            self.assertEqual(data, {"name": "example", "version": "2028.2.10", "custom": True})
        for name in (self.notes, self.guide):
            self.assertEqual(name.read_bytes(), before[name.relative_to(self.root)])
        with self.assertRaisesRegex(ValueError, "finish"):
            calver.check(self.root)
        for name in (calver.NOTES, calver.GUIDE):
            doc = self.root / "releases" / current / name
            text = doc.read_text(encoding="utf-8")
            self.assertIn("{{FILL}}", text)
            if name == calver.NOTES:
                self.assertIn("https://github.com/sponsors/geekdojo", text)
            doc.write_text(text.replace("{{FILL}}", "Approved."), encoding="utf-8")
        with patch.object(calver, "ROOT", self.root), redirect_stdout(StringIO()):
            calver.main(["check"])

    def test_refuses_existing_directory_older_month_and_redirected_files_before_writing(self):
        existing = self.root / "releases/2028.03.0"
        existing.mkdir()
        (existing / calver.NOTES).write_text("Keep these notes.", encoding="utf-8")
        before = self.snapshot()
        for day in (date(2028, 3, 1), date(2028, 1, 31)):
            with self.assertRaises(ValueError):
                calver.stage(self.root, day)
        self.assertEqual(before, self.snapshot())
        target = self.root / "other"
        self.guide.rename(target)
        self.guide.symlink_to(target)
        with self.assertRaisesRegex(ValueError, "redirected"):
            calver.stage(self.root, date(2028, 3, 2))

    def test_metadata_drift_and_unsupported_drafts_fail_verification(self):
        for path, old, new in (
                (self.root / "VERSION", self.version, self.version + "\nother"),
                (self.root / calver.MANIFESTS[0], "2028.2.9", "0.2.0"),
                (self.root / calver.MANIFESTS[1], "2028.2.9", "2028.2.8"),
                (self.notes, calver.guide_url(self.version), "other"),
                (self.notes, "Updates the board viewer.", "{{FILL}}"),
                (self.guide, "## Upgrade", "## Other"),
                (self.guide, "Run the tests.", ""),
                (self.guide, "Restore the prior revision.", "TODO")):
            original = path.read_text(encoding="utf-8")
            path.write_text(original.replace(old, new), encoding="utf-8")
            with self.subTest(path=path, old=old), self.assertRaises(ValueError):
                calver.check(self.root)
            path.write_text(original, encoding="utf-8")
        self.guide.unlink()
        with patch.object(calver, "ROOT", self.root), redirect_stderr(StringIO()), self.assertRaises(SystemExit):
            calver.main(["check"])


if __name__ == "__main__":
    unittest.main()
