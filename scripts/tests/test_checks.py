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
ARGS = ["checks.py", "--repo", REPO, "--pr", "7", "--base", BASE, "--head", HEAD]


class CheckTests(unittest.TestCase):
    def setUp(self):
        self.pr = {
            "number": 7, "state": "open", "merged": False, "draft": False,
            "head": {"sha": HEAD, "ref": "fix", "repo": {"full_name": REPO}},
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
            "check_suite_id": 5, "event": "pull_request", "head_sha": HEAD, "run_attempt": 1,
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
        self.assertEqual(kwargs["timeout"], 210)
        self.assertEqual(kwargs["stderr"], subprocess.DEVNULL)
        path = cmd[-1].removeprefix(f"repos/{REPO}/")
        self.assertIn(path, self.api)
        if isinstance(self.api[path], list):
            self.assertEqual(cmd[6:8], ["--paginate", "--slurp"])
        return json.dumps(self.api[path])

    def invoke(self, *extra, handler=None, pr_job=True):
        jobs = ["--expect", NAME] if pr_job else []
        with patch.object(sys, "argv", [*ARGS, *jobs, *extra]), redirect_stdout(StringIO()) as out:
            with patch.object(subprocess, "check_output", side_effect=handler or self.get):
                checks.main()
        self.assertIn("Named checks passed", out.getvalue())
        return out.getvalue()

    def hold(self, *extra, **kwargs):
        with self.assertRaisesRegex(SystemExit, "Hold for verification"):
            self.invoke(*extra, **kwargs)

    def test_green_draft_is_internal_only(self):
        self.pr["draft"] = True
        self.hold()
        output = self.invoke("--draft")
        self.assertNotIn(f"{REPO}#7", output)
        self.assertIn("internal", output)
        self.job["conclusion"] = "failure"
        self.hold("--draft")
        self.job["conclusion"] = "success"
        self.pr["draft"] = False
        self.hold("--draft")
        self.assertIn(f"{REPO}#7", self.invoke())

    def test_missing_or_invalid_draft_status_holds_both_checks(self):
        del self.pr["draft"]
        for flags in ([], ["--draft"]):
            self.hold(*flags)
            for value in (None, 0, "false", 1):
                with patch.dict(self.pr, draft=value):
                    self.hold(*flags)

    def test_draft_changes_during_check(self):
        def toggle(cmd, **kwargs):
            if cmd[-1].endswith("actions/runs/1"):
                self.pr["draft"] = not self.pr["draft"]
            return self.get(cmd, **kwargs)
        self.hold(handler=toggle)
        self.hold("--draft", handler=toggle)

    def test_followup_push_requires_same_open_pr_and_remote_branch(self):
        args = ["--draft", "--before-push", "fix"]
        self.pr.update(draft=True, mergeable=None, merge_commit_sha=None)
        self.job["conclusion"] = "failure"  # A fix can address a failed job.
        with patch.object(sys, "argv", [*ARGS, *args]), redirect_stdout(StringIO()) as out:
            with patch.object(subprocess, "check_output", side_effect=self.get) as gh:
                checks.main()
        self.assertEqual(gh.call_count, 1)
        self.assertIn("before push", out.getvalue())
        self.assertNotIn("Named checks passed", out.getvalue())
        self.assertNotIn(f"{REPO}#7", out.getvalue())
        self.hold(*args)  # Never accept CI flags in this mode.
        for data, changes in (
            (self.pr, {"state": "closed"}), (self.pr, {"merged": True}),
            (self.pr, {"draft": False}), (self.pr["head"], {"sha": MERGE}),
            (self.pr["head"], {"ref": "other"}), (self.pr["head"], {"repo": None}),
            (self.pr["head"]["repo"], {"full_name": "someone/expenses"}),
            (self.pr["base"], {"ref": "other"}), (self.pr["base"], {"sha": HEAD}),
        ):
            with self.subTest(changes=changes), patch.dict(data, changes):
                self.hold(*args, pr_job=False)

    def test_checks_only_and_legacy(self):
        self.invoke()
        self.hold("--expect-status", "build")
        self.status[HEAD].update(total_count=1, state="success",
                                 statuses=[{"state": "success", "id": 9, "context": "build"}])
        self.invoke("--expect-status", "build")
        self.invoke("--expect-status", "build", pr_job=False)
        self.status[HEAD]["statuses"][0]["state"] = "error"
        self.status[HEAD]["state"] = "failure"
        self.hold("--expect-status", "build")
        self.assertIn("error", self.invoke())

    def test_names_must_come_from_application_policy(self):
        self.hold(pr_job=False)
        self.hold("--expect-status", " ")
        self.hold("--expect", "")

    def test_legacy_only_needs_current_complete_status_evidence(self):
        self.runs[HEAD][0].update(total_count=0, check_runs=[])
        status = {"context": "build", "state": "success", "id": 1}
        self.status[HEAD].update(total_count=1, state="success", statuses=[status])
        self.invoke("--expect-status", "build", pr_job=False)
        self.status[HEAD]["state"] = "pending"
        self.hold("--expect-status", "build", pr_job=False)
        status["state"] = "pending"
        self.hold("--expect-status", "build", pr_job=False)
        self.status[HEAD].update(total_count=2, statuses=[status, dict(status, state="success", id=2)])
        self.hold("--expect-status", "build", pr_job=False)

    def test_pr_and_push_are_separate_requirements(self):
        self.hold("--expect-push", NAME)
        push = dict(self.job, id=3, check_suite={"id": 6},
                    details_url=f"https://github.com/{REPO}/actions/runs/8/job/3")
        self.api["actions/runs/8"] = dict(self.run, event="push", check_suite_id=6, pull_requests=[])
        self.runs[HEAD][0].update(total_count=2, check_runs=[push, self.job])
        self.invoke()
        self.invoke("--expect-push", NAME)
        push["conclusion"] = "failure"
        self.hold("--expect-push", NAME)
        push["conclusion"] = "success"
        self.job["conclusion"] = "skipped"
        self.hold()
        self.invoke("--expect-push", NAME, pr_job=False)
        self.api["actions/runs/8"]["head_sha"] = BASE
        self.hold("--expect-push", NAME, pr_job=False)

    def test_ambiguous_results_of_same_event(self):
        other = dict(self.job, id=3, check_suite={"id": 6}, conclusion="skipped",
                     details_url=f"https://github.com/{REPO}/actions/runs/8/job/3")
        self.api["actions/runs/8"] = dict(self.run, check_suite_id=6)
        self.runs[HEAD][0].update(total_count=2, check_runs=[self.job, other])
        self.hold()

    def test_green_job_requires_a_completed_successful_workflow(self):
        for status, conclusion in [
            ("in_progress", None), ("in_progress", "success"), ("completed", "failure"),
        ]:
            with self.subTest(status=status, conclusion=conclusion):
                self.run.update(status=status, conclusion=conclusion)
                self.hold()

    def test_same_commits_on_a_different_pr_do_not_count(self):
        self.run["pull_requests"][0]["number"] = 8
        self.hold()

    def test_workflow_rerun_is_visible_and_still_passes(self):
        first = self.invoke()
        self.assertIn("attempt 1", first)
        self.assertNotIn("Review earlier attempts", first)
        for attempt in (2, 3):
            self.run["run_attempt"] = attempt
            self.assertIn(f"Workflow passed on attempt {attempt}. Review earlier attempts", self.invoke())

    def test_missing_attempt_does_not_imply_a_first_pass(self):
        del self.run["run_attempt"]
        self.assertIn("attempt unknown", self.invoke())

    def test_unknown_job_url(self):
        self.job["details_url"] = "https://github.com/example/unrelated/actions/runs/1/job/2"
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

    def test_complete_pagination_and_app_selected_jobs(self):
        self.runs[HEAD][0]["total_count"] = 2
        self.hold()
        other = dict(self.job, id=3, name="other", conclusion="failure",
                     details_url=f"https://github.com/{REPO}/actions/runs/1/job/3")
        self.runs[HEAD].append({"total_count": 2, "check_runs": [other]})
        for outcome in ("failure", "neutral", "skipped", "cancelled"):
            with self.subTest(outcome=outcome):
                other["conclusion"] = outcome
                self.assertIn(outcome, self.invoke())
                self.hold("--expect", "other")
        self.runs[MERGE][0].update(total_count=1, check_runs=[dict(other, head_sha=MERGE, status="pending")])
        self.assertIn("pending", self.invoke())
        self.runs[MERGE][0]["check_runs"][0]["head_sha"] = BASE
        self.hold()

    def test_counts_and_merge_are_checked_even_on_clean_head(self):
        with patch.dict(self.api[f"commits/{HEAD}/check-suites?per_page=1"], total_count=1001):
            self.hold()
        with patch.dict(self.pr, merge_commit_sha=None):
            self.hold()
        self.runs[HEAD][0].update(total_count=2, check_runs=[self.job, self.job])
        self.hold()

    def test_pr_moves_during_read(self):
        def move(cmd, **kwargs):
            if cmd[-1].endswith("actions/runs/1"):
                self.pr["head"]["sha"] = BASE
            return self.get(cmd, **kwargs)
        self.hold(handler=move)

    def test_timeout_holds_without_revealing_private_details_or_retrying(self):
        timeout = subprocess.TimeoutExpired("sensitive log", 210, output=b"private detail", stderr=b"private detail")
        with patch.object(sys, "argv", [*ARGS, "--expect", NAME]), redirect_stdout(StringIO()) as out:
            with patch.object(subprocess, "check_output", side_effect=timeout) as gh:
                with self.assertRaisesRegex(SystemExit, "Hold for verification") as stopped:
                    checks.main()
        gh.assert_called_once()
        self.assertEqual(out.getvalue(), "")
        reason = str(stopped.exception)
        self.assertIn("210 seconds", reason)
        self.assertIn("gh auth status", reason)
        self.assertNotIn("sensitive log", reason)
        self.assertNotIn("private detail", reason)

    def test_unavailable_or_malformed(self):
        self.hold(handler=FileNotFoundError())
        self.hold(handler=lambda *args, **kwargs: "not JSON")
        self.hold("--base", "abcdef")
