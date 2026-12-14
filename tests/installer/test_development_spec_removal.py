from __future__ import annotations

import hashlib
import importlib.util
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import unittest
from unittest import mock
import zipfile

ROOT = Path(__file__).resolve().parents[2]
INSTALLER = ROOT / ".agents/skills/codebase-wiki/scripts/install-framework.py"
FIXTURE = ROOT / "tests/fixtures/development-spec-legacy.zip"


def load_installer():
    spec = importlib.util.spec_from_file_location("retirement_installer", INSTALLER)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def install_target(directory: str) -> Path:
    # The installer keeps a transaction lock beside the target.
    target = Path(directory).resolve() / "target"
    target.mkdir()
    return target


def snapshot(root):
    return {path.relative_to(root).as_posix(): path.read_bytes()
            for path in root.rglob("*") if path.is_file()}


def crash_during_upgrade(target, filename):
    script = """
import importlib.util, os, sys
from pathlib import Path
spec = importlib.util.spec_from_file_location('crash_installer', sys.argv[1])
module = importlib.util.module_from_spec(spec); spec.loader.exec_module(module)
real = module.os.replace
def replace(source, destination):
    real(source, destination)
    if Path(source).name == sys.argv[4]:
        os._exit(77)
module.os.replace = replace
module.apply_install(Path(sys.argv[2]), Path(sys.argv[3]), 'copilot', 'upgrade')
"""
    return subprocess.run(
        [sys.executable, "-X", "utf8", "-B", "-c", script, str(INSTALLER), str(ROOT), str(target), filename],
        capture_output=True,
    )


class DevelopmentSpecRemovalTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.target = install_target(self.temp.name)
        self.installer = load_installer()

    def legacy(self, surface="copilot"):
        self.installer.apply_install(ROOT, self.target, surface)
        state = self.add_legacy_framework_files(surface)
        personal = self.target / "wiki/synthesis/personal-development-spec.md"
        personal.parent.mkdir(parents=True, exist_ok=True)
        personal.write_text("# Personal specification\n", encoding="utf-8")
        return state

    def add_legacy_framework_files(self, surface):
        state_path = self.target / self.installer.INSTALL_STATE_PATH
        state = json.loads(state_path.read_text(encoding="utf-8"))
        with zipfile.ZipFile(FIXTURE) as archive:
            for name in archive.namelist():
                if name.startswith(".github/") and surface == "codex":
                    continue
                path = self.target / name
                path.parent.mkdir(parents=True, exist_ok=True)
                data = archive.read(name)
                path.write_bytes(data)
                state["files"][name] = {"kind": "file", "sha256": hashlib.sha256(data).hexdigest()}
        state_path.write_text(json.dumps(state), encoding="utf-8")
        return state

    def test_documented_target_checks_are_read_only_on_fresh_and_upgraded_surfaces(self):
        skill = Path(".agents/skills/codebase-wiki")
        workflow = skill / "references/install-workflow.md"
        commands = (
            ("validate-frontmatter.py", "wiki"),
            ("check-stale.py", "wiki", "."),
            ("validate-log.py", "wiki/log.md", "--repo-root", "."),
            ("lint-wiki.py", "wiki", "--repo-root", "."),
            ("rebuild-index.py", "wiki", "--check"),
        )
        documented = [
            f"python {(skill / 'scripts' / script).as_posix()} {' '.join(args)}"
            for script, *args in commands
        ]
        for surface in ("codex", "copilot"):
            target = Path(self.temp.name) / surface
            self.target = target
            self.installer.apply_install(ROOT, target, surface)
            for state in ("fresh", "upgraded"):
                with self.subTest(surface=surface, state=state):
                    if state == "upgraded":
                        self.add_legacy_framework_files(surface)
                        overview = target / "wiki/overview.md"
                        overview.write_bytes(overview.read_bytes() + b"\nOriginal user notes.\n")
                        wiki_before = snapshot(target / "wiki")
                        self.installer.apply_install(ROOT, target, surface, "upgrade")
                        self.assertEqual(snapshot(target / "wiki"), wiki_before)

                    adapter_docs = [target / "AGENTS.md", target / skill / "SKILL.md", target / workflow]
                    if surface == "codex":
                        self.assertTrue((target / ".codex/hooks.json").is_file())
                        adapter_docs.append(target / "Codex.md")
                    else:
                        self.assertTrue((target / ".github/hooks/wiki-write-guard.json").is_file())
                        adapter_docs.append(target / ".github/copilot-instructions.md")
                        adapter_docs.extend((target / ".github/prompts").glob("*.prompt.md"))
                    for doc in adapter_docs:
                        for link in re.findall(r"\[[^\]]+\]\(([^)]+)\)", doc.read_text(encoding="utf-8")):
                            destination = link.split("#", 1)[0]
                            if destination and "://" not in destination:
                                self.assertTrue((doc.parent / destination).is_file(), (doc.name, link))

                    instructions = (target / workflow).read_text(encoding="utf-8")
                    self.assertEqual([line for line in instructions.splitlines() if line.startswith("python ")], documented)
                    before = snapshot(target)
                    for script, *args in commands:
                        result = subprocess.run(
                            [sys.executable, "-X", "utf8", "-B", str(target / skill / "scripts" / script), *args],
                            cwd=target, capture_output=True, text=True, encoding="utf-8", check=False,
                        )
                        self.assertEqual(result.returncode, 0, f"{script}\n{result.stdout}\n{result.stderr}")
                    self.assertEqual(snapshot(target), before)

    def test_both_surfaces_remove_only_owned_retired_files_and_upgrade_is_idempotent(self):
        for surface in ("codex", "copilot"):
            with self.subTest(surface=surface), tempfile.TemporaryDirectory() as directory:
                self.target = install_target(directory)
                state = self.legacy(surface)
                before = snapshot(self.target)
                plan = self.installer.plan_install(ROOT, self.target, surface, "upgrade")
                self.assertEqual(before, snapshot(self.target))
                self.assertFalse(plan["conflicts"])
                retired = set(state["files"]) & self.installer.RETIRED_DEVELOPMENT_SPEC_PATHS
                self.assertTrue(retired <= set(plan["changes"]))
                self.installer.apply_install(ROOT, self.target, surface, "upgrade")
                self.assertTrue(all(not (self.target / name).exists() for name in retired))
                self.assertEqual(before["wiki/synthesis/personal-development-spec.md"], (self.target / "wiki/synthesis/personal-development-spec.md").read_bytes())
                self.assertEqual([], self.installer.plan_install(ROOT, self.target, surface, "upgrade")["changes"])

    def test_modified_and_unowned_retired_files_block_without_mutation(self):
        state = self.legacy()
        relative = ".github/prompts/development-spec.prompt.md"
        path = self.target / relative
        for unowned in (False, True):
            with self.subTest(unowned=unowned):
                if unowned:
                    del state["files"][relative]
                    (self.target / self.installer.INSTALL_STATE_PATH).write_text(json.dumps(state), encoding="utf-8")
                else:
                    path.write_text("# Locally modified prompt\n", encoding="utf-8")
                before = snapshot(self.target)
                self.assertIn(relative, self.installer.plan_install(ROOT, self.target, "copilot", "upgrade")["conflicts"])
                with self.assertRaises(FileExistsError):
                    self.installer.apply_install(ROOT, self.target, "copilot", "upgrade")
                self.assertEqual(before, snapshot(self.target))

    def test_failure_after_deletions_restores_all_original_bytes(self):
        self.legacy()
        before = snapshot(self.target)
        real = self.installer._write_transaction

        def fail_commit(path, payload):
            if payload["phase"] == "committed":
                raise OSError("injected commit failure")
            return real(path, payload)

        with mock.patch.object(self.installer, "_write_transaction", fail_commit):
            with self.assertRaises(OSError):
                self.installer.apply_install(ROOT, self.target, "copilot", "upgrade")
        self.assertEqual(before, snapshot(self.target))

    def test_crash_during_retirement_recovers_before_retry(self):
        self.legacy()
        before = snapshot(self.target)
        result = crash_during_upgrade(self.target, "development_spec.py")
        self.assertEqual(77, result.returncode, result.stderr)
        self.installer._recover_pending_transaction(self.target)
        self.assertEqual(before, snapshot(self.target))
        self.installer.apply_install(ROOT, self.target, "copilot", "upgrade")


if __name__ == "__main__":
    unittest.main()
