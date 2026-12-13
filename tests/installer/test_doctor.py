"""Portable smoke checks for installed surfaces. No agent host is launched."""
from __future__ import annotations

from contextlib import contextmanager
import copy
import hashlib
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import unittest

from tests.filesystem_fixtures import create_directory_reparse_point

ROOT = Path(__file__).resolve().parents[2]
SCRIPTS = Path(".agents/skills/codebase-wiki/scripts")


def hashes(root: Path) -> dict[str, str]:
    return {p.relative_to(root).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in root.rglob("*") if p.is_file()}


def doctor(root: Path, script: Path, expected: int, *, from_target: bool = False) -> dict:
    before = hashes(root)
    run = subprocess.run([sys.executable, "-X", "utf8", str(script), "--root", "." if from_target else str(root),
                          "--format", "json"], cwd=root if from_target else None,
                         capture_output=True, text=True, encoding="utf-8")
    if run.returncode != expected or "Traceback" in run.stderr or hashes(root) != before:
        raise AssertionError(f"unexpected exit or project changes: {run.stdout} {run.stderr}")
    result = json.loads(run.stdout)
    if (result["schema"] != "codebase-wiki-doctor/v1" or result["exit_code"] != expected
            or result["ok"] != (expected == 0)):
        raise AssertionError(f"inconsistent diagnostic result: {result}")
    return result


class DoctorTests(unittest.TestCase):
    def test_missing_installation(self):
        with tempfile.TemporaryDirectory() as directory:
            result = doctor(Path(directory).resolve(), ROOT / SCRIPTS / "doctor.py", 2)
            self.assertEqual("installation", result["checks"][-1]["check"])
            self.assertTrue(result["checks"][-1]["action"])

    def test_installed_surfaces_are_independent_and_read_only(self):
        for surface, config, guard in (("codex", ".codex/config.toml", "wiki-only"),
                                       ("copilot", ".github/hooks/config.toml", "coexist")):
            with self.subTest(surface=surface), tempfile.TemporaryDirectory() as directory:
                root = Path(directory).resolve() / "目標 project"
                shutil.copytree(ROOT / "samples/task-tracker", root)
                source = hashes(root)
                command = [sys.executable, "-X", "utf8", "-B", str(ROOT / SCRIPTS / "install-framework.py")]
                options = ["--target", str(root), "--surface", surface, "--guard-mode", guard, "--format", "json"]
                subprocess.check_output([*command, "install", *options])
                self.assertEqual(source, hashes(root))
                subprocess.check_output([*command, "install", *options, "--apply"])
                tool = root / SCRIPTS / "doctor.py"
                result = doctor(root, tool, 0)
                self.assertEqual([surface], result["surfaces"])
                self.assertEqual(guard, result["guard_mode"])
                self.assertEqual((ROOT / "VERSION").read_text().strip(), result["version"])
                self.assertTrue({"frontmatter", "stale", "lint", "log", "index"} <=
                                {item["check"] for item in result["checks"] if item["status"] == "pass"})
                self.assertEqual(source, {k: v for k, v in hashes(root).items() if k in source})
                subprocess.check_output([*command, "upgrade", *options, "--apply"])
                self.assertTrue(doctor(root, tool, 0)["ok"])
                index = root / "wiki/index.md"
                original = index.read_bytes()
                index.write_bytes(original.replace(b"[[overview]]", b"[[overview]] [[overview]]"))
                warning = doctor(root, tool, 1)
                self.assertIn("index", {item["check"] for item in warning["checks"] if item["status"] == "warning"})
                index.write_bytes(original.replace(b"[[overview]]", b"overview"))
                self.assertIn("lint", {item["check"] for item in doctor(root, tool, 2)["checks"]
                                       if item["status"] == "error"})
                index.write_bytes(original)
                (root / config).write_bytes(b"[wiki_guard]\nmode = 'framework'\n")
                result = doctor(root, tool, 2)
                self.assertIn(surface, {row["check"] for row in result["checks"] if row["status"] == "error"})


