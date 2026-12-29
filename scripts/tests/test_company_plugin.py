"""Offline checks using a fictional team's plugin and catalogs."""

import json
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import company_plugin as company


def save(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value), encoding="utf-8")


def add_company(root):
    """Install a test inventory without copying any team's registrations."""
    name = "dispatch-team"
    plugin = root / "plugins" / name
    save(root / company.CONFIG, {"name": name, "skills": ["shift-handoff"]})
    for host, (path, core) in company.CATALOGS.items():
        manifest = {"name": name, "version": "0.1.0", "author": {"name": "Dispatch"},
                    "description": "Skills for dispatchers."}
        entry = {"name": name, "source": "./plugins/dispatch-team"}
        catalog = {"name": company.PLUGIN + "-marketplace",
                   "plugins": [{"name": company.PLUGIN, "source": core}, entry]}
        if host == "codex":
            manifest.update(skills="./skills/", interface={"displayName": "Dispatch"})
            entry.update(source={"source": "local", "path": "./plugins/dispatch-team"},
                         category="Developer Tools", policy={"installation": "AVAILABLE", "authentication": "ON_INSTALL"})
            catalog["interface"] = {"displayName": "Geekdojo AI OS"}
        else:
            catalog["owner"] = {"name": "Geekdojo"}
        save(root / path, catalog)
        save(plugin / f".{host}-plugin/plugin.json", manifest)
    skill = plugin / "skills/shift-handoff/SKILL.md"
    skill.parent.mkdir(parents=True, exist_ok=True)
    skill.write_text("---\nname: shift-handoff\ndescription: Summarize a shift.\n---\nList open items.\n", encoding="utf-8")
    return plugin


class CompanyTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()
        self.config = self.root / company.CONFIG
        self.plugin = add_company(self.root)
        self.page = self.plugin / "skills/shift-handoff/SKILL.md"

    def test_optional_and_independent_of_unrelated_registrations(self):
        for file, _ in company.CATALOGS.values():
            path = self.root / file
            data = json.loads(path.read_text())
            data["plugins"].append({"name": "other", "source": "https://example.com/other"})
            save(path, data)
        self.assertEqual(company.validate(self.root),
                         {"name": "dispatch-team", "skills": ["shift-handoff"], "version": "0.1.0"})
        self.config.unlink()
        self.assertIsNone(company.validate(self.root))

    def test_multiple_skills_including_a_folded_description(self):
        save(self.config, {"name": "dispatch-team", "skills": ["shift-handoff", "track"]})
        extra = self.plugin / "skills/track/SKILL.md"
        extra.parent.mkdir()
        extra.write_text("---\nname: 'track'\ndescription: >-\n  Track an\n  open item.\n---\nReport progress.\n")
        self.assertEqual(company.validate(self.root)["skills"], ["shift-handoff", "track"])

    def test_bad_or_reserved_names_and_duplicate_keys(self):
        self.config.write_text('{"name":"other","name":"dispatch-team","skills":["shift-handoff"]}')
        with self.assertRaisesRegex(ValueError, "duplicate JSON"):
            company.validate(self.root)
        for change in ({"name": company.PLUGIN}, {"name": "../app"}, {"extra": True}, {"skills": []},
                       {"skills": ["dev-issue"]}, {"skills": ["shift-handoff"] * 2},
                       {"skills": ["Bad_Name"]}, {"skills": [{}]}, {"skills": "shift-handoff"}):
            with self.subTest(change=change), self.assertRaisesRegex(ValueError, "company-plugin.json"):
                save(self.config, {"name": "dispatch-team", "skills": ["shift-handoff"]} | change)
                company.validate(self.root)

    def test_missing_undeclared_nested_or_shadowed_skill(self):
        self.page.unlink()
        with self.assertRaisesRegex(ValueError, "shift-handoff"):
            company.validate(self.root)
        add_company(self.root)
        for extra in ("plugins/dispatch-team/skills/extra", "plugins/dispatch-team/skills/shift-handoff/extra",
                      ".agents/skills/shift-handoff", ".claude/skills/shift-handoff"):
            duplicate = self.root / extra / "SKILL.md"
            duplicate.parent.mkdir(parents=True)
            duplicate.write_bytes(self.page.read_bytes())
            with self.subTest(extra=extra), self.assertRaisesRegex(ValueError, "skill"):
                company.validate(self.root)
            duplicate.unlink()
            duplicate.parent.rmdir()

    def test_bad_header_or_blank_body(self):
        original = self.page.read_text()
        for old, new in (("name: ", "name:"), ("shift-handoff", "track"), ("description:", "summary:"),
                         ("description:", "description: Duplicate\ndescription:"),
                         ("Summarize a shift.", "[not, text]"), ("Summarize a shift.", "''"),
                         ("Summarize a shift.", ">-"), ("List open items.", " ")):
            with self.subTest(new=new), self.assertRaisesRegex(ValueError, "shift-handoff"):
                self.page.write_text(original.replace(old, new))
                company.validate(self.root)

    def test_manifest_identity_version_and_paths(self):
        for host in company.CATALOGS:
            path = self.plugin / f".{host}-plugin/plugin.json"
            original = json.loads(path.read_text())
            for change in ({"name": "other"}, {"version": "0.2.0"}, {"version": "one"}, {"author": {}},
                           {"description": " "}, {"skills": "../elsewhere"}):
                with self.subTest(host=host, change=change), self.assertRaises(ValueError):
                    save(path, original | change)
                    company.validate(self.root)
            path.unlink()
            with self.assertRaisesRegex(ValueError, "plugin.json"):
                company.validate(self.root)
            save(path, original)

    def test_missing_redirected_duplicate_or_aliased_catalog_entry(self):
        for file, _ in company.CATALOGS.values():
            path = self.root / file
            original = json.loads(path.read_text())
            core, team = original["plugins"]
            for entries in ([core], [team], [core, team, team], [core, core, team],
                            [core, team | {"source": "../app"}], [core, team | {"skills": "../app"}],
                            [core, team, team | {"name": "other"}], [core, team, core | {"name": "other"}],
                            [core, team, {"name": "DISPATCH-TEAM", "source": "./plugins/other"}]):
                with self.subTest(file=file, entries=entries), self.assertRaisesRegex(ValueError, "marketplace"):
                    save(path, original | {"plugins": entries})
                    company.validate(self.root)
            save(path, original)

    def test_symlinks_even_when_the_contents_are_valid(self):
        for path in (self.config, self.root / company.CATALOGS["codex"][0], self.plugin, self.page):
            original = path.rename(self.root / "original")
            path.symlink_to(original)
            with self.subTest(path=path), self.assertRaises(ValueError):
                company.validate(self.root)
            path.unlink()
            original.rename(path)
        (self.plugin / "resources").symlink_to(self.root)
        with self.assertRaisesRegex(ValueError, "symlinks"):
            company.validate(self.root)


if __name__ == "__main__":
    unittest.main()
