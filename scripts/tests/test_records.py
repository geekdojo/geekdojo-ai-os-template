"""Offline checks for the private records locator. No real GitHub or repository operations."""

from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import records
import states

URL = "https://github.com/example/tracker/issues/12"
SHA = "a" * 40
BRIEF = """- **Issue tracker** — Example/Tracker
- **Source** — https://github.com/example/app (main)
- **Issue repository** — second/tracker
"""
FIELD = "- **Development records** — Example/Records\n"


class RecordsTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        base = Path(tmp.name).resolve()
        self.clone = base / "records"
        (self.clone / ".git").mkdir(parents=True)
        self.issue = self.clone / "example/tracker/12"
        self.team = base / "os"
        os_dir = self.team / ".ai-os"
        os_dir.mkdir(parents=True)
        self.brief = self.team / "products/demo.md"
        self.brief.parent.mkdir(parents=True)
        (os_dir / "boards.json").write_text('{"boards": []}')
        (self.team / "programs.md").write_text("[Demo](products/demo.md)")
        self.brief.write_text(BRIEF + FIELD)
        self.origin = "git@github.com:example/records.git"
        self.team_origin = "https://github.com/example/os.git"
        self.github = {"nameWithOwner": "Example/Records", "visibility": "PRIVATE"}
        for module in (records, states):
            self.mock(module, "__file__", str(self.team / "scripts" / (module.__name__ + ".py")))
        self.git = self.mock(records, "git", side_effect=self.read_git)
        self.api = self.mock(records.boards, "graphql", return_value={"repository": self.github})

    def mock(self, *args, **kwargs):
        obj = patch.object(*args, **kwargs)
        self.addCleanup(obj.stop)
        return obj.start()

    def read_git(self, root, *args):
        if args == ("rev-parse", "--show-toplevel"):
            return str(root)
        self.assertEqual(args[:2], ("remote", "get-url"))
        if root == self.team:
            return self.team_origin
        return getattr(self, "push", self.origin) if "--push" in args else self.origin

    def locate(self, ref="#12", **kwargs):
        return records.locate(ref, "demo", self.clone, **kwargs)

    def test_separate_issue_and_source_identities_no_writes(self):
        result = self.locate()
        self.assertIn(URL, result)
        self.assertIn("example/tracker/12/", result)
        self.assertIn("Missing README.md", result)
        self.assertFalse(self.issue.exists())
        self.api.assert_called_once_with(records.PRIVATE, owner="example", name="records")
        self.assertTrue(records.PRIVATE.startswith("query("))
        self.assertIn("second/tracker/12/", self.locate("second/tracker#12"))
        self.assertIn("example/app/12/", self.locate("app#12"))
        for ref in ("tracker#12", "unrelated#12", "example/records#12", "../12", "#0"):
            with self.assertRaises(states.Stop):
                self.locate(ref)

    def test_absent_or_invalid_configuration(self):
        for extra in ("", "<!--\n" + FIELD + "-->\n", "```md\n" + FIELD + "```\n"):
            self.brief.write_text(BRIEF + extra)
            self.assertIn("No Development records configured", self.locate())
        for field in (FIELD * 2, FIELD.replace("Records", ".."), FIELD.replace("Records", "APP"),
                      FIELD.replace("Records", "Tracker")):
            self.brief.write_text(BRIEF + field)
            with self.assertRaises(ValueError):
                self.locate()
        self.git.assert_not_called()
        self.api.assert_not_called()

    def test_only_requested_revision_and_app(self):
        self.issue.mkdir(parents=True)
        (self.issue / "README.md").write_text(f"- **Issue** — {URL}\n")
        for name in (f"reviews/example/app/code-{SHA}.md", f"verification/example/app/{'b' * 40}.md",
                     f"verification/other/app/{SHA}.md"):
            path = self.issue / name
            path.parent.mkdir(parents=True)
            path.write_text("confidential")
        result = self.locate(URL, target="Example/App", sha=SHA.upper())
        self.assertIn(f"Found reviews/example/app/code-{SHA}.md", result)
        self.assertIn(f"Missing verification/example/app/{SHA}.md", result)
        self.assertNotIn("confidential", result)
        for target, sha in ((None, SHA), ("example/app", None), ("example/tracker", SHA),
                            ("other/app", SHA), ("example/app", SHA[:7])):
            with self.assertRaises(ValueError):
                self.locate(target=target, sha=sha)

    def test_unverified_clone_or_visibility(self):
        with self.assertRaisesRegex(ValueError, "--records"):
            records.locate("#12", "demo")
        for invalid in ("https://github.com/example/wrong", "https://github.com.evil/example/records",
                        self.origin + "\n" + self.origin):
            with patch.object(self, "origin", invalid), self.assertRaises(ValueError):
                self.locate()
        self.team_origin = self.origin
        with self.assertRaises(ValueError):
            self.locate()
        self.team_origin = "https://github.com/example/os"
        self.push = "https://github.com/example/app.git"
        with self.assertRaises(ValueError):
            self.locate()
        del self.push
        self.api.assert_not_called()
        for key, value in (("visibility", "PUBLIC"), ("visibility", "INTERNAL"), ("nameWithOwner", "new/place")):
            with patch.dict(self.github, {key: value}), self.assertRaises(ValueError):
                self.locate()

    def test_no_nested_or_other_product_repositories(self):
        for parent in (self.team, self.clone.parent / "app"):
            (parent / ".git").mkdir(parents=True)
            nested = parent / "private"
            (nested / ".git").mkdir(parents=True)
            with self.assertRaises(ValueError):
                records.locate("#12", "demo", nested)
        (self.brief.parent.parent / "programs.md").write_text(
            "[Demo](products/demo.md) [Other](products/other.md)")
        (self.brief.parent / "other.md").write_text("- **Issue tracker** — example/records")
        with self.assertRaises(ValueError):
            self.locate()
        self.api.assert_not_called()

    def test_no_redirects_or_reused_handoffs(self):
        self.issue.mkdir(parents=True)
        handoff = self.issue / "README.md"
        handoff.write_text(f"- **Issue** — {URL}3\n")
        with self.assertRaises(ValueError):
            self.locate()
        handoff.write_text(f"- **Issue** — {URL}\n")
        for path in (self.issue / "plan.md", self.issue / "reviews"):
            path.symlink_to(self.team)
            with self.assertRaises(ValueError):
                self.locate(target="example/app", sha=SHA)
            path.unlink()
        (self.issue / "plan.md").hardlink_to(handoff)
        with self.assertRaises(ValueError):
            self.locate()
        handoff.unlink()
        with self.assertRaises(ValueError):
            self.locate()
