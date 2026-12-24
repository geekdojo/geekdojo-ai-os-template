"""Drive checks.py against synthetic GitHub responses without credentials."""

from contextlib import redirect_stdout
import importlib.util
from io import StringIO
import json
from pathlib import Path
import subprocess
import sys
import unittest
from unittest.mock import patch

spec = importlib.util.spec_from_file_location("checks", Path(__file__).resolve().parents[1] / "checks.py")
checks = importlib.util.module_from_spec(spec)
spec.loader.exec_module(checks)

HEAD, BASE, MERGE = ("a" * 40, "b" * 40, "c" * 40)
NAME = "AI OS verification"
REPO = "example/expenses"
ARGS = ["checks.py", "--repo", REPO, "--pr", "7", "--base", BASE, "--head", HEAD, "--expect", NAME]


class CheckTests(unittest.TestCase):
    def setUp(self):
        self.pr = {
            "number": 7, "state": "open", "merged": False, "head": {"sha": HEAD},
            "base": {"repo": {"full_name": REPO}, "ref": "main", "sha": BASE},
            "mergeable": True, "merge_commit_sha": MERGE,
        }
        self.ref = {"ref": "refs/heads/main", "object": {"sha": BASE}}
        self.parents = [{"sha": BASE}, {"sha": HEAD}]
        self.job = {
            "name": NAME, "id": 2, "head_sha": HEAD, "app": {"slug": "github-actions"},
            "status": "completed", "conclusion": "success", "check_suite": {"id": 5},
            "details_url": f"https://github.com/{REPO}/actions/runs/1/job/2",
        }
        self.run = {
            "check_suite_id": 5, "event": "pull_request", "head_sha": HEAD,
            "status": "completed", "conclusion": "success", "path": ".github/workflows/ai-os.yml",
            "pull_requests": [{"number": 7, "head": {"sha": HEAD}, "base": {"sha": BASE}}],
        }
        self.api = {
            "pulls/7": self.pr, "git/ref/heads/main": self.ref,
            f"git/commits/{MERGE}": {"parents": self.parents}, "actions/runs/1": self.run,
        }
        self.runs, self.status = {}, {}
        for sha in [HEAD, MERGE]:
            self.runs[sha] = [{"total_count": 0, "check_runs": []}]
            self.status[sha] = {"total_count": 0, "sha": sha, "state": "pending", "statuses": []}
            self.api[f"commits/{sha}/check-suites?per_page=1"] = {"total_count": 1}
            self.api[f"commits/{sha}/check-runs?filter=latest&per_page=100"] = self.runs[sha]
            self.api[f"commits/{sha}/status?per_page=100"] = [self.status[sha]]
        self.runs[HEAD][0].update(total_count=1, check_runs=[self.job])

    def get(self, cmd, **kwargs):
        self.assertEqual(cmd[:6], ["gh", "api", "--hostname", "github.com", "--method", "GET"])
        path = cmd[-1].removeprefix(f"repos/{REPO}/")
        self.assertIn(path, self.api)
        if isinstance(self.api[path], list):
            self.assertEqual(cmd[6:8], ["--paginate", "--slurp"])
        return json.dumps(self.api[path])

    def invoke(self, *extra, handler=None):
        with patch.object(sys, "argv", [*ARGS, *extra]), redirect_stdout(StringIO()) as out:
            with patch.object(subprocess, "check_output", side_effect=handler or self.get):
                checks.main()
        self.assertIn("CI snapshot green", out.getvalue())

    def hold(self, *extra, handler=None):
        with self.assertRaisesRegex(SystemExit, "Hold for verification"):
            self.invoke(*extra, handler=handler)

    def test_checks_only_and_legacy(self):
        self.invoke()
        self.hold("--expect-status", "build")
        self.status[HEAD].update(total_count=1, state="success",
                                 statuses=[{"state": "success", "id": 9, "context": "build"}])
        self.invoke("--expect-status", "build")
        self.status[HEAD]["statuses"][0]["state"] = "error"
        self.hold()

    def test_missing_or_ambiguous(self):
        self.hold("--expect", "another job")
        self.runs[HEAD][0].update(total_count=2, check_runs=[self.job, dict(self.job, id=3)])
        self.hold()
        self.runs[HEAD][0].update(total_count=0, check_runs=[])
        self.status[HEAD].update(total_count=1, state="success",
                                 statuses=[{"state": "success", "id": 8, "context": NAME}])
        self.hold()

    def test_untrusted_or_stale_results(self):
        for field, value in [
            ("conclusion", "skipped"), ("conclusion", "neutral"), ("status", "queued"),
            ("conclusion", "cancelled"), ("conclusion", None), ("status", "unknown"),
            ("head_sha", BASE), ("app", {"slug": "other"}),
        ]:
            with self.subTest(field=field, value=value), patch.dict(self.job, {field: value}):
                self.hold()
        for data, changes in [
            (self.pr, {"state": "closed"}), (self.pr, {"head": {"sha": BASE}}),
            (self.pr, {"mergeable": None}), (self.pr["base"], {"ref": "other"}),
            (self.ref["object"], {"sha": MERGE}), (self.parents[0], {"sha": MERGE}),
            (self.run, {"event": "workflow_dispatch"}), (self.run, {"pull_requests": []}),
            (self.run["pull_requests"][0]["base"], {"sha": HEAD}), (self.run, {"check_suite_id": 99}),
            (self.status[HEAD], {"sha": MERGE}), (self.status[MERGE], {"state": "failure"}),
        ]:
            with self.subTest(changes=changes), patch.dict(data, changes):
                self.hold()

    def test_incomplete_or_red_later_page(self):
        self.runs[HEAD][0]["total_count"] = 2
        self.hold()
        other = dict(self.job, id=3, name="other", conclusion="failure")
        self.runs[HEAD].append({"total_count": 2, "check_runs": [other]})
        self.hold()
        other["conclusion"] = "success"
        self.invoke()
        self.runs[MERGE][0].update(total_count=1, check_runs=[dict(other, head_sha=MERGE, status="pending")])
        self.hold()

    def test_pr_moves_during_read(self):
        def move(cmd, **kwargs):
            if cmd[-1].endswith("actions/runs/1"):
                self.pr["head"]["sha"] = BASE
            return self.get(cmd, **kwargs)
        self.hold(handler=move)

    def test_unavailable_or_malformed(self):
        self.hold(handler=FileNotFoundError())
        self.hold(handler=lambda *args, **kwargs: "not JSON")
        self.hold("--base", "abcdef")
