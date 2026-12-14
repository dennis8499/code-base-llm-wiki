from __future__ import annotations

import hashlib
import json
import tempfile
import unittest
from unittest import mock

from tests.installer.test_development_spec_removal import (
    ROOT, crash_during_upgrade, install_target, load_installer, snapshot,
)
from tools.release import package_files


SKILL = ".agents/skills/codebase-wiki"
RETIRED = {
    f"{SKILL}/assets/business-analysis-template.md",
    f"{SKILL}/assets/business-glossary-template.md",
    f"{SKILL}/assets/business-knowledge-gaps-template.md",
    f"{SKILL}/assets/business-process-catalog-template.md",
    f"{SKILL}/assets/business-rule-catalog-template.md",
    f"{SKILL}/assets/codebase-functional-coverage-template.md",
    f"{SKILL}/assets/functional-requirement-catalog-template.md",
    f"{SKILL}/assets/notebooklm-ba-template.md",
    f"{SKILL}/assets/notebooklm-sa-template.md",
    f"{SKILL}/assets/notebooklm.toml",
    f"{SKILL}/assets/system-analysis-template.md",
    f"{SKILL}/assets/system-design-template.md",
    f"{SKILL}/references/analysis-document-standards.md",
    f"{SKILL}/references/ba-model.md",
    f"{SKILL}/references/ba-verification-workflow.md",
    f"{SKILL}/references/business-analysis-workflow.md",
    f"{SKILL}/references/notebooklm-export-workflow.md",
    f"{SKILL}/references/system-analysis-workflow.md",
    f"{SKILL}/references/system-design-workflow.md",
    f"{SKILL}/scripts/ba_verification.py",
    f"{SKILL}/scripts/export-notebooklm.py",
    f"{SKILL}/scripts/notebooklm_analysis.py",
    f"{SKILL}/scripts/notebooklm_dlp.py",
    f"{SKILL}/scripts/notebooklm_documents.py",
    f"{SKILL}/scripts/notebooklm_exporter.py",
    f"{SKILL}/scripts/notebooklm_identity.py",
    f"{SKILL}/scripts/notebooklm_inventory.py",
    f"{SKILL}/scripts/notebooklm_models.py",
    f"{SKILL}/scripts/notebooklm_output.py",
    f"{SKILL}/scripts/notebooklm_pack.py",
    f"{SKILL}/scripts/notebooklm_settings.py",
    f"{SKILL}/scripts/verify-ba.py",
    ".github/prompts/business-analysis-doc.prompt.md",
    ".github/prompts/export-notebooklm.prompt.md",
    ".github/prompts/system-analysis-doc.prompt.md",
    ".github/prompts/system-design-doc.prompt.md",
    ".github/prompts/verify-ba.prompt.md",
}
PERSONAL = (
    "wiki/synthesis/business-analysis.md",
    "wiki/requirements/customer.md",
    "notebooklm.toml",
    ".notebooklm/sources/private.md",
    f"{SKILL}/scripts/notebooklm_local.py",
)


