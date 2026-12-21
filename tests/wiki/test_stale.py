from __future__ import annotations

import importlib.util
import os
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
import io
from unittest import mock
from pathlib import Path


SCRIPTS = Path(__file__).parents[2] / ".agents" / "skills" / "codebase-wiki" / "scripts"
sys.path.insert(0, str(SCRIPTS))

spec = importlib.util.spec_from_file_location("check_stale", SCRIPTS / "check-stale.py")
check_stale_module = importlib.util.module_from_spec(spec)
assert spec.loader is not None
spec.loader.exec_module(check_stale_module)
check_stale = check_stale_module.check_stale


class StaleTests(unittest.TestCase):
    def test_repeated_sources_share_git_enumeration_and_hashes_only_within_one_check(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory).resolve()
            (root / "wiki").mkdir()
            (root / "src").mkdir()
            source = root / "src/service.py"
            source.write_bytes(b"return 1\n")
            digest = check_stale_module.compute_source_digest(root, ["src"], use_git=False)
            for name in ("one", "two"):
                (root / f"wiki/{name}.md").write_text(
                    "---\ntitle: Service\nsources: [src, src/service.py]\n"
                    f"source_digest: {digest}\nlast_updated: 2026-07-01\n---\n", encoding="utf-8")
            with (mock.patch.object(check_stale_module, "latest_source_date", return_value=None) as dates,
                  mock.patch.object(check_stale_module, "_source_files", wraps=check_stale_module._source_files) as files,
                  mock.patch.object(check_stale_module, "hash_source_file", wraps=check_stale_module.hash_source_file) as hashes):
                first = check_stale(root / "wiki", root)
                self.assertFalse(first["critical"] or first["warning"])
                self.assertEqual(dates.call_count, 0)
                self.assertEqual(files.call_count, 2)
                self.assertEqual(hashes.call_count, 1)
                source.write_bytes(b"return 2\n")
                (root / "src/new.py").write_bytes(b"added\n")
                second = check_stale(root / "wiki", root)
                self.assertEqual(len(second["warning"]), 2)
                self.assertEqual(dates.call_count, 0)
                self.assertEqual(files.call_count, 4)
                self.assertEqual(hashes.call_count, 3)

    def test_check_stale_cli_reports_success_warning_and_input_errors(self) -> None:
        script = str(SCRIPTS / "check-stale.py")
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            wiki = root / "wiki"
            wiki.mkdir()

            success = subprocess.run(
                [sys.executable, script, str(wiki), str(root)],
                capture_output=True,
                text=True,
                encoding="utf-8",
                check=False,
            )
            self.assertEqual(success.returncode, 0)
            self.assertIn("OK: 0/0", success.stdout)

            source = root / "service.py"
            source.write_text("return 1\n", encoding="utf-8")
            (wiki / "service.md").write_text(
                "---\ntitle: Service\ntype: module\nsources:\n"
                "  - service.py\nsource_digest: sha256:"
                + "0" * 64
                + "\nlast_updated: 2026-07-01\ntags: [module]\n"
                "status: active\n---\n",
                encoding="utf-8",
            )
            warning = subprocess.run(
                [sys.executable, script, str(wiki), str(root)],
                capture_output=True,
                text=True,
                encoding="utf-8",
                check=False,
            )
            self.assertEqual(warning.returncode, 1)
            self.assertIn("WARNING", warning.stdout)
            self.assertIn("source_digest:", warning.stdout)

            missing = subprocess.run(
                [sys.executable, script, str(root / "missing"), str(root)],
                capture_output=True,
                text=True,
                encoding="utf-8",
                check=False,
            )
            self.assertEqual(missing.returncode, 1)
            self.assertIn("wiki directory not found", missing.stderr)

    def test_check_stale_cli_computes_source_digest_for_files_and_directories(self) -> None:
        script = str(SCRIPTS / "check-stale.py")
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory).resolve()
            source_dir = root / "src"
            source_dir.mkdir()
            source = source_dir / "service.py"
            source.write_text("return 1\n", encoding="utf-8")
            expected = check_stale_module.compute_source_digest(root, ["src"], use_git=False)

            result = subprocess.run(
                [sys.executable, script, "--root", str(root), "--source-digest", "src"],
                capture_output=True,
                text=True,
                encoding="utf-8",
                check=False,
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(result.stdout.strip(), expected)

            missing = subprocess.run(
                [sys.executable, script, "--root", str(root), "--source-digest", "missing.py"],
                capture_output=True,
                text=True,
                encoding="utf-8",
                check=False,
            )
            self.assertEqual(missing.returncode, 2)
            self.assertIn("no regular files", missing.stderr)

    def test_check_stale_cli_fails_closed_on_unsafe_tree_error(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            wiki = Path(directory) / "wiki"
            wiki.mkdir()
            output = io.StringIO()
            error = io.StringIO()
            with (
                mock.patch.object(
                    check_stale_module,
                    "validate_regular_tree",
                    side_effect=OSError("unsafe tree"),
                ),
                redirect_stdout(output),
                redirect_stderr(error),
            ):
                with self.assertRaises(SystemExit) as raised:
                    check_stale_module.main([str(wiki), str(Path(directory))])
            self.assertEqual(raised.exception.code, 2)
            self.assertIn("unsafe tree", error.getvalue())

    def test_directory_sources_use_filesystem_fallback_without_git(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "wiki").mkdir(parents=True)
            (root / "src/nested").mkdir(parents=True)
            (root / "src/service.py").write_text("return 1\n", encoding="utf-8")
            (root / "src/nested/helper.py").write_text("return 2\n", encoding="utf-8")
            (root / "wiki/service.md").write_text(
                "---\ntitle: Service\ntype: module\nsources:\n  - src\n"
                "last_updated: 2026-07-01\ntags: [module]\nstatus: active\n---\n",
                encoding="utf-8",
            )

            result = check_stale(root / "wiki", root)

            self.assertEqual(result["critical"], [])
            self.assertEqual(result["warning"], [])
            self.assertRegex(
                check_stale_module.compute_source_digest(root, ["src"]),
                r"^sha256:[0-9a-f]{64}$",
            )

    def test_filesystem_fallback_prunes_digest_excluded_directories(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory).resolve()
            (root / "src/nested").mkdir(parents=True)
            (root / "src/node_modules/package").mkdir(parents=True)
            (root / "src/build").mkdir()
            (root / "src/service.py").write_text("return 1\n", encoding="utf-8")
            (root / "src/nested/helper.py").write_text("return 2\n", encoding="utf-8")
            (root / "src/node_modules/package/generated.js").write_text(
                "generated\n", encoding="utf-8"
            )
            (root / "src/build/output.py").write_text("generated\n", encoding="utf-8")

            files = check_stale_module._source_files(root, "src", use_git=False)

            self.assertEqual(
                {path.relative_to(root).as_posix() for path in files},
                {"src/service.py", "src/nested/helper.py"},
            )

    def test_legacy_sources_match_dirty_paths_using_repo_relative_names(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory).resolve()
            (root / "VERSION").write_text("1.0.1", encoding="utf-8")
            (root / "docs").mkdir()
            wiki = root / "wiki"
            wiki.mkdir()
            page = wiki / "example.md"
            page.touch()
            for dirty, expected, clean in (
                ("VERSION", ["VERSION", "./VERSION", r".\VERSION", ".", "./"], ["docs/"]),
                ("docs/removed.md", ["docs", "./docs/", ".\\docs\\", "."], ["VERSION"]),
                ("wiki/log.md", [], [".", "./", "docs"]),
            ):
                with (self.subTest(dirty=dirty),
                      mock.patch.object(check_stale_module, "git_dirty_paths", return_value={dirty}),
                      mock.patch.object(check_stale_module, "latest_source_date", return_value=None)):
                    fields = {page: {"sources": expected + clean, "last_updated": "2026-07-22"}}
                    result = check_stale(wiki, root, page_frontmatter=fields)
                    self.assertFalse(result["critical"])
                    self.assertEqual(expected, [s for row in result["warning"] for s in row["stale"]])

    def test_unreadable_source_directory_never_appears_fresh(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory).resolve()
            wiki = root / "wiki"
            wiki.mkdir()
            source = root / "src"
            source.mkdir()
            (source / "visible.py").write_text("visible\n", encoding="utf-8")
            digest = check_stale_module.compute_source_digest(root, ["src"], use_git=False)
            blocked = source / "restricted"
            blocked.mkdir()
            (blocked / "hidden.py").write_text("new content\n", encoding="utf-8")
            (wiki / "service.md").write_text(
                "---\ntitle: Service\nsources: [src]\n"
                f"source_digest: {digest}\nlast_updated: 2026-07-01\n---\n",
                encoding="utf-8",
            )
            original_iterdir = Path.iterdir

            def restricted_iterdir(path):
                if path == blocked:
                    raise PermissionError("source directory cannot be read")
                return original_iterdir(path)

            with mock.patch.object(Path, "iterdir", restricted_iterdir):
                with self.assertRaisesRegex(PermissionError, "source directory cannot be read"):
                    check_stale(wiki, root, use_git=False)

    def test_unreadable_source_entry_metadata_does_not_produce_a_digest(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory).resolve()
            source = root / "src"
            source.mkdir()
            blocked = source / "restricted.py"
            blocked.write_text("content\n", encoding="utf-8")
            original_lstat = Path.lstat

            def restricted_lstat(path):
                if path == blocked:
                    raise PermissionError("source entry cannot be inspected")
                return original_lstat(path)

            with mock.patch.object(Path, "lstat", restricted_lstat):
                with self.assertRaisesRegex(PermissionError, "source entry cannot be inspected"):
                    check_stale_module.compute_source_digest(root, ["src"], use_git=False)

    def test_dirty_source_is_reported_as_stale(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "wiki").mkdir()
            (root / "service.py").write_text("return 1\n", encoding="utf-8")
            (root / "wiki" / "service.md").write_text(
                "---\ntitle: Service\ntype: module\nsources:\n  - service.py\n"
                "last_updated: 2026-07-01\ntags: [module]\nstatus: active\n---\n",
                encoding="utf-8",
            )
            subprocess.run(["git", "init", "-q"], cwd=root, check=True)
            subprocess.run(["git", "add", "."], cwd=root, check=True)
            subprocess.run(
                ["git", "-c", "user.email=wiki@example.com", "-c", "user.name=Wiki", "commit", "-qm", "initial"],
                cwd=root,
                check=True,
            )
            (root / "service.py").write_text("return 2\n", encoding="utf-8")

            result = check_stale(root / "wiki", root)

            self.assertTrue(result["warning"])
            self.assertEqual(result["warning"][0]["stale"], ["service.py"])

    def test_parent_source_path_is_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "wiki").mkdir()
            (root / "wiki" / "unsafe.md").write_text(
                "---\ntitle: Unsafe\ntype: module\nsources:\n  - ../outside.py\n"
                "last_updated: 2026-07-01\ntags: [module]\nstatus: active\n---\n",
                encoding="utf-8",
            )

            result = check_stale(root / "wiki", root)

            self.assertTrue(result["critical"])
            self.assertEqual(result["critical"][0]["invalid_sources"], ["../outside.py"])

    def test_windows_drive_source_path_is_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "wiki").mkdir()
            (root / "wiki" / "unsafe.md").write_text(
                "---\ntitle: Unsafe\ntype: module\nsources:\n  - C:/outside.py\n"
                "last_updated: 2026-07-01\ntags: [module]\nstatus: active\n---\n",
                encoding="utf-8",
            )

            result = check_stale(root / "wiki", root)

            self.assertTrue(result["critical"])
            self.assertEqual(result["critical"][0]["invalid_sources"], ["C:/outside.py"])

    def test_windows_style_relative_source_path_is_resolved(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "wiki").mkdir()
            (root / "src").mkdir()
            (root / "src/service.py").write_text("return 1\n", encoding="utf-8")
            (root / "wiki/service.md").write_text(
                "---\ntitle: Service\ntype: module\nsources:\n"
                "  - src\\service.py\nlast_updated: 2026-07-01\n"
                "tags: [module]\nstatus: active\n---\n",
                encoding="utf-8",
            )

            result = check_stale(root / "wiki", root)

            self.assertEqual(result["critical"], [])
            self.assertEqual(result["warning"], [])
            self.assertEqual(
                check_stale_module.compute_source_digest(root, [r"src\service.py"]),
                check_stale_module.compute_source_digest(root, ["src/service.py"]),
            )

    def test_source_symlink_escape_is_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            temporary = Path(directory)
            root = temporary / "repo"
            (root / "wiki").mkdir(parents=True)
            outside = temporary / "outside.py"
            outside.write_text("return 1\n", encoding="utf-8")
            link = root / "linked.py"
            try:
                os.symlink(outside, link)
            except (OSError, NotImplementedError) as exc:
                self.skipTest(f"symlink creation unavailable: {exc}")
            (root / "wiki" / "unsafe.md").write_text(
                "---\ntitle: Unsafe\ntype: module\nsources:\n  - linked.py\n"
                "last_updated: 2026-07-01\ntags: [module]\nstatus: active\n---\n",
                encoding="utf-8",
            )

            result = check_stale(root / "wiki", root)

            self.assertTrue(result["critical"])
            self.assertEqual(result["critical"][0]["invalid_sources"], ["linked.py"])

    def test_repo_internal_source_symlink_uses_resolved_target_digest(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory).resolve()
            (root / "wiki").mkdir()
            target = root / "service.py"
            target.write_text("return 1\n", encoding="utf-8")
            link = root / "linked.py"
            try:
                os.symlink(target, link)
            except (OSError, NotImplementedError) as exc:
                self.skipTest(f"symlink creation unavailable: {exc}")

            digest = check_stale_module.compute_source_digest(root, ["linked.py"])
            expected = check_stale_module.compute_source_digest(root, ["service.py"])
            self.assertEqual(digest, expected)
            (root / "wiki" / "linked.md").write_text(
                "---\ntitle: Linked\ntype: module\nsources:\n  - linked.py\n"
                f"source_digest: {digest}\n"
                "last_updated: 2026-07-01\ntags: [module]\nstatus: active\n---\n",
                encoding="utf-8",
            )

            self.assertEqual(check_stale(root / "wiki", root)["warning"], [])
            target.write_text("return 2\n", encoding="utf-8")
            changed = check_stale(root / "wiki", root)
            self.assertIn("digest_mismatch", changed["warning"][0])

    def test_source_digest_detects_same_day_change_and_exact_revert(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "wiki").mkdir()
            source = root / "service.py"
            source.write_text("return 1\n", encoding="utf-8")
            digest = check_stale_module.compute_source_digest(root, ["service.py"])
            page = root / "wiki/service.md"
            page.write_text(
                "---\ntitle: Service\ntype: module\nsources:\n  - service.py\n"
                f"source_digest: {digest}\n"
                "last_updated: 2026-07-01\ntags: [module]\nstatus: active\n---\n",
                encoding="utf-8",
            )

            self.assertFalse(check_stale(root / "wiki", root)["warning"])
            source.write_text("return 2\n", encoding="utf-8")
            changed = check_stale(root / "wiki", root)
            self.assertIn("digest_mismatch", changed["warning"][0])

            source.write_text("return 1\n", encoding="utf-8")
            self.assertFalse(check_stale(root / "wiki", root)["warning"])


if __name__ == "__main__":
    unittest.main()
