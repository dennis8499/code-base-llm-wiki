from __future__ import annotations

import contextlib
import io
import json
from pathlib import Path
import os
import subprocess
import sys
from types import SimpleNamespace
import tempfile
import unittest
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / ".agents/skills/codebase-wiki/scripts"))
import project_scanner as scanner


class ProjectScannerTests(unittest.TestCase):
    def run_inventory(self, root: Path, script: str, *args: str, expected_code: int = 0) -> dict:
        result = subprocess.run(
            [sys.executable, "-X", "utf8", "-B", str(Path(scanner.__file__).parent / script),
             *args, "--root", str(root)],
            capture_output=True, encoding="utf-8",
        )
        self.assertEqual(expected_code, result.returncode, result.stdout + result.stderr)
        return json.loads(result.stdout or result.stderr)

    def test_inventory_commands_share_the_configured_profile_and_explicit_override(self) -> None:
        with tempfile.TemporaryDirectory(prefix="掃描-") as directory:
            root = Path(directory).resolve()
            adapter = ".agents/skills/codebase-wiki/scripts/example.py"
            (root / adapter).parent.mkdir(parents=True)
            (root / adapter).write_text("def foo(): pass\n", encoding="utf-8")
            (root / "app.py").write_text("def main(): pass\n", encoding="utf-8")
            (root / "codebase-wiki.toml").write_text('[scanner]\nscan_profile = "framework"\n', encoding="utf-8")

            for flags, expected in (([], "framework"), (["--profile", "target"], "target")):
                with self.subTest(profile=expected):
                    raw = self.run_inventory(root, "scan-project.py", *flags)
                    ingest = self.run_inventory(root, "ingest-coverage.py", "inventory", *flags)
                    exploration = self.run_inventory(root, "explore-functions.py", "scan", *flags)
                    for scan in (raw, ingest, exploration):
                        self.assertEqual(expected, scan["scan_profile"])
                    self.assertEqual(str(root), raw["root"])
                    self.assertEqual(str(root), exploration["root"])
                    files = {row["path"] for row in raw["included"]}
                    self.assertEqual(adapter in files, expected == "framework")
                    self.assertEqual(files, {row["path"] for row in ingest["files"]})
                    self.assertEqual(files, {row["path"] for row in exploration["included"]})
                    self.assertEqual(raw["snapshot_id"], ingest["snapshots"]["."])
                    self.assertEqual(raw["snapshot_id"], exploration["snapshot_id"])

    def test_all_commands_reject_misplaced_settings_before_reading_sources(self) -> None:
        with tempfile.TemporaryDirectory(prefix="掃描-") as directory:
            root = Path(directory).resolve()
            (root / "codebase-wiki.toml").write_text('[notebooklm]\nexclude_paths = ["omit"]\n', encoding="utf-8")
            for script, args, code in (
                ("scan-project.py", [], 2), ("ingest-coverage.py", ["inventory"], 1),
                ("explore-functions.py", ["scan"], 2),
            ):
                with self.subTest(script=script):
                    payload = self.run_inventory(root, script, *args, "--profile", "target", expected_code=code)
                    self.assertFalse(payload["ok"])
                    self.assertIn("exclude_paths", str(payload))
                    self.assertIn("[scanner]", str(payload))

    def test_misplaced_scanner_keys_block_migration_even_with_override(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            legacy = root / "notebooklm.toml"
            legacy.write_text('scan_profile = "framework"\n', encoding="utf-8")
            self.assertEqual("framework", scanner.load_scan_settings(root).scan_profile)
            config = root / "codebase-wiki.toml"
            for key, value in (
                ("scan_profile", '"framework"'), ("exclude_paths", '["omit"]'),
                ("business_source_paths", '["docs"]'), ("output_directory", '"out"'),
                ("analysis_include_tests", "false"), ("scan_max_file_bytes", "0"),
                ("scan_max_total_bytes", "-1"),
            ):
                for header in ("", "[notebooklm]\n", "[other]\n", "[scanner.extra]\n", "[[items]]\n"):
                    with self.subTest(key=key, header=header):
                        config.write_text(f"{header}{key} = {value}\n", encoding="utf-8")
                        with self.assertRaises(scanner.ScanError) as error:
                            scanner.load_scan_settings(root, "target")
                        for token in ("codebase-wiki.toml", key, "[scanner]"):
                            self.assertIn(token, str(error.exception))
            config.write_text('exclude_paths = ["omit"]\n[scanner]\nexclude_paths = []\n', encoding="utf-8")
            with self.assertRaisesRegex(scanner.ScanError, "exclude_paths"):
                scanner.load_scan_settings(root)
            config.write_text('[other]\nname = "example"\n', encoding="utf-8")
            self.assertEqual("target", scanner.load_scan_settings(root).scan_profile)

    def test_classify_automation(self) -> None:
        self.assertEqual("ci_cd", scanner.classify_project_file(".github/workflows/ci.yml"))
        self.assertEqual("engineering_tooling", scanner.classify_project_file("tools/report.py"))

    def test_colliding_ids(self) -> None:
        paths = ["a-b.py", "a_b.py", "a-b.js", "收款.py", "退款.py", "unique.py"]
        results = []
        for order in (paths, paths[::-1]):
            with tempfile.TemporaryDirectory() as directory:
                root = Path(directory)
                for name in order:
                    (root / name).write_text("def run(): pass\n", encoding="utf-8")
                scan = scanner.scan_project(root, self.settings())
                ids = {row["path"]: row["entrypoint_id"] for row in scan["entrypoint_candidates"]}
                self.assertEqual(len(paths), len(set(ids.values())))
                self.assertEqual(ids["unique.py"], "ENTRY-unique-public-api")
                results.append((ids, scan["snapshot_id"]))
        self.assertEqual(*results)

    def test_inventory_only(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "app.py").write_text("print(1)", encoding="utf-8")
            raw = scanner.scan_project(root, self.settings())
            self.assertEqual(["app.py"], [item["path"] for item in raw["included"]])
            self.assertFalse(raw["coverage_evaluated"])
            self.assertNotIn("coverage_ledger_issues", raw)

    def test_snapshot_id_is_stable_for_clone_and_worktree_git_metadata(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            parent = Path(directory)
            clone = parent / "clone"
            worktree = parent / "worktree"
            for root in (clone, worktree):
                root.mkdir()
                (root / "app.py").write_text("VALUE = 1\n", encoding="utf-8")
            (clone / ".git").mkdir()
            (clone / ".git/HEAD").write_text("ref: refs/heads/main\n", encoding="utf-8")
            (worktree / ".git").write_text("gitdir: ../metadata/worktrees/worktree\n", encoding="utf-8")

            def identity(root: Path) -> str:
                return scanner.scan_project(root, scanner.load_scan_settings(root))["snapshot_id"]

            self.assertEqual(identity(clone), identity(worktree))
            before = identity(worktree)
            (worktree / "app.py").write_text("VALUE = 2\n", encoding="utf-8")
            self.assertNotEqual(before, identity(worktree))

    def settings(self, profile: str = "target") -> SimpleNamespace:
        return SimpleNamespace(
            scan_profile=profile,
            output_directory=".notebooklm",
            analysis_include_tests=True,
            business_source_paths=(),
            exclude_paths=(),
        )

    def test_full_root_inventory_includes_project_owned_automation_and_nested_sources(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "src").mkdir()
            (root / "src/api.py").write_text("@app.get('/items')\ndef list_items():\n    return []\n", encoding="utf-8")
            (root / ".github/workflows").mkdir(parents=True)
            (root / ".github/workflows/ci.yml").write_text("name: ci\n", encoding="utf-8")
            (root / "infra").mkdir()
            (root / "infra/main.tf").write_text("resource \"x\" \"y\" {}\n", encoding="utf-8")
            (root / "tools").mkdir()
            (root / "tools/check.py").write_text("print('check')\n", encoding="utf-8")
            (root / "bin").mkdir()
            (root / "bin/run.sh").write_text("#!/bin/sh\n", encoding="utf-8")
            (root / "nested/.git").mkdir(parents=True)
            (root / "nested/.git/config").write_text("metadata\n", encoding="utf-8")
            (root / "nested/src").mkdir(parents=True)
            (root / "nested/src/job.py").write_text("def job():\n    return True\n", encoding="utf-8")
            (root / "ignored.py").write_text("VALUE = 1\n", encoding="utf-8")
            (root / ".gitignore").write_text("ignored.py\n", encoding="utf-8")
            (root / ".env").write_text("TOKEN=secret\n", encoding="utf-8")
            (root / "node_modules/pkg").mkdir(parents=True)
            (root / "node_modules/pkg/index.js").write_text("module.exports = {};\n", encoding="utf-8")

            scan = scanner.scan_project(root, self.settings())
            included = {item["path"]: item["category"] for item in scan["included"]}
            excluded = {item["path"]: item["reason"] for item in scan["excluded"]}

            self.assertIn("src/api.py", included)
            self.assertEqual(included[".github/workflows/ci.yml"], "ci_cd")
            self.assertEqual(included["infra/main.tf"], "iac")
            self.assertEqual(included["tools/check.py"], "engineering_tooling")
            self.assertEqual(included["bin/run.sh"], "engineering_tooling")
            self.assertIn("nested/src/job.py", included)
            self.assertIn("ignored.py", included)
            self.assertEqual(excluded[".env"], "sensitive_filename")
            self.assertTrue(any(item["path"] == "nested/.git" for item in scan["excluded_roots"]))
            self.assertTrue(any(item["path"] == "node_modules" for item in scan["excluded_roots"]))
            self.assertTrue(scan["entrypoint_candidates"])
            self.assertRegex(scan["snapshot_id"], r"^sha256:[0-9a-f]{64}$")

    def test_target_profile_only_excludes_framework_adapter_subtrees(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / ".agents/skills/codebase-wiki").mkdir(parents=True)
            (root / ".agents/skills/codebase-wiki/SKILL.md").write_text("framework\n", encoding="utf-8")
            (root / ".github/prompts").mkdir(parents=True)
            (root / ".github/prompts/a.prompt.md").write_text("framework adapter\n", encoding="utf-8")
            (root / ".github/instructions").mkdir(parents=True)
            (root / ".github/instructions/wiki-pages.instructions.md").write_text(
                "framework adapter\n", encoding="utf-8"
            )
            (root / ".github/copilot-instructions.md").write_text(
                "framework adapter\n", encoding="utf-8"
            )
            (root / ".github/workflows").mkdir(parents=True)
            (root / ".github/workflows/ci.yml").write_text("name: ci\n", encoding="utf-8")

            target = scanner.scan_project(root, self.settings("target"))
            target_paths = {item["path"] for item in target["included"]}
            target_roots = {item["path"]: item["reason"] for item in target["excluded_roots"]}
            self.assertNotIn(".agents/skills/codebase-wiki/SKILL.md", target_paths)
            self.assertNotIn(".github/prompts/a.prompt.md", target_paths)
            self.assertNotIn(".github/instructions/wiki-pages.instructions.md", target_paths)
            self.assertNotIn(".github/copilot-instructions.md", target_paths)
            self.assertIn(".github/workflows/ci.yml", target_paths)
            self.assertEqual(target_roots[".agents/skills/codebase-wiki"], "framework_adapter")
            self.assertEqual(target_roots[".github/prompts"], "framework_adapter")
            self.assertEqual(target_roots[".github/instructions"], "framework_adapter")
            self.assertEqual(
                {item["path"]: item["reason"] for item in target["excluded"]}[".github/copilot-instructions.md"],
                "framework_adapter",
            )

            framework = scanner.scan_project(root, self.settings("framework"))
            framework_paths = {item["path"] for item in framework["included"]}
            self.assertIn(".agents/skills/codebase-wiki/SKILL.md", framework_paths)
            self.assertIn(".github/prompts/a.prompt.md", framework_paths)
            self.assertIn(".github/instructions/wiki-pages.instructions.md", framework_paths)
            self.assertIn(".github/copilot-instructions.md", framework_paths)

    def test_scanner_config_takes_precedence_over_legacy_settings(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            for path in ("skip", "custom", ".notebooklm", "tests"):
                (root / path).mkdir()
                (root / path / "source.py").write_text("x = 1", encoding="utf-8")
            (root / "notebooklm.toml").write_text(
                '[notebooklm]\nscan_profile = "framework"\noutput_directory = "custom"\n'
                'exclude_paths = ["skip"]\nanalysis_include_tests = false\n'
                'business_source_paths = ["tests/source.py"]\nscan_max_file_bytes = 4096\n'
                'scan_max_total_bytes = 8192\n', encoding="utf-8",
            )
            legacy = scanner.load_scan_settings(root)
            self.assertEqual("framework", legacy.scan_profile)
            self.assertFalse(legacy.analysis_include_tests)
            self.assertEqual((4096, 8192), (legacy.scan_max_file_bytes, legacy.scan_max_total_bytes))
            self.assertEqual(("tests/source.py",), legacy.business_source_paths)
            files = {r["path"] for r in scanner.scan_project(root, legacy)["included"]}
            self.assertIn("tests/source.py", files)
            self.assertFalse({"skip/source.py", "custom/source.py", ".notebooklm/source.py"} & files)

            config = root / "codebase-wiki.toml"
            config.write_text('[scanner]\nexclude_paths = ["tests"]\n', encoding="utf-8")
            current = scanner.load_scan_settings(root)
            self.assertEqual("target", current.scan_profile)
            self.assertTrue(current.analysis_include_tests)
            self.assertEqual(("tests",), current.exclude_paths)
            self.assertEqual((), current.business_source_paths)
            config.write_text("[scanner]\nscan_max_total_bytes = 0", encoding="utf-8")
            with self.assertRaises(scanner.ScanError):
                scanner.load_scan_settings(root)

    def test_business_source_override_does_not_duplicate_test_exclusion(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            source = root / "docs/note_test.md"
            source.parent.mkdir(parents=True)
            source.write_text("business evidence\n", encoding="utf-8")
            settings = self.settings()
            settings.analysis_include_tests = False
            settings.business_source_paths = ("docs/note_test.md",)

            scan = scanner.scan_project(root, settings)

            included = {
                item["path"]: item["category"] for item in scan["included"]
            }
            self.assertEqual(included["docs/note_test.md"], "business_documentation")
            self.assertNotIn(
                "docs/note_test.md", {item["path"] for item in scan["excluded"]}
            )

    def test_unreadable_business_override_blocks_but_pruned_metadata_only_warns(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            tests = root / "tests"
            tests.mkdir()
            real_scandir = os.scandir

            def deny_tests(path):
                if path == tests:
                    raise PermissionError("business evidence unavailable")
                return real_scandir(path)

            settings = self.settings()
            settings.analysis_include_tests = False
            with mock.patch.object(os, "scandir", side_effect=deny_tests):
                pruned = scanner.scan_project(root, settings)
                self.assertFalse(pruned["read_issues"])
                self.assertTrue(any(row["errors"] for row in pruned["excluded_roots"]))
                settings.business_source_paths = ("tests",)
                scan = scanner.scan_project(root, settings)
            self.assertEqual(["tests"], [item["path"] for item in scan["read_issues"]])
            self.assertEqual("unreadable", scan["read_issues"][0]["reason"])

    def test_links_are_reported_as_boundaries_without_following_targets(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory) / "project"
            root.mkdir()
            outside = root.parent / "outside.py"
            outside.write_text("SECRET = 'outside'\n", encoding="utf-8")
            link = root / "linked.py"
            try:
                os.symlink(outside, link)
            except (OSError, NotImplementedError):
                self.skipTest("symlinks are unavailable in this environment")
            scan = scanner.scan_project(root, self.settings())
            self.assertNotIn("linked.py", {item["path"] for item in scan["included"]})
            self.assertIn("linked.py", {item["path"] for item in scan["excluded"]})
            self.assertIn(
                {"path": "linked.py", "reason": "link_boundary"},
                scan["skipped"],
            )

    def test_reparse_regular_file_is_reported_without_reading_target(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            linked = (root / "linked.py").absolute()
            linked.write_text("SECRET = 'outside'\n", encoding="utf-8")

            def is_reparse(path: Path) -> bool:
                return Path(path).absolute() == linked

            with mock.patch.object(scanner, "_is_reparse_point", side_effect=is_reparse):
                scan = scanner.scan_project(root, self.settings())

            self.assertNotIn("linked.py", {item["path"] for item in scan["included"]})
            self.assertIn(
                {"path": "linked.py", "reason": "link_boundary"},
                scan["excluded"],
            )
            self.assertIn(
                {"path": "linked.py", "reason": "link_boundary"},
                scan["skipped"],
            )

    def test_standalone_cli_rejects_linked_config_before_reading(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "src").mkdir()
            (root / "src/service.py").write_text("def service():\n    return 1\n", encoding="utf-8")
            config = (root / "codebase-wiki.toml").absolute()
            config.write_text('exclude_paths = ["src"]\n', encoding="utf-8")

            def is_reparse(path: Path) -> bool:
                return Path(path).absolute() == config

            stdout = io.StringIO()
            with mock.patch.object(scanner, "_is_reparse_point", side_effect=is_reparse):
                with contextlib.redirect_stdout(stdout):
                    code = scanner.main(["--root", str(root), "--format", "json"])

            payload = json.loads(stdout.getvalue())
            self.assertEqual(code, 2)
            self.assertFalse(payload["ok"])
            self.assertIn("config file must not be a symlink or reparse point", payload["error"])

    def test_standalone_cli_uses_defaults_when_config_is_missing(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "src").mkdir()
            (root / "src/service.py").write_text("def service():\n    return 1\n", encoding="utf-8")

            settings = scanner.cli_settings(root, "target")

            self.assertEqual(settings.exclude_paths, ())
            self.assertEqual(settings.business_source_paths, ())

    def test_standalone_cli_fails_closed_for_invalid_scan_configuration(self) -> None:
        invalid_configs = (
            "[scanner\n",
            "[scanner]\nanalysis_include_tests = \"false\"\n",
            "[scanner]\nexclude_paths = [\"../outside\"]\n",
        )
        for config_text in invalid_configs:
            with self.subTest(config_text=config_text):
                with tempfile.TemporaryDirectory() as directory:
                    root = Path(directory)
                    (root / "src").mkdir()
                    (root / "src/service.py").write_text(
                        "def service():\n    return 1\n", encoding="utf-8"
                    )
                    (root / "codebase-wiki.toml").write_text(
                        config_text, encoding="utf-8"
                    )
                    stdout = io.StringIO()
                    with contextlib.redirect_stdout(stdout):
                        code = scanner.main(
                            ["--root", str(root), "--format", "json"]
                        )
                    payload = json.loads(stdout.getvalue())
                    self.assertEqual(code, 2)
                    self.assertFalse(payload["ok"])
                    self.assertIn("error", payload)

    def test_business_source_path_cannot_escape_explicit_root(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory) / "project"
            root.mkdir()
            outside = root.parent / "outside.py"
            outside.write_text("OUTSIDE = True\n", encoding="utf-8")
            settings = self.settings()
            settings.business_source_paths = ("../outside.py",)

            scan = scanner.scan_project(root, settings)

            self.assertNotIn("../outside.py", {item["path"] for item in scan["included"]})
            self.assertIn(
                {"path": "../outside.py", "reason": "path_escape"},
                scan["skipped"],
            )


if __name__ == "__main__":
    unittest.main()
