"""Brain preferences are explicit and independent of development autonomy."""

import itertools
import json
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from preferences import FILE, load


class PreferencesTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        self.path = self.root / FILE
        self.path.parent.mkdir(parents=True)

    def test_all_viewer_and_audit_combinations_are_independent(self):
        for mode, audit in itertools.product(("markdown", "docfx"), ("report", "repair")):
            settings = {"viewer": mode, "driftAudit": audit}
            text = json.dumps(settings)
            self.path.write_text(text, encoding="utf-8")
            self.assertEqual(load(self.root), settings)
            self.assertEqual(self.path.read_text(encoding="utf-8"), text)

    def test_no_guessing_or_duplicate_override(self):
        with self.assertRaisesRegex(ValueError, "missing"):
            load(self.root)
        for raw in ("{}", "[]", '{"viewer":"docfx"}', '{"viewer":"public","driftAudit":"report"}',
                    '{"viewer":"markdown","driftAudit":true}', '{"viewer":"markdown","driftAudit":"fix"}',
                    '{"viewer":"markdown","driftAudit":"report","driftAudit":"repair"}',
                    '{"viewer":"markdown","driftAudit":"report","publish":true}'):
            self.path.write_text(raw, encoding="utf-8")
            with self.subTest(raw=raw), self.assertRaises(ValueError):
                load(self.root)

    def test_redirect_is_rejected(self):
        other = self.root / "settings.json"
        other.write_text('{"viewer":"docfx","driftAudit":"repair"}', encoding="utf-8")
        self.path.symlink_to(other)
        with self.assertRaisesRegex(ValueError, "redirected"):
            load(self.root)
