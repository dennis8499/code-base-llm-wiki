from __future__ import annotations

import importlib.util
import os
from pathlib import Path
import shutil
import sys
import tempfile
import unittest
from unittest import mock

SCRIPTS = Path(__file__).parents[2] / ".agents/skills/codebase-wiki/scripts"
sys.path.insert(0, str(SCRIPTS))
import notebooklm_exporter as exporter
import wiki_transaction as tx


def load_script(name: str, filename: str):
    spec = importlib.util.spec_from_file_location(name, SCRIPTS / filename)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class DirectoryTraversalTests(unittest.TestCase):
    def test_unreadable_descendant_aborts_snapshot_index_export_and_install(self):
        rebuild = load_script("traversal_rebuild", "rebuild-index.py")
        installer = load_script("traversal_installer", "install-framework.py")
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            wiki = root / "wiki"
            blocked = wiki / "blocked"
            blocked.mkdir(parents=True)
            (blocked / "notes.md").write_text("important user notes", encoding="utf-8")
            real_scandir = os.scandir

            def scandir(path):
                if Path(path) == blocked:
                    raise PermissionError("simulated unreadable directory")
                return real_scandir(path)

            operations = (
                (OSError, lambda: tx.snapshot(root)),
                (OSError, lambda: rebuild.expected_index_entries(wiki)),
                (exporter.ExportError, lambda: exporter._validate_output_tree(wiki)),
                (OSError, lambda: installer._files(root, "wiki")),
            )
            for error_type, operation in operations:
                with self.subTest(operation=operation), mock.patch.object(os, "scandir", side_effect=scandir):
                    with self.assertRaisesRegex(error_type, "unreadable directory"):
                        operation()
            self.assertEqual((blocked / "notes.md").read_text(encoding="utf-8"), "important user notes")

    def test_uninspectable_file_aborts_snapshot(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            wiki = root / "wiki"
            wiki.mkdir()
            inaccessible = wiki / "page.md"
            inaccessible.write_text("do not omit", encoding="utf-8")
            real_stat = os.stat

            def checked_stat(path, *args, **kwargs):
                if Path(path) == inaccessible and kwargs.get("follow_symlinks") is False:
                    raise PermissionError("simulated metadata failure")
                return real_stat(path, *args, **kwargs)

            with mock.patch.object(os, "stat", side_effect=checked_stat):
                with self.assertRaisesRegex(OSError, "metadata failure"):
                    tx.snapshot(root)

    def test_directory_becoming_unreadable_cannot_silently_drop_a_page(self):
        rebuild = load_script("transition_rebuild", "rebuild-index.py")
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            wiki = root / "wiki"
            nested = wiki / "nested"
            nested.mkdir(parents=True)
            (wiki / "index.md").write_text("# Index\n", encoding="utf-8")
            (nested / "notes.md").write_text("---\ntitle: Notes\ntype: module\n---\nImportant notes\n", encoding="utf-8")
            real_scandir = os.scandir
            operations = (
                (lambda: tx.snapshot(root), lambda result: self.assertIn("wiki/nested/notes.md", result)),
                (lambda: rebuild.expected_index_entries(wiki), lambda result: self.assertIn("notes", result)),
                (lambda: exporter.collect_wiki_pages(root),
                 lambda result: self.assertIn("wiki/nested/notes.md", [page.path for page in result[0]])),
            )
            for operation, assert_complete in operations:
                visits = 0

                def scandir(path):
                    nonlocal visits
                    if Path(path) == nested:
                        visits += 1
                        if visits > 1:
                            raise PermissionError("directory became unreadable")
                    return real_scandir(path)

                with self.subTest(operation=operation), mock.patch.object(os, "scandir", side_effect=scandir):
                    try:
                        result = operation()
                    except (OSError, exporter.ExportError):
                        pass  # Refusal is correct if the tree changes during a later walk.
                    else:
                        assert_complete(result)

    @unittest.skipUnless(os.name == "nt", "Windows long-path behavior")
    def test_windows_long_path_is_in_snapshot_or_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            first = root / "wiki" / ("a" * 70)
            deep = first / ("b" * 70) / ("c" * 70) / "notes.md"
            extended = "\\\\?\\" + str(deep)
            os.makedirs(os.path.dirname(extended))
            try:
                with open(extended, "wb") as stream:
                    stream.write(b"important long path content\n")
                try:
                    found = tx.snapshot(root)
                except OSError:
                    pass  # Explicit refusal is safe if this Python lacks long-path support.
                else:
                    self.assertIn(deep.relative_to(root).as_posix(), found)
            finally:
                shutil.rmtree("\\\\?\\" + str(first))

    @unittest.skipUnless(os.name == "nt", "Windows Markdown glob is case insensitive")
    def test_windows_uppercase_markdown_remains_discoverable(self):
        rebuild = load_script("uppercase_rebuild", "rebuild-index.py")
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            wiki = root / "wiki"
            wiki.mkdir()
            (wiki / "Notes.MD").write_text("---\ntitle: Notes\ntype: module\n---\nNotes\n", encoding="utf-8")
            self.assertIn("Notes", rebuild.expected_index_entries(wiki))
            pages, _, _ = exporter.collect_wiki_pages(root)
            self.assertIn("wiki/Notes.MD", [page.path for page in pages])


if __name__ == "__main__":
    unittest.main()
