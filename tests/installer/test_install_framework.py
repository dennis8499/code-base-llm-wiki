from __future__ import annotations

import contextlib
import datetime as dt
import hashlib
import importlib.util
import io
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
import uuid
from pathlib import Path
from unittest import mock


REPO_ROOT = Path(__file__).parents[2]
INSTALLER_PATH = REPO_ROOT / ".agents" / "skills" / "codebase-wiki" / "scripts" / "install-framework.py"
REMOVED_LIVE_DB_REFERENCE = ".agents/skills/codebase-wiki/references/mssql-evidence-rules.md"
REMOVED_CAPABILITY_PATHS = {
    ".agents/skills/codebase-wiki/references/guide-workflow.md",
    ".agents/skills/codebase-wiki/assets/guide-template.md",
    ".github/prompts/save-guide.prompt.md",
    ".github/prompts/onboarding-guide.prompt.md",
    ".github/agents/wiki-archaeologist.agent.md",
    ".github/agents/wiki-ingest.agent.md",
    ".github/agents/wiki-keeper.agent.md",
    ".github/agents/wiki-lint.agent.md",
    ".github/agents/wiki-query.agent.md",
    ".codex/agents/wiki-archaeologist.toml",
    ".codex/agents/wiki-ingest.toml",
    ".codex/agents/wiki-keeper.toml",
    ".codex/agents/wiki-lint.toml",
    ".codex/agents/wiki-query.toml",
}


