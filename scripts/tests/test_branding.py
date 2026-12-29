"""Resolve only the requested brand across repositories and keep existing brains optional."""

import json
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import branding
import view


class BrandingTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name).resolve()
        self.company = "branding/company.md"
        self.product = "branding/products/dispatch.md"
        self.index = "[Products](programs.md)\n"
        self.company_link = "- **Brand profile** — [Company](branding/company.md)\n"
        self.product_link = "- **Brand profile** — [Dispatch](../branding/products/dispatch.md)\n"
        self.owner = "- **Brand owner** — Sam\n"
        self.extend = "- **Company defaults** — extend\n"
        self.brief = ("- **Source** — https://github.com/team/web\n"
                      "- **Source** — https://github.com/team/print\n")
        self.write("index.md", self.index)
        self.write("programs.md", "[Template](products/_template.md)\n"
                   "[Dispatch](products/dispatch.md) [Returns](products/returns.md)")
        self.write("products/_template.md", "# Product {{FILL}}\n")
        self.write("products/dispatch.md", self.brief)
        self.write("products/returns.md", "# Returns\n")

    def write(self, name, text):
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
        return path

    def add_company(self):
        self.write("index.md", self.index + self.company_link)
        self.write(self.company, "# Company\n" + self.owner)

    def add_product(self, mode):
        self.write("products/dispatch.md", self.brief + self.product_link)
        self.write(self.product, "# Dispatch brand\n" + self.owner + self.extend.replace("extend", mode))

    def test_old_brain_and_unlinked_material_are_inactive(self):
        self.write(self.company, "Unapproved draft")
        self.assertEqual(branding.lookup(self.root), [])
        self.assertEqual(branding.lookup(self.root, "dispatch"), [])

    def test_company_is_inherited_by_default_and_extended_only_in_scope(self):
        self.add_company()
        self.assertEqual(branding.lookup(self.root), [self.company])
        self.assertEqual(branding.lookup(self.root, "dispatch"), [self.company])
        self.add_product("extend")
        self.assertEqual(branding.lookup(self.root, "dispatch"), [self.company, self.product])
        self.assertEqual(branding.lookup(self.root, "returns"), [self.company])

    def test_independent_product_stays_independent_after_company_setup(self):
        self.add_product("independent")
        self.assertEqual(branding.lookup(self.root, "dispatch"), [self.product])
        self.assertEqual(branding.lookup(self.root, "returns"), [])
        self.add_company()
        self.assertEqual(branding.lookup(self.root, "dispatch"), [self.product])

    def test_unrelated_broken_company_cannot_block_an_independent_lookup(self):
        self.add_product("independent")
        self.write("index.md", self.index + self.company_link)
        self.assertEqual(branding.lookup(self.root, "dispatch"), [self.product])
        with self.assertRaisesRegex(ValueError, "missing"):
            branding.lookup(self.root, "returns")

    def test_examples_and_comments_do_not_activate_or_approve_a_profile(self):
        for start, end in (("~~~md", "~~~~"), ("```markdown", "```"), ("<!--", "-->")):
            self.write("index.md", self.index + f"{start}\n{self.company_link}{end}\n")
            self.assertEqual(branding.lookup(self.root), [])
            self.add_company()
            self.write(self.company, f"# Company\n{start}\n{self.owner}{end}\n")
            with self.assertRaisesRegex(ValueError, "owner"):
                branding.lookup(self.root)
        self.write("index.md", self.index + "    " + self.company_link)
        self.assertEqual(branding.lookup(self.root), [])

    def test_missing_defaults_or_unknown_choice_cannot_be_guessed(self):
        self.add_product("extend")
        with self.assertRaisesRegex(ValueError, "missing company"):
            branding.lookup(self.root, "dispatch")
        self.add_company()
        for value in ("", self.extend * 2, self.extend.replace("extend", "maybe"), "{{FILL}}"):
            self.write(self.product, self.owner + value)
            with self.subTest(value=value), self.assertRaises(ValueError):
                branding.lookup(self.root, "dispatch")

    def test_duplicate_broken_or_cross_product_links_cannot_fall_back(self):
        self.add_company()
        self.add_product("independent")
        for link in (self.product_link * 2, self.product_link.replace(" — ", ": "),
                     self.product_link.replace("**", ""), self.product_link.replace("profile** —", "profile:**"),
                     self.product_link.replace("dispatch", "returns"),
                     self.product_link.replace("../", "../../"), self.product_link.replace("../", "https://host/")):
            self.write("products/dispatch.md", self.brief + link)
            with self.subTest(link=link), self.assertRaises(ValueError):
                branding.lookup(self.root, "dispatch")

    def test_missing_redirected_and_ownerless_sources_fail(self):
        self.write("index.md", self.index + self.company_link)
        with self.assertRaisesRegex(ValueError, "missing"):
            branding.lookup(self.root)
        path = self.write(self.company, "# Some rules")
        with self.assertRaisesRegex(ValueError, "owner"):
            branding.lookup(self.root)
        path.unlink()
        path.symlink_to(self.root / "programs.md")
        with self.assertRaisesRegex(ValueError, "redirected"):
            branding.lookup(self.root)

    def test_only_exact_registered_products_can_resolve(self):
        self.add_company()
        self.write("products/other.md", "Unregistered")
        for slug in ("Dispatch", "other", "_template", "../index", ""):
            with self.subTest(slug=slug), self.assertRaisesRegex(ValueError, "product slug"):
                branding.lookup(self.root, slug)

    def test_viewer_stages_the_linked_profiles_without_copying_artwork(self):
        self.add_company()
        self.add_product("extend")
        self.write("index.md", self.index + self.company_link +
                   "<!--\n[Draft](branding/unapproved.md)\n-->\n~~~\n[Draft](branding/unapproved.md)\n~~~")
        self.write("branding/unapproved.md", "Draft")
        self.write("branding/logo.svg", "<svg/>")
        snapshot = self.root / "snapshot"
        view.stage(self.root, snapshot, self.root / "index.md")
        toc = json.loads((snapshot / "team/toc.yml").read_text(encoding="utf-8"))
        group = next(item for item in toc if item["name"] == "Branding")
        self.assertEqual({item["href"] for item in group["items"]}, {self.company, self.product})
        self.assertFalse(list(snapshot.rglob("logo.svg")))
        self.assertFalse(list(snapshot.rglob("unapproved.md")))
