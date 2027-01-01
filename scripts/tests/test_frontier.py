"""An offline product with two features that both wait for a decision."""

from contextlib import redirect_stdout, redirect_stderr
from io import StringIO
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import autonomy
import frontier
import boards
import states


def url(n):
    return f"https://github.com/example/team/issues/{n}"


def links(numbers):
    return {"totalCount": len(numbers), "nodes": [{"url": url(n)} for n in numbers]}


def worker(n, repo="example/web", path=None, **extra):
    return {"issue": f"#{n}", "targets": {repo: [path or f"src/task{n}"]}, "resources": [], **extra}


class FrontierTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve() / ".ai-os"
        self.root.mkdir()
        brain = self.root.parent
        (brain / "products").mkdir(parents=True)
        (brain / "programs.md").write_text("[Dispatch](products/dispatch.md)")
        (brain / "products/dispatch.md").write_text(
            "- **Issue tracker** — example/team\n- **GitHub Project** — https://github.com/orgs/example/projects/2\n"
            "- **Source** — https://github.com/example/web\n- **Source** — https://github.com/example/api\n")
        self.board = {"product": "dispatch", "owner": "example", "number": 2, "tracker": "example/team"}
        (self.root / "boards.json").write_text(json.dumps({"boards": [self.board]}))
        self.policy = {"organization": {"level": "Deliver"}, "products": {}, "repositories": {}, "stories": {}}
        self.parents = {20: 10, 30: 10, 40: 10, 50: 10, 21: 20, 22: 20, 23: 20, 31: 30, 41: 40, 51: 50}
        self.links = {23: [21, 22], 30: [20], 40: [20], 50: [30, 40]}
        self.status = {10: "In progress", 20: "In progress"}
        self.closed = set()
        self.types, self.titles = {}, {}
        for module in (states, frontier, autonomy):
            mock = patch.object(module, "__file__", str(self.root.parent / "scripts" / Path(module.__file__).name))
            mock.start()
            self.addCleanup(mock.stop)
        mock = patch.object(boards, "graphql", self.project)
        mock.start()
        self.addCleanup(mock.stop)
        mock = patch.object(states, "graphql", self.github)
        mock.start()
        self.addCleanup(mock.stop)

    def project(self, query, **variables):
        self.assertEqual(query, frontier.IN_USE)
        second = variables["after"] is not None
        cards = [{"status": {"name": state}, "content": {"__typename": "Issue", "url": url(n),
                  "assignees": {"totalCount": 0}}} for n, state in self.status.items() if n != 10]
        return {"repositoryOwner": {"projectV2": {"items": {"nodes": cards if second else [],
                "pageInfo": {"hasNextPage": not second, "endCursor": "next"}}}}}

    def github(self, query, **variables):
        self.assertTrue(query.startswith("query"), "no writes on an ineligible claim or a wave")
        n = int(variables["url"].split("/")[-1])
        parent = self.parents.get(n)
        kind = "Decision" if n == 23 else "Feature" if n in self.parents.values() else "Story"
        card = {"id": str(n), "status": {"name": self.status.get(n, "Backlog")}, "isArchived": False,
                "project": {"owner": {"login": "example"}, "number": 2}}
        return {"viewer": {"login": "me"}, "resource": {
            "id": str(n), "number": n, "url": url(n), "state": "CLOSED" if n in self.closed else "OPEN",
            "title": self.titles.get(n, f"Task {n}"), "issueType": {"name": self.types.get(n, kind)},
            "repository": {"nameWithOwner": "example/team"},
            "assignees": {"nodes": []}, "parent": {"url": url(parent)} if parent else None,
            "projectItems": {"totalCount": 1, "nodes": [card]}, "blockedBy": links(self.links.get(n, [])),
            "subIssues": links([c for c, p in self.parents.items() if p == n])}}

    def run_cli(self, *items, capacity=8, ref="#10", error=None):
        (self.root / "autonomy.json").write_text(json.dumps(self.policy))
        argv = [ref, "--product", "dispatch"]
        if items:
            path = self.root / "private.json"
            path.write_text(json.dumps({"capacity": capacity, "items": items}))
            argv.extend(["--wave", str(path)])
        out, err = StringIO(), StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            if error:
                with self.assertRaises(SystemExit):
                    frontier.main(argv)
                self.assertIn(error, err.getvalue())
                self.assertEqual(out.getvalue(), "")
            else:
                frontier.main(argv)
        return out.getvalue()

    def test_native_links_and_blocked_ancestors_override_a_backlog_card(self):
        report = self.run_cli()
        self.assertIn("example/team#23 needs example/team#21, example/team#22", report)
        self.assertIn("example/team#31 (work) · example/team#30 needs example/team#20", report)
        wave = self.run_cli(*map(worker, [21, 22, 31, 41, 51]))
        self.assertEqual(wave.count("START"), 2)
        self.assertIn("WAIT example/team#51 (example/team#50 needs example/team#30, example/team#40", wave)
        with self.assertRaisesRegex(states.Stop, "#30 needs example/team#20"):
            states.claim("#31", [self.board], "dispatch")
        self.links.clear()
        self.status[10] = "Blocked"
        with self.assertRaisesRegex(states.Stop, "Parent example/team#10 is Blocked"):
            states.claim("#31", [self.board], "dispatch")
        self.assertNotIn("START", self.run_cli(worker(31), ref="#30"))

    def test_bugs_and_stories_share_slots_and_inherit_feature_blockers(self):
        self.types.update({21: "Bug", 22: "Task", 31: "Bug"})
        self.titles[22] = "[Bug] Wrong total"
        self.assertIn("example/team#31 (work) · example/team#30 needs example/team#20", self.run_cli())
        self.links.clear()
        wave = self.run_cli(worker(21), worker(22), worker(41))
        self.assertIn("START example/team#21", wave)
        self.assertIn("START example/team#22", wave)
        self.assertIn("WAIT example/team#41 (capacity)", wave)
        self.status[21] = "In progress"
        wave = self.run_cli(worker(21, active=True), worker(41), worker(22))
        self.assertIn("START example/team#41", wave)
        self.assertIn("WAIT example/team#22 (capacity)", wave)
        self.links[22] = [21]
        self.assertIn("needs example/team#21", self.run_cli(worker(21, active=True), worker(22)))
        del self.parents[31]
        self.assertIn("START example/team#31", self.run_cli(worker(21, active=True), worker(31), ref="#31"))

    def test_bug_cannot_manage_children_or_use_a_story_as_its_feature(self):
        self.types[20] = "Bug"
        self.run_cli(error="cannot be a parent")
        self.types.update({20: "Story", 21: "Bug"})
        self.run_cli(worker(21), ref="#21", error="cannot be a parent")
        with self.assertRaisesRegex(states.Stop, "cannot be a parent"):
            states.claim("#21", [self.board], "dispatch")
        self.types[20] = "Epic"
        self.run_cli(worker(21), ref="#21", error="under a feature")
        with self.assertRaisesRegex(states.Stop, "under a feature"):
            states.claim("#21", [self.board], "dispatch")

    def test_no_decision_worker_and_no_release_on_closure(self):
        self.closed.add(20)
        self.assertNotIn("START", self.run_cli(worker(31)))
        self.run_cli(worker(23), error="individual worker task")
        self.run_cli(worker(30), error="individual worker task")
        self.links.clear()
        self.assertIn("needs an owner decision", self.run_cli())

    def test_tiers_share_one_pool_across_features_and_managers_do_not_count(self):
        self.links.clear()
        for level, total in (("Assist", 0), ("Implement", 1), ("Deliver", 2), ("Delegate", 4), ("Direct", 5)):
            self.policy["organization"]["level"] = level
            result = self.run_cli(*map(worker, [21, 22, 31, 41, 51]))
            self.assertEqual(result.count("START"), total, result)
        self.assertEqual(self.run_cli(worker(21), worker(41), capacity=1).count("START"), 1)
        self.policy["products"]["dispatch"] = {"concurrency": 1}
        self.assertIn("WAIT example/team#41 (capacity)", self.run_cli(worker(21), worker(41)))

    def test_active_work_in_another_feature_reserves_first(self):
        self.links.clear()
        self.status[41] = "In progress"
        self.run_cli(worker(21), error="Include active work")
        self.run_cli(worker(21), ref="#21", error="Include active work")
        self.run_cli(worker(21), ref="#20", error="Include active work")
        result = self.run_cli(worker(21), worker(22), worker(41, active=True))
        self.assertIn("WAIT example/team#22 (capacity)", result)
        self.assertIn("ACTIVE example/team#41", result)
        self.run_cli(worker(21), worker(41), ref="#20", error="outside the requested scope")
        self.assertIn("WAIT example/team#21 (capacity)",
                      self.run_cli(worker(21), worker(41, active=True), ref="#20", capacity=1))

    def test_human_reservation_holds_paths_but_leaves_workers_available(self):
        self.links.clear()
        self.status[41] = "In progress"
        self.policy["stories"]["example/team#41"] = {"level": "Assist"}
        result = self.run_cli(worker(21), worker(22, path="src/task41"), worker(41, human=True, active=True), capacity=1)
        self.assertIn("START example/team#21", result)
        self.assertIn("reserves example/web/src/task41", result)

    def test_untracked_contributor_and_batch_validation_protect_scope_without_an_issue(self):
        self.links.clear()
        work = {"reservation": "editing", "targets": {"example/web": ["src/task21"]}, "resources": []}
        test = {"reservation": "batch", "targets": {}, "resources": ["account:demo"]}
        result = self.run_cli(worker(21), worker(22, resources=["account:demo"]), worker(41), work, test, capacity=1)
        self.assertIn("WAIT example/team#21 (editing reserves", result)
        self.assertIn("WAIT example/team#22 (batch reserves", result)
        self.assertIn("START example/team#41", result)
        self.run_cli(worker(21), work, work, error="repeated item")
        self.run_cli(worker(21), dict(work, reservation="example/team#21"), error="short reservation")

    def test_product_paths_and_shared_resources(self):
        self.links.clear()
        for first, second, reason in (
                (worker(21, path="db"), worker(31, path="DB/schema"), "reserves example/web/db"),
                (worker(21, path="."), worker(31), "reserves example/web"),
                (worker(21, resources=["device:tablet"]), worker(31, repo="example/api", resources=["device:tablet"]),
                 "reserves device:tablet")):
            self.assertIn(reason, self.run_cli(first, second))
        self.assertEqual(self.run_cli(worker(21, path="src"), worker(31, repo="example/api", path="src")).count("START"), 2)
        self.run_cli(worker(21, repo="example/private"), error="registered application")
        self.run_cli(worker(21, path="../api"), error="example/team#21 in example/web: invalid path '../api'")
        self.run_cli(worker(21), worker(21), error="duplicate issue")

    def test_frameworks_share_contracts_only_when_explicitly_reserved(self):
        self.links.clear()
        ui = worker(21, path="app/api/customers/[id]/route.ts")
        api = worker(31, repo="example/api", path="Controllers/CustomersController.cs")
        self.assertEqual(self.run_cli(ui, api).count("START"), 2)
        for item in (ui, api):
            item["resources"] = ["contract:customers-read"]
        self.assertIn("WAIT example/team#31 (example/team#21 reserves contract:customers-read)",
                      self.run_cli(ui, api))

    def test_literal_paths_obey_repo_directory_and_human_reservations(self):
        self.links.clear()
        path = "app/(docs)/[[...slug]]/page.tsx"
        editing = {"reservation": "editing", "targets": {"example/web": ["app/(docs)/[[...slug]]"]},
                   "resources": []}
        result = self.run_cli(worker(21, path=path), worker(22, path="app/(docs)/guide/page.tsx"),
                              worker(31, repo="example/api", path=path), editing)
        self.assertIn("WAIT example/team#21 (editing reserves example/web/app/(docs)/[[...slug]])", result)
        self.assertEqual(result.count("START"), 2)
        self.assertIn("WAIT example/team#31 (example/team#21 reserves example/web)",
                      self.run_cli(worker(21, path="."), worker(31, path=path)))

    def test_bad_targets_name_the_story_or_reservation_repo_and_path(self):
        self.links.clear()
        bad = worker(31)
        bad["targets"]["example/api"] = ["src/{id:int}", "src/*/server"]
        self.run_cli(worker(21), bad, error="example/team#31 in example/api: invalid path 'src/*/server'")
        bad["targets"]["example/api"] = ["src/[id]", "src/[id]"]
        self.run_cli(bad, error="example/team#31 in example/api: repeated path 'src/[id]'")
        editing = {"reservation": "editing", "targets": {"example/web": ["C:/path"]}, "resources": []}
        self.run_cli(worker(21), editing, error="editing in example/web: invalid path 'C:/path'")
        self.run_cli(worker(21, path="/customers/{id}"), capacity=0,
                     error="example/team#21 in example/web: invalid path '/customers/{id}'")

    def test_human_only_stories_and_conditions(self):
        self.policy["stories"]["example/team#21"] = {"level": "Assist"}
        self.policy["repositories"]["example/api"] = {"exceptions": {"Sensitive": ["implementation"]}}
        result = self.run_cli(worker(21), worker(22, "example/api", exceptions={"example/api": ["Sensitive"]}))
        self.assertEqual(result.count("human implementation"), 2)

    def test_parent_cycle_is_rejected(self):
        self.links[20] = [31]
        self.run_cli(worker(21), error="Dependency cycle")
