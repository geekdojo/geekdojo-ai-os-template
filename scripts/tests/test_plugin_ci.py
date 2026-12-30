"""Exercise the Actions path decision against real, local before and after trees."""

from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import plugin_ci


class PluginScopeTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.git("init", "-q", "-b", "main")
        self.first = self.commit("plugins/geekdojo-ai-os/hooks/register.tsx", "initial plugin")
        self.env = dict(GITHUB_REPOSITORY="team/brain", GITHUB_EVENT_NAME="push",
                        BASE_SHA=self.first, GITHUB_REF="refs/heads/main", DEFAULT_BRANCH="main")

    def git(self, *args):
        return subprocess.run(
            ["git", "-c", "user.name=Test", "-c", "user.email=ci@example.invalid",
             "-c", "commit.gpgsign=false", "-c", "core.hooksPath=/dev/null", *args],
            cwd=self.root, capture_output=True, text=True, check=True).stdout.strip()

    def commit(self, name, content):
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")
        self.git("add", "--", name)
        self.git("commit", "-qm", "record " + name)
        return self.git("rev-parse", "HEAD")

    def needs_plugin(self, **change):
        return plugin_ci.needs_plugin(self.root, self.env | change)

    def test_brain_only_change_skips_for_customers_but_never_for_upstream(self):
        self.commit("products/calendar.md", "Customer outcome")
        self.commit(".ai-os/boards.json", '{"boards":[]}')
        for event in ("push", "pull_request"):
            with self.subTest(event=event):
                self.assertFalse(self.needs_plugin(GITHUB_EVENT_NAME=event))
                self.assertTrue(self.needs_plugin(GITHUB_EVENT_NAME=event,
                                                  GITHUB_REPOSITORY="Geekdojo/geekdojo-ai-os-template"))

    def test_first_push_manual_run_missing_or_unavailable_history_run_checks(self):
        self.commit("index.md", "Team")
        self.assertTrue(self.needs_plugin(GITHUB_EVENT_NAME="workflow_dispatch"))
        for base in ("", "0" * 40, "a" * 40, "--not-a-revision"):
            with self.subTest(base=base):
                self.assertTrue(self.needs_plugin(BASE_SHA=base))
                self.assertTrue(self.needs_plugin(BASE_SHA=base, GITHUB_EVENT_NAME="pull_request"))

    def test_both_catalogs_skills_hooks_and_checking_infrastructure_trigger_tests(self):
        before = self.first
        for name in ("plugins/geekdojo-ai-os/.codex-plugin/plugin.json",
                     "plugins/geekdojo-ai-os/skills/os-setup/SKILL.md",
                     "plugins/geekdojo-ai-os/hooks/register.tsx",
                     "plugins/geekdojo-ai-os/tests/board.test.tsx",
                     ".ai-os/company-plugin.json", "plugins/dispatch-team/skills/shift-handoff/SKILL.md",
                     "plugins/dispatch-team/.claude-plugin/plugin.json",
                     "scripts/company_plugin.py", "scripts/company_setup.py",
                     "scripts/tests/test_company_plugin.py", "scripts/tests/test_company_setup.py",
                     ".claude-plugin/marketplace.json", ".agents/plugins/marketplace.json",
                     ".github/workflows/ai-os.yml", ".github/workflows/release.yml",
                     ".github/actions/plugin-checks/package-lock.json", "scripts/check_hosts.py",
                     "scripts/calver.py", "scripts/tests/test_calver.py",
                     "scripts/installations.py", "scripts/session.py", "scripts/brain_links.py",
                     "scripts/project_settings.py", "scripts/check_projects.py", "scripts/tests/test_installations.py",
                     "scripts/tests/test_project_settings.py", "scripts/plugin_ci.py", "scripts/verify.py"):
            with self.subTest(path=name):
                head = self.commit(name, "changed")
                self.assertTrue(self.needs_plugin(BASE_SHA=before))
                before = head

    def test_whole_push_including_rename_out_of_plugin(self):
        self.git("mv", "plugins/geekdojo-ai-os/hooks/register.tsx", "old-hook.tsx")
        self.git("commit", "-qm", "move hook")
        moved = self.git("rev-parse", "HEAD")
        self.commit("company/index.md", "Team")
        self.assertTrue(self.needs_plugin())
        self.assertFalse(self.needs_plugin(BASE_SHA=moved))

    def test_new_branch_and_pull_request_ignore_base_only_changes(self):
        updated = self.commit(".agents/plugins/marketplace.json", "base changed")
        self.git("update-ref", "refs/remotes/origin/main", updated)
        self.git("switch", "-qc", "topic", self.first)
        self.commit("engineering/principles.md", "rule")
        new = dict(BASE_SHA="0" * 40, GITHUB_REF="refs/heads/topic")
        pr = dict(GITHUB_EVENT_NAME="pull_request", BASE_SHA=updated)
        self.assertFalse(self.needs_plugin(**new))
        self.assertFalse(self.needs_plugin(**pr))
        self.commit("plugins/geekdojo-ai-os/.claude-plugin/plugin.json", "new version")
        self.assertTrue(self.needs_plugin(**new))
        self.assertTrue(self.needs_plugin(**pr))


if __name__ == "__main__":
    unittest.main()
