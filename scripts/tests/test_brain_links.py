"""Local Markdown checks must work without Git, DocFX or network access."""

from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import brain_links


class BrainLinkTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        self.folder = self.root / "notes"
        self.folder.mkdir(parents=True)
        self.page = self.folder / "index.md"
        (self.folder / "notes.md").write_text("# Design\n## Save a copy\n## Save a copy\n", encoding="utf-8")

    def check(self, text):
        self.page.write_text(text, encoding="utf-8")
        brain_links.check(self.root, [self.page])

    def test_offline_relative_paths_references_assets_and_fragments(self):
        (self.folder.parent / "rules.md").write_text("## Keep the brain current")
        (self.folder / "Maya (North).md").write_text('## Custom {#north}\n<a id="maya"></a>')
        (self.folder / "icon.svg").write_text("<svg/>")
        (self.root / "README.md").write_text("# Hello")
        with patch("socket.socket", side_effect=AssertionError("network access")):
            self.check("""# Top
[Home](#top) [Rules](../rules.md#keep-the-brain-current) [Root](/README.md)
[First](notes.md#save-a-copy "title") and [Second](notes.md?view=all#save-a-copy-1)
[North](<Maya (North).md#north>) ![test](icon.svg)
[Maya][a]
[a]: Maya%20(North).md#maya
[web](https://invalid.example/missing.md#n) [other](//invalid.example/missing.md)
[mail](mailto:nobody@example.invalid)""")

    def test_missing_destination_identifies_page_line_and_fix(self):
        for line in ("[bad](missing.md)", "[label]: missing.md", "[bad](<missing.md>)",
                     "![asset](missing.svg)", "[`real`](missing.md)", "[wrong case](NOTES.md)"):
            with self.subTest(line=line), self.assertRaisesRegex(
                ValueError, r"notes/index\.md:5 .*fix the path or restore"
            ):
                self.check("~~~\nexample\n~~~\n\n" + line)

    def test_reject_absent_heading_in_this_page_or_another(self):
        for target in ("#absent", "notes.md#absent"):
            with self.subTest(target=target), self.assertRaisesRegex(
                ValueError, r"index\.md:4 .*correct #absent or restore the heading"
            ):
                self.check("```\n# Absent\n```\n[bad](" + target + ")")

    def test_wrapped_links_nested_lists_and_reference_definitions(self):
        for line in ("[long label\ncontinued](missing.md)", "[reference]:\n  missing.md",
                     "- Details\n    - [nested](missing.md)", "`<!--`\n\n[more](missing.md)",
                     "[^1]: Read [the missing record](missing.md)"):
            with self.subTest(line=line), self.assertRaisesRegex(ValueError, r"restore 'missing\.md'"):
                self.check(line)

    def test_footnotes_and_titled_links(self):
        text = '[Notes](notes.md "About this decision")[^1]\n\n[^1]: The team chose this last week.'
        self.check(text)
        self.assertEqual(brain_links.links(text), {"notes.md"})

    def test_loose_list_links_and_indented_code_differ(self):
        text = "- Decisions\n\n    - [Real](notes.md)\n\n          [Example](missing.md)"
        self.check(text)
        self.assertEqual(brain_links.links(text), {"notes.md"})

    def test_examples_are_not_destinations_or_registrations(self):
        examples = """<!-- [draft](missing.md)
[next](missing.md) -->
    [indented](missing.md)
```markdown
[fenced](missing.md)
```
> ~~~markdown
> [quoted example](missing.md)
> ~~~
`[inline](missing.md)` ``[inline](missing.md)``
\\[escaped](missing.md)
[`actual`](notes.md#design)"""
        self.check(examples)
        self.assertEqual(brain_links.links(examples), {"notes.md"})

    def test_no_redirected_or_outside_destinations(self):
        (self.folder / "redirect").symlink_to(self.folder, target_is_directory=True)
        for path in ("../../../outside.md", "%2e%2e/../../outside.md", "redirect/notes.md", "redirect/../notes.md"):
            with self.subTest(path=path), self.assertRaisesRegex(ValueError, "inside the AI OS checkout|redirected"):
                self.check(f"[bad]({path})")