class DoctorRegressionTests(unittest.TestCase):
    """Exercise the installed CLI without loading any code from the inspected target."""

    @classmethod
    def setUpClass(cls):
        directory = cls.enterClassContext(tempfile.TemporaryDirectory())
        cls.parent = Path(directory).resolve()
        cls.tool = ROOT / SCRIPTS / "doctor.py"
        for surface, mode in (("codex", "wiki-only"), ("copilot", "coexist")):
            target = cls.parent / surface
            target.mkdir()
            subprocess.run([sys.executable, "-X", "utf8", "-B", str(ROOT / SCRIPTS / "install-framework.py"),
                            "install", "--apply", "--surface", surface, "--guard-mode", mode,
                            "--target", str(target), "--format", "json"], check=True, capture_output=True)

    @contextmanager
    def replaced(self, path, data):
        before = path.read_bytes()
        try:
            if data is None:
                path.unlink()
            else:
                path.write_text(data, encoding="utf-8")
            yield
        finally:
            path.write_bytes(before)

    def expect_error(self, root, check, detail, *, installed=False):
        tool = root / SCRIPTS / "doctor.py" if installed else self.tool
        result = doctor(root, tool, 2, from_target=installed)
        failures = [row for row in result["checks"] if row["status"] == "error" and row["check"] == check]
        self.assertTrue(failures, result)
        self.assertIn(detail, str(failures[0]["detail"]))
        self.assertTrue(failures[0]["action"])

    def test_installed_doctor_reports_hook_dependency_errors(self):
        for surface in ("codex", "copilot"):
            root = self.parent / surface
            common = root / SCRIPTS / "hooks/common.py"
            # A truncated assignment can be valid syntax but fail during module initialization.
            for broken in (None, "from missing_hook_dependency import tool", "def broken(:", "PATCH_FILE_PATTERN", ""):
                with self.subTest(surface=surface, broken=broken), self.replaced(common, broken):
                    self.expect_error(root, surface, "hooks/common.py", installed=True)
                    if broken is None:
                        self.expect_error(root, surface, "hooks/common.py")
            with self.replaced(common, "raise AssertionError('external target code executed')"):
                self.assertTrue(doctor(root, self.tool, 0)["ok"])

    def test_installed_doctor_requires_writer_and_its_baseline(self):
        for surface in ("codex", "copilot"):
            root = self.parent / surface
            writer = SCRIPTS / "wiki_transaction.py"
            state_file = root / SCRIPTS.parent / "install-state.json"
            with self.subTest(surface=surface, case="missing"), self.replaced(root / writer, None):
                self.expect_error(root, "installation", writer.name, installed=True)
                self.expect_error(root, "installation", writer.name)
                (root / writer).mkdir()
                try:
                    self.expect_error(root, "installation", writer.name, installed=True)
                finally:
                    (root / writer).rmdir()
            for field, bad in ((None, None), ("kind", "managed_block"), ("sha256", "invalid")):
                state = json.loads(state_file.read_text(encoding="utf-8"))
                if field is None:
                    del state["files"][writer.as_posix()]
                else:
                    state["files"][writer.as_posix()][field] = bad
                with self.subTest(surface=surface, field=field), self.replaced(state_file, json.dumps(state)):
                    self.expect_error(root, "installation", writer.name, installed=True)
            original = (root / writer).read_text(encoding="utf-8")
            with self.replaced(root / writer, original + "\n# Local note\n"):
                self.assertTrue(doctor(root, root / SCRIPTS / "doctor.py", 0, from_target=True)["ok"])
                snapshot = subprocess.check_output(
                    [sys.executable, "-B", str(SCRIPTS / "wiki-write.py"), "snapshot", "--root", "."], cwd=root)
                self.assertIn("wiki/index.md", json.loads(snapshot)["snapshot"])

    def test_installed_doctor_rejects_linked_writer(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve() / "linked-writer"
            shutil.copytree(self.parent / "codex", root)
            writer = root / SCRIPTS / "wiki_transaction.py"
            writer.unlink()
            create_directory_reparse_point(writer, root / "wiki")
            self.expect_error(root, "installation", "link boundary", installed=True)

    def test_registered_commands_and_scripts(self):
        for surface, config, event in (
            ("codex", ".codex/hooks.json", "PreToolUse"),
            ("copilot", ".github/hooks/wiki-write-guard.json", "preToolUse"),
        ):
            root = self.parent / surface
            path = root / config
            original = json.loads(path.read_text(encoding="utf-8"))
            if surface == "copilot":
                with self.replaced(path, json.dumps(dict(original, version=True))):
                    self.expect_error(root, surface, config)
            for bad in ("{}", "[]", "{", '{"hooks":[]}', json.dumps({"hooks": {event: [None]}})):
                with self.subTest(surface=surface, bad=bad), self.replaced(path, bad):
                    self.expect_error(root, surface, config)
            for key, value in (("type", "wrong"), ("matcher", "unrelated"), ("posix", "wrong-script"),
                               ("windows", "wrong-platform"), ("windows", None)):
                data = copy.deepcopy(original)
                group = data["hooks"][event][0]
                handler = group["hooks"][0] if surface == "codex" else group
                if key == "matcher":
                    group[key] = value
                elif key == "type":
                    handler[key] = value
                else:
                    commands = ("command", "commandWindows") if surface == "codex" else ("bash", "powershell")
                    field = commands[key == "windows"]
                    if value is None:
                        del handler[field]
                    elif value == "wrong-script":
                        handler[field] = handler[field].replace("wiki-write-guard.py", "other.py")
                    else:
                        handler[field] = handler[field].replace("--platform " + surface, "--platform other")
                with self.subTest(surface=surface, key=key, value=value), self.replaced(path, json.dumps(data)):
                    self.expect_error(root, surface, event)
            original["hooks"][event].insert(0, {"type": "command", "command": "echo extra"})
            with self.replaced(path, json.dumps(original)):
                self.assertTrue(doctor(root, self.tool, 0)["ok"])
            script = root / SCRIPTS / "hooks/wiki-log-reminder.py"
            with self.subTest(surface=surface), self.replaced(script, None):
                self.expect_error(root, surface, script.name)
        for hook in ("wiki-session-init", "wiki-log-reminder"):
            root = self.parent / "copilot"
            path = root / ".github/hooks" / (hook + ".json")
            with self.subTest(hook=hook), self.replaced(path, None):
                self.expect_error(root, "copilot", path.name)

    def test_invalid_matcher_and_nonexecuting_windows_command(self):
        root = self.parent / "codex"
        config = root / ".codex/hooks.json"
        original = config.read_text(encoding="utf-8")
        for token, altered in (("write)$", "write|[)$"),
                               ("python (Join-Path", "exit 0; python (Join-Path")):
            self.assertIn(token, original)
            with self.subTest(altered=altered), self.replaced(config, original.replace(token, altered)):
                self.expect_error(root, "codex", "hooks.json")

    def test_effective_mode_matches_guard(self):
        codex = self.parent / "codex"
        prefix = "[features]\nhooks = true\n[wiki_guard]\n"
        config = codex / ".codex/config.toml"
        with self.subTest(mode="legacy"), self.replaced(config, prefix + "mode = 'target'\n"):
            self.assertEqual(doctor(codex, self.tool, 0)["guard_mode"], "wiki-only")
        for setting in ("mode = 'wrong'", "mode = 'wiki-only'\nmode = 'coexist'", "mode = []", ""):
            with self.subTest(mode=setting), self.replaced(config, prefix + setting):
                self.expect_error(codex, "codex", "config.toml")
        copilot = self.parent / "copilot"
        with self.replaced(copilot / ".github/hooks/config.toml", "wiki_guard.mode = 'coexist'\n"):
            self.expect_error(copilot, "copilot", "wiki-only")

    def test_unusable_fingerprints_and_allowed_local_changes(self):
        root = self.parent / "codex"
        path = root / SCRIPTS.parent / "install-state.json"
        original = json.loads(path.read_text(encoding="utf-8"))
        for variant in ("absent", "empty", "list", "missing-key", "kind", "digest", "entry"):
            state = copy.deepcopy(original)
            if variant == "absent":
                del state["files"]
            elif variant == "empty":
                state["files"] = {}
            elif variant == "list":
                state["files"] = []
            elif variant == "missing-key":
                del state["files"][".codex/hooks.json"]
            elif variant == "kind":
                state["files"]["AGENTS.md"]["kind"] = "file"
            elif variant == "digest":
                state["files"]["Codex.md"]["sha256"] = "z" * 64
            else:
                state["files"]["Codex.md"] = None
            with self.subTest(variant=variant), self.replaced(path, json.dumps(state)):
                self.expect_error(root, "installation", "files")
        agents = root / "AGENTS.md"
        with self.replaced(agents, "Local notes\n" + agents.read_text(encoding="utf-8")):
            self.assertTrue(doctor(root, self.tool, 0)["ok"])

    def test_malformed_enum_diagnostics(self):
        root = self.parent / "codex"
        page = root / "wiki/overview.md"
        text = page.read_text(encoding="utf-8")
        for key in ("type", "status", "notebooklm_role", "analysis_status", "gap_classification",
                    "decision_status", "evidence_state", "notebooklm_document"):
            kind = {"decision_status": "decision", "evidence_state": "business-rule"}.get(key, "overview")
            damaged = text.replace("type: overview", "type: " + kind)
            if key in ("type", "status"):
                damaged = re.sub("^" + key + ":.*$", key + ":", damaged, flags=re.M)
            else:
                damaged = damaged.replace("---\n", "---\n" + key + ": [invalid]\n", 1)
            with self.subTest(key=key), self.replaced(page, damaged):
                self.expect_error(root, "frontmatter", "overview.md: " + key)
                if key == "type":
                    run = subprocess.run([sys.executable, "-B", str(ROOT / SCRIPTS / "rebuild-index.py"),
                                          str(root / "wiki"), "--stdout"], capture_output=True)
                    self.assertEqual(2, run.returncode)
                    self.assertNotIn(b"Traceback", run.stderr)

    def test_parent_git_log_is_not_the_baseline(self):
        with tempfile.TemporaryDirectory() as tmp:
            parent = Path(tmp).resolve()
            target = parent / "standalone"
            shutil.copytree(self.parent / "codex", target)
            (parent / "wiki").mkdir()
            (parent / "wiki/log.md").write_text("# Unrelated committed history\n", encoding="utf-8")
            for base in (parent, target):
                for args in (["init", "-q"], ["add", "wiki/log.md"],
                             ["-c", "user.name=Fixture", "-c", "user.email=test@example.invalid",
                              "commit", "-qm", "Local log fixture"]):
                    subprocess.run(["git", "-C", str(base), *args], check=True, capture_output=True)
                if base == parent:
                    self.assertTrue(doctor(target, self.tool, 0)["ok"])
                else:
                    log = target / "wiki/log.md"
                    log.write_text(log.read_text(encoding="utf-8") + "\nOriginal line\n", encoding="utf-8")
                    subprocess.run(["git", "-C", str(base), "-c", "user.name=Fixture",
                                    "-c", "user.email=test@example.invalid", "commit", "-qam", "New log baseline"],
                                   check=True, capture_output=True)
                    with self.replaced(log, log.read_text(encoding="utf-8").replace("Original line", "Changed line")):
                        result = doctor(target, self.tool, 2)
                        self.assertIn("log", [row["check"] for row in result["checks"] if row["status"] == "error"])

    def test_parent_relative_root_and_real_link(self):
        root = self.parent / "codex"
        link = self.parent / "alias"
        create_directory_reparse_point(link, root / "wiki")
        for candidate in (link / "..", link):
            with self.subTest(candidate=candidate):
                result = doctor(candidate, self.tool, 2)
                self.assertIn("root", [c["check"] for c in result["checks"] if c["status"] == "error"])
        self.assertEqual(doctor(root / "wiki/..", self.tool, 0)["root"], str(root))
