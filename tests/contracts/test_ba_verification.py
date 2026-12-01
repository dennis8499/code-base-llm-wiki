"""Finite BA verification and installed entrypoints."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[2]
SCRIPTS = ROOT / ".agents/skills/codebase-wiki/scripts"
sys.path.insert(0, str(SCRIPTS))
from ba_verification import MODEL_SCHEMA, ModelError, parse_model, replay, verify

BA = ROOT / "samples/task-tracker/docs/ba-create-task.md"
FIXTURE = ROOT / "tests/fixtures/ba-verification/task-tracker.json"


def data(**kwargs):
    return {"schema": MODEL_SCHEMA, "document_sha256": hashlib.sha256(BA.read_bytes()).hexdigest(), **kwargs}


def model(**kwargs):
    return parse_model(json.dumps(data(**kwargs)).encode("utf-8"))


def flow(**overrides):
    return {"id": "flow", "refs": ["L7-L9"],
            "state": {"count": {"type": "integer", "min": 0, "max": 2}},
            "initial": [{"count": 0}], "actions": [],
            "terminal": False,
            "goals": [{"id": "done", "refs": ["L8"], "expect": ["eq", ["var", "count"], 2]}],
            **overrides}


class BaVerificationTests(unittest.TestCase):
    def test_task_tracker_replays_rule_conflict_and_shortest_two_request_violation(self):
        parsed = parse_model(FIXTURE.read_bytes())
        self.assertEqual(parsed.document_sha256, hashlib.sha256(BA.read_bytes()).hexdigest())
        result = verify(parsed)
        self.assertEqual(result["status"], "complete")
        table, lifecycle = result["results"]
        self.assertIn({"kind": "rule-conflict", "target": "reject_full/allow_urgent",
                       "refs": ("L3", "L4"), "inputs": {"count": 1, "urgent": True},
                       "outcomes": {"reject_full": "reject", "allow_urgent": "allow"}}, table["findings"])
        problem = next(entry for entry in lifecycle["findings"] if entry["target"] == "within_capacity")
        trace = problem["trace"]
        self.assertEqual(problem["kind"], "invariant")
        self.assertEqual(trace["actions"], ["read_a", "read_b", "write_a", "write_b"])
        self.assertEqual(list(replay(parsed.flows[0], trace["initial_index"], trace["actions"]))[-1], trace["final"])
        self.assertEqual(trace["final"], {"count": 2, "a": "done", "b": "done"})
        self.assertEqual(lifecycle["goals"][0]["status"], "reachable")

    def test_complete_table_reports_a_missing_branch_and_an_inactive_rule(self):
        result = verify(model(tables=[{"id": "coverage", "refs": ["L3-L5"], "inputs": {"flag": {"type": "boolean"}},
                                       "complete": True, "rules": [
                {"id": "enabled", "refs": ["L5"], "when": ["var", "flag"], "outcome": 1},
                {"id": "never", "refs": ["L4"], "when": False, "outcome": 2}]}]))
        self.assertEqual(result["results"][0]["findings"], [
            {"kind": "missing-branch", "target": "coverage", "refs": ("L3-L5",), "inputs": {"flag": False}},
            {"kind": "inactive-rule", "target": "never", "refs": ("L4",)},
        ])

    def test_deadlock_and_unreachable_goal_require_a_completed_search(self):
        parsed = model(flows=[flow()])
        complete = verify(parsed)["results"][0]
        self.assertEqual(complete["findings"][0]["kind"], "deadlock")
        self.assertEqual(complete["goals"][0]["status"], "unreachable")
        partial = verify(parsed, evaluations=0)["results"][0]
        self.assertEqual((partial["status"], partial["reason"]), ("partial", "evaluation-limit"))
        self.assertEqual(partial["goals"][0]["status"], "unverified")

    def test_repeated_operation_breaks_an_invariant_and_a_terminal_stop_is_valid(self):
        second = {"id": "duplicate", "refs": ["L8"], "expect": ["le", ["var", "count"], 1]}
        action = {"id": "submit", "refs": ["L7"], "when": ["lt", ["var", "count"], 2],
                  "set": {"count": ["add", ["var", "count"], 1]}}
        parsed = model(flows=[flow(terminal=["eq", ["var", "count"], 2], actions=[action], invariants=[second])])
        scope = verify(parsed)["results"][0]
        self.assertEqual(scope["findings"][0]["trace"]["actions"], ["submit", "submit"])
        self.assertEqual({row["kind"] for row in scope["findings"]}, {"invariant"})
        self.assertEqual(scope["goals"][0]["trace"]["final"]["count"], 2)

    def test_out_of_domain_transition_and_large_lazy_range_leave_coverage_open(self):
        parsed = model(flows=[flow(actions=[{"id": "overflow", "refs": ["L7"], "when": True, "set": {"count": 3}}])])
        result = verify(parsed)["results"][0]
        self.assertEqual((result["status"], result["reason"]), ("partial", "transition-outside-domain"))
        self.assertEqual(result["findings"][0]["field"], "count")
        self.assertEqual(result["goals"][0]["status"], "unverified")
        huge = model(tables=[{"id": "large", "refs": ["L3"], "complete": False,
                               "inputs": {"x": {"type": "integer", "min": 0, "max": 10**12}}, "rules": [
            {"id": "allow", "refs": ["L3"], "when": True, "outcome": True}]}])
        bounded = verify(huge, evaluations=3)["results"][0]
        self.assertEqual((bounded["cases"], bounded["reason"]), (3, "evaluation-limit"))

    def test_model_rejects_code_expressions_and_duplicate_keys(self):
        with self.assertRaisesRegex(ModelError, "unsupported or ill-typed operator"):
            model(flows=[flow(terminal=["eval", "ignored"])])
        with self.assertRaisesRegex(ModelError, "repeated JSON keys"):
            parse_model(b'{"schema":1,"schema":2}')
        with self.assertRaisesRegex(ModelError, "outside its domain"):
            model(flows=[flow(initial=[{"count": True}])])

    def test_installed_surfaces_expose_verification_and_run_without_packages(self):
        for surface in ("copilot", "codex"):
            with self.subTest(surface=surface), tempfile.TemporaryDirectory() as directory:
                project = Path(directory)
                subprocess.run([sys.executable, "-B", str(SCRIPTS / "install-framework.py"), "install",
                                "--target", str(project), "--surface", surface, "--apply", "--format", "json"],
                               cwd=ROOT, check=True, capture_output=True)
                skill = project / ".agents/skills/codebase-wiki"
                capabilities = json.loads((skill / "capabilities.json").read_text(encoding="utf-8"))
                self.assertEqual(capabilities["intents"]["ba_verification"]["authorization_policy"], "explicit_persist")
                routing = (skill / "references/intent-routing.md").read_text(encoding="utf-8")
                self.assertIn("驗證這份需求文件", routing)
                if surface == "copilot":
                    prompt = (project / ".github/prompts/verify-ba.prompt.md").read_text(encoding="utf-8")
                    self.assertIn("ba-verification-workflow.md", prompt)
                    self.assertIn("Markdown 需求文件", prompt)
                else:
                    self.assertIn("ba-verification-workflow.md", (project / "Codex.md").read_text(encoding="utf-8"))
                result = subprocess.run([sys.executable, "-I", "-S", "-B", str(skill / "scripts/verify-ba.py"),
                                         "--model", str(FIXTURE)], cwd=project, check=True, capture_output=True)
                receipt = json.loads(result.stdout)
                self.assertEqual((receipt["engine"], receipt["status"]), ("stdlib", "complete"))
                self.assertEqual({row["kind"] for result in receipt["results"] for row in result["findings"]},
                                 {"rule-conflict", "invariant"})
                self.assertFalse((project / ".gitlab-workspace").exists())
                self.assertFalse(any((project / "wiki/synthesis").glob("ba-verification-*.md")))
