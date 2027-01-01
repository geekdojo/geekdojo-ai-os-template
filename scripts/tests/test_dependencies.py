"""Exercise approved GitHub dependency operations against an offline issue graph."""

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
import dependencies
import states

BOARD = {"product": "dispatch", "owner": "example", "number": 4, "tracker": "example/team"}


def url(ref):
    repo, number = ref.split("#")
    return f"https://github.com/example/{repo or 'team'}/issues/{number}"


def connection(items):
    return {"totalCount": len(items), "nodes": items}


class DependencyTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name).resolve()
        brief = self.root / "products/dispatch.md"
        brief.parent.mkdir(parents=True)
        self.config = self.root / ".ai-os/boards.json"
        self.config.parent.mkdir()
        self.config.write_text(json.dumps({"boards": [BOARD]}), encoding="utf-8")
        (self.root / "programs.md").write_text("[Dispatch](products/dispatch.md)", encoding="utf-8")
        brief.write_text("- **Issue tracker** — example/team\n- **Source** — https://github.com/example/app\n"
                         "- **GitHub Project** — https://github.com/orgs/example/projects/4\n", encoding="utf-8")
        for module in (states, dependencies):
            for key, value in (("__file__", str(self.root / "scripts" / Path(module.__file__).name)), ("graphql", self.github)):
                mock = patch.object(module, key, value)
                mock.start()
                self.addCleanup(mock.stop)
        self.writes, self.ignored, self.held, self.closed = [], set(), [], set()
        self.options = ["Backlog", "Blocked"]
        self.status, self.assignee, self.late_block = "Backlog", None, False
        self.links = {"#23": self.held}
        self.parents, self.titles = {}, {}
        self.missing, self.late_owner = False, None

    def github(self, query, **variables):
        if query.startswith("query"):
            repo, num = states.issue_ref(variables["url"])
            ref = ("" if repo == "example/team" else "app") + "#" + num
            parent = self.parents.get(ref)
            places = [] if self.missing else [{
                "id": "card-" + ref, "isArchived": False, "status": {"name": self.status},
                "project": {"id": "project", "number": 4, "owner": {"login": "example"},
                            "field": {"id": "field", "options": [{"name": s, "id": s} for s in self.options]}}}]
            return {"viewer": {"id": "me", "login": "me"}, "resource": {
                "url": url(ref), "id": ref, "repository": {"nameWithOwner": repo}, "number": int(num),
                "title": self.titles.get(ref, "[Story] " + num), "issueType": None,
                "state": "CLOSED" if ref in self.closed else "OPEN",
                "assignees": connection([{"login": self.assignee}] if self.assignee else []),
                "projectItems": connection(places), "parent": parent and {"url": url(parent)},
                "blockedBy": connection([{"url": url(b)} for b in self.links.get(ref, [])]),
                "subIssues": connection([{"url": url(c)} for c, p in self.parents.items() if p == ref])}}
        self.writes.append((query, variables))
        if query in self.ignored:
            return {}
        if query == states.MOVE:
            self.assertEqual(variables["item"], "card-#23")
            self.status = variables["option"]
        elif query == dependencies.ADD:
            self.links[variables["issue"]].append(variables["blocker"])
        elif query == dependencies.REMOVE:
            self.links[variables["issue"]].remove(variables["blocker"])
            if self.late_owner:
                self.assignee = self.late_owner
            if self.late_block:
                self.held.append("#20")
        else:
            self.fail("unexpected write")
        return {}

    def invoke(self, *args, success=True):
        out, err = StringIO(), StringIO()
        # Fail if any code path escapes the mock GitHub.
        with patch.object(subprocess, "run", side_effect=AssertionError("unexpected process")):
            with redirect_stdout(out), redirect_stderr(err):
                code = dependencies.main([*args, "--product", "dispatch"])
        self.assertEqual(code == 0, success, err.getvalue() or out.getvalue())
        return out.getvalue() if success else err.getvalue()

    def test_preview_and_cross_repository_link_idempotence(self):
        self.assertIn("Preview", self.invoke("block", "#23", "app#23"))
        self.assertEqual(self.writes, [])
        self.invoke("block", "#23", "app#23", "--apply")
        self.invoke("block", "#23", "app#23", "--apply")
        self.assertEqual(self.writes[0], (dependencies.ADD, {"issue": "#23", "blocker": "app#23"}))
        self.assertEqual((self.held, self.status, len(self.writes)), (["app#23"], "Blocked", 2))

    def test_every_blocker_must_be_verified_before_resuming(self):
        self.held.extend(["#20", "#22"])
        self.status = "Blocked"
        self.closed.add("#20")
        self.invoke("release", "#23", "#20", "--resume", "--apply", success=False)
        self.invoke("release", "#23", "#20", "--resume")
        self.assertEqual(self.writes, [])
        self.invoke("release", "#23", "#20", "--verified", "--resume", "--apply")
        self.assertEqual((self.held, self.status), (["#22"], "Blocked"))
        self.invoke("release", "#23", "#22", "--verified", "--resume", "--apply")
        self.assertEqual((self.held, self.status), ([], "Backlog"))

    def test_never_releases_unrelated_hold_assigned_or_progressed_work(self):
        for self.status, self.assignee, flags in [
            ("Blocked", None, []), ("Blocked", "me", ["--resume"]), ("Blocked", "them", ["--resume"]),
            ("In progress", None, ["--resume"]), ("Built", None, ["--resume"]),
        ]:
            self.held.append("#22")
            self.invoke("release", "#23", "#22", "--verified", "--apply", *flags)
            self.invoke("release", "#23", "#22", "--verified", "--apply", "--resume")
        self.assertEqual([q for q, _ in self.writes], [dependencies.REMOVE] * 5)

    def test_new_blocker_between_reads_prevents_release(self):
        self.status, self.late_block = "Blocked", True
        self.held.append("#22")
        self.invoke("release", "#23", "#22", "--verified", "--resume", "--apply")
        self.assertEqual((self.held, self.status), (["#20"], "Blocked"))

    def test_partial_release_and_changed_owner_do_not_free_card(self):
        self.status = "Blocked"
        self.held.append("#22")
        self.ignored.add(dependencies.REMOVE)
        args = ["release", "#23", "#22", "--verified", "--resume", "--apply"]
        self.assertIn("verify", self.invoke(*args, success=False))
        self.assertEqual((self.status, self.held), ("Blocked", ["#22"]))
        self.ignored.clear()
        self.late_owner = "sam"
        self.assertIn("assignees", self.invoke(*args, success=False))
        self.assertEqual((self.status, self.held), ("Blocked", []))
        self.invoke(*args)
        self.assertEqual(self.status, "Blocked")

    def test_closed_target_keeps_its_board_status(self):
        self.closed.add("#23")
        self.invoke("block", "#23", "#22", "--apply", success=False)
        self.held.extend(["#21", "#22"])
        self.invoke("release", "#23", "#22", "--verified", "--resume", "--apply")
        self.assertEqual([q for q, _ in self.writes], [dependencies.REMOVE])

    def test_transitive_and_nested_cycles_are_rejected(self):
        self.parents = {"#22": "#12", "#23": "#13"}
        self.titles.update({"#12": "[Feature] First", "#13": "[Feature] Second"})
        self.links.update({"#12": ["#24"], "#24": ["#13"]})
        for target, prerequisite in [("#23", "#23"), ("#12", "#22"), ("#22", "#12"), ("#23", "#22")]:
            self.invoke("block", target, prerequisite, "--apply", success=False)
        self.assertEqual(self.writes, [])

    def test_siblings_with_the_same_parent_can_depend_on_each_other(self):
        self.parents = {"#22": "#12", "#23": "#12", "#12": "#1"}
        self.titles.update({"#12": "[Feature] Receipts", "#1": "[Epic] Expenses"})
        self.invoke("block", "#23", "#22", "--apply")
        self.assertEqual(self.held, ["#22"])

    def test_bug_can_wait_for_a_sibling_but_cannot_manage_it(self):
        self.parents = {"#22": "#12", "#23": "#12"}
        self.titles.update({"#12": "[Feature] Receipts", "#23": "[Bug] Wrong total"})
        self.invoke("block", "#23", "#22", "--apply")
        self.assertEqual((self.held, self.status), (["#22"], "Blocked"))
        self.invoke("release", "#23", "#22", "--verified", "--resume", "--apply")
        self.assertEqual((self.held, self.status), ([], "Backlog"))
        self.writes.clear()
        self.parents["#22"] = "#23"
        self.assertIn("cannot be a parent", self.invoke("block", "#23", "#22", "--apply", success=False))
        self.assertFalse(self.writes)

    def test_registration_and_card_preflight(self):
        self.invoke("block", "#23", "unknown#22", "--apply", success=False)
        self.missing = True
        self.invoke("block", "#23", "#22", "--apply", success=False)
        self.missing = False
        self.options.remove("Blocked")
        self.invoke("block", "#23", "#22", "--apply", success=False)
        self.status = "In progress"
        self.invoke("block", "#23", "#22", "--apply", success=False)
        self.assertEqual(self.writes, [])

    def test_missing_edge_and_partial_board_write_are_detected(self):
        self.ignored.add(dependencies.ADD)
        self.assertIn("verify", self.invoke("block", "#23", "#22", "--apply", success=False))
        self.assertEqual((self.status, self.held), ("Backlog", []))
        self.ignored = {states.MOVE}
        self.assertIn("verify", self.invoke("block", "#23", "#22", "--apply", success=False))
        self.assertEqual((self.status, self.held), ("Backlog", ["#22"]))
        self.ignored.clear()
        self.invoke("block", "#23", "#22", "--apply")
        self.assertEqual((self.status, self.held), ("Blocked", ["#22"]))

    def test_no_board_still_tracks_native_dependencies(self):
        self.config.write_text('{"boards":[]}', encoding="utf-8")
        self.invoke("block", "#23", "#22", "--apply")
        self.invoke("release", "#23", "#22", "--verified", "--resume", "--apply")
        self.assertEqual([q for q, _ in self.writes], [dependencies.ADD, dependencies.REMOVE])


if __name__ == "__main__":
    unittest.main()
