"""Offline checks for the shared plugin and a separately configured brain."""

import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import verify


class BundleTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()
        self.plugin = self.root / "plugins/geekdojo-ai-os"
        self.brain = self.root

    def bundle(self):
        # The running checkout can already belong to a team. Its indexes may
        # link to private records that aren't part of this fictional project.
        starter = {
            "index.md": "[Tree](programs.md) [Rules](engineering/principles.md)\n",
            "company/index.md": "# Company\n",
            "branding/index.md": "# Branding\n",
            "programs.md": "{{FILL}}\n",
            "engineering/principles.md": "{{FILL}}\n",
            "engineering/standard-exceptions.md": "# Approved exceptions\n",
            ".ai-os/boards.json": '{"boards":[]}',
            ".ai-os/autonomy.json": '{"organization":{"level":"Deliver"},"products":{},"repositories":{},"stories":{}}',
            ".ai-os/preferences.json": '{"viewer":"markdown","driftAudit":"report"}',
        }
        release = f"releases/{verify.calver.current(verify.ROOT)}"
        for name in (*verify.REQUIRED, f"{release}/release-notes.md", f"{release}/upgrade-guide-for-agents.md"):
            dest = self.root / name
            dest.parent.mkdir(parents=True, exist_ok=True)
            if name in starter:
                dest.write_text(starter[name], encoding="utf-8")
            else:
                shutil.copyfile(verify.ROOT / name, dest)
        for host, (name, source) in verify.CATALOGS.items():
            catalog = self.root / name
            catalog.parent.mkdir(parents=True, exist_ok=True)
            catalog.write_text(json.dumps({"name": verify.PLUGIN + "-marketplace",
                                           "plugins": [{"name": verify.PLUGIN, "source": source}]}), encoding="utf-8")
            path = self.plugin / f".{host}-plugin/plugin.json"
            path.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(verify.ROOT / path.relative_to(self.root), path)
        for skill in verify.SKILLS:
            path = self.plugin / "skills" / skill / "SKILL.md"
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(f"---\nname: {skill}\ndescription: Test\n---\nRun a test.\n", encoding="utf-8")

    def configure(self):
        docs = {
            ".ai-os/autonomy.json": '{"organization":{"level":"Deliver"},"products":{},"repositories":{},"stories":{}}',
            "index.md": (
                "[Tree](programs.md) [Rules](engineering/principles.md)\n"
                "## Branding\n## Company strategy\n## Decisions\n[Blank](decisions/template.md) [Copy](decisions/0001-copy.md)\n"
                "## Backlog\n## Maintenance\n"
            ),
            "decisions/template.md": (verify.ROOT / "decisions/template.md").read_text(encoding="utf-8"),
            "decisions/0001-copy.md": (
                "- **Date** 2026-12-25\n- **Owner** Jo\n"
                "- **Applies to** [Dispatch](../products/dispatch.md)\n\n## What the owner decided\n\n"
                "- **Decision** — Save a copy.\n"
                "- **Owner's words** — “Give me a copy.”\n"
                "- **Rationale** — Not stated\n"
            ),
            "engineering/principles.md": "### TEST-01 Compare exact values\nReopen both views.",
            "programs.md": "[Delivery](programs/delivery.md) [Dispatch](products/dispatch.md)",
            "programs/delivery.md": "Help [dispatchers](../products/dispatch.md) cover shifts.",
            "products/dispatch.md": (
                "[Delivery](../programs/delivery.md) [Copy](../decisions/0001-copy.md)\n"
                "- **Issue tracker** — sample/brain\n"
                "- **Source** — https://github.com/sample/dispatch (main)\n"
            ),
        }
        for name, text in docs.items():
            path = self.brain / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text, encoding="utf-8")

        (self.root / ".ai-os/boards.json").write_text('{"boards":[]}', encoding="utf-8")

    def test_starter_switches_to_brain_checks_without_a_workflow_edit(self):
        self.bundle()
        self.assertFalse(verify.brain_started(self.root))
        with self.assertRaisesRegex(ValueError, "placeholders"):
            verify.check_brain(self.root)
        self.configure()
        with (self.brain / "programs.md").open("a", encoding="utf-8") as tree:
            tree.write("\n[Program form](programs/_template.md) [Product form](products/_template.md)\n")
        self.assertTrue(verify.brain_started(self.root))
        verify.check_brain(self.root)

    def test_configured_section_indexes_resolve_their_own_records(self):
        self.bundle()
        self.configure()
        for section, record in (("company", "strategy.md"), ("branding", "company.md")):
            index = self.brain / section / "index.md"
            index.write_text(f"[Team record]({record})\n", encoding="utf-8")
            with self.assertRaisesRegex(ValueError, f"{section}/index.md"):
                verify.check_brain(self.root)
            (index.parent / record).write_text("# Team record\n", encoding="utf-8")
        verify.check_brain(self.root)

    def test_private_records_are_optional_and_separate(self):
        self.bundle()
        self.configure()
        path = self.brain / "products/dispatch.md"
        before = path.read_text()
        field = "- **Development records** — sample/dev-records\n"
        path.write_text(before + field)
        verify.check_brain(self.root)
        self.assertNotIn("sample/dev-records", verify.repositories(path.read_text())[2])
        for value in (field + field, field.replace("dev-records", "dispatch"),
                      field.replace("dev-records", "Brain"), field.replace("dev-records", "../records")):
            path.write_text(before + value)
            with self.assertRaisesRegex(ValueError, "Development records"):
                verify.check_brain(self.root)

    def test_failure_identifies_the_incomplete_record(self):
        self.bundle()
        self.configure()
        (self.brain / "engineering/principles.md").write_text("{{FILL}}", encoding="utf-8")
        with patch.object(verify, "ROOT", self.root), patch.object(sys, "argv", ["verify.py", "--brain"]):
            with self.assertRaises(SystemExit) as failure:
                verify.main()
        self.assertEqual(str(failure.exception),
                         "Verification failed. Complete the placeholders in engineering/principles.md.")

    def test_partial_setup_does_not_fall_back_to_starter(self):
        self.configure()
        for folder in ("products", "programs"):
            shutil.rmtree(self.brain / folder)
        for file in ("programs.md", "engineering/principles.md"):
            (self.brain / file).write_text("{{FILL}}", encoding="utf-8")
        decision = self.brain / "decisions/0001-copy.md"
        self.assertTrue(verify.brain_started(self.root))
        decision.unlink()
        for name in ("products/dispatch.md", "programs/delivery.md"):
            path = self.brain / name
            path.parent.mkdir()
            path.write_text("{{FILL}}", encoding="utf-8")
            self.assertTrue(verify.brain_started(self.root))
            shutil.rmtree(path.parent)
        board = {"product": "dispatch", "owner": "sample", "number": 7, "tracker": "sample/brain"}
        (self.root / ".ai-os/boards.json").write_text(json.dumps({"boards": [board]}), encoding="utf-8")
        self.assertTrue(verify.brain_started(self.root))

    def test_autonomy_matches_configured_brain(self):
        self.configure()
        path = self.brain / ".ai-os/autonomy.json"
        policy = json.loads(path.read_text(encoding="utf-8"))
        policy["products"]["disptach"] = {"level": "Delegate"}
        path.write_text(json.dumps(policy), encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "indexed product"):
            verify.check_brain(self.root)

    def test_autonomy_distinguishes_application_and_issue_repositories(self):
        self.configure()
        with (self.brain / "products/dispatch.md").open("a", encoding="utf-8") as brief:
            brief.write("- **Source** — https://github.com/Sample/Mobile, main\n"
                        "- **Issue repository** — Sample/Support\n"
                        "- **Recovery** — https://github.com/sample/notes\n")
        # A source in an unrelated note does not register a repository for this product.
        (self.brain / "unused.md").write_text("- **Source** — https://github.com/sample/unused\n",
                                              encoding="utf-8")
        path = self.brain / ".ai-os/autonomy.json"
        policy = json.loads(path.read_text(encoding="utf-8"))
        policy["repositories"] = {"sample/mobile": {"level": "Assist"}, "SAMPLE/dispatch": {"level": "Deliver"}}
        policy["stories"] = {ref: {"require": ["review"]} for ref in
                             ("SAMPLE/BRAIN#12", "Sample/Mobile#3", "sample/SUPPORT#1")}
        path.write_text(json.dumps(policy), encoding="utf-8")
        verify.check_brain(self.root)
        for scope, name in (("repositories", "sample/brain"), ("repositories", "sample/support"),
                            ("repositories", "sample/disptach"), ("repositories", "sample/unused"),
                            ("stories", "sample/suport#3"), ("stories", "sample/notes#12"),
                            ("stories", "sample/unused#3")):
            with self.subTest(scope=scope, name=name):
                policy[scope][name] = {"require": ["merge"]}
                path.write_text(json.dumps(policy), encoding="utf-8")
                with self.assertRaisesRegex(ValueError, name):
                    verify.check_brain(self.root)
                del policy[scope][name]

    def test_autonomy_allows_a_product_before_its_first_application(self):
        self.configure()
        product = self.brain / "products/dispatch.md"
        text = product.read_text(encoding="utf-8").split("- **Source**")[0]
        product.write_text(text + "- **Source** — Pending\n", encoding="utf-8")
        path = self.brain / ".ai-os/autonomy.json"
        policy = json.loads(path.read_text(encoding="utf-8"))
        policy["products"]["dispatch"] = {"level": "Deliver"}
        path.write_text(json.dumps(policy), encoding="utf-8")
        verify.check_brain(self.root)
        policy["stories"]["sample/brain#1"] = {"require": ["merge"]}
        path.write_text(json.dumps(policy), encoding="utf-8")
        verify.check_brain(self.root)

    def test_board_matches_product_record(self):
        self.configure()
        board = {"product": "dispatch", "owner": "sample", "number": 7, "tracker": "sample/brain"}
        path = self.root / ".ai-os/boards.json"
        def connect(**change):
            path.write_text(json.dumps({"boards": [board | change]}), encoding="utf-8")

        connect()
        with self.assertRaisesRegex(ValueError, "Project URL"):
            verify.check_brain(self.root)
        product = self.brain / "products/dispatch.md"
        initial = product.read_text(encoding="utf-8")
        for kind in ("orgs", "users"):
            product.write_text(initial + f"- **GitHub Project** — https://github.com/{kind}/sample/projects/7\n",
                               encoding="utf-8")
            verify.check_brain(self.root)
        for change, message in (({"product": "Dispatch"}, "indexed product"),
                                ({"product": "other"}, "indexed product"),
                                ({"owner": "someone"}, "Project URL"),
                                ({"number": 70}, "Project URL"),
                                ({"tracker": "sample/dispatch"}, "tracker"),
                                ({"tracker": "sample/brain-extra"}, "tracker"),
                                ({"tracker": "sample/app"}, "tracker")):
            with self.subTest(change=change):
                connect(**change)
                with self.assertRaisesRegex(ValueError, message):
                    verify.check_brain(self.root)

    def test_board_requires_one_explicit_tracker_and_project(self):
        self.configure()
        board = {"product": "dispatch", "owner": "sample", "number": 7, "tracker": "sample/brain"}
        (self.root / ".ai-os/boards.json").write_text(json.dumps({"boards": [board]}), encoding="utf-8")
        product = self.brain / "products/dispatch.md"
        fields = product.read_text(encoding="utf-8") + "- **GitHub Project** — https://github.com/users/sample/projects/7\n"
        for invalid in (
            fields.replace("sample/brain", "sample/brain-old"),
            fields.replace("**Issue tracker**", "**Old tracker**"),
            fields.replace("**GitHub Project**", "**Old board**"),
            fields + "- **Issue tracker** — sample/dispatch\n",
            fields + "- **GitHub Project** — https://github.com/users/sample/projects/8\n",
        ):
            with self.subTest(brief=invalid), self.assertRaises(ValueError):
                product.write_text(invalid, encoding="utf-8")
                verify.check_brain(self.root)

    def test_shared_plugin_inventory(self):
        self.bundle()
        self.assertEqual(set(verify.SKILLS), {
            "os-setup", "os-update", "os-view", "os-drift-audit", "welcome", "co-strategy", "co-branding",
            "co-design-system", "content-plan", "content-write", "content-review",
            "dev-story-create", "dev-bug-create", "dev-feature-create", "dev-epic-create",
            "dev-story", "dev-bug", "dev-feature", "dev-epic",
            "dev-story-close", "dev-bug-close", "dev-feature-close", "dev-epic-close",
        })
        verify.check_bundle(self.root)
        (self.plugin / "skills/dev-story-create/SKILL.md").unlink()
        with self.assertRaisesRegex(ValueError, "dev-story-create"):
            verify.check_bundle(self.root)

    def test_story_and_bug_handoffs_use_matching_skills_and_shared_procedures(self):
        skills = verify.ROOT / "plugins" / verify.PLUGIN / "skills"
        for kind in ("story", "bug"):
            name = f"dev-{kind}"
            build = skills / name / "SKILL.md"
            close = skills / (name + "-close") / "SKILL.md"
            for page, target in (
                (skills / (name + "-create") / "SKILL.md", build),
                (build, close),
                (build, verify.ROOT / "process/develop-one.md"),
                (close, verify.ROOT / "process/close-one.md"),
            ):
                with self.subTest(page=page, target=target):
                    links = verify.links(page.read_text(encoding="utf-8"))
                    self.assertIn(target, {(page.parent / link).resolve() for link in links})

    def test_content_skills_and_their_shared_guide_are_required(self):
        self.bundle()
        for skill in ("content-plan", "content-write", "content-review"):
            with self.subTest(skill=skill):
                page = self.plugin / "skills" / skill / "SKILL.md"
                original = page.read_bytes()
                page.unlink()
                with self.assertRaisesRegex(ValueError, skill):
                    verify.check_bundle(self.root)
                page.write_bytes(original)
        (self.root / "process/content.md").unlink()
        with self.assertRaisesRegex(ValueError, "process/content"):
            verify.check_bundle(self.root)

    def test_content_entry_points_reach_the_same_team_guide(self):
        guide = verify.ROOT / "process/content.md"
        for skill in ("content-plan", "content-write", "content-review"):
            with self.subTest(skill=skill):
                page = verify.ROOT / "plugins" / verify.PLUGIN / "skills" / skill / "SKILL.md"
                links = verify.links(page.read_text(encoding="utf-8"))
                self.assertIn(guide, {(page.parent / link).resolve() for link in links})

    def test_company_skills_stay_out_of_the_shared_plugin(self):
        self.bundle()
        extra = self.plugin / "skills/shift-handoff"
        extra.mkdir()
        (extra / "SKILL.md").write_text("---\nname: shift-handoff\ndescription: Test\n---\nSummarize.\n")
        with self.assertRaisesRegex(ValueError, "shift-handoff"):
            verify.check_bundle(self.root)

    def test_company_inventory_is_checked_even_before_brain_setup(self):
        self.bundle()
        (self.root / ".ai-os/company-plugin.json").write_text('{"name":"dispatch-team","skills":["shift-handoff"]}')
        with self.assertRaisesRegex(ValueError, "dispatch-team"):
            verify.check_bundle(self.root)

    def test_design_system_is_in_the_bundle_without_a_configured_library(self):
        self.bundle()
        verify.check_bundle(self.root)
        (self.plugin / "skills/co-design-system/SKILL.md").unlink()
        with self.assertRaisesRegex(ValueError, "co-design-system"):
            verify.check_bundle(self.root)

    def test_bug_skill_requires_development_work_form(self):
        self.bundle()
        form = self.root / ".github/ISSUE_TEMPLATE/work.md"
        form.unlink()
        with self.assertRaisesRegex(ValueError, "ISSUE_TEMPLATE/work.md"):
            verify.check_bundle(self.root)
        shutil.copyfile(verify.ROOT / form.relative_to(self.root), form)
        (self.plugin / "skills/dev-bug-create/SKILL.md").unlink()
        with self.assertRaisesRegex(ValueError, "dev-bug-create"):
            verify.check_bundle(self.root)

    def test_strategy_applies_only_when_indexed_and_references_registered_products(self):
        self.bundle()
        self.configure()
        index = self.brain / "index.md"
        base = index.read_text()
        link = "[Company strategy](company/strategy.md)"
        page = self.brain / "company/strategy.md"
        index.write_text(base + f"\n<!-- {link} -->\n")
        verify.check_brain(self.root)
        index.write_text(base + f"\n{link}\n")
        with self.assertRaisesRegex(ValueError, "strategy.md"):
            verify.check_brain(self.root)
        page.write_text("# Company strategy\n{{FILL}}")
        with self.assertRaisesRegex(ValueError, "placeholders in company/strategy.md"):
            verify.check_brain(self.root)
        page.write_text("Prioritize [reporting](../products/unknown.md).")
        with self.assertRaisesRegex(ValueError, "products/unknown.md"):
            verify.check_brain(self.root)
        page.write_text("Start with [driver handoffs](../products/dispatch.md) for [Delivery](../programs/delivery.md).")
        verify.check_brain(self.root)
        (self.plugin / "skills/co-strategy/SKILL.md").unlink()
        with self.assertRaisesRegex(ValueError, "co-strategy"):
            verify.check_bundle(self.root)

    def test_configured_branding_is_verified_without_changing_the_repository_map(self):
        self.bundle()
        self.configure()
        brief = self.brain / "products/dispatch.md"
        base = brief.read_text(encoding="utf-8")
        link = "- **Brand profile** — [Dispatch](../branding/products/dispatch.md)\n"
        brief.write_text(base + link, encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "branding/products/dispatch.md"):
            verify.check_brain(self.root)
        profile = self.brain / "branding/products/dispatch.md"
        profile.parent.mkdir(parents=True)
        profile.write_text("- **Brand owner** — Jo\n- **Company defaults** — independent\n", encoding="utf-8")
        verify.check_brain(self.root)
        self.assertEqual(verify.repositories(base), verify.repositories(base + link))
        (self.plugin / "skills/co-branding/SKILL.md").unlink()
        with self.assertRaisesRegex(ValueError, "co-branding"):
            verify.check_bundle(self.root)

    def test_invalid_brain_preferences_block_the_bundle(self):
        self.bundle()
        path = self.brain / ".ai-os/preferences.json"
        path.write_text('{"viewer":"markdown","driftAudit":"auto"}', encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "driftAudit"):
            verify.check_bundle(self.root)

    def test_secret_scan_ships_in_the_team_checkout(self):
        self.bundle()
        scanner = self.root / ".github/workflows/secret-scan.yml"
        scanner.unlink()
        with self.assertRaisesRegex(ValueError, "missing or empty .github/workflows/secret-scan.yml"):
            verify.check_bundle(self.root)

    def test_required_check_calls_the_local_scanner(self):
        # The job IDs form the branch protection check. Release verification also
        # looks up the caller by filename on the approved commit.
        workflows = verify.ROOT / ".github/workflows"
        caller = (workflows / "gitleaks.yml").read_text(encoding="utf-8")
        scanner = (workflows / "secret-scan.yml").read_text(encoding="utf-8")
        self.assertRegex(caller, r"(?m)^  gitleaks:$")
        self.assertRegex(caller, r"(?m)^    uses: \./\.github/workflows/secret-scan\.yml$")
        self.assertRegex(scanner, r"(?m)^  workflow_call:$")
        self.assertRegex(scanner, r"(?m)^  scan:$")
        self.assertNotRegex(scanner, r"(?im)^\s*(?:-\s*)?uses:\s*['\"]?geekdojo/")

    def test_board_hook_requires_one_module_in_an_array(self):
        self.bundle()
        path = self.plugin / "hooks/hooks.json"
        for modules in (None, "./register.tsx", [], ["./register.tsx", "./other.tsx"]):
            with self.subTest(modules=modules), self.assertRaisesRegex(ValueError, "board module"):
                path.write_text(json.dumps({"modules": modules}), encoding="utf-8")
                verify.check_bundle(self.root)

    def test_catalog_and_version_must_agree(self):
        self.bundle()
        for file, patch in (
            (".agents/plugins/marketplace.json", {"plugins": []}),
            (".claude-plugin/marketplace.json", {"plugins": [{"name": verify.PLUGIN, "source": "../app"}]}),
            ("plugins/geekdojo-ai-os/.codex-plugin/plugin.json", {"version": "0.0.0-test"}),
            ("plugins/geekdojo-ai-os/.codex-plugin/plugin.json", {"skills": "../app"}),
            ("plugins/geekdojo-ai-os/.claude-plugin/plugin.json", {"displayName": "Other"}),
        ):
            with self.subTest(file=file):
                path = self.root / file
                original = path.read_text(encoding="utf-8")
                path.write_text(json.dumps(json.loads(original) | patch), encoding="utf-8")
                with self.assertRaises(ValueError):
                    verify.check_bundle(self.root)
                path.write_text(original, encoding="utf-8")

    def test_local_skill_cannot_shadow_the_plugin(self):
        self.bundle()
        duplicate = self.root / ".agents/skills/dev-story"
        duplicate.mkdir(parents=True)
        (duplicate / "SKILL.md").write_text("Stale copy", encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "duplicate"):
            verify.check_bundle(self.root)

    def test_no_page_may_be_left_half_merged(self):
        self.bundle()
        verify.check_bundle(self.root)
        for name in ("README.md", "notes/depots.md", "plugins/geekdojo-ai-os/skills/dev-story/more.md",
                     ".github/notes.md"):
            with self.subTest(name=name):
                page = self.root / name
                page.parent.mkdir(parents=True, exist_ok=True)
                page.write_text("One depot\n<<<<<<< HEAD\nNorth\n=======\nSouth\n>>>>>>> 1a2b3c4\n", encoding="utf-8")
                with self.assertRaisesRegex(ValueError, f"finish the merge in {name}.*indent them by four spaces"):
                    verify.check_bundle(self.root)
                page.unlink()
        page = self.root / "notes/merging.md"
        page.write_text("Look for this:\n\n    <<<<<<< HEAD\n    >>>>>>> 1a2b3c4\n", encoding="utf-8")
        verify.check_bundle(self.root)
        # Claude Code keeps other checkouts in here. They are not this brain.
        other = self.root / ".claude/worktrees/draft/README.md"
        other.parent.mkdir(parents=True)
        other.write_text("<<<<<<< HEAD\n", encoding="utf-8")
        verify.check_bundle(self.root)

    def test_no_application_checkout_required(self):
        self.configure()
        verify.check_brain(self.root)
        self.assertEqual({p.name for p in self.root.iterdir()},
                         {".ai-os", "index.md", "engineering", "decisions", "products", "programs", "programs.md"})

    def test_every_program_and_product_brief_must_be_listed_in_the_tree(self):
        self.configure()
        tree = self.brain / "programs.md"
        for folder in ("programs", "products"):
            brief = self.brain / folder / "driver.md"
            brief.write_text("# Driver")
            for example in ("", "<!-- {} -->", "`{}`", "~~~\n{}\n~~~"):
                with self.subTest(folder=folder, example=example):
                    with tree.open("a", encoding="utf-8") as out:
                        out.write("\n" + example.format(f"[Driver]({folder}/driver.md)") + "\n")
                    with self.assertRaisesRegex(ValueError, f"unlisted {folder}/driver.md.*programs.md"):
                        verify.check_brain(self.root)
            brief.unlink()
        verify.check_brain(self.root)

    def test_internal_links_on_non_indexed_pages_and_standard_pages(self):
        self.configure()
        for name in ("programs/delivery.md", "products/dispatch.md", "engineering/principles.md",
                     "decisions/0001-copy.md", "engineering/extra.md"):
            with self.subTest(name=name):
                page = self.brain / name
                original = page.read_text() if page.exists() else ""
                page.write_text(original + "\n[Reference](missing.md)")
                with self.assertRaisesRegex(ValueError, f"{name}:.*restore .*missing.md"):
                    verify.check_brain(self.root)
                page.write_text(original or "# Extra")
        verify.check_brain(self.root)

    def test_unique_visible_principles_allow_citations_but_reject_duplicate_ids(self):
        self.configure()
        path = self.brain / "engineering/principles.md"
        base = path.read_text() + "\n\nUse TEST-01 twice. See TEST-01.\n"
        illustration = "<!-- ### TEST-01 Hidden -->\n```\n### TEST-01 In a code block\n```\n"
        path.write_text(base + illustration + "### OPS-01 Another rule\n")
        verify.check_brain(self.root)
        path.write_text(illustration)
        with self.assertRaisesRegex(ValueError, "engineering principle"):
            verify.check_brain(self.root)
        path.write_text(base + "  ### TEST-01 Unrelated customer data\n")
        with self.assertRaisesRegex(ValueError, r"principles.md:5 duplicate engineering principle ID TEST-01.*line 1") as error:
            verify.check_brain(self.root)
        self.assertNotIn("customer data", str(error.exception))

    def test_markdown_formatting_cannot_hide_duplicate_rule_ids(self):
        for formatted in ("TEST-01:", "**TEST-01**", "`TEST-01`", "TEST-01—", "[TEST-01](#one)"):
            with self.subTest(heading=formatted):
                with self.assertRaisesRegex(ValueError, "duplicate engineering principle ID TEST-01"):
                    verify.check_principles(f"### TEST-01 Saved filter\n### {formatted} API behavior")
        verify.check_principles("### TEST-01 Saved filter\n### TEST-010 Depot order\n### TEST-01-A Color")

    def test_reject_setup_citations_and_leftovers_across_working_pages(self):
        self.bundle()
        self.configure()
        for file, sample in (
            ("index.md", "See `EXAMPLE-01`"),
            ("programs.md", "For example, a delivery operations program could include a dispatch dashboard."),
            ("programs/delivery.md", "- **Requirement** — EXAMPLE-02"),
            ("products/dispatch.md", "Use [the sample](../templates/setup-examples.md)"),
            ("engineering/principles.md", "### EXAMPLE-01 Only a suggestion"),
            ("engineering/principles.md", "**TEST-01 · Check what the user gets back.**"),
            ("engineering/standard-exceptions.md", "## EX-NNNN · Short reason"),
            ("decisions/0001-copy.md", "<!-- Example for two products: [Dispatch](../products/dispatch.md) -->"),
            ("company/index.md", "Ask about EXAMPLE-STRATEGY"),
            ("company/strategy.md", "Follow EXAMPLE-03"),
            ("branding/index.md", "<!-- EXAMPLE-04 -->"),
            ("branding/company.md", "Based on EXAMPLE-04"),
            ("branding/products/dispatch.md", "Asset EXAMPLE-04"),
        ):
            with self.subTest(file=file):
                path = self.brain / file
                path.parent.mkdir(parents=True, exist_ok=True)
                original = path.read_text() if path.exists() else None
                path.write_text((original or "") + "\n" + sample)
                with self.assertRaisesRegex(ValueError, file + r":\d+ contains a setup example"):
                    verify.check_brain(self.root)
                if original is None:
                    path.unlink()
                else:
                    path.write_text(original)
        verify.check_brain(self.root)

    def test_blank_exception_entry_and_unfinished_indexes_stay_out_of_the_brain(self):
        self.bundle()
        self.configure()
        for file in ("engineering/standard-exceptions.md", "company/index.md", "branding/index.md"):
            with self.subTest(file=file):
                path = self.brain / file
                original = path.read_text()
                path.write_text(original + "\n## {{FILL}} · {{FILL}}\n")
                with self.assertRaisesRegex(ValueError, f"placeholders in {file}"):
                    verify.check_brain(self.root)
                path.write_text(original)
        verify.check_brain(self.root)

    def test_adopted_examples_are_team_records_and_template_sources_stay_available(self):
        self.bundle()
        self.configure()
        (self.brain / "branding/company.md").write_text(
            "- **Brand owner** — Jo\n\nExample wording approved for Dispatch. Show “35 minutes late”.\n")
        with (self.brain / "index.md").open("a") as index:
            index.write("\n- **Brand profile** — [Company](branding/company.md)\n")
        with (self.brain / "products/dispatch.md").open("a") as product:
            product.write("\nExample for TEST-01. Show N17 before N42.\n")
        forms = ("templates/setup-examples.md", "templates/exception.md",
                 "programs/_template.md", "products/_template.md", "decisions/template.md")
        before = {name: (self.brain / name).read_bytes() for name in forms}
        verify.check_bundle(self.root)
        verify.check_brain(self.root)
        self.assertEqual(before, {name: (self.brain / name).read_bytes() for name in forms})

    def test_active_records_must_be_filled_and_linked(self):
        self.configure()
        for file, text in (
            ("programs/delivery.md", " "),
            ("programs/delivery.md", "<<<<<<< HEAD\nOne depot\n=======\nAll depots\n>>>>>>> 1a2b3c4 (Say who it is for)"),
            ("products/dispatch.md", "{{FILL}}"),
            ("products/dispatch.md", "[Delivery](../programs/delivery.md) [Missing](../decisions/0002-live.md)"),
            ("products/dispatch.md", "[Wrong](../programs/other.md) [Copy](../decisions/0001-copy.md)"),
            ("programs.md", "[Delivery](programs/delivery.md)"),
            ("programs.md", "[Dispatch](products/dispatch.md)"),
            ("engineering/principles.md", "Choose a rule."),
            ("decisions/0001-copy.md", "- **Date** 2026-02-31"),
            ("decisions/0001-copy.md", "Undated"),
            ("index.md", "[Tree](programs.md) [Rules](engineering/principles.md)"),
        ):
            with self.subTest(file=file, text=text):
                path = self.brain / file
                original = path.read_text(encoding="utf-8")
                path.write_text(text, encoding="utf-8")
                with self.assertRaises(ValueError):
                    verify.check_brain(self.root)
                path.write_text(original, encoding="utf-8")

    def test_upgrade_must_refresh_the_blank_form_without_losing_team_extensions(self):
        self.bundle()
        path = self.brain / "decisions/template.md"
        text = path.read_text(encoding="utf-8") + "\n## Team checklist\n\n{{FILL}}\n"
        path.write_text(text, encoding="utf-8")
        verify.check_bundle(self.root)
        for stale in ("## Decision and consequences\n\n{{FILL}}",
                      text.replace("- **Owner's words** — {{FILL}}", "<!-- - **Owner's words** — {{FILL}} -->"),
                      text.replace("**Rationale** — {{FILL}}", "**Rationale** — Not stated")):
            path.write_text(stale, encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "decisions/template.md"):
                verify.check_bundle(self.root)

    def test_distinguish_exact_words_summary_and_inference(self):
        self.configure()
        path = self.brain / "decisions/0001-copy.md"
        text = path.read_text(encoding="utf-8")
        for words, reason in (
            ("“Give me a copy.”", "Not stated\n- **Agent inference** — Jo may want to protect the original."),
            ('"I need a copy to keep my own settings."', "Owner stated — Keep my own settings."),
            ("Not recorded", "Owner confirmed — Preserve the original."),
            ("Not recorded", "Not stated"),
        ):
            with self.subTest(words=words, reason=reason):
                path.write_text(text.replace("“Give me a copy.”", words).replace("Not stated", reason),
                                encoding="utf-8")
                verify.check_brain(self.root)

    def test_require_visible_attribution_even_if_a_line_is_removed(self):
        self.configure()
        path = self.brain / "decisions/0001-copy.md"
        text = path.read_text(encoding="utf-8")
        for label in ("Decision", "Owner's words", "Rationale", "Applies to"):
            line = next(line for line in text.splitlines() if line.startswith(f"- **{label}**"))
            for replacement in ("", f"- **{label}** — ", f"<!-- {line} -->", f"~~~\n{line}\n~~~",
                                f"{line}\n{line}", "    " + line):
                with self.subTest(label=label, replacement=replacement):
                    path.write_text(text.replace(line, replacement), encoding="utf-8")
                    with self.assertRaisesRegex(ValueError, label):
                        verify.check_brain(self.root)

    def test_reject_ambiguous_attribution_without_echoing_content(self):
        self.configure()
        path = self.brain / "decisions/0001-copy.md"
        text = path.read_text(encoding="utf-8")
        for before, after in (
            ("“Give me a copy.”", "Jo asked for a private copy."),
            ("“Give me a copy.”", '“Private copy."'),
            ("“Give me a copy.”", '"   "'),
            ("Not stated", "Keep it private."),
            ("Not stated", "Agent inference — Keep it private."),
            ("Not stated", "Owner confirmed — "),
            ("Not stated", "Not stated\n- **Agent inference** — "),
            ("Not stated", "Not stated\n- **Rationale**: Keep it private."),
            ("Not stated", "Not stated\n- **Rationale:** Owner confirmed — Keep it private."),
            ("Not stated", "Not stated\n- Rationale — Owner confirmed — Keep it private."),
            ("**Owner** Jo", "**Owner** "),
            ("**Owner** Jo", "**Owner** —"),
            ("2026-12-25", "2026-02-31"),
            ("- **Date** 2026-12-25", "See the 2026-12-25 example."),
        ):
            with self.subTest(after=after):
                path.write_text(text.replace(before, after), encoding="utf-8")
                with self.assertRaisesRegex(ValueError, "0001-copy.md") as failure:
                    verify.check_brain(self.root)
                self.assertNotIn("private", str(failure.exception).lower())

    def test_previous_decision_form_survives_without_invented_quotes(self):
        self.configure()
        path = self.brain / "decisions/0001-copy.md"
        text = "- **Date** 2026-12-25\n- **Owner** Jo\n## Decision and consequences\n- **Decision**: Save a copy.\n"
        path.write_text(text, encoding="utf-8")
        verify.check_brain(self.root)
        self.assertEqual(path.read_text(encoding="utf-8"), text)
        for partial in ("- **Decision** — Save a copy.", "## What the owner decided"):
            path.write_text(text + partial, encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "0001-copy.md"):
                verify.check_brain(self.root)

    def test_first_product_without_any_decisions_still_checks_links_and_principles(self):
        self.configure()
        (self.brain / "decisions/0001-copy.md").unlink()
        index = self.brain / "index.md"
        text = index.read_text(encoding="utf-8").replace("[Copy](decisions/0001-copy.md)", "")
        index.write_text(text, encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "0001-copy.md"):
            verify.check_brain(self.root)
        brief = self.brain / "products/dispatch.md"
        text = brief.read_text().replace("[Copy](../decisions/0001-copy.md)", "")
        for suffix in ("", "\nNo decisions yet.\n"):
            brief.write_text(text + suffix)
            self.assertTrue(verify.brain_started(self.root))
            verify.check_brain(self.root)
        brief.write_text(text + "\n[Blank](../decisions/template.md)")
        with self.assertRaisesRegex(ValueError, "numbered decisions.*products/dispatch.md"):
            verify.check_brain(self.root)
        brief.write_text(text)
        (self.brain / "engineering/principles.md").write_text("No rules yet.")
        with self.assertRaisesRegex(ValueError, "engineering principle"):
            verify.check_brain(self.root)

    def second_product(self):
        with (self.brain / "programs.md").open("a") as out:
            out.write("\n[Delivery](programs/delivery.md) [Driver](products/driver.md)\n")
        with (self.brain / "programs/delivery.md").open("a") as out:
            out.write("\n[Driver](../products/driver.md)\n")
        brief = self.brain / "products/driver.md"
        brief.write_text("[Delivery](../programs/delivery.md)\n- **Issue tracker** — sample/driver\n")
        return brief

    def test_second_product_can_start_empty_but_cannot_borrow_an_unrelated_choice(self):
        self.configure()
        driver = self.second_product()
        base = driver.read_text()
        driver.write_text(base + "\nNo decisions yet\n")
        verify.check_brain(self.root)
        for link in ("[Copy](../decisions/0001-copy.md)", "[Copy](.././decisions/0001-copy.md)",
                     "- Prior decisions\n\n    - [Copy](../decisions/0001-copy.md)",
                     "[Decision [Copy]](../decisions/0001-copy.md)",
                     "[Copy](../decisions/0001-copy.md#what-the-owner-decided)",
                     "[Copy][ref]\n\n[ref]: ../decisions/0001-copy.md", "[Copy](../%64ecisions/0001-copy.md)"):
            with self.subTest(link=link):
                driver.write_text(base + link)
                with self.assertRaisesRegex(ValueError, "0001-copy.md.*does not apply.*products/driver.md"):
                    verify.check_brain(self.root)

    def test_single_record_can_cover_several_products_but_requires_each_direct_backlink(self):
        self.configure()
        driver = self.second_product()
        record = self.brain / "decisions/0001-copy.md"
        scope = "[Dispatch](../products/dispatch.md)"
        record.write_text(record.read_text().replace(scope, scope + ", [Driver](../products/driver.md)"))
        with self.assertRaisesRegex(ValueError, "0001-copy.md.*products/driver.md.*Applies to"):
            verify.check_brain(self.root)
        driver.write_text(driver.read_text() + "[Copy](../decisions/0001-copy.md)")
        verify.check_brain(self.root)

    def test_program_choice_inherited_by_members_only(self):
        self.configure()
        driver = self.second_product()
        record = self.brain / "decisions/0001-copy.md"
        record.write_text(record.read_text().replace("[Dispatch](../products/dispatch.md)",
                                                     "[Delivery](../programs/delivery.md)"))
        program = self.brain / "programs/delivery.md"
        link = "[Copy](../decisions/0001-copy.md)"
        with self.assertRaisesRegex(ValueError, "0001-copy.md.*programs/delivery.md"):
            verify.check_brain(self.root)
        program.write_text(program.read_text() + link)
        verify.check_brain(self.root)  # Dispatch cites it directly, Driver inherits through Delivery.
        empty = driver.read_text()
        driver.write_text(empty + link)
        verify.check_brain(self.root)
        program.write_text(program.read_text().replace("[Driver](../products/driver.md)", ""))
        for text in (empty, empty + link):
            driver.write_text(text)
            with self.assertRaisesRegex(ValueError, "membership.*driver.md.*delivery.md"):
                verify.check_brain(self.root)

    def test_cross_references_in_notes_cannot_grant_program_membership(self):
        self.configure()
        driver = self.second_product()
        with (self.brain / "programs.md").open("a") as out:
            out.write("[Payroll](programs/payroll.md)")
        (self.brain / "programs/payroll.md").write_text("- **Products** — [Driver](../products/driver.md)")
        program = self.brain / "programs/delivery.md"
        program.write_text("- **Products** — [Dispatch](../products/dispatch.md)\n"
                           "Compare with [Driver](../products/driver.md)\n[Copy](../decisions/0001-copy.md)")
        driver.write_text("- **Program and owner** — [Payroll](../programs/payroll.md) Jo\n"
                          "Compare with [Delivery](../programs/delivery.md)\n[Copy](../decisions/0001-copy.md)")
        record = self.brain / "decisions/0001-copy.md"
        record.write_text(record.read_text().replace("[Dispatch](../products/dispatch.md)",
                                                     "[Delivery](../programs/delivery.md)"))
        with self.assertRaisesRegex(ValueError, "does not apply.*driver.md"):
            verify.check_brain(self.root)

    def test_reject_partially_understood_scope_and_hidden_backlinks(self):
        self.configure()
        self.second_product()
        record = self.brain / "decisions/0001-copy.md"
        original = record.read_text()
        scope = "[Dispatch](../products/dispatch.md)"
        for extra in (", Driver", ", [Driver][ref]\n\n[ref]: ../products/driver.md",
                      "\n  [Driver](../products/driver.md)", ", [Driver](../products/driver.md?view=1)"):
            with self.subTest(extra=extra):
                record.write_text(original.replace(scope, scope + extra))
                with self.assertRaisesRegex(ValueError, "Applies to.*0001-copy.md"):
                    verify.check_brain(self.root)
        record.write_text(original)
        brief = self.brain / "products/dispatch.md"
        brief.write_text("- [Delivery](../programs/delivery.md)\n\n        [Copy](../decisions/0001-copy.md)")
        with self.assertRaisesRegex(ValueError, "0001-copy.md.*products/dispatch.md"):
            verify.check_brain(self.root)

    def test_scope_must_name_registered_briefs_and_cannot_be_broadened_by_a_note(self):
        self.configure()
        record = self.brain / "decisions/0001-copy.md"
        original = record.read_text()
        scope = "[Dispatch](../products/dispatch.md)"
        for wrong in ("[Rules](../engineering/principles.md)", "All", "Dispatch", "[Typo](../products/unknown.md)",
                      "`" + scope + "`", "![alt](../products/dispatch.md)"):
            record.write_text(original.replace(scope, wrong) + "\nSee " + scope)
            with self.assertRaisesRegex(ValueError, "0001-copy.md"):
                verify.check_brain(self.root)
        driver = self.second_product()
        driver.write_text(driver.read_text() + "[Copy](../decisions/0001-copy.md)")
        record.write_text(original + "\nSee [Driver](../products/driver.md)")
        with self.assertRaisesRegex(ValueError, "does not apply.*driver.md"):
            verify.check_brain(self.root)

    def test_legacy_scope_and_date_preserve_the_file_and_name_failures(self):
        self.configure()
        record = self.brain / "decisions/0001-copy.md"
        previous = "- **Date** 2026-12-25\n- **Applies to** Dispatch\n## Decision and consequences\nKeep a copy."
        record.write_text(previous)
        driver = self.second_product()
        verify.check_brain(self.root)
        self.assertEqual(record.read_text(), previous)
        driver.write_text(driver.read_text() + "[Copy](../decisions/0001-copy.md)")
        with self.assertRaisesRegex(ValueError, "does not apply.*driver.md"):
            verify.check_brain(self.root)
        record.write_text("# Follow-up from 2026-01-01\n" + previous.replace("2026-12-25", "2026-02-31"))
        with self.assertRaisesRegex(ValueError, "date.*0001-copy.md"):
            verify.check_brain(self.root)

    def test_two_decisions_cannot_share_a_number(self):
        self.configure()
        shutil.copyfile(self.brain / "decisions/0001-copy.md", self.brain / "decisions/0001-late.md")
        index = self.brain / "index.md"
        index.write_text(index.read_text(encoding="utf-8") + "\n[Late](decisions/0001-late.md)", encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "share number 0001"):
            verify.check_brain(self.root)

    def test_rejects_unsafe_record_paths_and_symlinks(self):
        self.configure()
        tree = self.brain / "programs.md"
        original = tree.read_text(encoding="utf-8")
        tree.write_text(original.replace("delivery.md", "../index.md"), encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "direct programs/"):
            verify.check_brain(self.root)
        tree.write_text(original, encoding="utf-8")
        products = self.brain / "products"
        products.rename(self.root / "outside")
        products.symlink_to(self.root / "outside", target_is_directory=True)
        with self.assertRaisesRegex(ValueError, "redirected"):
            verify.check_brain(self.root)

    def test_expense_example(self):
        cmd = [sys.executable, str(verify.ROOT / "scripts/examples/expense.py")]
        bad = subprocess.run([*cmd, "--broken"], text=True, capture_output=True)
        self.assertEqual(bad.returncode, 1)
        self.assertIn("'Market', ' East', '12.50'", bad.stderr)
        good = subprocess.check_output(cmd, text=True)
        self.assertIn('2026-12-01,"Market, East",12.50', good)
        self.assertIn('"Market, ""East"""', good)


if __name__ == "__main__":
    unittest.main()
