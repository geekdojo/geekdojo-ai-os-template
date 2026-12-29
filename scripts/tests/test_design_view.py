"""Exercise the interactive guide in isolated team folders without real services."""

from contextlib import redirect_stdout
from io import BytesIO, StringIO
import json
from pathlib import Path
import shutil
import sys
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import design_view as viewer


COMPANY = "- **Brand profile** — [Company](branding/company.md)\n"
OWNER = "- **Brand owner** — Design team\n"
TABLE = """
## Assets and rights

| Asset ID and meaning | Source and version | Approved variant and medium | Rights, credit and limits |
| --- | --- | --- | --- |
"""
SVG = '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 10 10"><path d="M0 0H1" stroke="#123456"/></svg>'


class DesignViewTests(unittest.TestCase):
    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name).resolve() / "Team checkout"
        shutil.copytree(viewer.ROOT / "scripts/design-view", self.root / "scripts/design-view")
        self.write("index.md", "# Team\n")
        self.write("programs.md", "# Programs\n[Program](programs/_template.md) "
                   "[Product](products/_template.md)\n{{FILL}}\n")

    def write(self, name, text):
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
        return path

    def data(self):
        return json.loads(viewer.resources(self.root)["/data.json"][1])

    def team(self):
        self.write("index.md", COMPANY + "- **Creative library** — PRIVATE-LOCATION\n")
        self.write("branding/company.md", "# Example brand\n" + OWNER + "## Identity\nCompany voice\n")
        self.write("programs.md", "[Program](programs/_template.md) [Product](products/_template.md)\n"
                   "[Delivery](programs/delivery.md) [Shifts](products/shifts.md) "
                   "[Returns](products/returns.md) [Maps](products/maps.md)\n"
                   "<!-- [Draft](products/hidden.md) -->\n~~~\n[Sample](products/sample.md)\n~~~\n")
        self.write("programs/delivery.md", "# Delivery\nDo not expose project details.")
        for slug, mode in (("shifts", "inherit"), ("returns", "extend"), ("maps", "independent")):
            brief = "[Delivery](../programs/delivery.md)\n- **Private evidence** — PRIVATE-LOCATION\n"
            if mode != "inherit":
                brief += f"- **Brand profile** — [Product](../branding/products/{slug}.md)\n"
                self.write(f"branding/products/{slug}.md", OWNER + f"- **Company defaults** — {mode}\n"
                           "## Visual identity\nMention #123456.\n")
            self.write(f"products/{slug}.md", brief)

    def test_empty_team_no_writes_no_network_or_setup(self):
        self.write("branding/company.md", OWNER + "## Identity\nUnlinked")
        before = set(self.root.rglob("*"))
        with patch.object(viewer, "ROOT", self.root), patch.object(viewer, "ThreadingHTTPServer") as server, \
                patch("socket.socket", side_effect=AssertionError("no network")), \
                patch("subprocess.run", side_effect=AssertionError("no tools")), redirect_stdout(StringIO()):
            self.assertEqual(viewer.main(["--check"]), 0)
            server.assert_not_called()
            data = self.data()
        self.assertEqual([scope["mode"] for scope in data["scopes"]], ["none"])
        self.assertEqual(data["scopes"][0]["profiles"], [])
        self.assertEqual(data["drift"], [])
        self.assertEqual(before, set(self.root.rglob("*")))

    def test_registered_scopes_follow_profiles_without_exporting_briefs(self):
        self.team()
        data = self.data()
        company, shifts, returns, maps = data["scopes"]
        self.assertEqual([scope["mode"] for scope in data["scopes"]],
                         ["company", "inherit", "extend", "independent"])
        self.assertEqual(shifts["name"], "Shifts")
        self.assertEqual(company["name"], "Example")
        self.assertEqual(shifts["programs"], ["Delivery"])
        self.assertEqual(company["profiles"], shifts["profiles"])
        self.assertEqual(returns["profiles"][:1], company["profiles"])
        self.assertEqual(maps["profiles"][0]["source"], "branding/products/maps.md")
        self.assertNotIn("Company voice", str(maps))
        self.assertNotIn("PRIVATE-LOCATION", str(data))
        self.assertNotIn("project details", str(data))

    def test_broken_company_does_not_change_an_independent_product(self):
        self.team()
        (self.root / "branding/company.md").unlink()
        data = self.data()
        self.assertEqual([scope["mode"] for scope in data["scopes"]],
                         ["unavailable", "unavailable", "unavailable", "independent"])
        self.assertEqual(len(data["drift"]), 3)

    def test_assets_states_and_one_review_per_source(self):
        self.team()
        self.write("branding/company.md", OWNER + TABLE +
                   "| mark — Badge | v1 preview=mark.svg | Print | Preview approved · internal use |\n"
                   "| other | v3 preview=missing.svg | UI | Preview approved |\n"
                   "| secret | PRIVATE-LOCATION preview=restricted.svg | Video | Restricted |\n"
                   "| example | v2 | Screen | |\n"
                   "| pending | | UI | For review |\n")
        self.write("branding/previews/mark.svg", SVG)
        self.write("branding/previews/restricted.svg", SVG)
        self.write("branding/previews/unrelated.svg", SVG)
        routes = viewer.resources(self.root)
        data = json.loads(routes["/data.json"][1])
        assets = data["scopes"][0]["profiles"][0]["assets"]
        self.assertEqual([asset["status"] for asset in assets],
                         ["reference", "missing", "restricted", "unverified", "missing"])
        self.assertEqual((assets[0]["id"], assets[0]["meaning"]), ("mark", "Badge"))
        self.assertNotIn("PRIVATE-LOCATION", str(data))
        self.assertEqual(len(data["drift"]), 3)
        urls = [path for path in routes if path.startswith("/preview/")]
        self.assertEqual(urls, [assets[0]["previewUrl"]])
        self.assertRegex(urls[0], r"^/preview/[0-9a-f]{64}\.svg$")
        self.assertEqual(routes[urls[0]][0], "image/svg+xml")

    def test_unapproved_files_are_never_read(self):
        self.write("index.md", COMPANY)
        self.write("branding/company.md", OWNER + TABLE +
                   "| x | v1 preview=logo.svg | Screen | Restricted |\n"
                   "| y | v1 preview=logo.svg | Screen | Preview approved for print only |\n"
                   "| z | v1 preview=logo.svg | Screen | |\n")
        with patch.object(viewer, "preview", side_effect=AssertionError("must not read")):
            self.data()

    def test_unsafe_svg_and_external_locations_never_reach_the_browser(self):
        self.write("index.md", COMPANY)
        self.write("branding/company.md", OWNER + "## Voice\n[Example](https://example.invalid/token)\n"
                   "<script>alert(1)</script>\n/Users/example/private\n" + TABLE +
                   "| icon | v1 preview=mark.svg | Screen | Preview approved |\n")
        for bad in ("<svg><image href='https://example.invalid'/></svg>", "<svg onload='bad'/>",
                    "<svg><script/></svg>", "<svg><rect fill='url(https://example.invalid)'/></svg>",
                    "<!DOCTYPE svg><svg/>", "<svg>", "<svg>" + " " * 16384 + "</svg>"):
            with self.subTest(sample=bad[:30]):
                self.write("branding/previews/mark.svg", bad)
                routes = viewer.resources(self.root)
                self.assertFalse(any(path.startswith("/preview/") for path in routes))
                payload = routes["/data.json"][1]
                self.assertNotIn(b"example.invalid", payload)
                self.assertNotIn(b"<script>", payload)
                self.assertNotIn(b"/Users/", payload)
                self.assertIn(b"unverified", payload)
        for name in ("../mark.svg", "file:///example.svg", "https://example.invalid/logo.svg"):
            with self.assertRaises(ValueError):
                viewer.preview(self.root, name)

    def test_redirected_files_are_rejected(self):
        target = self.write("elsewhere.svg", SVG)
        path = self.root / "branding/previews/mark.svg"
        path.parent.mkdir(parents=True)
        try:
            path.symlink_to(target)
        except OSError:
            self.skipTest("Symlink creation unavailable")
        with self.assertRaises(ValueError):
            viewer.preview(self.root, "mark.svg")
        self.write("index.md", COMPANY)
        (self.root / "branding/company.md").symlink_to(target)
        self.assertEqual(self.data()["scopes"][0]["mode"], "unavailable")

    def test_server_restricts_host_origin_and_in_memory_routes(self):
        server = SimpleNamespace(server_port=1234, routes=viewer.resources(self.root))

        def request(path, host="127.0.0.1:1234", headers=""):
            data = f"GET {path} HTTP/1.0\r\nHost: {host}\r\n{headers}\r\n".encode()
            output = BytesIO()
            stream = SimpleNamespace(makefile=lambda *args: BytesIO(data), sendall=output.write)
            viewer.DesignPage(stream, ("127.0.0.1", 9000), server)
            return output.getvalue()

        response = request("/data.json")
        self.assertIn(b"200 OK", response)
        self.assertIn(b"Content-Security-Policy: default-src 'none'", response)
        self.assertIn(b"Cache-Control: no-store", response)
        self.assertIn(b"403 Forbidden", request("/", "other.invalid:1234"))
        self.assertIn(b"403 Forbidden", request("/", headers="Origin: https://other.invalid\r\n"))
        self.assertIn(b"403 Forbidden", request("/", headers="Sec-Fetch-Site: cross-site\r\n"))
        for path in ("/../index.md", "/.git/config", "/%2e%2e/", "/preview/mark.svg",
                     "/branding/company.md", "/.ai-os/preferences.json"):
            self.assertIn(b"404 Not Found", request(path))

    def test_launcher_binds_only_to_loopback(self):
        with patch.object(viewer, "ROOT", self.root), patch.object(viewer, "ThreadingHTTPServer") as factory, \
                redirect_stdout(StringIO()):
            server = factory.return_value.__enter__.return_value
            server.serve_forever.side_effect = KeyboardInterrupt()
            self.assertEqual(viewer.main([]), 0)
            factory.assert_called_once_with(("127.0.0.1", 0), viewer.DesignPage)
            self.assertIn("/data.json", server.routes)


if __name__ == "__main__":
    unittest.main()
