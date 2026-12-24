"""Exercise the template's two opt-in checks without enabling hosted workflows."""
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

BUNDLE = Path(__file__).resolve().parents[1]


class RecipeTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.knowledge = self.root / ".ai-os/knowledge"
        self.decisions = self.knowledge / "decisions"
        self.decisions.mkdir(parents=True)
        self.index = self.knowledge / "index.md"
        self.index.write_text(
            "## Decisions\n[Blank](decisions/template.md)\n## Backlog\n## Maintenance\n",
            encoding="utf-8",
        )
        (self.decisions / "template.md").write_text("# A decision\n", encoding="utf-8")
        self.exercise = self.root / ".ai-os/examples/expense.py"
        self.exercise.parent.mkdir()
        shutil.copyfile(BUNDLE / "examples/expense.py", self.exercise)

    def check(self, name, success, message):
        result = subprocess.run(
            [sys.executable, "-IB", BUNDLE / "recipes" / (name + ".py")],
            cwd=self.root, capture_output=True, text=True, timeout=30,
        )
        self.assertEqual(result.returncode, 0 if success else 1, result)
        self.assertIn(message, result.stdout if success else result.stderr)

    def test_decision_added_linked_then_removed(self):
        self.check("decisions", True, "Matched 1 decision")
        extra = self.decisions / "0001-date.md"
        extra.write_text("Use purchase date.", encoding="utf-8")
        self.check("decisions", False, "unlisted decisions ['0001-date.md']")
        with self.index.open("a", encoding="utf-8") as out:
            out.write("[Purchase date](decisions/0001-date.md)\n")
        self.check("decisions", True, "Matched 2 decision")
        extra.unlink()
        self.check("decisions", False, "Broken decision links ['0001-date.md']")

    def test_empty_record_and_missing_heading(self):
        self.index.write_text("## Decisions\n", encoding="utf-8")
        self.check("decisions", False, "Restore the Backlog heading")
        (self.decisions / "template.md").write_text("  ", encoding="utf-8")
        self.check("decisions", False, "Invalid or empty decision")

    def test_example_round_trip(self):
        self.check("regression", True, "Caught the split merchant")

    def test_missing_test_false_success_and_unrelated_failure(self):
        for program in ("", "print('PASS')", "raise SystemExit('bad configuration')"):
            with self.subTest(program=program):
                self.exercise.write_text(program, encoding="utf-8")
                self.check("regression", False, "must fail on the split merchant")

    def test_detects_successful_but_lossy_export(self):
        original = self.exercise.read_text(encoding="utf-8")
        for old, new in [("Market, East", "Market East"), ("Two\nLines", "Two\rLines"),
                         ("Two\nLines", "Two\r\nLines")]:
            with self.subTest(new=new):
                # Leave the broken case intact. Corrupt only the corrected CSV on output.
                changed = original.replace(
                    'print(data, end="")',
                    f'print(data if "--broken" in sys.argv else data.replace({old!r}, {new!r}), end="")',
                )
                self.assertNotEqual(original, changed)
                self.exercise.write_text(changed, encoding="utf-8")
                self.check("regression", False, "lost or changed a value")
