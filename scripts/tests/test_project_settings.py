"""AI OS project activation leaves other teams, tools and unrelated settings intact."""

import json
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import project_settings as settings


class ProjectSettingsTests(unittest.TestCase):
    def setUp(self):
        base = tempfile.TemporaryDirectory()
        self.addCleanup(base.cleanup)
        self.root = Path(base.name).resolve()
        self.project = self.root / "project"
        self.project.mkdir()
        self.home = self.root / "profile"
        profile = patch.dict(os.environ, {"HOME": str(self.root), "CODEX_HOME": str(self.home)})
        profile.start()
        self.addCleanup(profile.stop)
        self.claude = self.project / ".claude/settings.local.json"
        self.codex = self.project / ".codex/config.toml"
        self.names = ["geekdojo-ai-os", "dispatch-team"]
        self.ids = [name + "@ai-os-42" for name in self.names]

    def configure(self, host, enable=True, apply=True, market="ai-os-42"):
        return settings.configure(self.project, host, market, self.names, enable=enable, apply=apply)

    def test_preview_never_writes_and_unknown_host_or_market_fails(self):
        for host in ("codex", "claude"):
            self.assertTrue(self.configure(host, apply=False))
            self.assertFalse(self.configure(host, enable=False))
            for market in ("ai-os-05", 'ai-os-"evil"', "geekdojo-ai-os-marketplace"):
                with self.assertRaises(ValueError):
                    self.configure(host, market=market)
        with self.assertRaises(ValueError):
            self.configure("unknown")
        with self.assertRaises(ValueError):
            settings.configure(self.project, "codex", "ai-os-42", ['test"\n'], enable=True, apply=True)
        self.assertTrue(settings.codex_defaults("ai-os-42", self.names))
        self.assertFalse(self.home.exists())
        self.assertEqual(list(self.project.iterdir()), [])

    def test_claude_local_activation_preserves_existing_project_settings(self):
        other = {"notes": "Héllo", "enabledPlugins": {"foreign@other": True, "geekdojo-ai-os@ai-os-8": False}}
        self.claude.parent.mkdir()
        self.claude.write_text(json.dumps(other))
        self.assertTrue(self.configure("claude"))
        entries = json.loads(self.claude.read_text())["enabledPlugins"]
        self.assertEqual(entries, {**other["enabledPlugins"], **dict.fromkeys(self.ids, True)})
        self.assertFalse(self.configure("claude"))
        self.assertTrue(self.configure("claude", False))
        self.assertFalse(self.configure("claude", False))
        self.assertEqual(json.loads(self.claude.read_text()), other)

    def test_conflicts_never_switch_active_company_implicitly(self):
        for path, host in ((self.claude, "claude"), (self.codex, "codex")):
            self.configure(host)
            before = path.read_bytes()
            with self.assertRaisesRegex(ValueError, "Another AI OS"):
                self.configure(host, market="ai-os-27")
            self.assertFalse(self.configure(host, False, market="ai-os-27"))
            self.assertEqual(path.read_bytes(), before)
            self.configure(host, False)
            self.assertTrue(self.configure(host, market="ai-os-27"))

    def test_codex_project_and_profile_use_opposite_scopes_under_both_parsers(self):
        for parser in [settings.tomllib, None]:
            with self.subTest(parser=parser), patch.object(settings, "tomllib", parser):
                self.home.mkdir(exist_ok=True)
                profile = self.home / "config.toml"
                profile.write_text(
                    'model = "model"\n[marketplaces.ai-os-42]\nsource_type = "local"\nsource = "/our brain"\n'
                    '[plugins."geekdojo-ai-os@ai-os-42"] # Our plugin\nenabled = true # keep\n'
                    '[plugins."dispatch-team@ai-os-42"]\nenabled = true\n'
                    '[plugins."tool@other"]\nenabled = true\n'
                    '[projects."/our brain"]\ntrust_level = "trusted"\n')
                self.assertTrue(settings.codex_defaults("ai-os-42", self.names, apply=True))
                self.assertFalse(settings.codex_defaults("ai-os-42", self.names, apply=True))
                raw = profile.read_text()
                global_settings = settings._parse(raw)
                self.assertIn("enabled = false # keep", raw)
                self.assertEqual(global_settings["plugins"]["tool@other"], {"enabled": True})
                self.assertEqual(global_settings["projects"]["/our brain"]["trust_level"], "trusted")
                self.codex.parent.mkdir(exist_ok=True)
                original = '# Existing project\n[plugins."tool@other"]\nenabled = true # leave this'
                self.codex.write_text(original)
                self.assertTrue(self.configure("codex"))
                self.assertFalse(self.configure("codex"))
                for key in self.ids:
                    self.assertFalse(global_settings["plugins"][key]["enabled"])
                    self.assertTrue(settings._parse(self.codex.read_text())["plugins"][key]["enabled"])
                self.assertTrue(self.configure("codex", False))
                self.assertFalse(self.configure("codex", False))
                self.assertEqual(self.codex.read_text().strip(), original)

    def test_editing_a_plugin_preserves_its_other_settings_and_comments(self):
        self.codex.parent.mkdir()
        text = '[plugins."geekdojo-ai-os@ai-os-42"] # owner\r\nenabled = false # keep\r\nexample = 1\r\n'
        self.codex.write_bytes(text.encode())
        self.configure("codex")
        self.assertIn(text.replace("false", "true").encode(), self.codex.read_bytes())
        self.configure("codex", False)
        after = self.codex.read_text()
        self.assertIn("# owner", after)
        self.assertIn("# keep", after)
        self.assertEqual(settings._parse(after)["plugins"], {self.ids[0]: {"example": 1}})
        self.assertTrue(self.configure("codex"))
        self.assertEqual(settings._parse(self.codex.read_text())["plugins"][self.ids[0]], {"enabled": True, "example": 1})

    def test_malformed_or_ambiguous_entries_do_not_get_rewritten(self):
        self.claude.parent.mkdir()
        self.codex.parent.mkdir()
        for text in ('{"enabledPlugins": {}, "enabledPlugins": {}}', '[]', '{"enabledPlugins": 1}', '{'):
            self.claude.write_text(text)
            with self.assertRaises(ValueError):
                self.configure("claude")
            self.assertEqual(self.claude.read_text(), text)
        for text in ('[plugins."x"]\nenabled = true\nenabled = false', '[plugins', 'plugins = 2',
                     '[plugins."geekdojo-ai-os@ai-os-42"]\nenabled = "no"'):
            self.codex.write_text(text)
            with self.assertRaises(ValueError):
                self.configure("codex")
            self.assertEqual(self.codex.read_text(), text)
        with patch.object(settings, "tomllib", None):
            self.codex.write_text('note = """\n[plugins."geekdojo-ai-os@ai-os-42"]\nenabled = true\n"""')
            with self.assertRaisesRegex(ValueError, "Python 3.11"):
                self.configure("codex")

    def test_redirects_and_shared_files_are_not_updated(self):
        self.home.mkdir()
        other = self.home / "config.toml"
        other.write_text("# other")
        self.codex.parent.symlink_to(self.home, target_is_directory=True)
        with self.assertRaises(ValueError):
            self.configure("codex")
        self.codex.parent.unlink()
        self.codex.parent.mkdir()
        self.codex.symlink_to(other)
        with self.assertRaises(ValueError):
            self.configure("codex")
        self.codex.unlink()
        os.link(other, self.codex)
        with self.assertRaises(ValueError):
            self.configure("codex")
        self.assertEqual(other.read_text(), "# other")

    def test_recheck_settings_before_atomic_replace(self):
        self.claude.parent.mkdir()
        self.claude.write_text("{}")
        actual_read = settings._read
        replacement = '{"another": true}'

        def edit(path):
            before = actual_read(path)
            path.write_text(replacement)
            return before

        with patch.object(settings, "_read", side_effect=edit), self.assertRaisesRegex(ValueError, "changed"):
            self.configure("claude")
        self.assertEqual(self.claude.read_text(), replacement)
        self.assertEqual(list(self.claude.parent.iterdir()), [self.claude])
