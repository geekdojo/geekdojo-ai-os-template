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
    "content": {"type": "Issue", "repository": {"nameWithOwner": "example/ai-os"}, "number": 23,
                "title": "[Story] List late deliveries", "body": "private detail",
                "assignees": {"nodes": [{"login": "maya"}]}},
    "status": {"name": "In progress"},
}


class BoardTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        root = Path(folder.name).resolve()
        self.path = root / ".ai-os/boards.json"
        self.path.parent.mkdir()
        self.configure(BOARD)
        self.patch(boards, "__file__", str(root / "scripts/boards.py"))
        self.gh = self.patch(boards.subprocess, "run")
        self.respond([ISSUE], 1)

    def patch(self, target, name, *args):
        mock = patch.object(target, name, *args)
        self.addCleanup(mock.stop)
        return mock.start()

    def configure(self, *entries):
        self.path.write_text(json.dumps({"boards": entries}), encoding="utf-8")

    def respond(self, items, total):
        page = {"nodes": items, "totalCount": total}
        payload = json.dumps({"data": {"repositoryOwner": {"projectV2": {"items": page}}}})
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
        self.assertIn("Ask your assistant to connect", self.invoke(success=False))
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
        for args, number in [((), 3), (("mobile",), 11)]:
            self.gh.reset_mock()
            result = self.invoke(*args)
            self.gh.assert_called_once()
            self.assertEqual(self.gh.call_args.args[0], ["gh", "api", "graphql", "--input", "-"])
            sent = json.loads(self.gh.call_args.kwargs["input"])
            self.assertEqual(sent["variables"], {"owner": "example", "number": number})
            self.assertIn('items(first: 100, query: "-is:closed -status:Dropped,Done")', sent["query"])
            self.assertIn("... on Issue { number title state issueType { name }", sent["query"])
            self.assertIn("... on PullRequest { isDraft", sent["query"])
            # Without these two every story would look free.
            self.assertIn("assignees(first: 5) { nodes { login } }", sent["query"])
            self.assertIn('fieldValueByName(name: "Status")', sent["query"])
            self.assertNotIn("mutation", sent["query"])
            self.assertFalse(self.gh.call_args.kwargs.get("shell", False))
            self.assertEqual(self.gh.call_args.kwargs["timeout"], 210)
            self.assertIn(f"example project {number} · example/ai-os", result)
            self.assertIn("example/ai-os#23 · [Story] List late deliveries · In progress · maya\n", result)
            self.assertIn("Showing 1 of 1", result)
            self.assertIn("refresh", result)
            self.assertNotIn("private detail", result)
            self.assertNotIn("sensitive log", result)
        self.assertEqual(self.path.read_bytes(), original)

    def test_open_shipped_items_remain_visible_for_manual_closeout(self):
        items = [
            {"content": dict(ISSUE["content"], number=number, state="OPEN", issueType={"name": kind},
                             title=f"Delivery {kind}"), "status": {"name": "Shipped"}}
            for number, kind in enumerate(("Story", "Feature", "Epic"), 1)
        ]
        self.respond([ISSUE, *items], 4)
        result = self.invoke()
        self.gh.assert_called_once()
        self.assertIn("Showing 4 of 4", result)
        self.assertEqual(result.splitlines()[-3:], [
            "example/ai-os#1 · Delivery Story · Shipped · maya",
            "example/ai-os#2 · Delivery Feature · Shipped · maya",
            "example/ai-os#3 · Delivery Epic · Shipped · maya",
        ])

    def test_host_is_scoped_to_the_board_read(self):
        with patch.dict(os.environ, GH_HOST="other.invalid", CLICOLOR_FORCE="1"):
            self.invoke()
            sent = self.gh.call_args.kwargs.get("env", {})
            self.assertEqual(sent.get("GH_HOST"), "github.com")
            # Color would break the JSON.
            self.assertEqual((sent.get("CLICOLOR_FORCE"), sent.get("NO_COLOR")), ("0", "1"))
            self.assertEqual(os.environ["GH_HOST"], "other.invalid")

    def test_only_confirmed_non_draft_pull_requests_are_visible(self):
        hidden = {"type": "PullRequest", "repository": {"nameWithOwner": "example/hidden"},
                  "number": 41, "title": "Private work"}
        items = [ISSUE, {"content": {"type": "DraftIssue", "title": "Test options"}},
                 {"content": dict(hidden, title="Build change", number=7,
                                  repository={"nameWithOwner": "example/app"}, isDraft=False)}]
        for flag in [{}, {"isDraft": True}, {"isDraft": None}, {"isDraft": 0}, {"isDraft": "false"}]:
            with self.subTest(flag=flag):
                self.respond([{"content": dict(hidden, **flag)}, *items], 4)
                result = self.invoke()
                self.assertIn("Showing 3 of 3", result)
                self.assertIn("example/ai-os#23", result)
                self.assertIn("Draft · Test options", result)
                self.assertIn("example/app#7 · Build change", result)
                self.assertNotIn("example/hidden", result)
                self.assertNotIn("Private work", result)

    def test_partial_page_counts_only_the_rows_shown(self):
        hidden = {"content": {"type": "PullRequest", "isDraft": True, "title": "Private work"}}
        self.respond([hidden] * 100 + [ISSUE], 111)
        result = self.invoke()
        self.assertIn("Showing 0 open items in project order. Checked the first 100 of 111 project entries.", result)
        self.assertNotIn("Private work", result)
        self.assertNotIn("[Story]", result)

    def test_bounded_rows_and_missing_metadata(self):
        self.respond([], 0)
        self.assertIn("Showing 0 of 0", self.invoke())
        items = [
            {"content": {"type": "PullRequest", "isDraft": False, "repository": {"nameWithOwner": "example/app"},
                         "number": 7, "title": "Build\nchange"}},
            {"content": {"type": "DraftIssue", "title": "Test options"}},
            {"content": {"title": "Restricted item"}}, {"content": None},
            {"content": {"title": "x" * 200}, "status": {"name": "\x1b[31mDone\u2028\u202e\ud800"}},
            {"content": {"title": "Odd name", "assignees": {"nodes": [{"login": "sam\x1b[31m\u202e"}, None]}}},
        ]
        self.respond(items + [ISSUE] * 95, 111)
        result = self.invoke()
        self.assertIn("Showing 100 open items in project order. Checked the first 100 of 111 project entries.", result)
        self.assertIn("example/app#7 · Build change · No status", result)
        self.assertIn("Draft · Test options · No status", result)
        self.assertIn("No issue reference · Restricted item · No status", result)
        self.assertIn("No issue reference · Untitled · No status", result)
        self.assertIn("x" * 159 + "… · [31mDone", result)
        self.assertNotRegex(result, r"[\x1b\u2028\u202e\ud800]")
        self.assertIn("No issue reference · Odd name · No status · sam [31m\n", result)
        self.assertEqual(result.count("[Story]"), 94)
        self.assertEqual(len(result.splitlines()), 102)

    def test_timeout_ignores_partial_output_and_never_replays_a_write(self):
        self.gh.side_effect = subprocess.TimeoutExpired("sensitive log", 210, output=self.gh.return_value.stdout)
        result = self.invoke(success=False)
        self.gh.assert_called_once()
        self.assertIn("No current snapshot", result)
        self.assertIn("210 seconds", result)
        self.assertIn("gh auth status", result)
        self.assertNotIn("sensitive log", result)
        self.assertNotIn("List late deliveries", result)
        self.gh.reset_mock()
        with self.assertRaises(subprocess.TimeoutExpired):
            boards.graphql("mutation { change }")
        self.gh.assert_called_once()

    def test_unavailable_or_malformed_output_does_not_show_a_stale_result(self):
        self.assertIn("In progress", self.invoke())
        for error in [FileNotFoundError("sensitive log"),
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
        self.gh.return_value = subprocess.CompletedProcess([], 0, '{"data": {"repositoryOwner": null}}')
        self.assertIn("Unexpected project data. Check the owner in .ai-os/boards.json", self.invoke(success=False))
        for answer in ("[]", "null", "7"):
            self.gh.return_value = subprocess.CompletedProcess([], 0, answer)
            self.assertIn("Unexpected project data", self.invoke(success=False))
        for items, total in [({}, 0), ([ISSUE], 0), ([], False), ([], -1), ([], 2**53)]:
            self.respond(items, total)
            self.assertIn("Unexpected project data", self.invoke(success=False))

    def test_the_plugin_asks_the_same_question_and_names_the_same_refusals(self):
        plugin = Path(__file__).resolve().parents[2] / "plugins/geekdojo-ai-os/hooks/register.tsx"
        plugin = plugin.read_text(encoding="utf-8")
        self.assertIn(f"`{boards.ITEMS}`", plugin)
        for kind, reason in boards.REFUSALS.items():
            self.assertIn(kind, plugin)
            self.assertIn(reason, plugin)
        self.assertIn(boards.NO_ANSWER, plugin)


if __name__ == "__main__":
    unittest.main()
