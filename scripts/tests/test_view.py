"""Exercise the viewer without installing DocFX, binding sockets or touching team files."""

from contextlib import redirect_stderr, redirect_stdout
import errno
from io import BytesIO, StringIO
import json
from pathlib import Path
from subprocess import CalledProcessError
import sys
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import view
import verify


class ViewerTests(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve() / "team"
        self.stage = self.root.parent / "snapshot"
        self.root.mkdir(parents=True)
        self.index = self.root / "index.md"
        self.index.write_text("# Home\n\n[Tree](programs.md)\n", encoding="utf-8")
        self.prefs = self.root / ".ai-os/preferences.json"
        self.prefs.parent.mkdir()
        self.prefs.write_text('{"viewer":"markdown","driftAudit":"report"}', encoding="utf-8")
        (self.root / "programs.md").write_text("[Dispatcher](products/dispatch.md)", encoding="utf-8")
        self.product = self.root / "products/dispatch.md"
        self.product.parent.mkdir()
        self.product.write_text("# Dispatch\n\n[Home](../index.md#decisions)", encoding="utf-8")

    def invoke(self, *args):
        output = StringIO()
        with patch.object(view, "ROOT", self.root), redirect_stdout(output), redirect_stderr(output):
            return view.main(args), output.getvalue().strip()

    def test_markdown_needs_no_tools_or_server_and_can_override_docfx(self):
        with patch.object(view, "build") as build, patch.object(view, "server") as server:
            self.assertEqual(self.invoke(), (0, str(self.index)))
            self.prefs.write_text('{"viewer":"docfx","driftAudit":"report"}', encoding="utf-8")
            self.assertEqual(self.invoke("products/dispatch.md", "--mode", "markdown"), (0, str(self.product)))
            self.assertIn("docfx", self.prefs.read_text(encoding="utf-8"))
            build.assert_not_called()
            server.assert_not_called()

    def test_rejects_missing_pages_traversal_and_redirects(self):
        for name in ("missing.md", "../rules.md", "preferences.json", str(self.product), ".drafts/example.md"):
            self.assertEqual(self.invoke(name)[0], 1)
        (self.root / "products/redirect.md").symlink_to(self.product)
        self.assertEqual(self.invoke("products/redirect.md")[0], 1)
        self.index.write_text("[Redirect](products/redirect.md)", encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "redirected"):
            view.stage(self.root, self.stage, self.index)

    def test_moving_the_index_to_root_does_not_expose_the_checkout(self):
        excluded = ("README.md", "AGENTS.md", ".ai-os/private.md", "scripts/private.md",
                    "plugins/example/SKILL.md", "process/local.md", "notes/.draft/private.md")
        for name in excluded:
            path = self.root / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text("Outside the brain", encoding="utf-8")
            with self.subTest(name=name):
                self.assertEqual(self.invoke(name)[0], 1)
                with self.assertRaises(ValueError):
                    view.stage(self.root, self.stage, path)
        self.index.write_text("\n".join(f"[Page]({name})" for name in excluded), encoding="utf-8")
        view.stage(self.root, self.stage, self.index)
        for name in excluded:
            self.assertFalse((self.stage / "team" / name).exists())

    def test_only_linked_pages_and_known_resources_reach_docfx(self):
        (self.root / "draft.md").write_text("Unlinked scratch file", encoding="utf-8")
        (self.root / ".env").write_text("Not a brain record", encoding="utf-8")
        target = view.stage(self.root, self.stage, self.product)
        self.assertEqual(target, "team/products/dispatch.html")
        self.assertFalse(list(self.stage.rglob("draft.md")))
        self.assertFalse(list(self.stage.rglob(".env")))
        menu = json.loads((self.stage / "team/toc.yml").read_text(encoding="utf-8"))
        self.assertIn({"name": "Products", "items": [
            {"name": "Dispatch", "href": "products/dispatch.md"}
        ]}, menu)
        config = json.loads((self.stage / "docfx.json").read_text(encoding="utf-8"))
        self.assertTrue(config["build"]["globalMetadata"]["_enableSearch"])

    def test_docfx_includes_blank_form_but_excludes_setup_examples_from_search(self):
        forms = self.root / "templates"
        forms.mkdir()
        (forms / "exception.md").write_text("# Exception")
        (forms / "setup-examples.md").write_text("# EXAMPLE-01")
        view.stage(self.root, self.stage, self.index)
        self.assertTrue((self.stage / "team/templates/exception.md").is_file())
        self.assertFalse(list(self.stage.rglob("setup-examples.md")))

    def test_titled_links_reach_the_viewer_but_code_examples_do_not(self):
        (self.root / "notes").mkdir()
        (self.root / "notes/receipt.md").write_text("# Notes")
        self.index.write_text('[`Notes`](notes/receipt.md "Open the notes")\n`[Example](notes/missing.md)`\n')
        view.stage(self.root, self.stage, self.index)
        self.assertTrue((self.stage / "team/notes/receipt.md").is_file())

    def test_team_pages_keep_their_links_and_do_not_list_templates_as_records(self):
        pages = {
            "company/index.md": "# Company\n[Goals](strategy.md)",
            "company/strategy.md": "# Goals",
            "engineering/principles.md": "# Principles\n[Preferences](../.ai-os/preferences.json)",
            "products/_template.md": "# New product",
            "programs/_template.md": "# New program",
            "decisions/template.md": "# New decision",
        }
        for name, body in pages.items():
            path = self.root / name
            path.parent.mkdir(exist_ok=True)
            path.write_text(body, encoding="utf-8")
        self.index.write_text("[Settings](.ai-os/preferences.json)\n" +
                              "\n".join(f"[Page]({name})" for name in pages if name != "company/strategy.md"),
                              encoding="utf-8")
        self.assertEqual(view.stage(self.root, self.stage, self.index), view.HOME)
        team = self.stage / "team"
        for name in pages:
            self.assertTrue((team / name).is_file(), name)
        menu = (team / "toc.yml").read_text(encoding="utf-8")
        self.assertNotIn("template.md", menu)
        self.assertIn("company/strategy.md", menu)
        self.assertIn("engineering/principles.md", menu)
        self.assertIn("](settings/preferences.json)", (team / "index.md").read_text())
        self.assertIn("](../settings/preferences.json)", (team / "engineering/principles.md").read_text())
        self.assertEqual((team / "settings/preferences.json").read_bytes(), self.prefs.read_bytes())

    def test_bundled_reader_guides_reach_the_site_and_menu(self):
        # Only bundled guides belong in the viewer. Setup and release instructions
        # stay in the checkout, as do arbitrary process files supplied by a team.
        excluded = {"process/bootstrap.md", "process/releasing.md", "process/setup.md"}
        required = {name for name in verify.REQUIRED if name.startswith("process/") and name.endswith(".md")}
        (self.root / "process").mkdir()
        for name in required | {"process/internal.md"}:
            (self.root / name).write_text(f"# {name}", encoding="utf-8")
        view.stage(self.root, self.stage, self.index)
        team = self.stage / "team"
        expected = required - excluded
        self.assertEqual({f"process/{p.name}" for p in (team / "process").glob("*.md")}, expected)
        menu = json.loads((team / "toc.yml").read_text(encoding="utf-8"))
        guides = next(section["items"] for section in menu if section["name"] == "Process")
        self.assertCountEqual([item["href"] for item in guides], expected)

    def test_process_links_to_local_guides_and_private_checkout_sources(self):
        process = self.root / "process"
        process.mkdir()
        for name in ("branding", "company-plugins", "installations", "records", "dependencies", "closeout", "updating"):
            (process / f"{name}.md").write_text(f"# {name}", encoding="utf-8")
        skill = "plugins/geekdojo-ai-os/skills/dev-bug-create/SKILL.md"
        (process / "rules.md").write_text(
            f"[dev-bug-create](../{skill}) and [installed plugin](setup.md#install-geekdojo-ai-os) "
            "and [CI](setup.md#check-a-plugin-change)",
            encoding="utf-8")
        for name, text in {
            "templates/work.md": "[Story](../.github/ISSUE_TEMPLATE/story.md)",
            ".github/ISSUE_TEMPLATE/story.md": "# Story",
            ".github/ISSUE_TEMPLATE/local.md": "# Unrelated",
            "process/scheduling.md": "[Queue](../scripts/examples/queue.json)",
            "scripts/examples/queue.json": "[]",
        }.items():
            path = self.root / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text, encoding="utf-8")
        view.stage(self.root, self.stage, self.index)
        for name in ("branding", "company-plugins", "installations", "records", "dependencies", "closeout", "updating"):
            self.assertTrue((self.stage / "team/process" / f"{name}.md").is_file())
        body = (self.stage / "team/process/rules.md").read_text(encoding="utf-8")
        self.assertIn(skill, body)
        self.assertIn("process/setup.md", body)
        self.assertNotIn("](", body)
        team = self.stage / "team"
        self.assertFalse((team / skill).exists())
        self.assertEqual((team / "templates/work.md").read_text(), "[Story](../forms/story.md)")
        self.assertEqual((team / "forms/story.md").read_text(), "# Story")
        self.assertFalse((team / "forms/local.md").exists())
        self.assertEqual((team / "scripts/examples/queue.json").read_text(), "[]")

    def test_missing_docfx_or_failed_build_never_starts_a_server(self):
        with patch.object(view, "server") as server, patch.object(view.shutil, "which") as which:
            which.return_value = None
            self.assertIn("--mode markdown", self.invoke("--mode", "docfx")[1])
            which.return_value = "docfx"
            with patch.object(view.subprocess, "run", side_effect=CalledProcessError(1, "docfx")) as run:
                self.assertEqual(self.invoke("--mode", "docfx")[0], 1)
                self.assertIn("--warningsAsErrors", run.call_args.args[0])
                self.assertTrue(run.call_args.kwargs["check"])
                self.assertFalse(run.call_args.kwargs["cwd"].exists())
            with patch.object(view.subprocess, "run"):
                self.assertEqual(self.invoke("--mode", "docfx")[0], 1)  # missing output
            server.assert_not_called()

    def test_build_only_discards_output_and_never_serves_it(self):
        with patch.object(view, "build", return_value=(self.stage, view.HOME)) as build, \
                patch.object(view, "server") as server:
            self.assertEqual(self.invoke("--build-only")[0], 0)
            self.assertFalse(build.call_args.args[1].exists())
            server.assert_not_called()

    def test_busy_port_uses_only_loopback(self):
        with patch.object(view, "ThreadingHTTPServer", side_effect=[OSError(errno.EADDRINUSE, "busy"), "new"]) as srv:
            self.assertEqual(view.server(self.stage, 8899), "new")
            self.assertEqual([call.args[0] for call in srv.call_args_list], [("127.0.0.1", 8899), ("127.0.0.1", 0)])

    def test_no_directory_listing_remote_host_or_cache(self):
        def request(path, host="127.0.0.1:8899"):
            stream = BytesIO(f"GET {path} HTTP/1.1\r\nHost: {host}\r\n\r\n".encode())
            response = BytesIO()
            client = Mock()
            client.makefile.return_value = stream
            client.sendall.side_effect = response.write
            view.BrainPage(client, ("127.0.0.1", 1234), SimpleNamespace(server_port=8899),
                           directory=str(self.stage))
            return response.getvalue()

        (self.stage / "team").mkdir(parents=True)
        (self.stage / "team/page.html").write_text("Private", encoding="utf-8")
        self.assertIn(b"200 OK", request("/team/page.html"))
        self.assertIn(b"Cache-Control: no-store", request("/team/page.html"))
        self.assertIn(b"404", request("/team/"))
        self.assertIn(b"403", request("/team/page.html", host="unexpected.example:8899"))
        self.assertIn(f"Location: /{view.HOME}".encode(), request("/"))
