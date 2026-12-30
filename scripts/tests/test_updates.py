"""No real repositories, GitHub calls, downloads, remote writes or plugin installations."""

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
import updates


def metadata(version="2026.12.10", sha="a"*40):
    release = {"tagName": version, "isDraft": False, "isPrerelease": False, "tagCommit": {"oid": sha, "tree": {"oid": "c" * 40}},
               "url": f"{updates.PUBLIC}/releases/tag/{version}"} if version else None
    return {"repository": {"nameWithOwner": updates.UPSTREAM, "latestRelease": release}}


class UpdateTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()
        for name in (".git", ".ai-os"):
            (self.root / name).mkdir()
        (self.root / "AGENTS.md").write_text("Keep our decisions.")
        self.version = self.root / "VERSION"
        self.version.write_text("2026.12.2\n")
        self.clock = 1800000000
        self.tree = "c" * 40
        self.history = "d" * 40
        def git(root, *args):
            self.assertEqual(root, self.root)
            return {("rev-parse", "--git-common-dir"): ".git", ("rev-parse", "HEAD"): "f" * 40,
                    ("rev-list", "--first-parent", "--max-parents=0", "HEAD"): "d" * 40,
                    ("rev-parse", "d" * 40 + "^{tree}"): self.tree,
                    ("rev-list", "HEAD"): self.history}[args]
        for target, name, value in ((updates, "git", git), (updates.time, "time", lambda: self.clock)):
            hook = patch.object(target, name, value)
            hook.start()
            self.addCleanup(hook.stop)
        hook = patch.object(updates.boards, "graphql", return_value=metadata())
        self.github = hook.start()
        self.addCleanup(hook.stop)
        hook = patch.object(subprocess, "run", side_effect=AssertionError("unexpected subprocess"))
        hook.start()
        self.addCleanup(hook.stop)

    def run_cli(self, *args, code=0):
        output = StringIO()
        with redirect_stderr(output), redirect_stdout(output):
            self.assertEqual(updates.main(["--team", str(self.root), *args]), code, output.getvalue())
        return output.getvalue()

    def test_check_only_uses_fixed_upstream_and_never_writes_the_checkout(self):
        text = self.run_cli("check")
        self.assertIn("2026.12.10 is available", text)
        self.assertIn("/blob/" + "a"*40 + "/releases/2026.12.10/upgrade-guide-for-agents.md", text)
        self.github.assert_called_once_with(updates.LATEST)
        self.assertFalse(list((self.root / ".git").iterdir()))
        self.assertEqual(self.version.read_text(), "2026.12.2\n")

    def test_due_once_per_week_with_manual_check_and_version_change(self):
        def check():
            return self.run_cli("check", "--if-due")
        self.assertIn("is available", check())
        self.clock += 7 * updates.DAY - 1
        self.assertEqual(check(), "")
        self.assertEqual(self.github.call_count, 1)
        self.assertIn("is available", self.run_cli("check"))
        self.clock += 1
        self.assertIn("is available", check())
        self.version.write_text("2026.12.10")
        self.assertEqual(check(), "")
        self.assertEqual(self.github.call_count, 4)
        data = json.loads(updates.stamp(self.root).read_text())
        self.assertEqual(set(data), {"installed", "checked", "success"})

    def test_offline_retries_later_and_does_not_disclose_gh_output(self):
        self.github.side_effect = subprocess.CalledProcessError(1, "secret")
        self.assertNotIn("secret", self.run_cli("check", "--if-due", code=1))
        self.github.side_effect = None
        self.assertEqual(self.run_cli("check", "--if-due"), "")
        self.clock += updates.DAY
        self.assertIn("is available", self.run_cli("check", "--if-due"))

    def test_missing_older_or_same_release_is_not_an_upgrade(self):
        for version in (None, "2026.11.18", "2026.12.2"):
            self.github.return_value = metadata(version)
            self.assertNotIn("is available", self.run_cli("check"))
            self.assertEqual(updates.check(self.root, automatic=True), "")

    def test_equal_version_checks_source_and_recognizes_later_upgrades(self):
        self.version.write_text("2026.12.10")
        self.assertIn("No newer", self.run_cli("check"))
        self.tree = "b" * 40
        self.assertIn("Review the baseline", self.run_cli("check"))
        self.history += "\n" + "a"*40
        self.assertIn("No newer", self.run_cli("check"))
        self.assertIn("already installed", self.run_cli("prepare", "2026.12.10", "--sha", "a"*40, code=1))

    def test_legacy_team_can_use_a_separately_reviewed_helper(self):
        self.version.unlink()
        self.assertIn("before CalVer", self.run_cli("check"))

    def test_preview_version_is_only_admitted_as_an_installed_baseline(self):
        self.version.write_text("2026.12.26.1\n")
        self.github.return_value = metadata("2026.12.0")
        self.assertIn("2026.12.0 is available", self.run_cli("check"))
        with patch("upgrade.prepare", return_value=self.root / "preview") as stage:
            self.run_cli("prepare", "2026.12.0", "--sha", "a" * 40)
            stage.assert_called_once_with(self.root, "2026.12.0", "a" * 40)
        self.github.return_value = metadata("2026.12.26.1")
        self.run_cli("check", code=1)
        self.version.write_text("2026.12.27.1")
        self.github.return_value = metadata("2026.12.0")
        self.run_cli("check", code=1)

    def test_company_recheck_uses_the_trusted_helper_offline(self):
        preview = self.root / "pending merge"
        with patch("upgrade.check_company", return_value="Unchanged") as compare:
            self.assertIn("Unchanged", self.run_cli("check-company", str(preview)))
            compare.assert_called_once_with(self.root, preview)
            compare.side_effect = ValueError("Company plugin changed")
            self.assertIn("Company plugin changed", self.run_cli("check-company", str(preview), code=1))
        self.github.assert_not_called()

    def test_reject_nonstable_foreign_or_incomplete_release(self):
        for key, value in (("isDraft", True), ("isPrerelease", True), ("url", "https://example.invalid"),
                           ("tagName", "2026.13.1"), ("tagCommit", None), ("tagCommit", {"oid": "abc"})):
            reply = metadata()
            reply["repository"]["latestRelease"][key] = value
            self.github.return_value = reply
            self.run_cli("check", code=1)
        self.github.return_value = {"repository": {"nameWithOwner": "other/team", "latestRelease": None}}
        self.run_cli("check", code=1)

    def test_only_matching_newer_approved_version_is_staged(self):
        with patch("upgrade.prepare", return_value=self.root / "preview") as stage:
            for version, sha in (("2026.12.9", "a" * 40), ("2026.12.10", "b" * 40),
                                 ("2026.12.1", "a" * 40), ("2026.12.10", "bad")):
                self.run_cli("prepare", version, "--sha", sha, code=1)
            stage.assert_not_called()
            output = self.run_cli("prepare", "2026.12.10", "--sha", "a" * 40)
            stage.assert_called_once_with(self.root, "2026.12.10", "a" * 40)
            self.assertIn("Preview only", output)
            self.assertIn("f" * 40, output)
            (self.root / ".ai-os/knowledge").mkdir()
            self.assertIn("relocated brain", self.run_cli("prepare", "2026.12.10", "--sha", "a" * 40))

    def test_cache_corruption_and_redirects(self):
        stamp = updates.stamp(self.root)
        stamp.write_text("{")
        self.assertIn("is available", self.run_cli("check", "--if-due"))
        stamp.unlink()
        stamp.symlink_to(self.version)
        self.run_cli("check", "--if-due", code=1)
        self.assertEqual(self.version.read_text(), "2026.12.2\n")
        self.version.unlink()
        self.version.symlink_to(self.root / "AGENTS.md")
        self.run_cli("check", code=1)
