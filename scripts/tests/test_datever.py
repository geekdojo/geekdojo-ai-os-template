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
import datever


class DateVerTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name).resolve()
        self.version = "2028.02.29.9"
        (self.root / "VERSION").write_text(self.version + "\n", encoding="utf-8")
        for name in datever.MANIFESTS:
            path = self.root / name
            path.parent.mkdir(parents=True)
            path.write_text('{"name":"example","version":"20280229.9.0","custom":true}', encoding="utf-8")
        self.folder = self.root / "releases" / self.version
        self.folder.mkdir(parents=True)
        self.notes = self.folder / datever.NOTES
        self.guide = self.folder / datever.GUIDE
        self.notes.write_text(f"# Release {self.version}\n\nUpdates the board viewer.\n\n"
                              f"[Upgrade]({datever.guide_url(self.version)})\n", encoding="utf-8")
        self.guide.write_text(f"# Upgrade {self.version}\n\n## Upgrade\n\nPreserve the team board.\n\n"
                              "## Verify\n\nRun the tests.\n\n## Rollback\n\nRestore the prior revision.\n",
                              encoding="utf-8")

    def snapshot(self):
        return {p.relative_to(self.root): p.read_bytes() for p in self.root.rglob("*") if p.is_file()}

    def test_real_dates_positive_sequences_and_numeric_comparison(self):
        self.assertEqual(datever.parse(self.version), (2028, 2, 29, 9))
        self.assertGreater(datever.parse("2028.02.29.10"), datever.parse(self.version))
        self.assertEqual(datever.plugin_version("2028.01.02.3"), "20280102.3.0")
        for invalid in (None, 5, "2027.02.29.1", "2028.13.01.1", "2028.00.01.1", "2028.01.00.1",
                        "2028.1.1.1", "2028.01.01.0", "2028.01.01.01", "v2028.01.01.1", "2028.01.01.1\n",
                        "2028.01.01.1-preview", "2028.01.01.1/../example", "2028.01.01.١"):
            with self.subTest(invalid=invalid), self.assertRaises(ValueError):
                datever.parse(invalid)

    def test_only_approved_new_version_on_its_utc_day_can_ship(self):
        day = date(2028, 2, 29)
        datever.release_check(self.version, self.version, day, [])
        datever.release_check(self.version, self.version, day, ["2027.12.31.11", "2028.02.29.8"])
        for approved, when, published in (("2028.02.29.1", day, []), (self.version, date(2028, 3, 1), []),
                                          (self.version, day, [self.version]), (self.version, day, ["2028.02.29.10"]),
                                          (self.version, day, ["invalid"]), (self.version, day, {})):
            with self.subTest(published=published), self.assertRaises(ValueError):
                datever.release_check(self.version, approved, when, published)

    def test_stage_updates_both_manifests_and_preserves_previous_release(self):
        self.assertEqual(datever.check(self.root), self.version)
        self.assertEqual(datever.next_version(self.version, date(2028, 3, 1)), "2028.03.01.1")
        before = self.snapshot()
        with patch.object(datever, "ROOT", self.root), redirect_stdout(StringIO()):
            datever.main(["stage", "2028-02-29"])
        current = datever.current(self.root)
        self.assertEqual(current, "2028.02.29.10")
        for name in datever.MANIFESTS:
            data = json.loads((self.root / name).read_text(encoding="utf-8"))
            self.assertEqual(data, {"name": "example", "version": "20280229.10.0", "custom": True})
        for name in (self.notes, self.guide):
            self.assertEqual(name.read_bytes(), before[name.relative_to(self.root)])
        with self.assertRaisesRegex(ValueError, "finish"):
            datever.check(self.root)
        for name in (datever.NOTES, datever.GUIDE):
            doc = self.root / "releases" / current / name
            text = doc.read_text(encoding="utf-8")
            self.assertIn("{{FILL}}", text)
            if name == datever.NOTES:
                self.assertIn("https://github.com/sponsors/geekdojo", text)
            doc.write_text(text.replace("{{FILL}}", "Approved."), encoding="utf-8")
        with patch.object(datever, "ROOT", self.root), redirect_stdout(StringIO()):
            datever.main(["check"])

    def test_refuses_existing_directory_older_date_and_redirected_files_before_writing(self):
        existing = self.root / "releases/2028.03.01.1"
        existing.mkdir()
        (existing / datever.NOTES).write_text("Keep these notes.", encoding="utf-8")
        before = self.snapshot()
        for day in (date(2028, 3, 1), date(2028, 2, 28)):
            with self.assertRaises(ValueError):
                datever.stage(self.root, day)
        self.assertEqual(before, self.snapshot())
        target = self.root / "other"
        self.guide.rename(target)
        self.guide.symlink_to(target)
        with self.assertRaisesRegex(ValueError, "redirected"):
            datever.stage(self.root, date(2028, 3, 2))

    def test_metadata_drift_and_unsupported_drafts_fail_verification(self):
        for path, old, new in (
                (self.root / "VERSION", self.version, self.version + "\nother"),
                (self.root / datever.MANIFESTS[0], "20280229.9.0", "0.2.0"),
                (self.root / datever.MANIFESTS[1], "20280229.9.0", "20280229.8.0"),
                (self.notes, datever.guide_url(self.version), "other"),
                (self.notes, "Updates the board viewer.", "{{FILL}}"),
                (self.guide, "## Upgrade", "## Other"),
                (self.guide, "Run the tests.", ""),
                (self.guide, "Restore the prior revision.", "TODO")):
            original = path.read_text(encoding="utf-8")
            path.write_text(original.replace(old, new), encoding="utf-8")
            with self.subTest(path=path, old=old), self.assertRaises(ValueError):
                datever.check(self.root)
            path.write_text(original, encoding="utf-8")
        self.guide.unlink()
        with patch.object(datever, "ROOT", self.root), redirect_stderr(StringIO()), self.assertRaises(SystemExit):
            datever.main(["check"])


if __name__ == "__main__":
    unittest.main()
