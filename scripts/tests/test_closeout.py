"""Exercise manual closeout against a changing, offline GitHub issue tree."""

from contextlib import redirect_stderr, redirect_stdout
from io import StringIO
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import closeout
import states


def url(ref):
    repo, number = ref.split("#")
    return f"https://github.com/example/{repo}/issues/{number}"


def links(*refs):
    return {"totalCount": len(refs), "nodes": [{"url": url(ref)} for ref in refs]}


def issue(ref, kind=None, parent=None, children=()):
    repo, number = ref.split("#")
    card = {"status": {"name": "Validated"}, "isArchived": False,
            "project": {"owner": {"login": "example"}, "number": 2}}
    return {"number": int(number), "url": url(ref), "title": "Example", "state": "OPEN",
            "repository": {"nameWithOwner": f"example/{repo}"}, "issueType": {"name": kind} if kind else None,
            "reopened": {"nodes": []}, "parent": {"url": url(parent)} if parent else None, "subIssues": links(*children),
            "assignees": {"nodes": []}, "blockedBy": links(), "projectItems": {"totalCount": 1, "nodes": [card]}}


class CloseoutTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        root = Path(temp.name).resolve() / ".ai-os"
        root.mkdir()
        brain = root.parent
        (brain / "products").mkdir(parents=True)
        (brain / "programs.md").write_text("[Dispatch](products/dispatch.md)")
        (brain / "products/dispatch.md").write_text(
            "- **Issue tracker** — example/team\n- **GitHub Project** — https://github.com/orgs/example/projects/2\n"
            "- **Source** — https://github.com/example/web\n")
        self.board = root / "boards.json"
        self.board.write_text(json.dumps({"boards": [
            {"product": "dispatch", "owner": "example", "number": 2, "tracker": "example/team"}]}))
        self.data = {row["url"]: row for row in (
            issue("team#80", "Epic", children=("team#42", "team#43")),
            issue("team#42", "Feature", "team#80", ("team#21", "web#21")),
            issue("team#21", "Task", "team#42"), issue("web#21", None, "team#42"),
            issue("team#43", "Feature", "team#80", ("team#24",)), issue("team#24", "Story", "team#43"))}
        self.story = self.data[url("web#21")]
        for module in (closeout, states):
            mock = patch.object(module, "__file__", str(root.parent / "scripts" / Path(module.__file__).name))
            mock.start()
            self.addCleanup(mock.stop)

    def read(self, query, **variables):
        expected = states.ISSUE.replace("REOPENED", states.REOPENED)
        self.assertEqual(query, expected.replace("PLACES", states.PLACES if "projectItems" in query else ""))
        self.assertIn("timelineItems(last: 1, itemTypes: [REOPENED_EVENT])", query)
        return {"viewer": {"login": "viewer"}, "resource": self.data[variables["url"]].copy()}

    def check(self, expected, scope="epic", ref="#80"):
        out, err = StringIO(), StringIO()
        with patch.object(subprocess, "run", side_effect=AssertionError("unexpected command")), \
                patch.object(states, "graphql", self.read), redirect_stdout(out), redirect_stderr(err):
            try:
                result = closeout.main([scope, ref, "--product", "dispatch"])
            except SystemExit as error:
                result = error.code
        self.assertEqual(result, expected, out.getvalue() + err.getvalue())
        if expected == 2:
            self.assertFalse(out.getvalue(), "incomplete reads must not print partial results")
            return err.getvalue()
        return out.getvalue()

    def test_direct_story_and_bug_closeout_require_matching_work(self):
        for scope in ("story", "bug"):
            self.assertIn("does not match", self.check(2, scope, "web#21"))
        self.story["title"] = "[Bug] Show totals"
        self.assertIn("dev-bug-close", self.check(0, "bug", "web#21"))
        self.assertIn("dev-story-close", self.check(0, "story", "#24"))
        self.assertIn("does not match", self.check(2, "story", "web#21"))
        self.assertIn("does not match", self.check(2, "bug", "#24"))

    def test_parent_inventory_identifies_the_matching_closeout_for_each_typed_child(self):
        self.story["title"] = "[Bug] Wrong total"
        report = self.check(0)
        lines = [line for line in report.splitlines() if line.startswith("REVIEW")]
        self.assertIn("dev-bug-close", next(line for line in lines if "web#21 " in line))
        self.assertIn("dev-story-close", next(line for line in lines if "team#24 " in line))
        self.assertNotIn("dev-", next(line for line in lines if "team#21 " in line))

    def test_child_first_across_repos_and_fresh_reads_after_regression(self):
        self.story["state"] = "CLOSED"
        rows = self.check(0).splitlines()
        self.assertEqual([line.split()[1] for line in rows if line.startswith("REVIEW")],
                         ["example/team#21", "example/web#21", "example/team#42",
                          "example/team#24", "example/team#43", "example/team#80"])
        self.assertIn(url("web#21"), rows[1])
        self.story["state"] = "OPEN"
        self.story["projectItems"]["nodes"][0]["status"]["name"] = "In progress"
        report = self.check(1)
        self.assertIn("HOLD example/web#21 (issue) · OPEN · In progress", report)
        self.assertIn("HOLD example/team#42", report)
        self.assertIn("HOLD example/team#80", report)
        self.assertIn("REVIEW example/team#43", report)
        self.assertEqual(report.count("HOLD"), 3)

    def test_reopened_after_validation_with_stale_project_card(self):
        event = "2026-12-26T17:30:00Z"
        self.story["reopened"]["nodes"] = [{"createdAt": event}]
        status = self.story["projectItems"]["nodes"][0]["status"]
        for updated in (None, "2026-12-25T17:30:00Z", event):
            status["updatedAt"] = updated
            report = self.check(1)
            self.assertIn("HOLD example/web#21 (issue) · OPEN · Validated", report)
            self.assertIn("reopened since the last recorded status", report)
            self.assertIn("HOLD example/team#80", report)
        status["updatedAt"] = "2026-12-26T18:00:00Z"
        self.assertIn("reopened " + event, self.check(0))
        del self.story["reopened"]
        self.assertIn("Incomplete", self.check(2))

    def test_bug_uses_the_issue_closeout_and_never_manages_children(self):
        self.story["title"] = "[Bug] Wrong total"
        self.data[url("team#21")]["issueType"] = {"name": "Bug"}
        self.data[url("team#42")]["issueType"] = {"name": "Task"}
        self.assertIn("REVIEW example/web#21 (issue)", self.check(0, "feature", "#42"))
        self.assertIn("check issue type", self.check(1, "feature", "web#21"))
        self.assertIn("check issue type", self.check(1, "epic", "#21"))
        self.story["reopened"]["nodes"] = [{"createdAt": "2026-10-21T11:00:00Z"}]
        self.assertIn("HOLD example/team#80", self.check(1))
        self.data[url("team#42")]["issueType"] = {"name": "Bug"}
        self.assertIn("cannot be a parent", self.check(2))

    def test_built_closed_missing_card_or_no_board_never_proves_validation(self):
        self.story["state"] = "CLOSED"
        self.story["projectItems"]["nodes"][0]["status"]["name"] = "Built"
        report = self.check(1, "issue", "web#21")
        self.assertIn("validation still owed", report)
        self.assertIn("closure does not prove validation", report)
        self.story["projectItems"] = links()
        self.assertIn("unknown", self.check(1, "feature", "#42"))
        self.board.write_text('{"boards":[]}')
        for row in self.data.values():
            del row["projectItems"]
        self.assertIn("unknown", self.check(1, "issue", "web#21"))

    def test_owner_decision_and_native_block_even_if_blocker_closed(self):
        self.story["title"] = "[Decision] Choose a format"
        self.story["blockedBy"] = links("team#21")
        self.data[url("team#21")]["state"] = "CLOSED"
        report = self.check(1, "feature", "#42")
        self.assertIn("owner's recorded decision", report)
        self.assertIn("blocked by example/team#21", report)
        self.assertIn("held children example/web#21", report)

    def test_reject_partial_visibility_parent_mismatch_and_cycles(self):
        for field in ("blockedBy", "subIssues", "projectItems"):
            with self.subTest(field=field):
                self.story[field]["totalCount"] += 1
                self.assertIn("Incomplete", self.check(2))
                self.story[field]["totalCount"] -= 1
        self.story["blockedBy"] = links("team#80")
        self.assertIn("cycle", self.check(2))
        self.story["blockedBy"] = links()
        self.story["parent"] = {"url": url("team#43")}
        self.assertIn("links disagree", self.check(2))
        self.assertIn("links disagree", self.check(2, "issue", "web#21"))

    def test_narrow_scope_rechecks_blocked_parents_and_current_disposition(self):
        parent = self.data[url("team#42")]
        parent["blockedBy"] = links("team#43")
        self.assertIn("check parent example/team#42", self.check(1, "issue", "web#21"))
        parent["blockedBy"] = links()
        card = self.story["projectItems"]["nodes"][0]
        for status in ("Accepted", "Shipped"):
            card["status"]["name"] = status
            self.assertIn("REVIEW example/web#21", self.check(0, "issue", "web#21"))
        card["status"]["name"] = "Dropped"
        self.assertIn("owner's disposition", self.check(1, "issue", "web#21"))
        self.assertIn("check issue type", self.check(1, "issue", "#42"))

    def test_missing_children_or_unknown_product_repository(self):
        self.data[url("team#42")]["subIssues"] = links()
        self.assertIn("no children", self.check(1))
        self.data[url("team#42")]["subIssues"] = links("other#1")
        self.assertIn("No registered product", self.check(2))
