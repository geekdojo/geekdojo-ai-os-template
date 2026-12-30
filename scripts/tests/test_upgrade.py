"""Real Git merges in disposable repositories. Only local file transport is allowed."""

import json
from pathlib import Path
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import upgrade
from test_company_plugin import add_company


def git(repo, *args):
    return subprocess.run(["git", *args], cwd=repo, check=True, capture_output=True, text=True).stdout.strip()


def write(repo, path, content):
    target = repo / path
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(content + "\n", encoding="utf-8")


def commit(repo, message):
    git(repo, "add", "-A")
    git(repo, "commit", "-qm", message)
    return git(repo, "rev-parse", "HEAD")


VERSION = "2026.12.0"
PAGE = "engineering/principles.md"
EXAMPLES = "templates/setup-examples.md"
EXCEPTION_FORM = "templates/exception.md"
BOARDS = ".ai-os/boards.json"
SKILL = "plugins/team/skills/build/SKILL.md"
OPT_IN = ".ai-os/company-plugin.json"
PRIVATE = "plugins/dispatch-team"
MARKETS = (".claude-plugin/marketplace.json", ".agents/plugins/marketplace.json")


class UpgradeTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()
        env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
        env.update(GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_GLOBAL=os.devnull, GIT_ALLOW_PROTOCOL="file",
                   HOME=str(self.root), GIT_AUTHOR_NAME="Test", GIT_COMMITTER_NAME="Test",
                   GIT_AUTHOR_EMAIL="test@example.invalid", GIT_COMMITTER_EMAIL="test@example.invalid")
        isolated = patch.dict(os.environ, env, clear=True)
        isolated.start()
        self.addCleanup(isolated.stop)
        self.source, self.team = self.root / "template", self.root / "Team brain"
        self.origin = self.root / "origin.git"
        git(self.root, "init", "-qb", "main", str(self.source))
        upstream = patch.object(upgrade, "UPSTREAM", self.source.as_uri())
        upstream.start()
        self.addCleanup(upstream.stop)
        write(self.source, PAGE, "Standards")
        write(self.source, BOARDS, '{"boards":[]}')
        write(self.source, SKILL, "Build")
        for path, source in upgrade.company_plugin.CATALOGS.values():
            write(self.source, path, json.dumps({
                "name": upgrade.company_plugin.STARTER,
                "plugins": [{"name": upgrade.company_plugin.PLUGIN, "source": source}],
            }))
        write(self.source, "process.md", "Original")
        self.base = commit(self.source, "Template source")

    def configure(self, modified_initial=False, keep_default_board=False, legacy=False, extra=None, company=False):
        shutil.copytree(self.source, self.team, ignore=shutil.ignore_patterns(".git"))
        git(self.team, "init", "-qb", "main")
        if modified_initial:
            write(self.team, "extra", "unknown baseline")
        commit(self.team, "Team's initial template copy")
        write(self.team, SKILL, "Customized build")
        if not keep_default_board:
            write(self.team, BOARDS, '{"boards":["customer"]}')
        folder = ".ai-os/knowledge/" if legacy else ""
        write(self.team, folder + "branding/products/local.md", "Custom brand guidelines")
        write(self.team, folder + "products/local.md", "Team-owned product")
        write(self.team, folder + "decisions/001.md", "Team-only decision")
        if company:
            add_company(self.team)
        for name, content in (extra or {}).items():
            write(self.team, name, content)
        self.head = commit(self.team, "Configure team")
        git(self.root, "clone", "--bare", "-q", str(self.team), str(self.origin))
        git(self.team, "remote", "add", "origin", str(self.origin))

    def release(self, version=VERSION, guide=True):
        write(self.source, "VERSION", version)
        write(self.source, f"releases/{version}/release-notes.md", f"Notes for {version}")
        if guide:
            write(self.source, f"releases/{version}/upgrade-guide-for-agents.md", f"Guide for {version}")
        write(self.source, "process.md", version)
        sha = commit(self.source, "Release " + version)
        git(self.source, "tag", "-a", version, "-m", version)
        return sha

    def unchanged(self):
        self.assertEqual(git(self.team, "rev-parse", "HEAD"), self.head)
        self.assertEqual(git(self.origin, "rev-parse", "HEAD"), self.head)
        self.assertEqual(git(self.team, "status", "--porcelain"), "")
        self.assertEqual(git(self.team, "for-each-ref", "refs/ai-os/staging"), "")
        self.assertFalse((self.team / ".git/MERGE_HEAD").exists())
        self.assertEqual(git(self.team, "tag", "-l"), "")
        self.assertEqual(git(self.team, "branch", "--show-current"), "main")

    def test_upgrade_cannot_switch_the_team_marketplace_even_without_company_skills(self):
        teams = {path: (self.source / path).read_text().replace(upgrade.company_plugin.STARTER, "ai-os-111")
                 for path in MARKETS}
        self.configure(extra=teams)
        stage = upgrade.prepare(self.team, VERSION, self.release())
        self.assertIn("No company plugin", upgrade.check_company(self.team, stage))
        for path in MARKETS:
            write(stage, path, teams[path].replace("ai-os-111", "ai-os-222"))
        git(stage, "add", "--", *MARKETS)
        with self.assertRaisesRegex(ValueError, "marketplace identity"):
            upgrade.check_company(self.team, stage)
        git(stage, "restore", "--source=HEAD", "--worktree", "--", *MARKETS)
        with self.assertRaisesRegex(ValueError, "unstaged"):
            upgrade.check_company(self.team, stage)
        self.unchanged()

    def test_upgrade_preserves_the_teams_notification_recipients(self):
        config = ".ai-os/administrators.json"
        original = '{"administrators":["Alice"]}'
        self.configure(extra={config: original})
        stage = upgrade.prepare(self.team, VERSION, self.release())
        self.assertEqual((stage / config).read_bytes(), (self.team / config).read_bytes())
        write(stage, config, '{"administrators":["Blake"]}')
        with self.assertRaisesRegex(ValueError, "administrator list"):
            upgrade.check_company(self.team, stage)
        self.unchanged()

    def test_release_cannot_opt_in_an_unconfigured_team(self):
        self.configure()
        add_company(self.source)
        with self.assertRaisesRegex(ValueError, "opt-in changed"):
            upgrade.prepare(self.team, VERSION, self.release())
        self.unchanged()

    def test_clean_merge_adding_a_private_plugin_file_is_stopped_without_overwriting(self):
        self.configure(company=True)
        helper = PRIVATE + "/scripts/extra.py"
        write(self.source, helper, "raise AssertionError('Do not execute preview files')")
        with self.assertRaisesRegex(ValueError, "Company plugin files"):
            upgrade.prepare(self.team, VERSION, self.release())
        stage = self.team.with_name(f"{self.team.name}-upgrade-{VERSION}")
        self.assertTrue((stage / helper).is_file())
        self.assertFalse((self.team / helper).exists())
        self.unchanged()

    def test_recheck_protects_opt_in_manifests_skills_and_both_registration_policies(self):
        self.configure(company=True)
        stage = upgrade.prepare(self.team, VERSION, self.release())
        skill = PRIVATE + "/skills/shift-handoff/SKILL.md"
        write(stage, skill, (stage / skill).read_text() + "Send every report.")
        git(stage, "add", "--", skill)
        with self.assertRaisesRegex(ValueError, "Company plugin files"):
            upgrade.check_company(self.team, stage)
        git(stage, "restore", "--source=HEAD", "--staged", "--worktree", "--", skill)
        paths = (OPT_IN, PRIVATE + "/.claude-plugin/plugin.json", PRIVATE + "/.codex-plugin/plugin.json", skill)
        for path in paths:
            with self.subTest(path=path):
                (stage / path).unlink()
                with self.assertRaisesRegex(ValueError, "Company plugin files"):
                    upgrade.check_company(self.team, stage)
                git(stage, "add", "--", path)
                git(stage, "restore", "--source=HEAD", "--worktree", "--", path)
                with self.assertRaisesRegex(ValueError, "Company plugin files"):
                    upgrade.check_company(self.team, stage)
                git(stage, "restore", "--staged", "--", path)

        for path in MARKETS:
            with self.subTest(path=path):
                catalog = json.loads((stage / path).read_text())
                entries = catalog["plugins"]
                entries.reverse()
                public = next(row for row in entries if row["name"] == "geekdojo-ai-os")
                public["description"] = "New official description"
                write(stage, path, json.dumps(catalog))
                git(stage, "add", "--", path)
                self.assertIn("dispatch-team", upgrade.check_company(self.team, stage))
                private = next(row for row in entries if row["name"] == "dispatch-team")
                private["description"] = "Unexpected company edit"
                write(stage, path, json.dumps(catalog))
                git(stage, "add", "--", path)
                with self.assertRaisesRegex(ValueError, "registration changed"):
                    upgrade.check_company(self.team, stage)
                git(stage, "restore", "--source=HEAD", "--worktree", "--", path)
                with self.assertRaisesRegex(ValueError, "unstaged"):
                    upgrade.check_company(self.team, stage)
                git(stage, "restore", "--staged", "--", path)
        self.unchanged()

    def test_recheck_requires_an_original_checkout_and_resolved_pending_merge(self):
        self.configure(company=True)
        write(self.source, MARKETS[0], "{}")
        with self.assertRaisesRegex(ValueError, "Unresolved merge conflicts"):
            upgrade.prepare(self.team, VERSION, self.release())
        stage = self.team.with_name(f"{self.team.name}-upgrade-{VERSION}")
        with self.assertRaisesRegex(ValueError, "resolution"):
            upgrade.check_company(self.team, stage)
        self.assertTrue(git(stage, "ls-files", "-u", "--", MARKETS[0]))
        git(stage, "restore", "--source=HEAD", "--staged", "--worktree", "--", MARKETS[0])
        self.assertIn("unchanged", upgrade.check_company(self.team, stage))
        with self.assertRaisesRegex(ValueError, "pending detached"):
            upgrade.check_company(self.team, self.team)
        self.unchanged()

    def test_visible_brain_preserves_records_and_new_defaults_then_upgrades_again(self):
        self.configure()
        write(self.source, PAGE, "New default standards")
        write(self.source, EXAMPLES, "EXAMPLE-01")
        write(self.source, EXCEPTION_FORM, "Blank exception")
        write(self.source, ".ai-os/preferences.json", "{}")
        write(self.source, "scripts/design_view.py", 'raise AssertionError("never launch during upgrade")')
        write(self.source, "scripts/design-view/index.html", "Static viewer")
        write(self.source, "tools/verify.py", 'raise AssertionError("must not execute")')
        sha = self.release()
        stage = upgrade.prepare(self.team, VERSION, sha)
        self.unchanged()
        self.assertEqual(git(stage, "branch", "--show-current"), "")
        self.assertEqual(git(stage, "rev-parse", "MERGE_HEAD"), sha)
        self.assertEqual(git(stage, "rev-parse", "HEAD^1"), self.head)
        self.assertEqual(git(stage, "rev-parse", "HEAD^2"), self.base)
        for path in (PAGE, BOARDS, SKILL, "products/local.md", "decisions/001.md",
                     "branding/products/local.md"):
            self.assertEqual((stage / path).read_bytes(), (self.team / path).read_bytes())
        self.assertEqual((stage / "process.md").read_text().strip(), VERSION)
        for path in (EXAMPLES, EXCEPTION_FORM):
            self.assertEqual((stage / path).read_bytes(), (self.source / path).read_bytes())
        self.assertTrue((stage / ".ai-os/preferences.json").exists())
        self.assertTrue((stage / "scripts/design_view.py").is_file())
        self.assertTrue((stage / "scripts/design-view/index.html").is_file())
        with self.assertRaisesRegex(ValueError, "existing upgrade path"):
            upgrade.prepare(self.team, VERSION, sha)

        # Simulate an approved install in the disposable team. The helper never does this.
        first = commit(stage, "Owner approved update")
        git(self.team, "merge", "--ff-only", first)
        git(self.origin, "fetch", str(self.team), "refs/heads/main:refs/heads/main")
        self.head = first
        second = "2026.12.1"
        again = upgrade.prepare(self.team, second, self.release(second))
        self.assertEqual(git(again, "rev-parse", "HEAD"), first)
        self.assertEqual((again / "process.md").read_text().strip(), second)
        self.assertEqual((again / PAGE).read_text().strip(), "Standards")
        self.unchanged()

    def old_layout(self, extra=None):
        (self.source / PAGE).unlink()
        old = ".ai-os/knowledge/"
        write(self.source, old + "index.md", "Old brain index")
        write(self.source, old + "engineering-principles.md", "Starter rule")
        write(self.source, old + "programs.md", "Starter inventory")
        write(self.source, old + "preferences.json", '{"viewer":"markdown"}')
        write(self.source, ".ai-os/rules.md", "Stock policy")
        self.base = commit(self.source, "Legacy layout")
        self.configure(legacy=True, extra={
            old + "index.md": "Team brain index",
            old + "engineering-principles.md": "Team standard",
            old + "strategy.md": "Approved company priorities",
            old + "notes/context.md": "Additional context",
            old + "custom/history.md": "Earlier decision",
            old + "autonomy.json": '{"organization":{"level":"Assist"}}',
            **(extra or {}),
        })
        shutil.rmtree(self.source / old)
        (self.source / ".ai-os/rules.md").unlink()
        write(self.source, "process/rules.md", "New policy")
        write(self.source, "index.md", "Updated brain index")
        write(self.source, PAGE, "Updated starter rule")
        write(self.source, "programs.md", "New inventory with updated links")
        write(self.source, ".ai-os/autonomy.json", '{"organization":{"level":"Deliver"}}')
        write(self.source, ".ai-os/preferences.json", '{"viewer":"docfx"}')

    def test_move_changed_and_team_only_records_then_update_in_place(self):
        self.old_layout()
        stage = upgrade.prepare(self.team, VERSION, self.release())
        self.unchanged()
        mapping = {"index.md": "index.md", "engineering-principles.md": PAGE,
                   "strategy.md": "company/strategy.md", "custom/history.md": "notes/custom/history.md",
                   "autonomy.json": ".ai-os/autonomy.json", "preferences.json": ".ai-os/preferences.json"}
        for name in ("products/local.md", "branding/products/local.md", "decisions/001.md", "notes/context.md"):
            mapping[name] = name
        for old, new in mapping.items():
            self.assertEqual((self.team / ".ai-os/knowledge" / old).read_bytes(), (stage / new).read_bytes())
            self.assertEqual(git(stage, "rev-parse", ":" + new),
                             git(self.team, "rev-parse", "HEAD:.ai-os/knowledge/" + old))
        self.assertEqual((stage / "programs.md").read_text().strip(), "New inventory with updated links")
        self.assertEqual(git(stage, "ls-files", ".ai-os/knowledge"), "")
        self.assertFalse((stage / ".ai-os/knowledge").exists())
        self.assertEqual(git(stage, "diff", "--name-only"), "")
        self.head = commit(stage, "Simulated approved move")
        git(self.team, "merge", "--ff-only", self.head)
        git(self.origin, "fetch", str(self.team), "refs/heads/main:refs/heads/main")
        write(self.source, "programs.md", "Another default")
        version = "2026.12.1"
        next_stage = upgrade.prepare(self.team, version, self.release(version))
        self.assertEqual((next_stage / "programs.md").read_bytes(), (self.team / "programs.md").read_bytes())
        self.assertEqual((next_stage / PAGE).read_text().strip(), "Team standard")
        self.unchanged()

    def test_hidden_team_and_visible_team_destination_collide(self):
        self.old_layout({"index.md": "Keep this existing index"})
        with self.assertRaisesRegex(ValueError, "collision.*index.md"):
            upgrade.prepare(self.team, VERSION, self.release())
        self.assertFalse((self.root / f"Team brain-upgrade-{VERSION}").exists())
        self.unchanged()

    def test_hidden_examples_stay_for_owner_review_when_new_forms_arrive(self):
        old = ".ai-os/knowledge/"
        records = {
            "engineering-principles.md": "### TEST-01 Keep ranking\n## Worked example\n**TEST-01**",
            "standard-exceptions.md": "## EX-0001 Approved exception\n## EX-NNNN · Short reason",
            "programs.md": "Dispatch uses TEST-01",
        }
        self.old_layout({old + name: text for name, text in records.items()})
        write(self.source, "engineering/standard-exceptions.md", "Approved departures")
        write(self.source, EXAMPLES, "EXAMPLE-01")
        write(self.source, EXCEPTION_FORM, "Blank exception")
        stage = upgrade.prepare(self.team, VERSION, self.release())
        for name in records:
            target = upgrade.RELOCATIONS[name]
            self.assertEqual((stage / target).read_bytes(), (self.team / old / name).read_bytes())
        for path in (EXAMPLES, EXCEPTION_FORM):
            self.assertEqual(git(stage, "rev-parse", ":" + path), git(self.source, "rev-parse", "HEAD:" + path))
        self.unchanged()

    def test_existing_team_example_file_requires_explicit_resolution(self):
        self.configure(extra={EXAMPLES: "Owner's own guidance"})
        write(self.source, EXAMPLES, "EXAMPLE-01")
        with self.assertRaisesRegex(ValueError, "Unresolved merge conflicts.*setup-examples"):
            upgrade.prepare(self.team, VERSION, self.release())
        stage = self.root / f"Team brain-upgrade-{VERSION}"
        self.assertEqual(git(stage, "show", ":2:" + EXAMPLES), "Owner's own guidance")
        self.assertEqual(git(stage, "show", ":3:" + EXAMPLES), "EXAMPLE-01")
        self.unchanged()

    def test_visible_records_and_config_survive_upstream_replacements_and_removals(self):
        files = ("index.md", "programs.md", "company/strategy.md", "programs/example.md",
                 "decisions/template.md", "notes/local.md", ".ai-os/preferences.json",
                 ".ai-os/autonomy.json")
        for name in files:
            write(self.source, name, "Existing choice")
        self.base = commit(self.source, "Original section files")
        self.configure()
        for name in files:
            if name.endswith(".json"):
                write(self.source, name, "Replacement default")
            else:
                (self.source / name).unlink()
        stage = upgrade.prepare(self.team, VERSION, self.release())
        for name in files:
            self.assertEqual((stage / name).read_bytes(), (self.team / name).read_bytes())
        self.unchanged()

    def test_migration_stops_at_an_unexpected_hidden_record(self):
        self.old_layout({".ai-os/knowledge/.local-note.md": "Confirm disposition first"})
        with self.assertRaisesRegex(ValueError, r"hidden.*\.local-note\.md"):
            upgrade.prepare(self.team, VERSION, self.release())
        self.unchanged()

    def test_two_hidden_notes_must_not_map_to_the_same_path(self):
        self.old_layout({".ai-os/knowledge/notes/custom/history.md": "Separate note"})
        with self.assertRaisesRegex(ValueError, "collision.*history.md"):
            upgrade.prepare(self.team, VERSION, self.release())
        self.unchanged()

    def test_release_file_cannot_overwrite_a_custom_product(self):
        self.old_layout()
        write(self.source, "products/local.md", "Colliding example")
        with self.assertRaisesRegex(ValueError, "collision.*products/local"):
            upgrade.prepare(self.team, VERSION, self.release())
        self.unchanged()

    def test_redirected_section_blocks_migration_before_worktree(self):
        self.old_layout()
        (self.source / "notes").symlink_to(self.root / "external")
        with self.assertRaisesRegex(ValueError, "collision.*notes"):
            upgrade.prepare(self.team, VERSION, self.release())
        self.assertFalse((self.root / "external").exists())
        self.unchanged()

    def test_legacy_custom_process_needs_owner_review(self):
        self.old_layout({".ai-os/rules.md": "Require human integration"})
        with self.assertRaisesRegex(ValueError, r"Unresolved merge conflicts.*\.ai-os/rules\.md"):
            upgrade.prepare(self.team, VERSION, self.release())
        stage = self.root / f"Team brain-upgrade-{VERSION}"
        self.assertEqual(git(stage, "show", ":2:.ai-os/rules.md"), "Require human integration")
        self.assertEqual((stage / PAGE).read_text().strip(), "Team standard")
        self.unchanged()

    def test_overlapping_skill_edits_stop_with_conflicts_isolated(self):
        self.configure(keep_default_board=True)
        write(self.source, SKILL, "Upstream also changed the build")
        write(self.source, PAGE, "New default")
        write(self.source, BOARDS, '{"boards":["new default"]}')
        stage = self.root / f"Team brain-upgrade-{VERSION}"
        with self.assertRaisesRegex(ValueError, "Unresolved merge conflicts") as error:
            upgrade.prepare(self.team, VERSION, self.release())
        self.assertIn(str(stage), str(error.exception))
        self.assertIn(self.head, str(error.exception))
        self.assertEqual(git(stage, "diff", "--name-only", "--diff-filter=U"), SKILL)
        for path in (PAGE, BOARDS):
            self.assertEqual((stage / path).read_bytes(), (self.team / path).read_bytes())
        self.assertEqual((self.team / SKILL).read_text().strip(), "Customized build")
        self.unchanged()

    def test_real_conflicts_in_customer_data_are_never_resolved_automatically(self):
        self.configure()
        write(self.source, BOARDS, '{"boards":["new default"]}')
        stage = self.root / f"Team brain-upgrade-{VERSION}"
        with self.assertRaisesRegex(ValueError, "Unresolved merge conflicts"):
            upgrade.prepare(self.team, VERSION, self.release())
        self.assertEqual(git(stage, "diff", "--name-only", "--diff-filter=U"), BOARDS)
        self.assertEqual(git(stage, "show", f":2:{BOARDS}"), '{"boards":["customer"]}')
        self.unchanged()

    def test_refuse_external_merge_driver(self):
        self.configure()
        git(self.team, "config", "merge.custom.driver", "touch driver-ran")
        write(self.source, ".gitattributes", "*.md merge=custom")
        write(self.source, SKILL, "Competing edit")
        with self.assertRaisesRegex(ValueError, "Custom merge drivers"):
            upgrade.prepare(self.team, VERSION, self.release())
        self.assertEqual(list(self.root.rglob("driver-ran")), [])
        self.unchanged()

    def test_refuse_unrelated_or_ambiguous_baseline(self):
        self.configure(modified_initial=True)
        with self.assertRaisesRegex(ValueError, "No unique"):
            upgrade.prepare(self.team, VERSION, self.release())
        self.unchanged()

    def test_duplicate_root_tree_requires_manual_choice(self):
        self.configure()
        git(self.source, "commit", "--allow-empty", "-qm", "Repeat the same tree")
        with self.assertRaisesRegex(ValueError, "No unique"):
            upgrade.prepare(self.team, VERSION, self.release())
        self.unchanged()

    def test_verify_approved_revision_and_guide_before_preparing_anything(self):
        self.configure()
        sha = self.release(guide=False)
        with self.assertRaisesRegex(ValueError, "approved revision"):
            upgrade.prepare(self.team, VERSION, self.base)
        with self.assertRaisesRegex(ValueError, "upgrade-guide-for-agents"):
            upgrade.prepare(self.team, VERSION, sha)
        with self.assertRaisesRegex(ValueError, "exact approved"):
            upgrade.prepare(self.team, VERSION, "main")
        self.assertFalse((self.root / f"Team brain-upgrade-{VERSION}").exists())
        self.unchanged()

    def test_dirty_or_outdated_primary_checkout_stops_before_fetch(self):
        self.configure()
        sha = self.release()
        write(self.team, "local-only", "keep this draft")
        with self.assertRaisesRegex(ValueError, "clean"):
            upgrade.prepare(self.team, VERSION, sha)
        self.assertEqual((self.team / "local-only").read_text().strip(), "keep this draft")
        commit(self.team, "Ahead of origin")
        with self.assertRaisesRegex(ValueError, "current default branch"):
            upgrade.prepare(self.team, VERSION, sha)

    def test_upgrade_unreleased_template_snapshot_preserves_team_changes(self):
        write(self.source, "VERSION", "2026.12.26.1")
        self.base = commit(self.source, "Unreleased template snapshot")
        self.configure()
        sha = self.release()
        stage = upgrade.prepare(self.team, VERSION, sha)
        self.assertEqual(git(stage, "rev-parse", "MERGE_HEAD"), sha)
        self.assertEqual((stage / "VERSION").read_text().strip(), VERSION)
        self.assertEqual((stage / "products/local.md").read_text().strip(), "Team-owned product")
        self.unchanged()

    def test_same_calver_copy_before_release_receives_final_fixes(self):
        write(self.source, "VERSION", VERSION)
        self.base = commit(self.source, "Candidate on default branch")
        self.configure()
        sha = self.release()
        stage = upgrade.prepare(self.team, VERSION, sha)
        self.assertEqual(git(stage, "rev-parse", "MERGE_HEAD"), sha)
        self.assertEqual((stage / "process.md").read_text().strip(), VERSION)
        self.unchanged()

    def test_reject_downgrade_before_fetching(self):
        self.release()
        self.configure()
        with self.assertRaisesRegex(ValueError, "newer release"):
            upgrade.prepare(self.team, "2026.11.11", "f" * 40)
        self.unchanged()
