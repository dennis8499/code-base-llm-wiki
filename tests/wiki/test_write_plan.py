from __future__ import annotations

import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest


REPO_ROOT = Path(__file__).resolve().parents[2]
SCRIPTS = REPO_ROOT / ".agents/skills/codebase-wiki/scripts"


class WritePlanValidationTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name).resolve()
        (self.root / "src").mkdir()
        (self.root / "src/example.py").write_text("def example():\n    return 'evidence'\n", encoding="utf-8")
        wiki = self.root / "wiki"
        wiki.mkdir()
        (wiki / "overview.md").write_text(
            "---\ntitle: Example Codebase\ntype: overview\nsummary: Example overview.\n"
            "sources: []\nderived_from: []\nlast_updated: 2026-12-22\n"
            "tags: [overview]\nstatus: active\n---\n\n# Example Codebase\n\n"
            "## Related pages\n\nNo module pages have been ingested yet.\n",
            encoding="utf-8",
        )
        (wiki / "log.md").write_text(
            "---\ntitle: Wiki Activity Log\ntype: log\nsources: []\nlast_updated: 2026-12-22\n"
            "tags: [log]\nstatus: active\n---\n\n# Activity Log\n\n"
            "<!-- codebase-wiki:log-contract-v1 -->\n\n"
            "## [2026-12-22] init | Wiki initialized\n\n- Affected pages: [[index]], [[overview]]\n",
            encoding="utf-8",
        )
        baseline_index = self._run(["rebuild-index.py", str(wiki), "--stdout"]).stdout.decode("utf-8")
        (wiki / "index.md").write_text(baseline_index, encoding="utf-8")
        self.digest = self._run([
            "check-stale.py", "--root", str(self.root), "--source-digest", "src/example.py"
        ]).stdout.decode("utf-8").strip()

    def _run(self, args: list[str], *, check: bool = True) -> subprocess.CompletedProcess:
        result = subprocess.run(
            [sys.executable, "-X", "utf8", "-B", str(SCRIPTS / args[0]), *args[1:]],
            cwd=REPO_ROOT,
            capture_output=True,
            timeout=30,
        )
        if check and result.returncode:
            self.fail(result.stdout.decode("utf-8", "replace") + result.stderr.decode("utf-8", "replace"))
        return result

    def _make_plan(self, *, digest: str | None = None) -> tuple[Path, dict]:
        wiki = self.root / "wiki"
        module = (
            "---\ntitle: Example Module\ntype: module\nsummary: Documents the example module.\n"
            "sources: [src/example.py]\nderived_from: []\n"
            f"source_digest: {digest or self.digest}\nlast_updated: 2026-12-22\n"
            "tags: [example]\nstatus: active\n---\n\n# Example Module\n\n"
            "This module exposes the example function.\n\n## Related pages\n\n[[overview]]\n"
        )
        with tempfile.TemporaryDirectory() as temporary:
            staged = Path(temporary) / "wiki"
            shutil.copytree(wiki, staged)
            (staged / "modules").mkdir()
            (staged / "modules/example.md").write_text(module, encoding="utf-8")
            overview = (
                "---\ntitle: Example Codebase\ntype: overview\nsummary: Example overview.\n"
                "sources: []\nderived_from: []\nlast_updated: 2026-12-22\n"
                "tags: [overview]\nstatus: active\n---\n\n# Example Codebase\n\n"
                "## Related pages\n\n[[modules/example]] documents the code.\n"
            )
            (staged / "overview.md").write_text(overview, encoding="utf-8")
            index = self._run(["rebuild-index.py", str(staged), "--stdout"]).stdout.decode("utf-8")
        plan = {
            "schema": "codebase-wiki-write/v1",
            "snapshot": self._snapshot(),
            "writes": {
                "wiki/modules/example.md": module,
                "wiki/overview.md": overview,
                "wiki/index.md": index,
            },
            "deletes": [],
            "log_append": (
                "## [2026-12-22] ingest | Example module\n\n"
                "- Affected pages: [[modules/example]], [[overview]], [[index]]"
            ),
        }
        path = self.root / "plan.json"
        path.write_text(json.dumps(plan, ensure_ascii=False), encoding="utf-8")
        return path, plan

    def _snapshot(self) -> dict[str, str]:
        result = self._run(["wiki-write.py", "snapshot", "--root", str(self.root)])
        return json.loads(result.stdout)["snapshot"]

    def test_valid_plan_passes_isolated_checks_without_mutating_wiki(self):
        plan_path, plan = self._make_plan()
        before = self._snapshot()
        result = self._run(["validate-write-plan.py", "--root", str(self.root), "--plan", str(plan_path)], check=False)
        self.assertEqual(result.returncode, 0, result.stdout.decode("utf-8", "replace") + result.stderr.decode("utf-8", "replace"))
        report = json.loads(result.stdout)
        self.assertTrue(report["ok"])
        self.assertEqual({check["check"] for check in report["checks"]},
                         {"frontmatter", "stale-sources", "log", "index", "lint"})
        self.assertEqual(self._snapshot(), before)
        self.assertNotIn("wiki/modules/example.md", before)
        self.assertEqual(plan["writes"]["wiki/modules/example.md"].split("source_digest: ", 1)[1].splitlines()[0], self.digest)

    def test_stale_digest_fails_preflight_and_keeps_wiki_unchanged(self):
        plan_path, _ = self._make_plan(digest="sha256:" + "0" * 64)
        before = self._snapshot()
        result = self._run(["validate-write-plan.py", "--root", str(self.root), "--plan", str(plan_path)], check=False)
        self.assertNotEqual(result.returncode, 0)
        report = json.loads(result.stdout)
        stale = next(check for check in report["checks"] if check["check"] == "stale-sources")
        self.assertNotEqual(stale["exit_code"], 0)
        self.assertEqual(self._snapshot(), before)


if __name__ == "__main__":
    unittest.main()
