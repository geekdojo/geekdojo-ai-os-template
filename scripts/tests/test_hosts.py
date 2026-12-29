"""Exercise host checks offline. Regular verification needs neither CLI."""

import json
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import call, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import check_hosts as hosts


class HostTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.home = Path(folder.name).resolve()
        self.market = "ai-os-421"
        self.identifier = f"{hosts.PLUGIN}@{self.market}"
        catalog = patch.object(hosts.company_plugin, "marketplace", return_value=self.market)
        catalog.start()
        self.addCleanup(catalog.stop)

    def test_profile_does_not_reuse_credentials_or_existing_installs(self):
        with patch.dict(os.environ, {"HOME": "/live", "CODEX_HOME": "/live", "CLAUDE_CONFIG_DIR": "/live",
                                     "OPENAI_API_KEY": "sentinel", "ANTHROPIC_API_KEY": "sentinel",
                                     "GH_TOKEN": "sentinel", "GITHUB_TOKEN": "sentinel"}):
            env = hosts.profile(self.home)
        for key in ("HOME", "CLAUDE_CONFIG_DIR", "CODEX_HOME", "TMPDIR"):
            self.assertTrue(Path(env[key]).is_relative_to(self.home))
        self.assertNotIn("sentinel", env.values())

    def test_partial_stale_and_redirected_skill_installations_fail(self):
        plugin = hosts.ROOT / "plugins" / hosts.PLUGIN
        skill = self.home / "skills/os-setup/SKILL.md"
        with patch.object(hosts, "SKILLS", ("os-setup",)):
            with self.assertRaisesRegex(ValueError, "inventory"):
                hosts.check_copy(plugin, self.home, "codex")
            for name in (".codex-plugin/plugin.json", "skills/os-setup/SKILL.md"):
                (self.home / name).parent.mkdir(parents=True)
                (self.home / name).write_bytes((plugin / name).read_bytes())
            hosts.check_copy(plugin, self.home, "codex")
            skill.write_text("Stale copy")
            with self.assertRaisesRegex(ValueError, "different copy"):
                hosts.check_copy(plugin, self.home, "codex")
            skill.unlink()
            skill.symlink_to(plugin / "skills/os-setup/SKILL.md")
            with self.assertRaisesRegex(ValueError, "different copy"):
                hosts.check_copy(plugin, self.home, "codex")

    def test_wrong_marketplace_stops_before_installation(self):
        bad = [{"name": self.market, "path": str(self.home)}]
        with patch.object(hosts.subprocess, "run") as command:
            command.return_value.stdout = json.dumps(bad)
            with self.assertRaisesRegex(ValueError, "marketplace"):
                hosts.smoke("claude", self.home, "1.0.0")
            self.assertEqual(command.call_count, 2)

    def test_company_copy_checks_its_own_skills_and_manifest_without_board_hooks(self):
        plugin = self.home / "dispatch-team"
        cache = self.home / "cache"
        skills = ["shift-handoff"]
        for name in (".claude-plugin/plugin.json", "skills/shift-handoff/SKILL.md"):
            for folder in (plugin, cache):
                (folder / name).parent.mkdir(parents=True)
                (folder / name).write_text("original")
        hosts.check_copy(plugin, cache, "claude", skills)
        for name in (".claude-plugin/plugin.json", "skills/shift-handoff/SKILL.md"):
            (cache / name).write_text("stale")
            with self.assertRaisesRegex(ValueError, "different copy"):
                hosts.check_copy(plugin, cache, "claude", skills)
            (cache / name).write_text("original")
        extra = cache / "skills/os-setup/SKILL.md"
        extra.parent.mkdir()
        extra.write_text("extra skill")
        with self.assertRaisesRegex(ValueError, "inventory"):
            hosts.check_copy(plugin, cache, "claude", skills)

    def test_both_hosts_install_company_alongside_core_at_its_own_version(self):
        company = {"name": "dispatch-team", "skills": ["shift-handoff"], "version": "0.2.0"}
        team = f"dispatch-team@{self.market}"
        for host in ("codex", "claude"):
            home = self.home / host
            home.mkdir()
            claude = host == "claude"
            action = "install" if claude else "add"
            key = "id" if claude else "pluginId"
            market = [{"name": self.market, "path" if claude else "root": str(hosts.ROOT)}]
            rows = [{key: self.identifier, "version": "1.0.0", "enabled": True},
                    {key: team, "version": "0.2.0", "enabled": True}]
            responses = {
                ("marketplace", "add", "./"): "",
                ("marketplace", "list", "--json"): json.dumps(market if claude else {"marketplaces": market}),
                (action, self.identifier): "", (action, team): "",
                ("list", "--json"): json.dumps(rows if claude else {"installed": rows}),
            }
            if claude:
                responses[("validate", "--strict", "./plugins/dispatch-team")] = ""
                responses[("details", self.identifier)] = f"Skills ({len(hosts.SKILLS)}) " + ", ".join(hosts.SKILLS)
                responses[("details", team)] = "Skills (1) shift-handoff"

            def run(args, **kwargs):
                self.assertEqual(args[:2], [host, "plugin"])
                return hosts.subprocess.CompletedProcess(args, 0, stdout=responses[tuple(args[2:])])

            with self.subTest(host=host), patch.object(hosts.subprocess, "run", side_effect=run) as command, \
                    patch.object(hosts, "check_copy") as check, patch("builtins.print"):
                hosts.smoke(host, home, "1.0.0", company)
                self.assertCountEqual([tuple(item.args[0][2:]) for item in command.call_args_list], responses)
                cache = home / f".{host}/plugins/cache" / self.market
                self.assertEqual(check.call_args_list, [
                    call(hosts.ROOT / "plugins" / hosts.PLUGIN, cache / hosts.PLUGIN / "1.0.0", host, hosts.SKILLS),
                    call(hosts.ROOT / "plugins/dispatch-team", cache / "dispatch-team/0.2.0", host, company["skills"]),
                ])
                failed = home / "failed"
                failed.mkdir()
                if claude:
                    responses[("details", team)] = "Skills (1) os-setup"
                else:
                    rows[1]["version"] = "1.0.0"
                    responses[("list", "--json")] = json.dumps({"installed": rows})
                with self.assertRaisesRegex(ValueError, "dispatch-team"):
                    hosts.smoke(host, failed, "1.0.0", company)

    def test_disabled_or_wrong_version_cannot_pass_on_exit_code_alone(self):
        market = {"marketplaces": [{"name": self.market, "root": str(hosts.ROOT)}]}
        for enabled, version in ((False, "1.0.0"), (True, "0.9.0")):
            status = {"installed": [{"pluginId": self.identifier, "enabled": enabled, "version": version}]}
            folder = self.home / version
            folder.mkdir()
            with patch.object(hosts.subprocess, "run") as command:
                command.return_value.stdout = json.dumps({**market, **status})
                with self.assertRaisesRegex(ValueError, "did not enable"):
                    hosts.smoke("codex", folder, "1.0.0")
