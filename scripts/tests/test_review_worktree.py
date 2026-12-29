"""Exercise checker receipts across separate CLI calls in disposable, offline repositories."""

import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

HELPER = Path(__file__).resolve().parents[1] / "review_worktree.py"
ISSUE = "https://github.com/example/team/issues/21"
OTHER = "https://github.com/example/web/issues/21"
FLAGS = ("--evidence-saved", "--released")


class ReviewWorktreeTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()
        self.repo = self.root / "test app"
        self.repo.mkdir()
        self.env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
        self.env.update(HOME=str(self.root), GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM="1",
                        GIT_CONFIG_COUNT="1", GIT_CONFIG_KEY_0="core.hooksPath", GIT_CONFIG_VALUE_0=os.devnull,
                        GIT_ALLOW_PROTOCOL="", GIT_AUTHOR_NAME="Fixture", GIT_COMMITTER_NAME="Fixture",
                        GIT_AUTHOR_EMAIL="test@example.invalid", GIT_COMMITTER_EMAIL="test@example.invalid")
        self.git("init", "-qb", "main", "--template=")
        (self.repo / ".gitignore").write_text("ignored.log\n")
        (self.repo / "tracked").write_text("baseline\n")
        self.git("add", ".")
        self.git("commit", "-qm", "baseline")
        self.git("commit", "--allow-empty", "-qm", "review target")
        self.sha = self.git("rev-parse", "HEAD")

    def git(self, *args, cwd=None):
        return subprocess.check_output(["git", *args], cwd=cwd or self.repo, env=self.env,
                                       text=True, timeout=15).strip()

    def cli(self, action, *args, issue=ISSUE, success=True):
        result = subprocess.run([sys.executable, "-B", HELPER, action, "--repo", self.repo, "--issue", issue, *args],
                                cwd=self.root, env=self.env, capture_output=True, text=True, timeout=30)
        if success is not None:
            self.assertEqual(result.returncode == 0, success, result)
        return result.stdout

    def create(self, name, role="reviewer", issue=ISSUE, sha=None):
        path, sha = self.root / name, sha or self.sha
        receipt = json.loads(self.cli("create", "--role", role, "--path", path, "--sha", sha, issue=issue))
        self.assertTrue(receipt["id"])
        self.assertEqual((receipt["role"], receipt["issue"], receipt["path"], receipt["sha"]),
                         (role, issue, str(path), sha))
        self.assertEqual(self.git("rev-parse", "HEAD", cwd=path), sha)
        self.assertEqual(self.git("rev-parse", "--abbrev-ref", "HEAD", cwd=path), "HEAD")
        return receipt

    def inventory(self, issue=ISSUE):
        return json.loads(self.cli("list", issue=issue))

    def test_recover_interrupted_checks_and_remove_only_the_selected_receipt(self):
        builder = self.root / "builder"
        self.git("worktree", "add", "-q", "--detach", builder)
        review = self.create("first review")
        verify = self.create("verify", "verifier")
        separate = self.create("another issue", issue=OTHER)
        self.assertCountEqual(self.inventory(), [review, verify])
        self.assertEqual(self.inventory(OTHER), [separate])

        # An unrelated missing checkout must keep its registration even if eligible for pruning.
        missing = self.root / "offline"
        self.git("worktree", "add", "-q", "--detach", missing)
        missing.rename(self.root / "moved")
        for path in (self.repo, builder):
            (path / "tracked").write_text("unfinished work\n")

        recovered = next(item for item in self.inventory() if item["role"] == "reviewer")
        trace = self.root / "remove.jsonl"
        self.env["GIT_TRACE2_EVENT"] = str(trace)
        self.cli("remove", "--id", recovered["id"], *FLAGS)
        del self.env["GIT_TRACE2_EVENT"]
        calls = [event["argv"] for event in map(json.loads, trace.read_text().splitlines())
                 if event["event"] == "start"]
        removals = [args[args.index("worktree") + 1:] for args in calls if "worktree" in args and "remove" in args]
        self.assertEqual(removals, [["remove", review["path"]]])
        self.assertFalse(Path(review["path"]).exists())
        self.assertEqual(self.inventory(), [verify])
        self.assertEqual(self.inventory(OTHER), [separate])
        remaining = self.git("worktree", "list", "--porcelain")
        for path in (self.repo, builder, missing, verify["path"], separate["path"]):
            self.assertIn(f"worktree {path}\n", remaining)
        self.cli("remove", "--id", recovered["id"], *FLAGS, success=None)
        self.assertEqual(self.git("worktree", "list", "--porcelain"), remaining)
        for path in (self.repo, builder):
            self.assertEqual((path / "tracked").read_text(), "unfinished work\n")
        self.cli("remove", "--id", verify["id"], *FLAGS)
        self.assertEqual(self.inventory(), [])
        self.assertEqual(self.inventory(OTHER), [separate])

    def test_refuse_builder_unknown_commit_and_existing_path(self):
        target = self.root / "candidate"
        for role, sha in (("builder", self.sha), ("reviewer", "f" * len(self.sha)), ("verifier", "HEAD")):
            with self.subTest(role=role, sha=sha):
                self.cli("create", "--role", role, "--path", target, "--sha", sha, success=False)
                self.assertFalse(target.exists())
        target.mkdir()
        (target / "notes").write_text("keep")
        self.cli("create", "--role", "reviewer", "--path", target, "--sha", self.sha, success=False)
        self.assertEqual((target / "notes").read_text(), "keep")
        self.assertEqual(self.inventory(), [])

    def test_receipt_issue_and_both_confirmations_are_required(self):
        review = self.create("review")
        for flags in ((), FLAGS[:1], FLAGS[1:]):
            self.cli("remove", "--id", review["id"], *flags, success=False)
        self.cli("remove", "--id", review["id"], *FLAGS, issue=OTHER, success=False)
        self.cli("remove", "--id", "0" * len(review["id"]), *FLAGS, success=False)
        self.assertTrue(Path(review["path"]).is_dir())
        self.assertEqual(self.inventory(), [review])

    def test_refuse_dirty_untracked_and_ignored_files(self):
        for name in ("tracked", "notes", "ignored.log"):
            with self.subTest(name=name):
                receipt = self.create("checker " + name)
                file = Path(receipt["path"]) / name
                file.write_text("unsaved work")
                self.cli("remove", "--id", receipt["id"], *FLAGS, success=False)
                self.assertEqual(file.read_text(), "unsaved work")

    def test_refuse_locked_attached_or_changed_checkout(self):
        receipt = self.create("verify", "verifier")
        path = Path(receipt["path"])
        args = ("remove", "--id", receipt["id"], *FLAGS)
        self.git("worktree", "lock", path)
        self.cli(*args, success=False)
        self.git("worktree", "unlock", path)
        self.git("switch", "-qc", "new-work", cwd=path)
        self.cli(*args, success=False)
        self.assertEqual(self.git("branch", "--show-current", cwd=path), "new-work")
        earlier = self.git("rev-parse", "HEAD^")
        self.git("switch", "-q", "--detach", earlier, cwd=path)
        self.cli(*args, success=False)
        self.assertEqual(self.git("rev-parse", "HEAD", cwd=path), earlier)

    def test_preserve_detached_work_even_after_switching_back(self):
        review = self.create("review")
        path = Path(review["path"])
        self.git("commit", "-qm", "keep my experiment", "--allow-empty", cwd=path)
        experiment = self.git("rev-parse", "HEAD", cwd=path)
        self.git("switch", "--quiet", "--detach", self.sha, cwd=path)
        self.cli("remove", "--id", review["id"], *FLAGS, success=False)
        self.assertIn(experiment, self.git("reflog", "show", "--format=%H", "HEAD", cwd=path))

    def test_preserve_in_progress_bisect(self):
        review = self.create("review")
        self.git("bisect", "start", cwd=review["path"])
        self.cli("remove", "--id", review["id"], *FLAGS, success=False)
        self.assertTrue(Path(review["path"]).exists())

    def test_old_id_cannot_remove_another_round_using_the_same_path(self):
        first = self.create("round")
        self.cli("remove", "--id", first["id"], *FLAGS)
        current = self.create("round")
        self.assertNotEqual(first["id"], current["id"])
        self.cli("remove", "--id", first["id"], *FLAGS, success=False)
        self.assertEqual(self.inventory(), [current])
        self.assertTrue(Path(current["path"]).exists())

    def test_refuse_unpreserved_tip_until_tag_restored(self):
        sha = self.git("commit-tree", "HEAD^{tree}", "-m", "independent revision")
        self.git("tag", "snapshot", sha)
        receipt = self.create("review", sha=sha)
        self.git("tag", "-d", "snapshot")
        self.cli("remove", "--id", receipt["id"], *FLAGS, success=False)
        self.assertEqual(self.git("rev-parse", "HEAD", cwd=receipt["path"]), sha)
        self.git("tag", "snapshot", sha)
        self.cli("remove", "--id", receipt["id"], *FLAGS)
        self.assertEqual(self.git("rev-parse", "snapshot"), sha)
        self.assertFalse(Path(receipt["path"]).exists())
