"""Offline tests for the board states and for claiming an issue."""

from contextlib import redirect_stderr, redirect_stdout
from io import StringIO
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import boards
import states

BOARD = {"product": "dispatch", "owner": "example", "number": 3, "tracker": "example/ai-os"}
URL = "https://github.com/example/ai-os/issues/23"
EIGHT = ["Backlog", "In progress", "Blocked", "Built", "Validated", "Accepted", "Shipped", "Dropped"]
DEFAULT = ["Todo", "In Progress", "Done"]


def option(name):
    return {"id": "id-" + name, "name": name, "color": "GRAY", "description": "Old"}


class StateTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path = Path(folder.name).resolve() / ".ai-os/boards.json"
        self.path.parent.mkdir()
        self.path.write_text(json.dumps({"boards": [BOARD]}), encoding="utf-8")
        for target, name, value in ((states, "__file__", str(self.path.with_name("states.py"))),
                                    (boards.subprocess, "run", self.github)):
            mock = patch.object(target, name, value)
            mock.start()
            self.addCleanup(mock.stop)
        # What the pretend GitHub holds. Tests change it before a command runs.
        self.columns = [option(name) for name in EIGHT]
        self.items = 0
        self.state, self.status, self.people, self.numbers = "OPEN", "Backlog", [], [3]
        # Who joined the issue between reading it and claiming it, and whether this account may be assigned at all.
        self.late, self.assignable = [], True
        self.owners, self.archived, self.address = {}, False, URL
        self.other_columns = {}
        # What GitHub answers to everything after the first change.
        self.broken = None
        # Columns GitHub quietly left out when it saved.
        self.unsaved = []
        self.sent = []

    def github(self, command, **kwargs):
        self.assertEqual(command, ["gh", "api", "graphql", "--input", "-"])
        self.assertEqual(kwargs["env"]["GH_HOST"], "github.com")
        self.assertTrue(kwargs["check"])
        if self.broken and self.sent:
            return subprocess.CompletedProcess(command, 0, self.broken)
        request = json.loads(kwargs["input"])
        query, values = request["query"], request["variables"]
        if query == states.BOARD:
            self.assertEqual(values, {"owner": "example", "number": 3})
            data = {"repositoryOwner": {"projectV2": {
                "items": {"totalCount": self.items}, "field": {"id": "FIELD", "options": self.columns}}}}
        elif "resource(url: $url)" in query:
            self.assertEqual(values, {"url": URL})
            data = {"viewer": {"id": "ME", "login": "me"}, "resource": self.address and {
                "id": "ISSUE", "number": 23, "state": self.state, "repository": {"nameWithOwner": "example/ai-os"},
                "url": self.address,
                "assignees": {"nodes": [{"login": login} for login in self.people]}}}
            if self.address and "projectItems" in query:
                data["resource"]["projectItems"] = {"nodes": [{
                    "id": f"ITEM-{number}", "isArchived": self.archived,
                    "status": self.status and {"name": self.status, "updatedAt": "2026-01-05T09:30:00Z"},
                    "project": {"id": f"PROJECT-{number}", "number": number,
                                "owner": {"login": self.owners.get(number, "Example")},
                                "field": {"id": "FIELD", "options": self.other_columns.get(number, self.columns)}},
                } for number in self.numbers]}
            self.asked_for_boards = "projectItems" in query
        else:
            self.sent.append((query, values))
            people = [{"login": login} for login in [*self.people, *self.late, *["me"] * self.assignable]]
            saved = [one for one in values.get("options", []) if one["name"] not in self.unsaved]
            data = {"updateProjectV2Field": {"projectV2Field": {"options": saved}},
                    "addAssigneesToAssignable": {"assignable": {"assignees": {"nodes": people}}}}
        return subprocess.CompletedProcess(command, 0, json.dumps({"data": data}).encode())

    def invoke(self, *args, success=True):
        out, err = StringIO(), StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            code = states.main(list(args))
        self.assertEqual(code == 0, success, err.getvalue())
        return out.getvalue() if success else err.getvalue()

    def saved(self):
        (query, values), = self.sent
        self.assertEqual((query, values["field"]), (states.COLUMNS, "FIELD"))
        return [(one["name"], one.get("id")) for one in values["options"]]

    def test_a_new_board_gets_exactly_the_eight_states(self):
        for first in ("Todo", "To do"):
            with self.subTest(first=first):
                self.sent, self.columns = [], [option(name) for name in [first, *DEFAULT[1:]]]
                self.assertIn("dispatch now uses " + ", ".join(EIGHT) + ".", self.invoke("setup", "dispatch"))
                # GitHub adds new items to the column with the id of Todo, so Backlog has to keep it.
                self.assertEqual(self.saved(), [("Backlog", "id-" + first), ("In progress", "id-In Progress")]
                                 + [(name, None) for name in EIGHT[2:]])

    def test_setup_says_when_github_saved_something_else(self):
        self.unsaved = ["Dropped"]
        self.assertIn("GitHub saved Backlog, In progress", self.invoke("setup", "dispatch", success=False))

    def test_a_board_in_use_keeps_every_item_where_it_is(self):
        self.items = 1
        self.columns = [option(name) for name in ("Backlog", "Todo", "In review", "blocked", "Done")]
        result = self.invoke("setup", "dispatch")
        self.assertIn("Kept Todo, In review, Done", result)
        self.assertIn("turn off Item closed", result)
        self.sent, self.columns = [], [option(name) for name in ("Todo", "Abandoned")]
        self.assertNotIn("Item closed", self.invoke("setup", "dispatch"))
        self.sent, self.columns = [], [option(name) for name in ("Backlog", "Todo", "In review", "blocked", "Done")]
        self.invoke("setup", "dispatch")
        # A board whose cards are all archived is in use too. Its cards would lose their states.
        self.assertIn("items(archivedStates: [ARCHIVED, NOT_ARCHIVED]) { totalCount }", states.BOARD)
        saved = self.saved()
        self.assertEqual([name for name, _ in saved], EIGHT + ["Todo", "In review", "Done"])
        # Dropping an id would clear the state of every item in that column.
        self.assertLessEqual({one["id"] for one in self.columns}, {key for _, key in saved})
        self.assertEqual(saved[2], ("Blocked", "id-blocked"))

    def test_claim_assigns_the_issue_and_marks_it_in_progress(self):
        for self.status in ("Backlog", "Todo", "To do", None):
            with self.subTest(status=self.status):
                self.sent = []
                self.assertIn("example/ai-os#23 is In progress and assigned to me.", self.invoke("claim", URL))
                self.assertEqual(self.sent, [
                    (states.ASSIGN, {"issue": "ISSUE", "people": ["ME"]}),
                    (states.MOVE, {"project": "PROJECT-3", "item": "ITEM-3", "field": "FIELD",
                                   "option": "id-In progress"})])

    def test_claim_leaves_work_that_is_not_free_alone(self):
        for change, message in (({"people": ["sam"]}, "belongs to sam"), ({"people": ["me", "sam"]}, "belongs to sam"),
                                # This account's own claim still stops a second chat, and says when it was made.
                                ({"people": ["me"], "status": "In progress"},
                                 "In progress on the dispatch board since 2026-01-05 09:30 UTC, assigned to me."),
                                ({"status": "Blocked"}, "Blocked on the dispatch board since 2026-01-05 09:30 UTC, "
                                                        "assigned to nobody."),
                                ({"status": "Validated"}, "Validated on the dispatch board"),
                                ({"status": "In review"}, "not one of the eight states"),
                                ({"archived": True}, "archived on the dispatch board"),
                                # GitHub answers for a pull request under an issue's address too.
                                ({"address": URL.replace("issues", "pull")}, "not an issue"), ({"address": None}, "not an issue"),
                                ({"state": "CLOSED"}, "reopen it on GitHub, set it to Backlog and claim it again")):
            with self.subTest(**change):
                self.people, self.status, self.state, self.archived, self.address = [], "Backlog", "OPEN", False, URL
                for key, value in change.items():
                    setattr(self, key, value)
                self.assertIn(message, self.invoke("claim", URL, success=False))
                self.assertEqual(self.sent, [])

    def test_claim_gives_way_to_someone_who_was_a_moment_faster(self):
        self.late = ["sam"]
        self.assertIn("went to sam a moment ago", self.invoke("claim", URL, success=False))
        # The name goes on and comes off again, and the card stays where it was.
        self.assertEqual([query for query, _ in self.sent], [states.ASSIGN, states.UNASSIGN])
        self.assertEqual(self.sent[1][1], {"issue": "ISSUE", "people": ["ME"]})
        # A name that was there before the claim stays.
        self.sent, self.people = [], ["me"]
        self.assertIn("went to sam a moment ago", self.invoke("claim", URL, success=False))
        self.assertEqual([query for query, _ in self.sent], [states.ASSIGN])
        self.sent, self.people, self.late, self.assignable = [], [], [], False
        self.assertIn("did not assign example/ai-os#23 to me", self.invoke("claim", URL, success=False))
        self.assertEqual([query for query, _ in self.sent], [states.ASSIGN])

    def test_without_a_board_the_name_on_the_issue_holds_the_claim(self):
        self.path.write_text(json.dumps({"boards": []}), encoding="utf-8")
        self.assertIn("assigned to me. No configured board", self.invoke("claim", URL))
        # Reading a Project needs a permission that a team without a board may never have given.
        self.assertFalse(self.asked_for_boards)
        self.sent, self.people = [], ["me"]
        self.assertIn("already assigned to me", self.invoke("claim", URL, success=False))
        self.assertEqual(self.sent, [])
        self.assertIn("example/ai-os#23 is free to pick up.", self.invoke("set", URL, "Backlog"))
        self.assertEqual([query for query, _ in self.sent], [states.UNASSIGN])
        self.sent = []
        self.assertIn("in a comment", self.invoke("set", URL, "Built", success=False))
        self.assertEqual(self.sent, [])

    def test_every_configured_board_moves_and_the_same_number_elsewhere_does_not(self):
        self.path.write_text(json.dumps({"boards": [BOARD, dict(BOARD, product="mobile", number=8)]}), encoding="utf-8")
        self.numbers = [3, 8]
        self.invoke("claim", URL)
        self.assertEqual([values["item"] for query, values in self.sent if query == states.MOVE], ["ITEM-3", "ITEM-8"])
        self.sent, self.owners = [], {8: "someone-else"}
        self.invoke("set", URL, "Built")
        self.assertEqual([values["item"] for _, values in self.sent], ["ITEM-3"])
        # GitHub ignores the case of an owner's name.
        self.path.write_text(json.dumps({"boards": [dict(BOARD, owner="EXAMPLE")]}), encoding="utf-8")
        self.sent = []
        self.invoke("set", URL, "Built")
        self.assertEqual([values["item"] for _, values in self.sent], ["ITEM-3"])

    def test_every_column_is_looked_up_before_any_card_moves(self):
        self.path.write_text(json.dumps({"boards": [BOARD, dict(BOARD, product="mobile", number=8)]}), encoding="utf-8")
        self.numbers, self.other_columns = [3, 8], {8: [option("Backlog")]}
        self.assertIn("mobile board has no Built column", self.invoke("set", URL, "Built", success=False))
        self.assertEqual(self.sent, [])

    def test_a_column_named_in_other_capitals_still_counts(self):
        self.columns = [option(name.upper()) for name in EIGHT]
        self.assertIn("example/ai-os#23 is Built.", self.invoke("set", URL, "Built"))
        self.assertEqual(self.sent[0][1]["option"], "id-BUILT")

    def test_moving_someone_elses_story_says_whose_it_is(self):
        self.people, self.status = ["sam"], "In progress"
        self.assertIn("example/ai-os#23 is Built. It belongs to sam.", self.invoke("set", URL, "Built"))

    def test_only_configured_boards_change(self):
        self.numbers = [3, 8]
        self.invoke("set", URL, "built")
        self.assertEqual([values["item"] for _, values in self.sent], ["ITEM-3"])
        self.sent, self.numbers = [], [8]
        self.assertIn("no configured board", self.invoke("claim", URL).lower())
        self.assertEqual([query for query, _ in self.sent], [states.ASSIGN])
        self.sent = []
        self.assertIn("no board listed in .ai-os/boards.json that this account can open",
                      self.invoke("set", URL, "Built", success=False))
        self.assertEqual(self.sent, [])

    def test_backlog_frees_the_issue(self):
        self.people, self.status = ["me"], "In progress"
        result = self.invoke("set", URL, "Backlog")
        self.assertIn("free to pick up", result)
        # The next person has to learn that the owner put it off, or that a branch already exists.
        self.assertIn("why you stopped and which branch holds unfinished work", result)
        self.assertEqual([query for query, _ in self.sent], [states.MOVE, states.UNASSIGN])
        self.assertEqual(self.sent[1][1], {"issue": "ISSUE", "people": ["ME"]})
        # A story that was closed and reopened keeps its old state, and nobody here stopped work on it.
        self.sent, self.people, self.status = [], [], "Dropped"
        self.assertEqual("example/ai-os#23 is back in Backlog and free to pick up.\n", self.invoke("set", URL, "Backlog"))
        self.assertEqual(self.sent[0][1]["option"], "id-Backlog")
        self.sent, self.people = [], ["sam"]
        self.assertIn("belongs to sam, so it is not free", self.invoke("set", URL, "Backlog", success=False))
        self.assertEqual(self.sent, [])
        # Nobody can claim a closed issue, and no board shows it.
        self.people, self.state = ["me"], "CLOSED"
        self.assertIn("is closed, so nobody can pick it up", self.invoke("set", URL, "Backlog", success=False))
        self.assertEqual(self.sent, [])
        self.assertIn("is Shipped.", self.invoke("set", URL, "Shipped"))
        self.sent, self.state, self.numbers = [], "OPEN", [8]
        result = self.invoke("set", URL, "Backlog")
        self.assertIn("no longer assigned to me. No configured board that this account can open shows it.", result)
        self.assertNotIn("free to pick up", result)

    def test_a_missing_column_or_unknown_state_changes_nothing(self):
        self.columns = [option(name) for name in ("Todo", "Doing", "Done")]
        self.assertIn("states.py setup dispatch", self.invoke("set", URL, "Built", success=False))
        self.assertIn("no In progress column", self.invoke("claim", URL, success=False))
        with self.assertRaises(SystemExit), redirect_stderr(StringIO()) as shown:
            states.main(["set", URL, "Done"])
        self.assertIn("choose one of Backlog", shown.getvalue())
        self.assertIn("not in .ai-os/boards.json", self.invoke("setup", "mobile", success=False))
        self.assertEqual(self.sent, [])

    def test_a_change_that_stops_halfway_says_so(self):
        refused = json.dumps({"data": {"updateProjectV2ItemFieldValue": None}, "errors": [{"message": "sensitive log"}]})
        for self.broken in (refused.encode(), b"<html>sensitive log</html>"):
            with self.subTest(answer=self.broken):
                self.sent = []
                result = self.invoke("claim", URL, success=False)
                self.assertEqual([query for query, _ in self.sent], [states.ASSIGN])
                self.assertIn("Part of the change may have gone through", result)
                self.assertNotIn("sensitive log", result)

    def test_a_refusal_from_github_is_reported_without_its_log(self):
        for error, message in ((FileNotFoundError("sensitive log"), "gh got no answer from GitHub"),
                               (subprocess.TimeoutExpired("sensitive log", 30), "gh got no answer from GitHub"),
                               (subprocess.CalledProcessError(1, "sensitive log"), "gh got no answer from GitHub"),
                               (subprocess.CalledProcessError(1, "gh", b"sensitive log"), "GitHub did not accept that")):
            with patch.object(boards.subprocess, "run", side_effect=error), patch.dict(os.environ, GH_HOST="other.invalid"):
                result = self.invoke("claim", URL, success=False)
            self.assertIn(message, result)
            self.assertNotIn("sensitive log", result)
        for kind, message in (("RATE_LIMIT", "hourly limit for this account is used up"),
                              ("RATE_LIMITED", "hourly limit for this account is used up"),
                              ("INSUFFICIENT_SCOPES", "gh auth refresh -h github.com -s project"),
                              ("NOT_FOUND", "This account cannot open that on GitHub")):
            answer = json.dumps({"errors": [{"type": kind, "message": "sensitive log"}]}).encode()
            error = subprocess.CalledProcessError(1, "gh", output=answer)
            with self.subTest(kind=kind), patch.object(boards.subprocess, "run", side_effect=error):
                result = self.invoke("claim", URL, success=False)
                self.assertIn(message, result)
                self.assertIn("look at GitHub before you try again", result)
                self.assertNotIn("sensitive log", result)
                with redirect_stderr(StringIO()) as shown, patch.object(boards, "__file__", states.__file__):
                    self.assertEqual(boards.main([]), 1)
                self.assertIn(message, shown.getvalue())
                self.assertNotIn("sensitive log", shown.getvalue())
        self.assertIn("starting with https://github.com/", self.invoke("claim", "example/ai-os#23", success=False))
        self.assertEqual(self.sent, [])

    def test_the_brain_index_explains_the_same_states(self):
        index = (ROOT / "knowledge/index.md").read_text(encoding="utf-8")
        # Only the table of states under Backlog. A team may add tables of its own.
        backlog = index.split("\n## Backlog\n")[1].split("\n## ")[0]
        table = backlog.split("\n| State |")[1].split("\n\n")[0]
        rows = re.findall(r"^\| ([A-Z][a-z ]+) \|", table, re.M)
        self.assertEqual(rows, [name for name, _, _ in states.STATES])
        self.assertEqual([name for name, _, _ in states.STATES], EIGHT)


if __name__ == "__main__":
    unittest.main()