class AnalysisRetirementTests(unittest.TestCase):
    def setUp(self):
        self.installer = load_installer()
        self.assertEqual(RETIRED, self.installer.RETIRED_ANALYSIS_PATHS)

    def legacy(self, target, surface):
        self.installer.apply_install(ROOT, target, surface)
        state_path = target / self.installer.INSTALL_STATE_PATH
        state = json.loads(state_path.read_text(encoding="utf-8"))
        self.assertEqual(9, state["contract_version"])
        self.assertTrue(RETIRED.isdisjoint(state["files"]))
        state["contract_version"] = 8
        old = {name for name in RETIRED if surface == "copilot" or name.startswith(".agents/")}
        for name in old | {f"{SKILL}/capabilities.json"}:
            path = target / name
            path.parent.mkdir(exist_ok=True, parents=True)
            if path.name == "capabilities.json":
                manifest = json.loads(path.read_text(encoding="utf-8"))
                manifest["contract_version"] = 8
                data = json.dumps(manifest).encode()
            else:
                self.assertFalse(path.exists())
                data = f"legacy {name}\n".encode()
            path.write_bytes(data)
            state["files"][name] = {"kind": "file", "sha256": hashlib.sha256(data).hexdigest()}
        state_path.write_text(json.dumps(state), encoding="utf-8")
        for name in PERSONAL:
            path = target / name
            path.parent.mkdir(exist_ok=True, parents=True)
            path.write_bytes(f"user content {name}\n".encode())
        return old

    def test_packages_and_v8_upgrade_on_both_surfaces(self):
        for surface in ("codex", "copilot"):
            with self.subTest(surface=surface), tempfile.TemporaryDirectory() as directory:
                target = install_target(directory)
                packaged = {p.relative_to(ROOT).as_posix() for p in package_files(ROOT, surface)}
                self.assertTrue(RETIRED.isdisjoint(packaged))
                for kind in ("process", "rule", "requirement"):
                    self.assertIn(f"{SKILL}/assets/business-{kind}-template.md", packaged)
                old = self.legacy(target, surface)
                before = snapshot(target)
                plan = self.installer.plan_install(ROOT, target, surface, "upgrade")
                self.assertEqual(before, snapshot(target))
                self.assertFalse(plan["conflicts"])
                self.assertEqual(old, RETIRED.intersection(plan["changes"]))
                self.installer.apply_install(ROOT, target, surface, "upgrade")
                after = snapshot(target)
                self.assertTrue(RETIRED.isdisjoint(after))
                state = json.loads(after[self.installer.INSTALL_STATE_PATH])
                self.assertEqual(9, state["contract_version"])
                self.assertTrue(RETIRED.isdisjoint(state["files"]))
                for name in PERSONAL:
                    self.assertEqual(before[name], after[name])
                self.assertFalse(self.installer.plan_install(ROOT, target, surface, "upgrade")["changes"])

    def test_modified_or_unowned_paths_stop_before_any_writes(self):
        with tempfile.TemporaryDirectory() as directory:
            target = install_target(directory)
            self.legacy(target, "copilot")
            modified = f"{SKILL}/scripts/export-notebooklm.py"
            unowned = ".github/prompts/verify-ba.prompt.md"
            (target / modified).write_bytes(b"modified")
            state_path = target / self.installer.INSTALL_STATE_PATH
            state = json.loads(state_path.read_text(encoding="utf-8"))
            del state["files"][unowned]
            state_path.write_text(json.dumps(state), encoding="utf-8")
            before = snapshot(target)
            plan = self.installer.plan_install(ROOT, target, "copilot", "upgrade")
            self.assertEqual({modified, unowned}, set(plan["conflicts"]))
            with self.assertRaises(FileExistsError):
                self.installer.apply_install(ROOT, target, "copilot", "upgrade")
            self.assertEqual(before, snapshot(target))

    def test_interrupted_retirement_recovers_before_retry(self):
        with tempfile.TemporaryDirectory() as directory:
            target = install_target(directory)
            self.legacy(target, "copilot")
            before = snapshot(target)
            result = crash_during_upgrade(target, "export-notebooklm.py")
            self.assertEqual(77, result.returncode, result.stderr)
            self.installer._recover_pending_transaction(target)
            self.assertEqual(before, snapshot(target))
            self.installer.apply_install(ROOT, target, "copilot", "upgrade")
            self.assertTrue(RETIRED.isdisjoint(snapshot(target)))

    def test_failed_commit_restores_v8_installation(self):
        with tempfile.TemporaryDirectory() as directory:
            target = install_target(directory)
            self.legacy(target, "copilot")
            before = snapshot(target)
            original = self.installer._write_transaction

            def fail_commit(path, payload):
                if payload["phase"] == "committed":
                    self.assertTrue(RETIRED.isdisjoint(snapshot(target)))
                    raise OSError("injected commit failure")
                return original(path, payload)

            with mock.patch.object(self.installer, "_write_transaction", fail_commit):
                with self.assertRaisesRegex(OSError, "injected commit failure"):
                    self.installer.apply_install(ROOT, target, "copilot", "upgrade")
            self.assertEqual(before, snapshot(target))
