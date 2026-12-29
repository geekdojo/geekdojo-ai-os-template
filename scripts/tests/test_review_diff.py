"""Exercise the offline comparison in a disposable repository with no remotes."""

import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

HELPER = Path(__file__).resolve().parents[1] / "review_diff.py"


class ReviewDiffTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        tmp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(tmp.cleanup)
        cls.repo = tmp.name
        cls.env = {key: value for key, value in os.environ.items() if not key.startswith("GIT_")}
        cls.env.update(GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM="1",
                       GIT_CONFIG_COUNT="1", GIT_CONFIG_KEY_0="core.hooksPath",
                       GIT_CONFIG_VALUE_0=os.devnull, GIT_ALLOW_PROTOCOL="",
                       GIT_AUTHOR_NAME="Fixture", GIT_AUTHOR_EMAIL="test@example.invalid",
                       GIT_COMMITTER_NAME="Fixture", GIT_COMMITTER_EMAIL="test@example.invalid")

        def git(*args, data=b""):
            return subprocess.check_output(["git", *args], cwd=cls.repo, env=cls.env,
                                           input=data, timeout=15).decode().strip()

        def revision(files, *parents):
            tree = []
            for name, (mode, value) in files.items():
                blob = git("hash-object", "-w", "--stdin", data=value)
                tree.append(f"{mode} blob {blob}\t{name}\n")
            oid = git("mktree", data="".join(tree).encode())
            return git("commit-tree", oid, *(arg for p in parents for arg in ("-p", p)), "-m", "fixture")

        git("init", "--quiet", "--bare", "--template=")
        first = {"binary": ("100644", b"\0old")}
        story = {"binary": ("100644", b"\0new")}
        unrelated = {"readme": ("100644", b"New instructions")}
        cls.start = revision(first)
        cls.reviewed = revision(story, cls.start)
        cls.base = revision(first | unrelated, cls.start)
        cls.clean = revision(story | unrelated, cls.base, cls.reviewed)
        cls.rebased = revision(story | unrelated, cls.base)
        cls.changed = revision({"binary": ("100644", b"\0other")} | unrelated, cls.base)
        cls.mode = revision({"binary": ("100755", b"\0new")} | unrelated, cls.base)
        cls.renamed = revision({"moved": story["binary"]} | unrelated, cls.base)
        cls.hidden = revision(story, cls.base)
        cls.unrelated = revision(first | unrelated)
        cls.diverged = revision(story | unrelated, cls.unrelated)

    def check(self, head, *, clean=True, base=None, succeeds=False):
        command = [sys.executable, "-IB", HELPER, "--repo", self.repo,
                   "--reviewed-base", self.start, "--reviewed-head", self.reviewed,
                   "--base", base or self.base, "--head", head]
        if clean:
            command.append("--clean-refresh")
        result = subprocess.run(command, env=self.env, capture_output=True, text=True, timeout=30)
        if succeeds:
            self.assertEqual(result.returncode, 0, result)
            self.assertIn("only after current repository CI passes", result.stdout)
        else:
            self.assertEqual(result.returncode, 1, result)
            self.assertIn("Fresh review required", result.stderr)

    def test_clean_merge_and_rebase(self):
        self.check(self.clean, succeeds=True)
        self.check(self.rebased, succeeds=True)

    def test_conflicts_or_uncertain_refresh_require_review_even_if_identical(self):
        self.check(self.clean, clean=False)

    def test_changed_content_mode_path_and_dropped_base_file(self):
        for sha in (self.changed, self.mode, self.renamed, self.hidden):
            with self.subTest(head=sha):
                self.check(sha)

    def test_no_advance_unrelated_or_missing_commit(self):
        self.check(self.reviewed, base=self.start)
        self.check(self.diverged, base=self.unrelated)
        self.check(self.reviewed)
        self.check("f" * 40)
        self.check("HEAD")