def load_installer():
    spec = importlib.util.spec_from_file_location("install_framework", INSTALLER_PATH)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Unable to load installer: {INSTALLER_PATH}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class FrameworkInstallerTests(unittest.TestCase):
    def run_main(self, module, arguments: list[str]) -> tuple[int, dict[str, object]]:
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            exit_code = module.main(arguments)
        return exit_code, json.loads(output.getvalue())

    def test_install_dry_run_reports_contract_without_mutating_target(self) -> None:
        installer = load_installer()
        with tempfile.TemporaryDirectory() as directory:
            target = Path(directory) / "target"
            target.mkdir()

            exit_code, payload = self.run_main(
                installer,
                ["install", "--target", str(target), "--surface", "codex", "--format", "json"],
            )

            self.assertEqual(exit_code, 0)
            self.assertEqual(payload["contract_version"], 8)
            self.assertEqual(payload["framework_version"], (REPO_ROOT / "VERSION").read_text(encoding="utf-8").strip())
            self.assertEqual(payload["action"], "install")
            self.assertEqual(payload["surface"], "codex")
            self.assertEqual(payload["guard_mode"], "wiki-only")
            self.assertTrue(payload["ok"])
            self.assertFalse(payload["applied"])
            self.assertEqual(payload["obsolete_paths"], [])
            self.assertEqual(list(target.iterdir()), [])

    def test_archify_vendor_hash_drift_is_rejected_before_install(self) -> None:
        installer = load_installer()
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory) / "source"
            vendor = root / ".agents/skills/codebase-wiki/vendor/archify"
            vendor.parent.mkdir(parents=True)
            shutil.copytree(REPO_ROOT / ".agents/skills/codebase-wiki/vendor/archify", vendor)
            shutil.copyfile(
                REPO_ROOT / ".agents/skills/codebase-wiki/vendor/archify-manifest.json",
                vendor.parent / "archify-manifest.json",
            )
            (vendor / "bin/archify.mjs").write_text("tampered\n", encoding="utf-8")
            with self.assertRaisesRegex(OSError, "SHA-256 mismatch"):
                installer._validate_archify_bundle(root)

    def test_tgrep_license_validation_rejects_missing_and_mispointed_notice(self) -> None:
        installer = load_installer()
        manifest_source = REPO_ROOT / ".agents/skills/codebase-wiki/bin/tgrep-manifest.json"
        license_source = REPO_ROOT / ".agents/skills/codebase-wiki/bin/windows-x64/LICENSE.txt"
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            manifest_path = root / installer.TGREP_MANIFEST_RELATIVE
            manifest_path.parent.mkdir(parents=True)
            shutil.copyfile(manifest_source, manifest_path)
            license_path = root / installer.TGREP_LICENSE_RELATIVE
            license_path.parent.mkdir(parents=True)
            shutil.copyfile(license_source, license_path)

            installer._validate_tgrep_license(root)
            license_path.unlink()
            with self.assertRaisesRegex(OSError, "missing or empty bundled tgrep license"):
                installer._validate_tgrep_license(root)

            shutil.copyfile(license_source, license_path)
            manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
            manifest["license_file"] = "../LICENSE.txt"
            manifest_path.write_text(json.dumps(manifest), encoding="utf-8")
            with self.assertRaisesRegex(OSError, "bundled tgrep license metadata mismatch"):
                installer._validate_tgrep_license(root)

    def test_upgrade_plan_exposes_code_audit_resources_for_both_surfaces(self) -> None:
        installer = load_installer()
        new_paths = {
            "codex": [
                ".agents/skills/codebase-wiki/references/code-audit-workflow.md",
                ".agents/skills/codebase-wiki/assets/code-audit-template.md",
                ".agents/skills/codebase-wiki/scripts/validate-code-audit.py",
                "Codex.md",
            ],
            "copilot": [
                ".agents/skills/codebase-wiki/references/code-audit-workflow.md",
                ".agents/skills/codebase-wiki/assets/code-audit-template.md",
                ".agents/skills/codebase-wiki/scripts/validate-code-audit.py",
                ".github/prompts/code-audit.prompt.md",
            ],
        }
        root = REPO_ROOT / f".code-audit-installer-test-{uuid.uuid4().hex}"
        root.mkdir()
        try:
            for surface, paths in new_paths.items():
                with self.subTest(surface=surface):
                    target = root / surface
                    target.mkdir()
                    plan = installer.plan_install(REPO_ROOT, target, surface, "upgrade")
                    self.assertTrue(set(paths).issubset(plan["changes"]))
                    self.assertEqual(plan["conflicts"], [])
                    self.assertEqual(list(target.iterdir()), [])
        finally:
            self.assertTrue(root.resolve().is_relative_to(REPO_ROOT.resolve()))
            for target in root.iterdir():
                target.rmdir()
            root.rmdir()

    def test_apply_copies_codex_surface_in_target_mode_without_runtime(self) -> None:
        installer = load_installer()
        with tempfile.TemporaryDirectory() as directory:
            target = Path(directory) / "target"
            target.mkdir()

            exit_code, payload = self.run_main(
                installer,
                [
                    "install",
                    "--target",
                    str(target),
                    "--surface",
                    "codex",
                    "--apply",
                    "--format",
                    "json",
                ],
            )

            self.assertEqual(exit_code, 0)
            self.assertTrue(payload["applied"])
            self.assertTrue((target / "AGENTS.md").exists())
            self.assertTrue((target / "Codex.md").exists())
            self.assertTrue((target / ".agents" / "skills" / "codebase-wiki" / "SKILL.md").exists())
            self.assertTrue(
                (
                    target
                    / ".agents/skills/codebase-wiki/scripts/validate-code-audit.py"
                ).exists()
            )
            self.assertTrue(
                (
                    target
                    / ".agents/skills/codebase-wiki/scripts/tgrep-search.py"
                ).exists()
            )
            self.assertTrue(
                (
                    target
                    / ".agents/skills/codebase-wiki/bin/tgrep-manifest.json"
                ).exists()
            )
            self.assertTrue(
                (
                    target
                    / ".agents/skills/codebase-wiki/bin/windows-x64/tgrep.exe"
                ).exists()
            )
            self.assertTrue(
                (
                    target
                    / ".agents/skills/codebase-wiki/bin/windows-x64/LICENSE.txt"
                ).is_file()
            )
            self.assertTrue(
                (target / ".agents/skills/codebase-wiki/vendor/archify/bin/archify.mjs").is_file()
            )
            self.assertTrue(
                (target / ".agents/skills/codebase-wiki/vendor/archify-manifest.json").is_file()
            )
            self.assertTrue(
                (
                    target
                    / ".agents"
                    / "skills"
                    / "codebase-wiki"
                    / "scripts"
                    / "export-notebooklm.py"
                ).exists()
            )
            self.assertTrue(
                (
                    target
                    / ".agents"
                    / "skills"
                    / "codebase-wiki"
                    / "scripts"
                    / "notebooklm_exporter.py"
                ).exists()
            )
            for template in (
                "business-analysis-template.md",
                "business-process-template.md",
                "business-requirement-template.md",
                "business-rule-template.md",
                "functional-requirement-catalog-template.md",
                "business-process-catalog-template.md",
                "business-rule-catalog-template.md",
                "business-glossary-template.md",
                "business-knowledge-gaps-template.md",
                "codebase-functional-coverage-template.md",
                "system-analysis-template.md",
                "system-design-template.md",
                "code-audit-template.md",
            ):
                self.assertTrue(
                    (
                        target
                        / ".agents"
                        / "skills"
                        / "codebase-wiki"
                        / "assets"
                        / template
                    ).exists()
                )
            self.assertTrue(
                (
                    target
                    / ".agents"
                    / "skills"
                    / "codebase-wiki"
                    / "references"
                    / "notebooklm-export-workflow.md"
                ).exists()
            )
            for reference in (
                "analysis-document-standards.md",
                "business-analysis-workflow.md",
                "system-analysis-workflow.md",
                "system-design-workflow.md",
                "code-audit-workflow.md",
            ):
                self.assertTrue(
                    (
                        target
                        / ".agents"
                        / "skills"
                        / "codebase-wiki"
                        / "references"
                        / reference
                    ).exists()
                )
            self.assertFalse((target / REMOVED_LIVE_DB_REFERENCE).exists())
            for relative in REMOVED_CAPABILITY_PATHS:
                self.assertFalse((target / relative).exists())
            self.assertEqual(
                (target / ".agents" / "skills" / "codebase-wiki" / "VERSION").read_text(
                    encoding="utf-8"
                ),
                (REPO_ROOT / "VERSION").read_text(encoding="utf-8").strip() + "\n",
            )
            self.assertTrue((target / ".codex" / "hooks.json").exists())
            self.assertTrue(
                (target / ".agents/skills/codebase-wiki/install-state.json").exists()
            )
            self.assertTrue((target / "wiki" / "index.md").exists())
            self.assertTrue((target / "wiki" / "processes").is_dir())
            self.assertTrue((target / "wiki" / "rules").is_dir())
            self.assertFalse((target / ".github").exists())
            self.assertFalse((target / ".codebase-wiki").exists())
            self.assertIn(
                'mode = "wiki-only"',
                (target / ".codex" / "config.toml").read_text(encoding="utf-8"),
            )

            repeat_plan = installer.plan_install(REPO_ROOT, target, "codex", "install")
            self.assertEqual(repeat_plan["changes"], [])
            self.assertEqual(repeat_plan["conflicts"], [])

            rerun_code, rerun_payload = self.run_main(
                installer,
                [
                    "install",
                    "--target",
                    str(target),
                    "--surface",
                    "codex",
                    "--apply",
                    "--format",
                    "json",
                ],
            )
            self.assertEqual(rerun_code, 0)
            self.assertEqual(rerun_payload["conflicts"], [])
            self.assertTrue(rerun_payload["applied"])

    @unittest.skipUnless(os.name == "nt", "Windows DACL inheritance contract")
    def test_windows_installed_files_inherit_target_permissions(self) -> None:
        installer = load_installer()
        with tempfile.TemporaryDirectory() as directory:
            subprocess.run(
                ["icacls", directory, "/grant", "*S-1-5-11:(OI)(CI)(RX)"],
                check=True,
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
            )
            target = Path(directory) / "target"
            target.mkdir()

            exit_code, payload = self.run_main(
                installer,
                [
                    "install",
                    "--target",
                    str(target),
                    "--surface",
                    "codex",
                    "--apply",
                    "--format",
                    "json",
                ],
            )

            self.assertEqual(exit_code, 0)
            self.assertTrue(payload["applied"])
            installed = target / "wiki" / "overview.md"
            acl = subprocess.run(
                ["icacls", str(installed)],
                check=True,
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
            )
            self.assertTrue(
                "Authenticated Users" in acl.stdout or "S-1-5-11" in acl.stdout,
                acl.stdout,
            )

    def test_copilot_surface_excludes_codex_files(self) -> None:
        installer = load_installer()
        with tempfile.TemporaryDirectory() as directory:
            target = Path(directory) / "target"
            target.mkdir()

            exit_code, payload = self.run_main(
                installer,
                [
                    "install",
                    "--target",
                    str(target),
                    "--surface",
                    "copilot",
                    "--apply",
                    "--format",
                    "json",
                ],
            )

            self.assertEqual(exit_code, 0)
            self.assertTrue(payload["applied"])
            self.assertTrue((target / ".github" / "copilot-instructions.md").exists())
            self.assertTrue((target / ".agents" / "skills" / "codebase-wiki" / "SKILL.md").exists())
            self.assertTrue(
                (
                    target
                    / ".agents/skills/codebase-wiki/scripts/validate-code-audit.py"
                ).exists()
            )
            self.assertTrue(
                (
                    target
                    / ".agents/skills/codebase-wiki/scripts/tgrep-search.py"
                ).exists()
            )
            self.assertTrue(
                (
                    target
                    / ".agents/skills/codebase-wiki/bin/tgrep-manifest.json"
                ).exists()
            )
            self.assertTrue(
                (
                    target
                    / ".agents/skills/codebase-wiki/bin/windows-x64/tgrep.exe"
                ).exists()
            )
            self.assertTrue(
                (
                    target
                    / ".agents/skills/codebase-wiki/bin/windows-x64/LICENSE.txt"
                ).is_file()
            )
            for prompt in (
                "business-analysis-doc.prompt.md",
                "system-analysis-doc.prompt.md",
                "system-design-doc.prompt.md",
                "code-audit.prompt.md",
            ):
                self.assertTrue((target / ".github" / "prompts" / prompt).exists())
            self.assertFalse((target / REMOVED_LIVE_DB_REFERENCE).exists())
            for relative in REMOVED_CAPABILITY_PATHS:
                self.assertFalse((target / relative).exists())
            self.assertFalse((target / ".codex").exists())
            self.assertFalse((target / "Codex.md").exists())
            self.assertFalse((target / ".github" / "workflows" / "release.yml").exists())

    def test_upgrade_reports_removed_live_database_rule_without_deleting_it(self) -> None:
        installer = load_installer()
        with tempfile.TemporaryDirectory() as directory:
            target = Path(directory) / "target"
            target.mkdir()
            installer.apply_install(REPO_ROOT, target, "codex", "install")

            legacy_bytes = b"# locally retained live database rule\n"
            legacy_path = target / REMOVED_LIVE_DB_REFERENCE
            legacy_path.parent.mkdir(parents=True, exist_ok=True)
            legacy_path.write_bytes(legacy_bytes)

            state_path = target / ".agents/skills/codebase-wiki/install-state.json"
            state = json.loads(state_path.read_text(encoding="utf-8"))
            state["files"][REMOVED_LIVE_DB_REFERENCE] = {
                "kind": "file",
                "sha256": hashlib.sha256(legacy_bytes).hexdigest(),
            }
            state_path.write_text(
                json.dumps(state, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
                encoding="utf-8",
            )

            plan = installer.plan_install(REPO_ROOT, target, "codex", "upgrade")
            self.assertIn(REMOVED_LIVE_DB_REFERENCE, plan["obsolete_paths"])

            result = installer.apply_install(REPO_ROOT, target, "codex", "upgrade")
            self.assertIn(REMOVED_LIVE_DB_REFERENCE, result["obsolete_paths"])
            self.assertEqual(legacy_path.read_bytes(), legacy_bytes)
            updated_state = json.loads(state_path.read_text(encoding="utf-8"))
            self.assertNotIn(REMOVED_LIVE_DB_REFERENCE, updated_state["files"])

    def test_upgrade_marks_removed_capability_paths_obsolete_without_deleting_them(self) -> None:
        installer = load_installer()
        with tempfile.TemporaryDirectory() as directory:
            target = Path(directory) / "target"
            target.mkdir()
            installer.apply_install(REPO_ROOT, target, "codex", "install")

            state_path = target / ".agents/skills/codebase-wiki/install-state.json"
            state = json.loads(state_path.read_text(encoding="utf-8"))
            retained: dict[str, bytes] = {}
            for index, relative in enumerate(sorted(REMOVED_CAPABILITY_PATHS), 1):
                content = f"locally retained obsolete capability {index}\n".encode()
                retained[relative] = content
                path = target / relative
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(content)
                state["files"][relative] = {
                    "kind": "file",
                    "sha256": hashlib.sha256(content).hexdigest(),
                }
            state_path.write_text(
                json.dumps(state, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
                encoding="utf-8",
            )

            plan = installer.plan_install(REPO_ROOT, target, "codex", "upgrade")
            self.assertEqual(set(plan["obsolete_paths"]), REMOVED_CAPABILITY_PATHS)

            result = installer.apply_install(REPO_ROOT, target, "codex", "upgrade")
            self.assertEqual(set(result["obsolete_paths"]), REMOVED_CAPABILITY_PATHS)
            for relative, content in retained.items():
                with self.subTest(relative=relative):
                    self.assertEqual((target / relative).read_bytes(), content)

    def test_conflicting_target_file_blocks_apply(self) -> None:
        installer = load_installer()
        with tempfile.TemporaryDirectory() as directory:
            target = Path(directory) / "target"
            target.mkdir()
            (target / "Codex.md").write_text("local guide\n", encoding="utf-8")

            exit_code, payload = self.run_main(
                installer,
                [
                    "install",
                    "--target",
                    str(target),
                    "--surface",
                    "codex",
                    "--apply",
                    "--format",
                    "json",
                ],
            )

            self.assertEqual(exit_code, 2)
            self.assertFalse(payload["ok"])
            self.assertFalse(payload["applied"])
            self.assertIn("Codex.md", payload["conflicts"])
            self.assertFalse((target / ".agents").exists())

    def test_target_symlink_escape_blocks_apply_without_writing_outside(self) -> None:
        installer = load_installer()
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            target = root / "target"
            outside = root / "outside"
            target.mkdir()
            outside.mkdir()
            protected = outside / "config.toml"
            protected.write_text("keep me\n", encoding="utf-8")
            link = target / ".codex"
            try:
                os.symlink(outside, link, target_is_directory=True)
            except (OSError, NotImplementedError) as exc:
                self.skipTest(f"symlink creation unavailable: {exc}")

            exit_code, payload = self.run_main(
                installer,
                [
                    "install",
                    "--target",
                    str(target),
                    "--surface",
                    "codex",
                    "--apply",
                    "--format",
                    "json",
                ],
            )

            self.assertEqual(exit_code, 2)
            self.assertFalse(payload["applied"])
            self.assertTrue(any(path.startswith(".codex/") for path in payload["conflicts"]))
            self.assertEqual(protected.read_text(encoding="utf-8"), "keep me\n")

    def test_target_root_reparse_point_is_rejected_before_apply(self) -> None:
        installer = load_installer()
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            target = root / "target"
            target.mkdir()

            def fake_reparse_point(path: Path) -> bool:
                return path == target

            with mock.patch.object(
                installer, "_is_reparse_point", side_effect=fake_reparse_point
            ):
                exit_code, payload = self.run_main(
                    installer,
                    [
                        "install",
                        "--target",
                        str(target),
                        "--surface",
                        "codex",
                        "--apply",
                        "--format",
                        "json",
                    ],
                )

            self.assertEqual(exit_code, 2)
            self.assertFalse(payload["applied"])
            self.assertTrue(payload["conflicts"])
            self.assertEqual(list(target.iterdir()), [])

    def test_framework_source_symlink_is_rejected(self) -> None:
        installer = load_installer()
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            source = root / "source"
            target = root / "target"
            outside = root / "outside.md"
            (source / ".agents/skills/codebase-wiki").mkdir(parents=True)
            target.mkdir()
            outside.write_text("outside\n", encoding="utf-8")
            try:
                os.symlink(outside, source / ".agents/skills/codebase-wiki/SKILL.md")
            except (OSError, NotImplementedError) as exc:
                self.skipTest(f"symlink creation unavailable: {exc}")

            with self.assertRaisesRegex(OSError, "symlink or reparse point"):
                installer.plan_install(source, target, "codex")

    def test_target_path_rejects_windows_drive_paths(self) -> None:
        installer = load_installer()
        with tempfile.TemporaryDirectory() as directory:
            target = Path(directory) / "target"
            target.mkdir()

            self.assertFalse(installer._target_path_is_safe(target, "C:/outside.txt"))
            self.assertFalse(installer._target_path_is_safe(target, r"C:\outside.txt"))
            self.assertFalse(installer._target_path_is_safe(target, r"..\outside.txt"))

    def test_target_directory_junction_is_rejected(self) -> None:
        installer = load_installer()
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            target = root / "target"
            outside = root / "outside"
            target.mkdir()
            outside.mkdir()
            link = target / "linked"
            try:
                result = subprocess.run(
                    ["cmd", "/c", "mklink", "/J", str(link), str(outside)],
                    check=False,
                    capture_output=True,
                    text=True,
                    encoding="utf-8",
                    errors="replace",
                )
                if result.returncode != 0:
                    raise OSError(result.stderr or result.stdout or "unable to create directory junction")
            except (OSError, FileNotFoundError) as exc:
                self.skipTest(f"directory junction unavailable: {exc}")

            self.assertFalse(installer._target_path_is_safe(target, "linked/file.txt"))

    def test_upgrade_reports_legacy_runtime_without_deleting_it(self) -> None:
        installer = load_installer()
        with tempfile.TemporaryDirectory() as directory:
            target = Path(directory) / "target"
            legacy = target / ".codebase-wiki" / "custom.txt"
            legacy.parent.mkdir(parents=True)
            legacy.write_text("keep me\n", encoding="utf-8")

            exit_code, payload = self.run_main(
                installer,
                [
                    "upgrade",
                    "--target",
                    str(target),
                    "--surface",
                    "codex",
                    "--apply",
                    "--format",
                    "json",
                ],
            )

            self.assertEqual(exit_code, 0)
            self.assertEqual(payload["obsolete_paths"], [".codebase-wiki/"])
            self.assertTrue(legacy.exists())
            self.assertEqual(legacy.read_text(encoding="utf-8"), "keep me\n")

    def test_installer_excludes_unrelated_local_skills(self) -> None:
        installer = load_installer()
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            source = root / "source"
            target = root / "target"
            (source / ".agents/skills/codebase-wiki").mkdir(parents=True)
            (source / ".agents/skills/unrelated").mkdir(parents=True)
            (source / ".codex").mkdir()
            target.mkdir()
            (source / "AGENTS.md").write_text("rules\n", encoding="utf-8")
            (source / "Codex.md").write_text("guide\n", encoding="utf-8")
            (source / ".agents/skills/codebase-wiki/SKILL.md").write_text(
                "shared\n", encoding="utf-8"
            )
            (source / ".agents/skills/unrelated/SKILL.md").write_text(
                "private\n", encoding="utf-8"
            )
            (source / ".codex/config.toml").write_text(
                '[wiki_guard]\nmode = "framework"\n', encoding="utf-8"
            )

            plan = installer.plan_install(source, target, "codex")

            self.assertIn(".agents/skills/codebase-wiki/SKILL.md", plan["files"])
            self.assertNotIn(".agents/skills/unrelated/SKILL.md", plan["files"])

    def test_upgrade_preserves_modified_target_wiki(self) -> None:
        installer = load_installer()
        with tempfile.TemporaryDirectory() as directory:
            target = Path(directory) / "target"
            target.mkdir()
            installer.apply_install(REPO_ROOT, target, "codex", "install")
            index_path = target / "wiki/index.md"
            index_path.write_text(
                index_path.read_text(encoding="utf-8") + "\nlocal knowledge\n",
                encoding="utf-8",
            )
            before = index_path.read_bytes()
            policy_path = target / "wiki/policy.md"
            policy_path.write_text("# Local policy\n", encoding="utf-8")
            policy_before = policy_path.read_bytes()

            plan = installer.plan_install(REPO_ROOT, target, "codex", "upgrade")
            installer.apply_install(REPO_ROOT, target, "codex", "upgrade")

            self.assertFalse(any(path.startswith("wiki/") for path in plan["files"]))
            self.assertFalse(any(path.startswith("wiki/") for path in plan["obsolete_paths"]))
            self.assertEqual(plan["conflicts"], [])
            self.assertEqual(index_path.read_bytes(), before)
            self.assertEqual(policy_path.read_bytes(), policy_before)

    def test_atomic_install_rolls_back_after_mid_commit_failure(self) -> None:
        installer = load_installer()
        with tempfile.TemporaryDirectory() as directory:
            target = Path(directory) / "target"
            target.mkdir()
            local = target / "AGENTS.md"
            local.write_text("# Local rules\n", encoding="utf-8")
            before = local.read_bytes()
            original_replace = installer.os.replace
            staged_moves = 0

            def fail_second_staged_move(source, destination):
                nonlocal staged_moves
                if "codebase-wiki-stage-" in str(source):
                    staged_moves += 1
                    if staged_moves == 2:
                        raise OSError("injected commit failure")
                return original_replace(source, destination)

            with mock.patch.object(
                installer.os, "replace", side_effect=fail_second_staged_move
            ):
                with self.assertRaisesRegex(OSError, "injected commit failure"):
                    installer.apply_install(REPO_ROOT, target, "codex", "install")

            self.assertEqual(local.read_bytes(), before)
            self.assertEqual(
                sorted(path.relative_to(target).as_posix() for path in target.rglob("*") if path.is_file()),
                ["AGENTS.md"],
            )

    def test_legacy_recovery_is_non_destructive(self) -> None:
        installer = load_installer()
        with tempfile.TemporaryDirectory() as directory:
            parent = Path(directory)
            target = parent / "project"
            target.mkdir()
            created = target / "new.txt"
            created.write_bytes(b"edits")
            journal = installer._transaction_path(target)
            payload = dict(version=1, target_name=target.name, phase="active",
                           stage="codebase-wiki-stage-old", backup="codebase-wiki-backup-old",
                           originals=[], created=["new.txt"])
            journal.write_text(json.dumps(payload), encoding="utf-8")
            with self.assertRaisesRegex(OSError, "v1"):
                installer._recover_pending_transaction(target)
            self.assertTrue(journal.is_file())
            payload["phase"] = "committed"
            journal.write_text(json.dumps(payload), encoding="utf-8")
            self.assertTrue(installer._recover_pending_transaction(target))
            self.assertEqual(b"edits", created.read_bytes())

    def test_recovery_rejects_edits_to_new_files_and_corrupt_backups(self) -> None:
        installer = load_installer()
        with tempfile.TemporaryDirectory() as directory:
            parent = Path(directory)
            target = parent / "project"
            target.mkdir()
            original, created = target / "a", target / "b"
            original.write_bytes(b"old")
            write = installer._write_transaction

            def stop_before_commit(path, payload):
                if payload["phase"] == "committed":
                    raise RuntimeError("simulate process exit before commit")
                write(path, payload)

            with mock.patch.object(installer, "_write_transaction", stop_before_commit):
                with self.assertRaises(RuntimeError):
                    installer._atomic_write(target, {"a": b"new", "b": b"created"})
            saved = next(parent.glob("codebase-wiki-backup-*")) / "a"
            created.write_bytes(b"user")
            with self.assertRaisesRegex(OSError, "conflict: b"):
                installer._recover_pending_transaction(target)
            self.assertEqual(b"user", created.read_bytes())
            self.assertEqual(b"new", original.read_bytes())
            created.write_bytes(b"created")
            saved.write_bytes(b"corrupt")
            with self.assertRaisesRegex(OSError, "conflict: a"):
                installer._recover_pending_transaction(target)
            self.assertEqual(b"new", original.read_bytes())
            self.assertTrue(created.is_file())
            saved.write_bytes(b"old")
            replace = os.replace

            def edit_while_restoring(source, destination):
                replace(source, destination)
                if destination == original:
                    created.write_bytes(b"typed during recovery")

            with mock.patch.object(installer.os, "replace", side_effect=edit_while_restoring):
                with self.assertRaisesRegex(OSError, "conflict: b"):
                    installer._recover_pending_transaction(target)
            self.assertEqual(b"typed during recovery", created.read_bytes())
            self.assertTrue(installer._transaction_path(target).is_file())
            created.write_bytes(b"created")
            self.assertTrue(installer._recover_pending_transaction(target))
            self.assertFalse(created.exists())
            self.assertEqual(b"old", original.read_bytes())

    def test_transaction_hashes_only_regular_files(self) -> None:
        installer = load_installer()
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory)
            with mock.patch.object(installer, "sha256_file", side_effect=AssertionError("opened directory")):
                with self.assertRaisesRegex(OSError, "regular file"):
                    installer._fingerprint(path)
                self.assertIsNone(installer._fingerprint(path / "absent"))

    def test_converged_changes(self) -> None:
        installer = load_installer()
        with tempfile.TemporaryDirectory() as directory:
            target = Path(directory) / "project"
            installer.apply_install(REPO_ROOT, target, "codex")
            state_file = target / installer.INSTALL_STATE_PATH
            state = json.loads(state_file.read_bytes())
            paths = ["AGENTS.md", ".agents/skills/codebase-wiki/SKILL.md"]
            agents = target / paths[0]
            agents.write_bytes(b"user notes\r\n" + agents.read_bytes())
            expected = agents.read_bytes()
            for name in paths:
                state["files"][name]["sha256"] = "0" * 64
            state_file.write_text(json.dumps(state), encoding="utf-8")
            plan = installer.apply_install(REPO_ROOT, target, "codex", "upgrade")
            self.assertFalse(set(paths) & set(plan["changes"]))
            self.assertEqual(agents.read_bytes(), expected)
            self.assertIn(installer.INSTALL_STATE_PATH, plan["changes"])
            self.assertFalse(installer.plan_install(REPO_ROOT, target, "codex", "upgrade")["changes"])

    def test_atomic_install_recovers_after_process_kill(self) -> None:
        installer = load_installer()
        with tempfile.TemporaryDirectory() as directory:
            target = Path(directory) / "target"
            target.mkdir()
            original = target / "a.txt"
            original.write_text("old\n", encoding="utf-8")
            installer_path = repr(str(INSTALLER_PATH))
            target_path = repr(str(target))
            child = f"""
import importlib.util
import os
from pathlib import Path

spec = importlib.util.spec_from_file_location("install_framework_child", {installer_path})
assert spec and spec.loader
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)
target = Path({target_path})
original_replace = module.os.replace

def crash_after_first_new_file(source, destination):
    result = original_replace(source, destination)
    if "codebase-wiki-stage-" in str(source) and Path(destination) == target / "a.txt":
        os._exit(91)
    return result

module.os.replace = crash_after_first_new_file
module._atomic_write(target, {{"a.txt": b"new\\n", "b.txt": b"second\\n"}})
"""
            result = subprocess.run(
                [sys.executable, "-c", child],
                check=False,
                capture_output=True,
                text=True,
                encoding="utf-8",
            )
            self.assertEqual(result.returncode, 91, result.stderr)
            self.assertTrue(installer._transaction_path(target).is_file())

            # Check the entire transaction before touching even the first file.
            other = target / "b.txt"
            other.write_bytes(b"unrelated file")
            with self.assertRaisesRegex(OSError, "b.txt"):
                installer._recover_pending_transaction(target)
            self.assertEqual(b"new\n", original.read_bytes())
            self.assertEqual(b"unrelated file", other.read_bytes())
            other.unlink()
            original.write_bytes(b"edited after crash")
            with self.assertRaisesRegex(OSError, "a.txt"):
                installer._recover_pending_transaction(target)
            self.assertEqual(b"edited after crash", original.read_bytes())
            self.assertTrue(installer._transaction_path(target).is_file())
            original.write_bytes(b"new\n")
            self.assertTrue(installer._recover_pending_transaction(target))
            self.assertEqual(original.read_text(encoding="utf-8"), "old\n")
            self.assertFalse((target / "b.txt").exists())
            self.assertFalse(installer._transaction_path(target).exists())
            self.assertEqual(list(target.parent.glob("codebase-wiki-stage-*")), [])
            self.assertEqual(list(target.parent.glob("codebase-wiki-backup-*")), [])

    def test_atomic_install_rejects_concurrent_writer(self) -> None:
        installer = load_installer()
        with tempfile.TemporaryDirectory() as directory:
            target = Path(directory) / "target"
            target.mkdir()
            installer_path = repr(str(INSTALLER_PATH))
            lock_path = repr(str(installer._transaction_lock_path(target)))
            child = f"""
import importlib.util
from pathlib import Path
import sys

spec = importlib.util.spec_from_file_location("install_framework_lock_child", {installer_path})
assert spec and spec.loader
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)
with module._TransactionLock(Path({lock_path})):
    print("ready", flush=True)
    sys.stdin.buffer.read()
"""
            process = subprocess.Popen(
                [sys.executable, "-c", child],
                stdin=subprocess.PIPE,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
                encoding="utf-8",
            )
            try:
                self.assertEqual(process.stdout.readline().strip(), "ready")
                exit_code, payload = self.run_main(
                    installer,
                    [
                        "install",
                        "--target",
                        str(target),
                        "--surface",
                        "codex",
                        "--apply",
                        "--format",
                        "json",
                    ],
                )
                self.assertEqual(exit_code, 2)
                self.assertFalse(payload["applied"])
                self.assertIn("transaction lock", payload["error"])
            finally:
                if process.stdin is not None:
                    process.stdin.close()
                process.wait(timeout=10)
                stderr = process.stderr.read() if process.stderr is not None else ""
                if process.stdout is not None:
                    process.stdout.close()
                if process.stderr is not None:
                    process.stderr.close()
                self.assertEqual(process.returncode, 0, stderr)

    def test_invalid_utf8_transaction_journal_fails_closed(self) -> None:
        installer = load_installer()
        with tempfile.TemporaryDirectory() as directory:
            target = Path(directory) / "target"
            target.mkdir()
            installer._transaction_path(target).write_bytes(b"\xff\xfe invalid utf-8")

            exit_code, payload = self.run_main(
                installer,
                [
                    "install",
                    "--target",
                    str(target),
                    "--surface",
                    "codex",
                    "--apply",
                    "--format",
                    "json",
                ],
            )

            self.assertEqual(exit_code, 2)
            self.assertFalse(payload["ok"])
            self.assertFalse(payload["applied"])
            self.assertIn("unable to read installer transaction journal", payload["error"])

    def test_existing_agent_instructions_are_preserved_around_managed_block(self) -> None:
        installer = load_installer()
        with tempfile.TemporaryDirectory() as directory:
            target = Path(directory) / "target"
            target.mkdir()
            (target / "AGENTS.md").write_text(
                "# Local rules\n\nKeep this section.\n", encoding="utf-8"
            )

            plan = installer.apply_install(REPO_ROOT, target, "codex", "install")

            text = (target / "AGENTS.md").read_text(encoding="utf-8")
            self.assertIn("Keep this section.", text)
            self.assertIn(installer.MANAGED_BEGIN, text)
            self.assertIn(installer.MANAGED_END, text)
            self.assertNotIn("AGENTS.md", plan["conflicts"])

    def test_guard_mode_and_starter_date_are_explicit_and_reproducible(self) -> None:
        installer = load_installer()
        with tempfile.TemporaryDirectory() as directory:
            target = Path(directory) / "target"
            target.mkdir()
            installer.apply_install(
                REPO_ROOT,
                target,
                "codex",
                "install",
                guard_mode="coexist",
                install_date=dt.date(2030, 1, 2),
            )

            config = (target / ".codex/config.toml").read_text(encoding="utf-8")
            self.assertIn('mode = "coexist"', config)
            for relative in ("wiki/index.md", "wiki/log.md", "wiki/overview.md"):
                self.assertIn(
                    "last_updated: 2030-01-02",
                    (target / relative).read_text(encoding="utf-8"),
                )
            self.assertIn(
                "## [2030-01-02] init",
                (target / "wiki/log.md").read_text(encoding="utf-8"),
            )

    def test_manifest_distinguishes_user_only_and_two_sided_changes(self) -> None:
        installer = load_installer()
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            source = root / "source"
            target = root / "target"
            (source / ".agents/skills/codebase-wiki/assets/wiki-starter").mkdir(
                parents=True
            )
            (source / ".codex").mkdir(parents=True)
            target.mkdir()
            (source / "AGENTS.md").write_text("wiki rules\n", encoding="utf-8")
            (source / "Codex.md").write_text("guide v1\n", encoding="utf-8")
            (source / "VERSION").write_text("0.1.0\n", encoding="utf-8")
            (source / ".agents/skills/codebase-wiki/SKILL.md").write_text(
                "skill v1\n", encoding="utf-8"
            )
            (source / ".codex/config.toml").write_text(
                '[wiki_guard]\nmode = "framework"\n', encoding="utf-8"
            )
            installer.apply_install(source, target, "codex", "install")

            codex = target / "Codex.md"
            codex.write_text("local guide\n", encoding="utf-8")
            user_only = installer.plan_install(source, target, "codex", "upgrade")
            self.assertIn("Codex.md", user_only["preserved"])
            self.assertNotIn("Codex.md", user_only["conflicts"])

            (source / "Codex.md").write_text("guide v2\n", encoding="utf-8")
            two_sided = installer.plan_install(source, target, "codex", "upgrade")
            self.assertIn("Codex.md", two_sided["conflicts"])

    def test_script_resolves_framework_root_outside_repo_working_directory(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            target = root / "target"
            target.mkdir()

            result = subprocess.run(
                [
                    sys.executable,
                    str(INSTALLER_PATH),
                    "install",
                    "--target",
                    str(target),
                    "--surface",
                    "codex",
                    "--format",
                    "json",
                ],
                cwd=root,
                capture_output=True,
                text=True,
                check=False,
            )

            self.assertEqual(result.returncode, 0, result.stderr)
            payload = json.loads(result.stdout)
            self.assertIn("AGENTS.md", payload["files"])
            self.assertEqual(list(target.iterdir()), [])


if __name__ == "__main__":
    unittest.main()
