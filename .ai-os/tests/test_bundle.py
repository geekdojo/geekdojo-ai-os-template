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
        self.brain = self.root / ".ai-os/knowledge"

    def bundle(self):
        for name in verify.REQUIRED:
            dest = self.root / name
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(verify.ROOT / name, dest)
        for host, (name, _) in verify.CATALOGS.items():
            for path in (self.root / name, self.plugin / f".{host}-plugin/plugin.json"):
                path.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(verify.ROOT / path.relative_to(self.root), path)
        for skill in verify.SKILLS:
            path = self.plugin / "skills" / skill / "SKILL.md"
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(f"---\nname: {skill}\ndescription: Test\n---\nRun a test.\n", encoding="utf-8")

    def configure(self):
        docs = {
            "index.md": (
                "[Tree](programs.md) [Rules](engineering-principles.md)\n"
                "## Decisions\n[Blank](decisions/template.md) [Copy](decisions/0001-copy.md)\n"
                "## Backlog\n## Maintenance\n"
            ),
            "decisions/template.md": "# Decision {{FILL}}",
            "decisions/0001-copy.md": "- **Date** 2026-12-25\nSave a copy to protect the original.",
            "engineering-principles.md": "### TEST-01 Compare exact values\nReopen both views.",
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
        # The repository running these tests may already be configured.
        (self.root / ".ai-os/boards.json").write_text('{"boards":[]}', encoding="utf-8")
        for file in ("programs.md", "engineering-principles.md"):
            (self.brain / file).write_text("{{FILL}}", encoding="utf-8")
        self.assertFalse(verify.brain_started(self.root))
        with self.assertRaisesRegex(ValueError, "placeholders"):
            verify.check_brain(self.root)
        self.configure()
        self.assertTrue(verify.brain_started(self.root))
        verify.check_brain(self.root)

    def test_failure_identifies_the_incomplete_record(self):
        self.bundle()
        self.configure()
        (self.brain / "engineering-principles.md").write_text("{{FILL}}", encoding="utf-8")
        with patch.object(verify, "ROOT", self.root), patch.object(sys, "argv", ["verify.py", "--brain"]):
            with self.assertRaises(SystemExit) as failure:
                verify.main()
        self.assertEqual(str(failure.exception),
                         "Verification failed. Complete the placeholders in engineering-principles.md.")

    def test_partial_setup_does_not_fall_back_to_starter(self):
        self.configure()
        for folder in ("products", "programs"):
            shutil.rmtree(self.brain / folder)
        for file in ("programs.md", "engineering-principles.md"):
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

    def test_shared_plugin_and_eight_skills(self):
        self.bundle()
        self.assertEqual(set(verify.SKILLS), {
            "os-setup", "welcome", "create-story", "create-feature", "create-epic",
            "dev-issue", "dev-feature", "dev-epic",
        })
        verify.check_bundle(self.root)
        (self.plugin / "skills/create-story/SKILL.md").unlink()
        with self.assertRaisesRegex(ValueError, "create-story"):
            verify.check_bundle(self.root)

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
        duplicate = self.root / ".agents/skills/dev-issue"
        duplicate.mkdir(parents=True)
        (duplicate / "SKILL.md").write_text("Stale copy", encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "duplicate"):
            verify.check_bundle(self.root)

    def test_no_page_may_be_left_half_merged(self):
        self.bundle()
        verify.check_bundle(self.root)
        for name in ("README.md", ".ai-os/knowledge/notes/depots.md", "plugins/geekdojo-ai-os/skills/dev-issue/more.md",
                     ".github/notes.md"):
            with self.subTest(name=name):
                page = self.root / name
                page.parent.mkdir(parents=True, exist_ok=True)
                page.write_text("One depot\n<<<<<<< HEAD\nNorth\n=======\nSouth\n>>>>>>> 1a2b3c4\n", encoding="utf-8")
                with self.assertRaisesRegex(ValueError, f"finish the merge in {name}.*indent them by four spaces"):
                    verify.check_bundle(self.root)
                page.unlink()
        page = self.root / ".ai-os/knowledge/notes/merging.md"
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
        self.assertEqual(list(self.root.iterdir()), [self.root / ".ai-os"])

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
            ("engineering-principles.md", "Choose a rule."),
            ("decisions/0001-copy.md", "- **Date** 2026-02-31"),
            ("decisions/0001-copy.md", "Undated"),
            ("index.md", "[Tree](programs.md) [Rules](engineering-principles.md)"),
        ):
            with self.subTest(file=file, text=text):
                path = self.brain / file
                original = path.read_text(encoding="utf-8")
                path.write_text(text, encoding="utf-8")
                with self.assertRaises(ValueError):
                    verify.check_brain(self.root)
                path.write_text(original, encoding="utf-8")

    def test_decision_template_alone_is_not_a_decision(self):
        self.configure()
        (self.brain / "decisions/0001-copy.md").unlink()
        index = self.brain / "index.md"
        text = index.read_text(encoding="utf-8").replace("[Copy](decisions/0001-copy.md)", "")
        index.write_text(text, encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "numbered decision"):
            verify.check_brain(self.root)

    def test_two_decisions_cannot_share_a_number(self):
        self.configure()
        (self.brain / "decisions/0001-late.md").write_text("- **Date** 2026-01-06", encoding="utf-8")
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
        cmd = [sys.executable, str(verify.ROOT / ".ai-os/examples/expense.py")]
        bad = subprocess.run([*cmd, "--broken"], text=True, capture_output=True)
        self.assertEqual(bad.returncode, 1)
        self.assertIn("'Market', ' East', '12.50'", bad.stderr)
        good = subprocess.check_output(cmd, text=True)
        self.assertIn('2026-12-01,"Market, East",12.50', good)
        self.assertIn('"Market, ""East"""', good)


if __name__ == "__main__":
    unittest.main()
