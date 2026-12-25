"""Offline tests for the read-only board command and shared setup validation."""

from contextlib import redirect_stderr, redirect_stdout
from io import StringIO
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import boards

BOARD = {"product": "dispatch", "owner": "example", "number": 3, "tracker": "example/ai-os"}
MOBILE = dict(BOARD, product="mobile", number=11)
ISSUE = {
    "content": {"type": "Issue", "repository": "example/ai-os", "number": 23,
                "title": "[Story] List late deliveries", "body": "private detail"},
    "status": "In progress",
}


class BoardTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        root = Path(folder.name).resolve()
        self.path = root / ".ai-os/boards.json"
        self.path.parent.mkdir()
        self.configure(BOARD)
        self.patch(boards, "__file__", str(self.path.with_name("boards.py")))
        self.gh = self.patch(boards.subprocess, "run")
        self.respond([ISSUE], 1)

    def patch(self, target, name, *args):
        mock = patch.object(target, name, *args)
        self.addCleanup(mock.stop)
        return mock.start()

    def configure(self, *entries):
        self.path.write_text(json.dumps({"boards": entries}), encoding="utf-8")

    def respond(self, items, total):
        payload = json.dumps({"items": items, "totalCount": total})
        self.gh.return_value = subprocess.CompletedProcess([], 0, payload, "sensitive log")

    def invoke(self, *args, success=True):
        out, err = StringIO(), StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            code = boards.main(list(args))
        self.assertEqual(code == 0, success)
        self.assertEqual(err.getvalue() if success else out.getvalue(), "")
        return out.getvalue() if success else err.getvalue()

    def test_pending_setup_and_unknown_selection_stay_offline(self):
        self.configure()
        boards.validate({"boards": []})
        self.assertIn("os-setup", self.invoke(success=False))
        self.configure(BOARD, MOBILE)
        self.assertIn("dispatch, mobile", self.invoke("unknown", success=False))
        self.gh.assert_not_called()

    def test_invalid_or_duplicate_configuration(self):
        for invalid in [
            None, {}, [], {"boards": {}}, {"boards": [], "other": []}, {"boards": [None]},
            {"boards": [BOARD, dict(BOARD, number=11)]},
            {"boards": [{"product": "dispatch"}]}, {"boards": [dict(BOARD, extra="value")]},
        ]:
            with self.subTest(config=invalid), self.assertRaises(ValueError):
                boards.validate(invalid)
        for key, invalid in [
            ("product", ["", "-x", "a/b", "a\n", []]),
            ("owner", ["--help", "not valid", "a;b", None]),
            ("number", [False, True, -1, 0, 1.5, "3", 2**53]),
            ("tracker", ["repo", "org/.", "org/..", "org/repo/extra", "org/repo\n", None]),
        ]:
            for value in invalid:
                with self.subTest(field=key, value=value), self.assertRaises(ValueError):
                    boards.validate({"boards": [dict(BOARD, **{key: value})]})
        self.configure(BOARD, dict(MOBILE, owner="--help"))
        self.assertIn("boards.json", self.invoke(success=False))
        self.gh.assert_not_called()

    def test_missing_or_malformed_config_and_redirects(self):
        self.path.unlink()
        self.invoke(success=False)
        for text in ["{sensitive log", '{"boards": [], "boards": []}']:
            self.path.write_text(text, encoding="utf-8")
            self.assertNotIn("sensitive log", self.invoke(success=False))
        self.configure(BOARD)
        outside = self.path.parents[1] / "outside"
        self.path.rename(outside)
        self.path.symlink_to(outside)
        self.invoke(success=False)
        self.path.unlink()
        outside.rename(self.path)
        # Redirect the whole .ai-os directory to another configured checkout.
        # Resolving the script before finding its root would follow this link.
        directory = self.path.parent
        outside.mkdir()
        directory.rename(outside / ".ai-os")
        directory.symlink_to(outside / ".ai-os", target_is_directory=True)
        self.invoke(success=False)
        self.gh.assert_not_called()

    def test_only_selected_project_is_read(self):
        self.configure(BOARD, MOBILE)
        original = self.path.read_bytes()
        for args, number in [((), "3"), (("mobile",), "11")]:
            self.gh.reset_mock()
            result = self.invoke(*args)
            self.gh.assert_called_once()
            cmd = self.gh.call_args.args[0]
            self.assertEqual(cmd, ["gh", "project", "item-list", number, "--owner", "example",
                                   "--format", "json", "--limit", "100"])
            self.assertFalse(self.gh.call_args.kwargs.get("shell", False))
            self.assertEqual(self.gh.call_args.kwargs["timeout"], 30)
            self.assertIn(f"example project {number} · example/ai-os", result)
            self.assertIn("example/ai-os#23 · [Story] List late deliveries · In progress", result)
            self.assertIn("Showing 1 of 1", result)
            self.assertIn("refresh", result)
            self.assertNotIn("private detail", result)
            self.assertNotIn("sensitive log", result)
        self.assertEqual(self.path.read_bytes(), original)

    def test_host_is_scoped_to_the_board_read(self):
        with patch.dict(os.environ, GH_HOST="other.invalid"):
            self.invoke()
            self.assertEqual(self.gh.call_args.kwargs.get("env", {}).get("GH_HOST"), "github.com")
            self.assertEqual(os.environ["GH_HOST"], "other.invalid")

    def test_bounded_rows_and_missing_metadata(self):
        self.respond([], 0)
        self.assertIn("Showing 0 of 0", self.invoke())
        items = [
            {"content": {"type": "PullRequest", "repository": "example/app",
                         "number": 7, "title": "Build\nchange"}},
            {"content": {"type": "DraftIssue", "title": "Test options"}},
            {"title": "Restricted item"}, {"content": None},
            {"title": "x" * 200, "status": "\x1b[31mDone\u2028\u202e\ud800"},
        ]
        self.respond(items + [ISSUE] * 96, 111)
        result = self.invoke()
        self.assertIn("Showing 100 of 111", result)
        self.assertIn("example/app#7 · Build change · No status", result)
        self.assertIn("Draft · Test options · No status", result)
        self.assertIn("No issue reference · Restricted item · No status", result)
        self.assertIn("No issue reference · Untitled · No status", result)
        self.assertIn("x" * 159 + "… · [31mDone", result)
        self.assertNotRegex(result, r"[\x1b\u2028\u202e\ud800]")
        self.assertEqual(result.count("[Story]"), 95)
        self.assertEqual(len(result.splitlines()), 102)

    def test_unavailable_or_malformed_output_does_not_show_a_stale_result(self):
        self.assertIn("In progress", self.invoke())
        for error in [FileNotFoundError("sensitive log"), subprocess.TimeoutExpired("sensitive log", 30),
                      subprocess.CalledProcessError(1, "sensitive log", output="private detail")]:
            self.gh.side_effect = error
            result = self.invoke(success=False)
            self.assertNotIn("In progress", result)
            self.assertNotIn("Showing", result)
            self.assertNotIn("sensitive log", result)
            self.assertNotIn("private detail", result)
        self.gh.side_effect = None
        self.gh.return_value = subprocess.CompletedProcess([], 0, "{sensitive log")
        self.assertNotIn("sensitive log", self.invoke(success=False))
        for items, total in [({}, 0), ([ISSUE], 0), ([], False), ([], -1), ([], 2**53)]:
            self.respond(items, total)
            self.assertIn("Unexpected project data", self.invoke(success=False))


if __name__ == "__main__":
    unittest.main()
