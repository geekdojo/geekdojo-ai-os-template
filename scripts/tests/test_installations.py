"""Two trusted AI OS clones, one shared app origin and no real host or GitHub calls."""

import contextlib
import io
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import check_projects
import installations as install
import session


class Projects(unittest.TestCase):
    def setUp(self):
        stack = contextlib.ExitStack()
        self.addCleanup(stack.close)
        self.base = Path(stack.enter_context(tempfile.TemporaryDirectory())).resolve()
        home = self.base / "home"
        home.mkdir()
        stack.enter_context(patch.dict(os.environ, install.check_hosts.profile(home), clear=True))
        self.brain = check_projects.synthetic_team(self.base, "north")
        self.app = self.brain.parent / "store"
        stack.enter_context(patch.object(install, "ROOT", self.brain))
        stack.enter_context(patch.object(install, "github", return_value=101))
        stack.enter_context(contextlib.redirect_stdout(io.StringIO()))
        self.sources = stack.enter_context(patch.object(install, "sources", return_value=[]))
        self.active = stack.enter_context(patch.object(install, "active", return_value={}))
        stack.enter_context(patch.object(session, "active"))
        self.host = "claude"
        self.market = "ai-os-101"
        self.version = install.verify.metadata(self.brain, "plugins/geekdojo-ai-os/.claude-plugin/plugin.json")["version"]
        session.active.return_value = {"geekdojo-ai-os@ai-os-101": self.version}
        self.folder = session.directory(self.host)
        self.binding = {"root": str(self.brain), "plugins": ["geekdojo-ai-os"],
                        "projects": {str(self.brain): session.checkout(self.brain)[1],
                                     str(self.app): {**session.checkout(self.app)[1], "product": "store"}}}

    def register(self):
        self.folder.mkdir()
        install.company.identify(self.brain, 101, apply=True)
        install.write_registry(self.host, {self.market: self.binding})
        self.sources.return_value = [(self.market, str(self.brain))]

    def test_check_local_is_silent_until_this_assistant_needs_refresh(self):
        self.register()
        self.active.return_value = {"geekdojo-ai-os@ai-os-101": self.version}
        for host in ("claude", "codex"):
            if host == "codex":
                session.directory(host).mkdir(parents=True)
                install.write_registry(host, {self.market: self.binding})
            before = session.registry(host)
            with patch.object(install, "github", side_effect=AssertionError("unexpected GitHub call")), \
                    patch.object(install, "connect", side_effect=AssertionError("unexpected install")):
                with contextlib.redirect_stdout(io.StringIO()) as out:
                    install.main(["check-local", host])
                self.assertEqual(out.getvalue(), "")
                with patch.object(install, "active", return_value={"geekdojo-ai-os@ai-os-101": "1.0.0"}):
                    with self.assertRaisesRegex(ValueError, f"connect {host}"):
                        install.main(["check-local", host])
                with patch.object(install, "active", return_value={"geekdojo-ai-os@ai-os-202": self.version}):
                    with self.assertRaisesRegex(ValueError, "unexpected plugins"):
                        install.main(["check-local", host])
            self.assertEqual(session.registry(host), before)

    def test_check_local_includes_only_the_company_plugin_previously_enabled(self):
        self.register()
        self.binding["plugins"].append("team-tools")
        install.write_registry("claude", {self.market: self.binding})
        path = self.brain / "plugins/team-tools/.claude-plugin/plugin.json"
        path.parent.mkdir(parents=True)
        path.write_text('{"version":"2.0.0"}', encoding="utf-8")
        self.active.return_value = {"geekdojo-ai-os@ai-os-101": self.version, "team-tools@ai-os-101": "1.0.0"}
        with self.assertRaisesRegex(ValueError, "team-tools 2.0.0"):
            install.main(["check-local", "claude"])
        self.sources.return_value = [(self.market, "/different")]
        with self.assertRaisesRegex(ValueError, "different source"):
            install.main(["check-local", "claude"])

    def test_preview_does_not_register_or_change_catalogs(self):
        install.main(["connect", "claude", "--initialize"])
        self.assertEqual(install.company.marketplace(self.brain), install.company.STARTER)
        self.assertFalse(self.folder.exists())
        self.assertFalse((self.brain / ".claude").exists())

    def test_starter_needs_owner_and_existing_team_identity_cannot_be_replaced(self):
        with self.assertRaisesRegex(ValueError, "owner"):
            install.main(["connect", "claude"])
        self.register()
        with patch.object(install, "github", return_value=202), self.assertRaisesRegex(ValueError, "another"):
            install.main(["connect", "claude", "--initialize", "--apply"])

    def test_conflicting_source_and_inherited_plugin_fail_before_activation(self):
        self.sources.return_value = [(self.market, "/different")]
        with self.assertRaisesRegex(ValueError, "different"):
            install.main(["connect", "claude", "--initialize", "--apply"])
        self.sources.return_value = []
        self.active.side_effect = lambda host, cwd: {"geekdojo-ai-os@ai-os-202": "1.0.0"} if cwd == self.brain else {}
        with self.assertRaisesRegex(ValueError, "inherited"):
            install.main(["connect", "claude", "--initialize", "--apply"])
        self.assertEqual(install.company.marketplace(self.brain), install.company.STARTER)
        self.assertFalse(session.registry("claude"))

    def test_standalone_profile_helper_checks_product_and_cannot_import_application_code(self):
        self.register()
        install.install_resolver("claude", True)
        (self.app / "json.py").write_text("raise ValueError('app import')")
        args = [sys.executable, "-I", "-B", str(self.folder / install.RESOLVER), "claude", str(self.app)]
        executable = self.base / "claude"
        response = json.dumps([{"id": "geekdojo-ai-os@ai-os-101", "enabled": True, "version": self.version}])
        executable.write_text("#!/bin/sh\necho '" + response + "'\n")
        executable.chmod(0o700)
        os.environ["PATH"] = str(self.base) + os.pathsep + os.environ["PATH"]
        found = json.loads(subprocess.check_output(args, cwd=self.app, text=True))
        self.assertEqual((found["team"], found["product"]), ("north/brain", "store"))
        (self.brain / "products/store.md").write_text("<!-- - **Source** — https://github.com/shared/store -->\n")
        self.assertNotEqual(subprocess.run(args, cwd=self.app, capture_output=True).returncode, 0)
        with self.assertRaisesRegex(ValueError, "no longer"):
            session.resolve("claude", self.app)

    def test_nested_folder_but_not_new_clone_and_changed_remote(self):
        self.register()
        nested = self.app / "src"
        nested.mkdir()
        self.assertEqual(session.resolve("claude", nested)["brain"], str(self.brain))
        session.active.assert_called_with("claude", nested)
        with patch.object(session, "active", return_value={"geekdojo-ai-os@ai-os-202": self.version}):
            with self.assertRaisesRegex(ValueError, "activation"):
                install.main(["resolve", "claude", "--project", str(nested)])
        other = self.base / "copy"
        check_projects.repo(other, "shared/store")
        with self.assertRaisesRegex(ValueError, "new checkout"):
            session.resolve("claude", other)
        session.git(self.app, "remote", "set-url", "origin", "git@github.com:another/store.git")
        with self.assertRaisesRegex(ValueError, "changed"):
            session.resolve("claude", nested)

    def test_unrelated_and_ambiguous_projects_stay_inactive(self):
        self.register()
        other = self.base / "unrelated"
        check_projects.repo(other, "another/store")
        with self.assertRaisesRegex(ValueError, "No team"):
            session.resolve("claude", other)
        install.write_registry("claude", {self.market: self.binding, "ai-os-202": self.binding})
        with self.assertRaisesRegex(ValueError, "Ambiguous"):
            session.resolve("claude", self.app)
        with self.assertRaisesRegex(ValueError, "Shared"):
            session.resolve("claude", self.app.parent / "story")

    def test_rejects_redirected_board_and_pending_setup(self):
        self.register()
        board = self.brain / ".ai-os/boards.json"
        board.symlink_to(self.app / "boards.json")
        with self.assertRaisesRegex(ValueError, "board"):
            session.resolve("claude", self.app)
        self.binding["pending"] = True
        install.write_registry("claude", {self.market: self.binding})
        with self.assertRaisesRegex(ValueError, "pending"):
            session.resolve("claude", self.app)

    def test_application_must_be_indexed_and_distinct(self):
        self.register()
        with self.assertRaisesRegex(ValueError, "Source"):
            install.product_for(self.brain, "unknown/app", None)
        page = self.brain / "products/new.md"
        page.write_text("- **Source** — https://github.com/shared/store\n")
        (self.brain / "programs.md").write_text("[Store](products/store.md) [New](products/new.md)\n")
        with self.assertRaisesRegex(ValueError, "--product"):
            install.product_for(self.brain, "shared/store", None)
        self.assertEqual(install.product_for(self.brain, "shared/store", "new"), "new")

    def test_disconnect_protects_unmanaged_plugin(self):
        self.register()
        with patch.object(install, "inventory", return_value={"other@ai-os-101": {}}):
            with self.assertRaisesRegex(ValueError, "Other plugins"):
                install.main(["disconnect", "claude", "--market", self.market, "--apply"])
        self.assertEqual(session.registry("claude")[self.market], self.binding)

    def test_tracked_settings_never_become_private_overrides(self):
        self.register()
        path = self.app / ".codex/config.toml"
        path.parent.mkdir()
        path.write_text("# team policy\n")
        session.git(self.app, "add", "--", ".codex/config.toml")
        with self.assertRaisesRegex(ValueError, "tracked"):
            install.project_settings(self.app, "codex", self.market, self.binding["plugins"], True, True)
        self.assertEqual(path.read_text(), "# team policy\n")

    def test_codex_disconnect_stops_for_other_plugins_with_or_without_source(self):
        self.register()
        session.directory("codex").mkdir()
        install.write_registry("codex", {self.market: self.binding})
        cache = session.profile("codex") / "plugins/cache" / self.market / "external"
        cache.mkdir(parents=True)
        for present in (True, False):
            if not present:
                self.brain.rename(self.base / "moved")
            with self.subTest(present=present), patch.object(install, "inventory", return_value={}):
                with self.assertRaisesRegex(ValueError, "Other plugins"):
                    install.main(["disconnect", "codex", "--market", self.market, "--apply"])
                self.assertTrue(cache.is_dir())
                self.assertEqual(session.registry("codex")[self.market], self.binding)
        cache.rmdir()
        (session.profile("codex") / "config.toml").write_text('[plugins."external@ai-os-101"]\nenabled = false\n')
        with self.assertRaisesRegex(ValueError, "Other plugins"):
            install.main(["disconnect", "codex", "--market", self.market, "--apply"])

    def test_activation_failure_restores_settings_and_preserves_other_sessions(self):
        self.register()
        story = self.app.parent / "story"
        path = story / ".claude/settings.local.json"
        path.parent.mkdir()
        original = b'{"permissions":{"allow":[]}}\n'
        path.write_bytes(original)
        with patch.object(install, "check_activation", side_effect=[None, ValueError("refused")]):
            with self.assertRaisesRegex(ValueError, "refused"):
                install.main(["connect", "claude", "--project", str(story), "--apply"])
        self.assertEqual(path.read_bytes(), original)
        self.assertEqual(session.resolve("claude", self.app)["product"], "store")
        with self.assertRaisesRegex(ValueError, "pending"):
            session.resolve("claude", story)
        with patch.object(install, "check_activation"):
            install.main(["connect", "claude", "--project", str(story), "--apply"])
        self.assertEqual(session.resolve("claude", story)["market"], self.market)
