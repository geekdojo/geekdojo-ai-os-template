"""Use temporary files only. The team's asset store is never a test fixture."""

from contextlib import redirect_stdout
import hashlib
from io import StringIO
import os
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import design_system


class DesignSystemTests(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()
        self.share = self.root / "Creative files"
        self.name = "Print/Shift sheet.svg"
        self.file = self.share / self.name
        self.file.parent.mkdir(parents=True)
        self.file.write_bytes(b"example")
        self.expected = hashlib.sha256(b"example").hexdigest()

    def check(self, name=None, expected=None, root=None):
        output = StringIO()
        settings = {"AI_OS_CREATIVE_ROOT": str(self.share if root is None else root)}
        with patch.dict(os.environ, settings), redirect_stdout(output):
            code = design_system.main([name or self.name, expected or self.expected])
        self.assertNotIn(str(self.root), output.getvalue())
        return code, output.getvalue()

    def test_missing_configuration_or_invalid_reference_never_opens_a_file(self):
        with patch.object(os, "open") as opened, patch.object(os, "supports_dir_fd", {opened, os.stat}):
            for root in ("", ".", "relative", self.root.anchor):
                self.assertEqual(self.check(root=root)[0], 2)
            self.assertEqual(self.check(expected="invalid")[0], 2)
            for name in (str(self.file), "../secret", "./name", "a//b", "file:///a",
                         "a\\b", "C:/a", "~/secret", "a/../../secret", ".env", "a\nb"):
                with self.subTest(name=name):
                    self.assertEqual(self.check(name=name)[0], 2)
            opened.assert_not_called()

    def test_unavailable_or_unsupported_is_not_drift(self):
        self.assertEqual(self.check(root=self.root / "missing")[0], 2)
        self.assertEqual(self.check(name="missing")[0], 2)
        self.assertEqual(self.check(name="Print")[0], 2)
        with patch.object(os, "supports_dir_fd", set()):
            self.assertEqual(self.check()[0], 2)

    @unittest.skipUnless(os.name == "posix", "Requires descriptor-relative lookup")
    def test_empty_directory_proves_reachability_only(self):
        empty = self.root / "empty"
        empty.mkdir()
        for path, expected in ((empty, 0), (self.root / "missing", 2), (self.file, 2), ("", 2)):
            out = StringIO()
            with patch.dict(os.environ, {"AI_OS_CREATIVE_ROOT": str(path)}), redirect_stdout(out), \
                    patch.object(os, "read") as read, patch.object(os, "scandir") as scan:
                self.assertEqual(design_system.main(["--check-root"]), expected)
                read.assert_not_called()
                scan.assert_not_called()
            self.assertIn("unverified", out.getvalue().lower())
            self.assertNotIn(str(self.root), out.getvalue())
        self.assertEqual(list(empty.iterdir()), [])
        self.assertEqual(self.check(root=empty)[0], 2)

    @unittest.skipUnless(os.name == "posix", "Requires descriptor-relative lookup")
    def test_two_bindings_and_a_git_worktree(self):
        second = self.root / "other machine"
        copy = second / self.name
        copy.parent.mkdir(parents=True)
        copy.write_bytes(self.file.read_bytes())
        self.assertEqual(self.check(root=second)[0], 0)
        copy.write_bytes(b"different team")
        self.assertEqual(self.check(root=second)[0], 1)
        self.assertEqual(self.check()[0], 0)
        (second / ".git").write_text("gitdir: elsewhere")
        self.assertEqual(self.check(root=second)[0], 2)
        self.assertEqual(self.check(root=copy.parent, name=copy.name)[0], 2)

    @unittest.skipUnless(os.name == "posix", "Requires descriptor-relative lookup")
    def test_match_and_drift_do_not_change_the_asset(self):
        self.assertEqual(self.check(expected=self.expected.upper())[0], 0)
        self.file.write_bytes(b"changed")
        code, text = self.check()
        self.assertEqual(code, 1)
        self.assertIn("Design drift", text)
        self.assertEqual(self.file.read_bytes(), b"changed")

    @unittest.skipUnless(os.name == "posix", "Requires links and named pipes")
    def test_refuses_redirects_and_special_files(self):
        (self.share / "file").symlink_to(self.file)
        (self.share / "folder").symlink_to(self.root)
        (self.root / "redirect").symlink_to(self.share)
        (self.root / "parent").symlink_to(self.root)
        os.mkfifo(self.share / "pipe")
        with patch.object(os, "read") as read:
            self.assertEqual(self.check(root=self.root / "redirect")[0], 2)
            self.assertEqual(self.check(root=self.root / "parent" / self.share.name)[0], 2)
            for name in ("file", "folder/Creative files/" + self.name, "pipe"):
                self.assertEqual(self.check(name=name)[0], 2)
            read.assert_not_called()

    @unittest.skipUnless(os.name == "posix", "Requires descriptor-relative lookup")
    def test_replacement_mid_check_is_unverified(self):
        def swap(fd, size):
            next_file = self.share / "new"
            next_file.write_bytes(b"example")
            next_file.replace(self.file)
            return b""

        with patch.object(os, "read", side_effect=swap):
            self.assertEqual(self.check()[0], 2)
