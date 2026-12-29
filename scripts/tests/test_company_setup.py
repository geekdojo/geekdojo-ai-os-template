"""Creating a company plugin must leave existing skills and other catalog entries alone."""

from contextlib import redirect_stderr, redirect_stdout
from io import StringIO
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import company_plugin as company
import company_setup as setup


class CompanySetupTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        base = Path(temp.name).resolve()
        self.root = base / "team"
        self.name = "dispatch-team"
        self.private = self.root / "plugins" / self.name
        self.core = self.root / "plugins" / company.PLUGIN
        self.core.mkdir(parents=True)
        (self.core / "README.md").write_text("Keep this core file.\n")
        (self.root / ".ai-os").mkdir()
        for rel, source in company.CATALOGS.values():
            path = self.root / rel
            path.parent.mkdir(parents=True)
            path.write_bytes(setup.encoded({
                "name": company.PLUGIN + "-marketplace",
                "plugins": [{"name": company.PLUGIN, "source": source},
                            {"name": "other", "source": "./plugins/other"}],
            }))
        self.draft = base / "shift-handoff.md"
        self.draft.write_text("---\nname: shift-handoff\ndescription: Draft shift notes.\n---\nReturn open deliveries.\n")

    def snapshot(self):
        return {p.relative_to(self.root): p.read_bytes() for p in self.root.rglob("*") if p.is_file()}

    def plan(self):
        return setup.plan(self.root, self.name, "Dispatch", self.draft)

    def test_adding_a_plugin_keeps_the_verified_team_identity(self):
        company.identify(self.root, 845, apply=True)
        files, originals = self.plan()
        setup.apply(self.root, self.name, files, originals)
        self.assertEqual(company.marketplace(self.root), "ai-os-845")
        self.assertEqual(company.validate(self.root)["name"], self.name)

    def test_preview_then_create_only_the_reviewed_plugin(self):
        before = self.snapshot()
        args = [self.name, "--author", "Dispatch", "--skill", str(self.draft)]
        with (patch.object(setup, "ROOT", self.root), patch.object(Path, "cwd", return_value=self.root),
              redirect_stdout(StringIO()) as out):
            self.assertEqual(setup.main(args), 0)
            self.assertIn(str(self.root), out.getvalue())
            self.assertEqual(self.snapshot(), before)
            self.assertIn("Preview only", out.getvalue())
            self.assertEqual(setup.main(args + ["--apply"]), 0)
        self.assertEqual(company.validate(self.root),
                         {"name": self.name, "version": "0.1.0", "skills": ["shift-handoff"]})
        after = self.snapshot()
        self.assertEqual(len(after) - len(before), 4)
        self.assertEqual((self.private / "skills/shift-handoff/SKILL.md").read_bytes(), self.draft.read_bytes())
        self.assertEqual((self.core / "README.md").read_text(), "Keep this core file.\n")
        for rel, _ in company.CATALOGS.values():
            self.assertEqual(json.loads(after[Path(rel)])["plugins"][:-1], json.loads(before[Path(rel)])["plugins"])
        with self.assertRaises(ValueError):
            self.plan()
        self.assertEqual(after, self.snapshot())

    def test_refuse_another_checkouts_script_even_with_apply(self):
        before = self.snapshot()
        args = [self.name, "--author", "Dispatch", "--skill", str(self.draft), "--apply"]
        with patch.object(setup, "ROOT", self.root), redirect_stderr(StringIO()) as err:
            self.assertEqual(setup.main(args), 1)
            self.assertIn("team AI OS root", err.getvalue())
        self.assertEqual(before, self.snapshot())

    def test_invalid_inputs_leave_no_files(self):
        before = self.snapshot()
        for slug in ("../elsewhere", "bad_name", company.PLUGIN, "os-setup", company.PLUGIN + "-marketplace"):
            with self.subTest(slug=slug), self.assertRaises(ValueError):
                setup.plan(self.root, slug, "Dispatch", self.draft)
        for name in ("os-view", "other"):
            path = self.draft.with_name(name + ".md")
            path.write_bytes(self.draft.read_bytes())
            with self.assertRaises(ValueError):
                setup.plan(self.root, self.name, "Dispatch", path)
        self.draft.write_text(self.draft.read_text().split("Return")[0])
        with self.assertRaises(ValueError):
            self.plan()
        self.assertEqual(before, self.snapshot())

    def test_refuse_existing_directories_aliases_and_redirects(self):
        self.private.symlink_to(self.core, target_is_directory=True)
        with self.assertRaises(ValueError):
            self.plan()
        self.private.unlink()
        self.private.mkdir()
        with self.assertRaises(ValueError):
            self.plan()
        self.private.rmdir()
        path = self.root / company.CATALOGS["claude"][0]
        catalog = json.loads(path.read_bytes())
        catalog["plugins"][1]["source"] = "./plugins/dispatch-team/"
        path.write_bytes(setup.encoded(catalog))
        with self.assertRaises(ValueError):
            self.plan()

    def test_preserve_concurrent_changes(self):
        files, originals = self.plan()
        path = self.root / company.CATALOGS["codex"][0]
        path.write_bytes(path.read_bytes() + b"\n")
        before = self.snapshot()
        with self.assertRaisesRegex(ValueError, "catalog changed"):
            setup.apply(self.root, self.name, files, originals)
        self.assertEqual(before, self.snapshot())
        self.assertFalse(self.private.exists())

    def test_failed_final_check_rolls_back_both_catalogs_and_created_files(self):
        files, originals = self.plan()
        before = self.snapshot()
        with patch.object(company, "validate", side_effect=ValueError("failed")), self.assertRaises(ValueError):
            setup.apply(self.root, self.name, files, originals)
        self.assertEqual(before, self.snapshot())
        self.assertFalse(self.private.exists())
