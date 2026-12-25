"""Offline installation, verification and example tests using isolated working trees."""

from contextlib import redirect_stdout
from io import StringIO
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import install
import verify

STARTER = '{"profile":"starter","commands":[]}'


class BundleTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()
        self.target = self.root / "expenses"
        subprocess.run(["git", "init", "-q", str(self.target)], check=True)

    def source(self):
        # Exercise the installer even in an adopted project that has no supplied CI.
        root = self.root / "source"
        for name in install.REQUIRED:
            dest = root / name
            dest.parent.mkdir(exist_ok=True, parents=True)
            shutil.copyfile(install.ROOT / name, dest)
        for name in (*install.ROUTERS, install.WORKFLOW, "LICENSE"):
            dest = root / name
            dest.parent.mkdir(exist_ok=True, parents=True)
            dest.write_text("fixture", encoding="utf-8")
        (root / install.CONFIG).write_text(STARTER, encoding="utf-8")
        (root / "personal.txt").write_text("never copy this", encoding="utf-8")
        return root

    def invoke(self, source, *args):
        argv = ["install.py", str(self.target), *args]
        with patch.object(install, "ROOT", source), patch.object(sys, "argv", argv):
            with redirect_stdout(StringIO()) as out:
                install.main()
            return out.getvalue()

    def test_preview_apply_and_repeat_preserve_project(self):
        root = self.source()
        existing = ["AGENTS.md", "CLAUDE.md", "README.md", "LICENSE", ".gitignore"]
        for name in existing:
            (self.target / name).write_bytes(b"mine")
        self.invoke(root)
        self.assertFalse((self.target / ".ai-os").exists())
        self.invoke(root, "--apply")
        self.assertFalse((self.target / install.WORKFLOW).exists())
        self.assertFalse((self.target / "personal.txt").exists())
        self.assertEqual((self.target / ".ai-os/LICENSE").read_bytes(), (root / "LICENSE").read_bytes())
        for name in existing:
            self.assertEqual((self.target / name).read_bytes(), b"mine")
        verify.check_bundle(self.target)
        config = self.target / install.CONFIG
        self.assertEqual(json.loads(config.read_bytes()), {"profile": "project", "commands": []})
        config.write_bytes(b"customized")
        self.assertIn("Created 0 files", self.invoke(root, "--apply"))
        self.assertEqual(config.read_bytes(), b"customized")
        self.invoke(root, "--apply", "--with-ci")
        self.assertEqual((self.target / install.WORKFLOW).read_bytes(), b"fixture")

    def test_existing_bundle_license_conflict_stops_before_writing(self):
        root = self.source()
        dest = self.target / ".ai-os/LICENSE"
        dest.parent.mkdir()
        dest.write_bytes(b"existing terms")
        with self.assertRaisesRegex(SystemExit, "conflict"):
            self.invoke(root, "--apply")
        self.assertEqual(dest.read_bytes(), b"existing terms")
        self.assertFalse((self.target / "AGENTS.md").exists())
        self.assertFalse((self.target / "LICENSE").exists())

    def test_conflict_never_overwrites_or_partially_installs(self):
        root = self.source()
        dest = self.target / install.WORKFLOW
        dest.parent.mkdir(parents=True)
        dest.write_bytes(b"own workflow")
        with self.assertRaisesRegex(SystemExit, "conflict"):
            self.invoke(root, "--with-ci", "--apply")
        self.assertFalse((self.target / "AGENTS.md").exists())
        self.assertEqual(dest.read_bytes(), b"own workflow")

    def test_refuses_links_and_nonstarter_source(self):
        root = self.source()
        link = self.target / ".claude"
        link.symlink_to(self.root / "elsewhere", target_is_directory=True)
        with self.assertRaisesRegex(SystemExit, "link"):
            self.invoke(root, "--apply")
        self.assertFalse((self.target / ".ai-os").exists())
        link.unlink()
        (root / install.CONFIG).write_bytes(b'{"profile":"project","commands":[]}')
        with self.assertRaisesRegex(SystemExit, "pristine starter"):
            self.invoke(root, "--apply")

    def test_skill_drift_blocks(self):
        root = self.source()
        (root / ".claude/skills/dev-issue/SKILL.md").write_bytes(b"stale")
        with self.assertRaisesRegex(ValueError, "copies differ"):
            verify.check_bundle(root)

    def test_project_profile_cannot_be_empty_or_shell_text(self):
        self.assertEqual(verify.commands(json.loads(STARTER), False), [])
        with self.assertRaisesRegex(ValueError, "starter checks"):
            verify.commands(json.loads(STARTER), True)
        for value in (None, [], [""], ["echo hello"], [[None]], [[" "]], [[1]]):
            with self.assertRaises(ValueError):
                verify.commands({"profile": "project", "commands": value}, False)
        with self.assertRaises(ValueError):
            verify.commands({"profile": "other", "commands": [["true"]]}, False)

    def test_commands_run_at_root_without_shell_and_stop_on_failure(self):
        steps = [
            [sys.executable, "-c", "import pathlib,sys; pathlib.Path('result').write_text(sys.argv[1])", "$HOME"],
            [sys.executable, "-c", "raise SystemExit(3)"],
            [sys.executable, "-c", "open('unexpected', 'w').close()"],
        ]
        with self.assertRaises(subprocess.CalledProcessError) as error, redirect_stdout(StringIO()):
            verify.run(verify.commands({"profile": "project", "commands": steps}, True), self.target)
        self.assertEqual(error.exception.returncode, 3)
        self.assertEqual((self.target / "result").read_bytes(), b"$HOME")
        self.assertFalse((self.target / "unexpected").exists())

    def test_expense_example(self):
        cmd = [sys.executable, str(install.ROOT / ".ai-os/examples/expense.py")]
        bad = subprocess.run([*cmd, "--broken"], text=True, capture_output=True)
        self.assertEqual(bad.returncode, 1)
        self.assertIn("'Market', ' East', '12.50'", bad.stderr)
        good = subprocess.check_output(cmd, text=True)
        self.assertIn('2026-12-01,"Market, East",12.50', good)
        self.assertIn('"Market, ""East"""', good)


if __name__ == "__main__":
    unittest.main()
