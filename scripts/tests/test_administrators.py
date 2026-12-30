"""Offline routing, administrator changes and scheduled release notifications."""

from contextlib import ExitStack, redirect_stdout
from io import StringIO
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import administrators as admin


class Administrators(unittest.TestCase):
    def setUp(self):
        stack = ExitStack()
        self.addCleanup(stack.close)
        self.root = Path(stack.enter_context(TemporaryDirectory())).resolve()
        self.config = self.root / admin.CONFIG
        self.config.parent.mkdir()
        (self.root / "VERSION").write_text("2026.12.0\n")
        stack.enter_context(redirect_stdout(StringIO()))
        stack.enter_context(patch.dict(os.environ, dict(
            GITHUB_ACTIONS="true", GITHUB_EVENT_NAME="schedule", GITHUB_REPOSITORY="Team/Brain",
            GITHUB_SHA="a" * 40, GITHUB_REF="refs/heads/release"), clear=True))
        stack.enter_context(patch.object(admin.session, "git", return_value="a" * 40))
        self.origin = {"repo": "team/brain"}
        self.info = {"full_name": "Team/Brain", "visibility": "internal", "id": 18,
                     "default_branch": "release", "archived": False, "has_issues": True}
        stack.enter_context(patch.object(admin.session, "checkout", return_value=(self.root, self.origin)))
        stack.enter_context(patch.object(admin.company_plugin, "marketplace", return_value="ai-os-18"))
        self.latest = stack.enter_context(patch.object(
            admin.updates, "latest", return_value=admin.updates.Release("2026.12.1", "b"*40, "c"*40)))
        self.api = stack.enter_context(patch.object(admin, "api", side_effect=self.fake_api))
        stack.enter_context(patch.object(subprocess, "run", side_effect=AssertionError("not offline")))
        self.issues = [[]]
        self.created = []
        self.bad_assignee = None
        self.drop_assignments = False
        self.head = "a" * 40

    def fake_api(self, endpoint, *, pages=False, data=None):
        if endpoint == "user":
            return {"login": "Alice"}
        if endpoint == "repos/team/brain":
            return self.info
        if endpoint.startswith("repos/team/brain/assignees/"):
            if endpoint.split("/")[-1] == self.bad_assignee:
                raise subprocess.CalledProcessError(1, "gh", stderr="secret")
            return None
        if endpoint == "repos/team/brain/commits/HEAD":
            return {"sha": self.head}
        if endpoint.startswith("repos/team/brain/issues?"):
            self.assertTrue(pages)
            self.assertIn("state=all", endpoint)
            self.assertIn("creator=github-actions%5Bbot%5D", endpoint)
            return self.issues
        if endpoint == "repos/team/brain/issues":
            self.created.append(data)
            names = [] if self.drop_assignments else data["assignees"]
            issue = dict(data, number=45, state="open", assignees=[{"login": name} for name in names])
            self.issues.append([issue])
            return issue
        self.fail(endpoint)

    def test_default_setup_uses_authenticated_user_and_owner_can_change_list(self):
        admin.configure(self.root, [], [], False)
        self.assertFalse(self.config.exists())
        admin.configure(self.root, [], [], True)
        self.assertEqual(admin.load(self.root), ["Alice"])
        admin.configure(self.root, ["Bo", "Cy"], [], True)
        admin.configure(self.root, [], ["alice"], True)
        self.assertEqual(admin.load(self.root), ["Bo", "Cy"])
        admin.configure(self.root, [], [], True)
        self.assertEqual(admin.load(self.root), ["Bo", "Cy"])
        with self.assertRaises(ValueError):
            admin.configure(self.root, [], ["Bo", "Cy"], True)
        self.assertEqual(admin.load(self.root), ["Bo", "Cy"])
        self.assertFalse(self.created)

    def test_invalid_lists_and_redirects_never_expose_other_files(self):
        for names in ([], ["a", "A"], ["@alice"], ["a/b"], [1], ["a\nb"], ["u"+str(i) for i in range(11)]):
            self.config.write_text(json.dumps({"administrators": names}))
            with self.subTest(names=names), self.assertRaises(ValueError):
                admin.load(self.root)
        self.config.write_text('{"administrators":["a"],"administrators":["b"]}')
        with self.assertRaises(ValueError):
            admin.load(self.root)
        self.config.unlink()
        self.config.symlink_to(self.root / "VERSION")
        with self.assertRaises(ValueError):
            admin.configure(self.root, [], [], True)
        self.api.assert_not_called()

    def test_ineligible_administrator_blocks_edit_and_delivery(self):
        admin.configure(self.root, [], [], True)
        self.bad_assignee = "Blake"
        with self.assertRaisesRegex(ValueError, "@Blake"):
            admin.configure(self.root, ["Blake"], [], True)
        self.assertEqual(admin.load(self.root), ["Alice"])
        self.bad_assignee = "Alice"
        with self.assertRaisesRegex(ValueError, "@Alice"):
            admin.notify(self.root)
        self.assertFalse(self.created)

    def test_rejects_public_archived_disabled_redirected_or_unrelated_team(self):
        bad = dict(full_name="other/brain", visibility="public", has_issues=False, archived=True, id=23)
        for field, value in bad.items():
            with self.subTest(field=field), patch.dict(self.info, {field: value}), self.assertRaises(ValueError):
                admin.configure(self.root, [], [], True)
        self.origin["repo"] = admin.updates.UPSTREAM
        with self.assertRaises(ValueError):
            admin.configure(self.root, [], [], True)
        self.assertFalse(self.config.exists())

    def test_unconfigured_teams_and_unapproved_workflow_contexts_do_not_notify(self):
        admin.notify(self.root)
        self.api.assert_not_called()
        admin.configure(self.root, [], [], True)
        invalid = dict(GITHUB_REPOSITORY="other/team", GITHUB_ACTIONS="false", GITHUB_REF="refs/heads/dev",
                       GITHUB_EVENT_NAME="pull_request", GITHUB_SHA="d"*40)
        for key, value in invalid.items():
            with self.subTest(key=key), patch.dict(os.environ, {key: value}), self.assertRaises(ValueError):
                admin.notify(self.root)
        self.latest.assert_not_called()
        self.head = "f" * 40
        with self.assertRaisesRegex(ValueError, "advanced"):
            admin.notify(self.root)
        self.assertFalse(self.created)

    def test_no_notice_without_a_new_stable_release_or_a_source_discrepancy(self):
        admin.configure(self.root, [], [], True)
        for release in (None, admin.updates.Release("2026.12.0", "a"*40, "b"*40),
                        admin.updates.Release("2026.11.11", "a"*40, "b"*40)):
            self.latest.return_value = release
            with patch.object(admin.updates, "has_source", return_value=True):
                admin.notify(self.root)
        self.assertFalse(self.created)
        self.latest.return_value = admin.updates.Release("2026.12.0", "a"*40, "b"*40)
        with patch.object(admin.updates, "has_source", return_value=False):
            admin.notify(self.root)
        self.assertIn("starting revision", self.created[0]["body"])

    def test_one_maintenance_issue_per_release_even_after_rename_or_closure(self):
        admin.configure(self.root, ["Bo"], [], True)
        self.issues[0].append({"pull_request": {}, "title": "Review Geekdojo AI OS 2026.12.1"})
        admin.notify(self.root)
        admin.notify(self.root)
        self.issues[-1][0].update(title="Decided to skip", state="closed")
        admin.notify(self.root)
        self.assertEqual(len(self.created), 1)
        issue = self.created[0]
        self.assertEqual(set(issue), {"title", "body", "assignees"})
        self.assertEqual(issue["assignees"], ["Alice", "Bo"])
        self.assertIn("/releases/tag/2026.12.1", issue["body"])
        self.assertIn(self.latest.return_value.guide, issue["body"])
        self.assertIn("os-update", issue["body"])
        self.latest.return_value = admin.updates.Release("2026.12.2", "e"*40, "d"*40)
        admin.notify(self.root)
        self.assertEqual(len(self.created), 2)

    def test_new_month_allows_micro_zero_and_keeps_just_one_notice(self):
        admin.configure(self.root, [], [], True)
        (self.root / "VERSION").write_text("2026.12.11\n")
        self.latest.return_value = admin.updates.Release("2027.01.0", "a"*40, "b"*40)
        admin.notify(self.root)
        admin.notify(self.root)
        self.assertEqual(len(self.created), 1)
        self.assertEqual(self.created[0]["title"], "Review Geekdojo AI OS 2027.01.0")
        self.assertIn("/releases/tag/2027.01.0", self.created[0]["body"])

    def test_lost_assignment_fails_visibly_without_repeating_the_write(self):
        admin.configure(self.root, [], [], True)
        self.drop_assignments = True
        for _ in range(2):
            with self.assertRaisesRegex(ValueError, "issue #45"):
                admin.notify(self.root)
        self.assertEqual(len(self.created), 1)

    def test_partial_assignment_still_warns_on_retry_without_assigning_new_admins(self):
        admin.configure(self.root, ["Bo"], [], True)
        admin.notify(self.root)
        issue = self.issues[-1][0]
        issue["assignees"] = [{"login": "Alice"}]
        with self.assertRaisesRegex(ValueError, "issue #45"):
            admin.notify(self.root)
        issue["assignees"].append({"login": "bo"})
        admin.notify(self.root)
        admin.configure(self.root, ["Cy"], [], True)
        admin.notify(self.root)
        self.assertEqual(len(self.created), 1)
        self.assertEqual(issue["assignees"], [{"login": "Alice"}, {"login": "bo"}])

    def test_workflow_is_serial_and_scoped_to_the_team_default_branch(self):
        workflow = (admin.ROOT / ".github/workflows/update-notices.yml").read_text()
        for value in ("schedule:", "github.event.repository.default_branch",
                      "github.repository != 'geekdojo/geekdojo-ai-os-template'",
                      "persist-credentials: false", "fetch-depth: 0", "issues: write", "contents: read",
                      "group: ai-os-release-notices", "cancel-in-progress: false", "administrators.py notify"):
            self.assertIn(value, workflow)
        self.assertNotIn("contents: write", workflow)
        self.assertNotIn("pull_request", workflow)
