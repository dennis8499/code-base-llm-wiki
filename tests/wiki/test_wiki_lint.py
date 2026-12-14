from __future__ import annotations

import importlib.util
import io
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from contextlib import chdir, redirect_stderr, redirect_stdout
from unittest import mock


REPO_ROOT = Path(__file__).parents[2]
sys.path.insert(0, str(REPO_ROOT))
from tests.filesystem_fixtures import create_directory_reparse_point

SCRIPTS = REPO_ROOT / ".agents" / "skills" / "codebase-wiki" / "scripts"
sys.path.insert(0, str(SCRIPTS))

import frontmatter


def load_script(name: str, filename: str):
    path = SCRIPTS / filename
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


LINT = load_script("wiki_lint_under_test", "lint-wiki.py")
REBUILD = load_script("rebuild_index_under_test", "rebuild-index.py")
VALIDATE = load_script("validate_frontmatter_under_test", "validate-frontmatter.py")


def page(title: str, page_type: str, body: str = "") -> str:
    return (
        "---\n"
        f"title: {title}\n"
        f"type: {page_type}\n"
        "sources: []\n"
        "last_updated: 2026-07-29\n"
        f"tags: [{page_type}]\n"
        "status: active\n"
        "---\n\n"
        f"# {title}\n\n{body}\n"
    )


class WikiLintTests(unittest.TestCase):
    def test_rebuild_canonical_index_from_relative_paths(self) -> None:
        for cwd, relative in ((".", "wiki"), (".", "./wiki"), (".", "wiki/../wiki"),
                              (".", "tests/../wiki"), ("tests", "../wiki")):
            with self.subTest(cwd=cwd, relative=relative), tempfile.TemporaryDirectory() as directory:
                root = Path(directory).resolve()
                (root / "tests").mkdir()
                wiki = root / "wiki"
                wiki.mkdir()
                (wiki / "orders.md").write_text(page("Orders", "module"), encoding="utf-8")
                index = wiki / "index.md"
                notes = f"Intro\n{REBUILD.MANAGED_START}\nold\n{REBUILD.MANAGED_END}\nTeam notes"
                index.write_text(page("Index", "index", notes), encoding="utf-8")
                run = subprocess.run([sys.executable, "-B", str(SCRIPTS / "rebuild-index.py"), relative],
                                     cwd=root / cwd, capture_output=True, text=True, encoding="utf-8")
                self.assertEqual(run.returncode, 0, run.stderr)
                text = index.read_text(encoding="utf-8")
                for expected in ("Intro", "[[orders]]", "Team notes"):
                    self.assertIn(expected, text)
                log = (wiki / "log.md").read_text(encoding="utf-8")
                self.assertEqual(log.count("] update | Rebuild managed Wiki index"), 1)
                self.assertFalse((root / "tests/wiki").exists())

    def test_index_checks_first_component_before_parent_navigation(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory).resolve()
            (root / "wiki").mkdir()
            (root / "alias").mkdir()
            with chdir(root), mock.patch.object(frontmatter, "is_reparse_point",
                                                side_effect=lambda p: p == root / "alias") as check:
                with redirect_stderr(io.StringIO()):
                    self.assertEqual(REBUILD.main(["missing/wiki"]), 1)
                    for path in ("alias/../wiki", "alias/missing/wiki"):
                        with self.subTest(path=path):
                            check.reset_mock()
                            self.assertEqual(REBUILD.main([path]), 2)
                            check.assert_any_call(root / "alias")
            self.assertFalse((root / ".codebase-wiki-write.lock").exists())
            self.assertEqual(list((root / "wiki").iterdir()), [])

    def test_index_rejects_traversed_link_even_before_parent(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory).resolve()
            wiki = root / "wiki"
            wiki.mkdir()
            index = wiki / "index.md"
            index.write_bytes(b"keep me")
            try:
                create_directory_reparse_point(root / "alias", wiki)
            except (OSError, NotImplementedError) as exc:
                self.skipTest(f"directory reparse point unavailable: {exc}")
            run = subprocess.run([sys.executable, "-B", str(SCRIPTS / "rebuild-index.py"), "alias/../wiki"],
                                 cwd=root, capture_output=True, text=True, encoding="utf-8")
            self.assertEqual(run.returncode, 2, run.stderr)
            self.assertEqual(index.read_bytes(), b"keep me")
            self.assertFalse((wiki / "log.md").exists())
            self.assertFalse((root / ".codebase-wiki-write.lock").exists())

    def test_custom_index_is_read_only(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory).resolve()
            canonical = root / "wiki"
            canonical.mkdir()
            index = canonical / "index.md"
            index.write_bytes(b"personal index")
            other = root / "other"
            other.mkdir()
            (other / "index.md").write_text(page("Other", "index"), encoding="utf-8")
            with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
                self.assertEqual(0, REBUILD.main([str(other), "--stdout"]))
                self.assertIn(REBUILD.main([str(other), "--check"]), (0, 1))
                self.assertEqual(2, REBUILD.main([str(other)]))
            self.assertEqual(b"personal index", index.read_bytes())
            self.assertFalse((canonical / "log.md").exists())
            self.assertFalse((root / ".codebase-wiki-write.lock").exists())

    def test_business_requirement_process_and_rule_frontmatter_and_index_sections(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            wiki = Path(directory) / "wiki"
            processes = wiki / "processes"
            requirements = wiki / "requirements"
            rules = wiki / "rules"
            processes.mkdir(parents=True)
            requirements.mkdir()
            rules.mkdir()
            process = processes / "order-cancellation.md"
            process.write_text(
                """---
title: Order Cancellation
type: business-process
sources: []
last_updated: 2026-08-26
tags: [business-process]
status: active
process_id: bp-order-cancellation
actors: [customer]
coverage_status: partial
---

# Order Cancellation
""",
                encoding="utf-8",
            )
            rule = rules / "cancellation-window.md"
            rule.write_text(
                """---
title: Cancellation Window
type: business-rule
sources: []
last_updated: 2026-08-26
tags: [business-rule]
status: active
rule_id: br-order-cancellation-window
applies_to: ["[[order-cancellation]]"]
evidence_state: business-confirmed
---

# Cancellation Window
""",
                encoding="utf-8",
            )
            requirement = requirements / "cancel-order.md"
            requirement.write_text(
                """---
title: Cancel Order
type: business-requirement
sources: []
last_updated: 2026-08-26
tags: [business-requirement]
status: active
requirement_id: fr-order-cancellation
capability_id: cap-order-cancellation
applies_to: ["[[order-cancellation]]"]
evidence_state: implementation-observed
---

# Cancel Order

## 驗收條件

- `AC-ORDER-001`: Given an eligible order, when cancellation is requested, then the order is cancelled.
""",
                encoding="utf-8",
            )

            self.assertEqual(VALIDATE.validate_page(process, wiki), [])
            self.assertEqual(VALIDATE.validate_page(requirement, wiki), [])
            self.assertEqual(VALIDATE.validate_page(rule, wiki), [])
            self.assertEqual(
                REBUILD.expected_index_entries(wiki),
                {
                    "cancel-order": "Business Requirements",
                    "order-cancellation": "Business Processes",
                    "cancellation-window": "Business Rules",
                },
            )

            for path in (process, rule, requirement):
                legacy = path.read_text(encoding="utf-8").replace(
                    "status: active", "status: active\nnotebooklm_role: business\nnotebooklm_group: orders"
                )
                path.write_text(legacy, encoding="utf-8")
                self.assertEqual(VALIDATE.validate_page(path, wiki), [])

            rule.write_text(
                rule.read_text(encoding="utf-8").replace(
                    "evidence_state: business-confirmed",
                    "evidence_state: assumed",
                ),
                encoding="utf-8",
            )
            self.assertTrue(
                any(
                    "evidence_state must be one of" in error
                    for error in VALIDATE.validate_page(rule, wiki)
                )
            )

    def test_applies_to_requires_each_target_to_be_a_non_retired_process(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory).resolve()
            wiki = root / "wiki"
            for folder in ("processes", "rules", "requirements"):
                (wiki / folder).mkdir(parents=True)
            (wiki / "log.md").write_text(page("Log", "log"), encoding="utf-8")
            (wiki / "overview.md").write_text(
                page("Overview", "overview", "Order changes.\n\n[[orders]] [[orders.v1]] [[window]] [[cancel]]"), encoding="utf-8"
            )
            process = page("Orders", "business-process").replace(
                "status: active", "status: active\nprocess_id: bp-orders\nactors: [buyer]\ncoverage_status: partial"
            )
            (wiki / "processes/orders.md").write_text(process, encoding="utf-8")
            (wiki / "processes/orders.v1.md").write_text(
                page("Legacy", "business-process").replace("status: active", "status: retired"), encoding="utf-8"
            )
            rule = wiki / "rules/window.md"
            requirement = wiki / "requirements/cancel.md"
            for path, kind, fields in (
                (rule, "business-rule", "rule_id: br-window"),
                (requirement, "business-requirement", "requirement_id: fr-cancel\ncapability_id: cap-cancel"),
            ):
                text = page(path.stem, kind, "## 驗收條件\n\n- AC-1: Cancel an order.").replace(
                    "status: active", f"status: active\n{fields}\nevidence_state: business-confirmed\n"
                    'applies_to: ["[[processes/orders.md#Steps|Orders]]"]'
                )
                path.write_text(text, encoding="utf-8")
            (wiki / "index.md").write_text(REBUILD.rebuild_index(wiki), encoding="utf-8")
            self.assertFalse(any(REBUILD.check_index(wiki).values()))
            self.assertTrue(LINT.lint_wiki(wiki, root, use_git=False)["ok"])
            for path in (rule, requirement):
                original = path.read_text(encoding="utf-8")
                for targets, bad in (
                    (["[[overview]]"], "[[overview]]"),
                    (["[[orders.v1]]"], "[[orders.v1]]"),
                    (["[[orders]]", "[[orders.v1#Notes|Old]]"], "[[orders.v1#Notes|Old]]"),
                    (["[[processes/orders.v1]]"], "[[processes/orders.v1]]"),
                    (["[[orders.v1.md]]"], "[[orders.v1.md]]"),
                    (["[[overview]]", "[[orders]]"], "[[overview]]"),
                ):
                    with self.subTest(page=path.name, targets=targets):
                        changed = original.replace('["[[processes/orders.md#Steps|Orders]]"]', json.dumps(targets))
                        result = LINT.lint_wiki(wiki, root, use_git=False, page_texts={path: changed})
                        self.assertEqual("critical", result["deterministic_status"])
                        issues = [f for f in result["findings"] if f["code"] == "invalid_process_link"]
                        self.assertEqual(1, len(issues))
                        self.assertEqual(path.relative_to(wiki).as_posix(), issues[0]["page"])
                        self.assertEqual(bad, issues[0]["details"]["link"])
                for target in ("missing", "modules/orders.md", "orders.missing"):
                    with self.subTest(page=path.name, missing=target):
                        missing = original.replace("processes/orders.md#Steps|Orders", target)
                        result = LINT.lint_wiki(wiki, root, use_git=False, page_texts={path: missing})
                        self.assertIn("broken_wikilink", {item["code"] for item in result["findings"]})
                retired = original.replace("status: active", "status: retired").replace(
                    "processes/orders.md#Steps|Orders", "orders.v1"
                )
                self.assertTrue(LINT.lint_wiki(wiki, root, use_git=False, page_texts={path: retired})["ok"])

    def test_index_and_lint_resolve_dotted_names_and_check_the_directory(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory).resolve()
            wiki = root / "wiki"
            (wiki / "modules").mkdir(parents=True)
            (wiki / "log.md").write_text(page("Log", "log"), encoding="utf-8")
            (wiki / "overview.md").write_text(
                page("Overview", "overview", "Order history.\n\n[[modules\\orders.v1.md#Steps|Orders]]"), encoding="utf-8"
            )
            (wiki / "modules/orders.v1.md").write_text(
                page("Orders", "module", "See [[overview]]."), encoding="utf-8"
            )
            index = wiki / "index.md"
            built = REBUILD.rebuild_index(wiki)
            self.assertIn("| [[orders.v1]] | See [[overview]] |", built)
            for target in ("orders.v1", "orders.v1.md", "modules/orders.v1", "modules/orders.v1.md#Steps|Orders"):
                with self.subTest(target=target):
                    index.write_text(built.replace("[[orders.v1]]", f"[[{target}]]"), encoding="utf-8")
                    self.assertFalse(any(REBUILD.check_index(wiki).values()))
                    self.assertTrue(LINT.lint_wiki(wiki, root, use_git=False)["ok"])
            duplicate = built.replace("[[orders.v1]]", "[[orders.v1|Orders]] [[modules/orders.v1.md]]")
            index.write_text(duplicate, encoding="utf-8")
            self.assertEqual({"orders.v1": ["Modules", "Modules"]}, REBUILD.check_index(wiki)["duplicates"])
            index.write_text(built.replace("[[orders.v1]]", "[[processes/orders.v1.md]]"), encoding="utf-8")
            diff = REBUILD.check_index(wiki)
            self.assertEqual({"orders.v1"}, diff["missing"])
            self.assertTrue(diff["unknown"])
            codes = {item["code"] for item in LINT.lint_wiki(wiki, root, use_git=False)["findings"]}
            self.assertTrue({"broken_wikilink", "index_missing"} <= codes)

    def test_validate_frontmatter_cli_reports_success_failures_and_tree_errors(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            wiki = root / "wiki"
            wiki.mkdir()
            (wiki / "index.md").write_text(page("Index", "index"), encoding="utf-8")

            success_output = io.StringIO()
            with redirect_stdout(success_output):
                self.assertIsNone(VALIDATE.main([str(wiki)]))
            self.assertIn("OK: validated 1 wiki page(s)", success_output.getvalue())

            (wiki / "broken.md").write_text("not frontmatter\n", encoding="utf-8")
            failure_output = io.StringIO()
            with redirect_stdout(failure_output):
                with self.assertRaises(SystemExit) as failed:
                    VALIDATE.main([str(wiki)])
            self.assertEqual(failed.exception.code, 1)
            self.assertIn("FAILED: 1 issue(s)", failure_output.getvalue())

            missing_error = io.StringIO()
            with redirect_stderr(missing_error):
                with self.assertRaises(SystemExit) as missing:
                    VALIDATE.main([str(root / "missing")])
            self.assertEqual(missing.exception.code, 1)
            self.assertIn("wiki directory not found", missing_error.getvalue())

            tree_error = io.StringIO()
            with mock.patch.object(
                VALIDATE,
                "validate_regular_tree",
                side_effect=OSError("unsafe tree"),
            ), redirect_stderr(tree_error):
                with self.assertRaises(SystemExit) as unsafe:
                    VALIDATE.main([str(wiki)])
            self.assertEqual(unsafe.exception.code, 2)
            self.assertIn("unsafe tree", tree_error.getvalue())

    def test_frontmatter_accepts_legacy_v2_v3_and_v4_audit_versions(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            wiki = Path(directory) / "wiki"
            wiki.mkdir()
            for version in (2, 3, 4):
                report = wiki / f"audit-v{version}.md"
                report.write_text(
                    page("Audit", "synthesis").replace(
                        "sources: []\n",
                        f"sources: []\naudit_report_version: {version}\n",
                    ),
                    encoding="utf-8",
                )
                errors = VALIDATE.validate_page(report, wiki)
                self.assertFalse(
                    any("audit_report_version" in error for error in errors),
                    errors,
                )

    def test_validate_frontmatter_rejects_invalid_utf8_without_traceback(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            wiki = Path(directory) / "wiki"
            wiki.mkdir()
            (wiki / "index.md").write_bytes(b"\xff\xfe invalid utf-8")
            error = io.StringIO()

            with redirect_stderr(error):
                with self.assertRaises(SystemExit) as failed:
                    VALIDATE.main([str(wiki)])

            self.assertEqual(failed.exception.code, 2)
            self.assertIn("Error:", error.getvalue())
            self.assertNotIn("Traceback", error.getvalue())

    def test_rebuild_index_rejects_invalid_utf8_without_traceback(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            wiki = Path(directory) / "wiki"
            wiki.mkdir()
            (wiki / "index.md").write_bytes(b"\xff\xfe invalid utf-8")
            error = io.StringIO()

            with redirect_stderr(error):
                exit_code = REBUILD.main([str(wiki), "--check"])

            self.assertEqual(exit_code, 2)
            self.assertIn("Error:", error.getvalue())
            self.assertNotIn("Traceback", error.getvalue())

    def test_wiki_tools_reject_reparse_tree_before_reading_pages(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            wiki = Path(directory) / "wiki"
            wiki.mkdir()
            (wiki / "linked.md").write_text("outside\n", encoding="utf-8")

            with mock.patch.object(
                frontmatter,
                "is_reparse_point",
                side_effect=lambda path: path.name == "linked.md",
            ):
                with self.assertRaisesRegex(OSError, "symlink or reparse point"):
                    frontmatter.validate_regular_tree(wiki)
                with self.assertRaisesRegex(OSError, "symlink or reparse point"):
                    LINT.lint_wiki(wiki, Path(directory))

    def test_lint_cli_rejects_reparse_wiki_root_before_resolving(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            actual = root / "actual-wiki"
            actual.mkdir()
            linked = root / "wiki-link"
            try:
                create_directory_reparse_point(linked, actual)
            except (OSError, NotImplementedError) as exc:
                self.skipTest(f"directory reparse point unavailable: {exc}")

            result = subprocess.run(
                [
                    sys.executable,
                    str(SCRIPTS / "lint-wiki.py"),
                    str(linked),
                    "--repo-root",
                    str(root),
                    "--format",
                    "json",
                ],
                check=False,
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
            )
            self.assertEqual(result.returncode, 2)
            self.assertIn("symlink or reparse point", result.stdout)

    def test_retirement_preserves_common_checks_and_moves_only_retired_pages_to_history(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            wiki = Path(directory) / "wiki"
            (wiki / "requirements").mkdir(parents=True)
            index = wiki / "index.md"
            index.write_text(page("Index", "index"), encoding="utf-8")
            self.assertNotIn("## History", REBUILD.rebuild_index(wiki))
            request = wiki / "requirements/old.md"
            active = page("Old", "business-requirement")
            request.write_text(active, encoding="utf-8")
            self.assertTrue(VALIDATE.validate_page(request, wiki))
            retired = active.replace("status: active", "status: retired")
            rendered = REBUILD.rebuild_index(wiki, proposed={request: retired})
            self.assertIn("[[old]]", rendered.split("## History")[1])
            request.write_text(retired, encoding="utf-8")
            self.assertEqual(VALIDATE.validate_page(request, wiki), [])
            index.write_text(rendered, encoding="utf-8")
            self.assertFalse(any(REBUILD.check_index(wiki).values()))
            request.write_text(retired.replace("last_updated:", "invalid:"), encoding="utf-8")
            self.assertTrue(VALIDATE.validate_page(request, wiki))
            overview = wiki / "overview.md"
            overview.write_text(page("Overview", "overview").replace("active", "retired"), encoding="utf-8")
            self.assertTrue(VALIDATE.validate_page(overview, wiki))

    def test_analysis_document_optional_frontmatter_is_validated_without_breaking_legacy_sa(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            wiki = Path(directory) / "wiki"
            synthesis = wiki / "synthesis"
            synthesis.mkdir(parents=True)
            legacy = synthesis / "legacy-system-analysis.md"
            legacy.write_text(
                page("Legacy System Analysis", "synthesis"), encoding="utf-8"
            )
            current = synthesis / "business-analysis.md"
            current.write_text(
                page("Business Analysis", "synthesis").replace(
                    "sources: []",
                    "standards_profile: business-analysis-aligned-v1\n"
                    "coverage_status: partial\n"
                    "sources: []",
                ),
                encoding="utf-8",
            )

            self.assertEqual(VALIDATE.validate_page(legacy, wiki), [])
            self.assertEqual(VALIDATE.validate_page(current, wiki), [])

            current.write_text(
                current.read_text(encoding="utf-8")
                .replace(
                    "standards_profile: business-analysis-aligned-v1",
                    "standards_profile: Business Analysis v1",
                )
                .replace("coverage_status: partial", "coverage_status: unknown"),
                encoding="utf-8",
            )
            errors = "\n".join(VALIDATE.validate_page(current, wiki))
            self.assertIn("standards_profile must be a non-empty kebab-case string", errors)
            self.assertIn("coverage_status must be one of covered, gap, partial", errors)

            current.write_text(
                current.read_text(encoding="utf-8").replace(
                    "coverage_status: unknown", "coverage_status: [partial]"
                ),
                encoding="utf-8",
            )
            errors = "\n".join(VALIDATE.validate_page(current, wiki))
            self.assertIn("coverage_status must be one of covered, gap, partial", errors)

    def test_cli_exit_code_contract(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            wiki = Path(directory)
            cases = (
                (0, {"critical": 0, "warning": 0}),
                (1, {"critical": 0, "warning": 1}),
                (2, {"critical": 1, "warning": 0}),
            )
            for expected, counts in cases:
                result = {
                    "ok": expected == 0,
                    "wiki_dir": wiki.as_posix(),
                    "summary": {"pages": 0, **counts, "types": {}, "statuses": {}},
                    "findings": [],
                    "agent_review_required": [],
                }
                with self.subTest(expected=expected), mock.patch.object(
                    LINT, "lint_wiki", return_value=result
                ), redirect_stdout(io.StringIO()):
                    self.assertEqual(
                        LINT.main([str(wiki), "--format", "json"]),
                        expected,
                    )
            with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
                self.assertEqual(
                    LINT.main([str(wiki / "missing"), "--format", "json"]),
                    2,
                )

    def test_reports_broken_orphan_and_index_missing_as_json(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            wiki = root / "wiki"
            (wiki / "modules").mkdir(parents=True)
            (wiki / "index.md").write_text(page("Index", "index"), encoding="utf-8")
            (wiki / "log.md").write_text(page("Log", "log"), encoding="utf-8")
            (wiki / "modules/orders.md").write_text(
                page("Orders", "module", "[[missing-page]]"), encoding="utf-8"
            )

            result = LINT.lint_wiki(wiki, root)
            codes = {item["code"] for item in result["findings"]}

            self.assertIn("broken_wikilink", codes)
            self.assertIn("orphan", codes)
            self.assertIn("index_missing", codes)
            self.assertEqual(
                {item["status"] for item in result["agent_review_required"]},
                {"agent_review_required"},
            )
            self.assertEqual(result["deterministic_status"], "critical")
            self.assertEqual(result["semantic_status"], "review_required")
            self.assertEqual(result["overall_status"], "critical")

    def test_reports_overview_missing_from_index_without_marking_it_orphan(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            wiki = root / "wiki"
            wiki.mkdir()
            (wiki / "index.md").write_text(page("Index", "index"), encoding="utf-8")
            (wiki / "log.md").write_text(page("Log", "log"), encoding="utf-8")
            (wiki / "overview.md").write_text(
                page("Overview", "overview"), encoding="utf-8"
            )

            result = LINT.lint_wiki(wiki, root)
            overview_findings = [
                item
                for item in result["findings"]
                if item.get("page") == "overview.md"
            ]

            self.assertEqual(
                [item["code"] for item in overview_findings], ["index_missing"]
            )
            self.assertEqual(result["deterministic_status"], "critical")

    def test_index_and_self_links_do_not_hide_orphans(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            wiki = root / "wiki"
            (wiki / "modules").mkdir(parents=True)
            (wiki / "guides").mkdir()
            (wiki / "index.md").write_text(
                page("Index", "index", "## Modules\n\n[[orders]]\n\n## Guides\n\n[[usage]]"),
                encoding="utf-8",
            )
            (wiki / "log.md").write_text(page("Log", "log"), encoding="utf-8")
            (wiki / "modules/orders.md").write_text(
                page("Orders", "module", "[[orders]]"), encoding="utf-8"
            )
            (wiki / "guides/usage.md").write_text(
                page("Usage", "guide", "See [[orders]]."), encoding="utf-8"
            )

            result = LINT.lint_wiki(wiki, root)
            orphan_pages = {
                item["page"] for item in result["findings"] if item["code"] == "orphan"
            }

            self.assertIn("guides/usage.md", orphan_pages)
            self.assertNotIn("modules/orders.md", orphan_pages)

    def test_invalid_source_has_stable_json_details(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            wiki = root / "wiki"
            wiki.mkdir()
            (wiki / "index.md").write_text(
                page("Index", "index", "[[unsafe]]"), encoding="utf-8"
            )
            (wiki / "log.md").write_text(page("Log", "log"), encoding="utf-8")
            unsafe = page("Unsafe", "module").replace(
                "sources: []", "sources:\n  - ../outside.py"
            )
            (wiki / "unsafe.md").write_text(unsafe, encoding="utf-8")

            first = LINT.lint_wiki(wiki, root)
            second = LINT.lint_wiki(wiki, root)
            self.assertEqual(
                json.dumps(first, ensure_ascii=False, sort_keys=True),
                json.dumps(second, ensure_ascii=False, sort_keys=True),
            )
            invalid = next(
                item for item in first["findings"] if item["code"] == "invalid_source"
            )
            self.assertEqual(invalid["severity"], "critical")
            self.assertEqual(invalid["details"]["sources"], ["../outside.py"])

    def test_windows_drive_source_is_rejected_by_frontmatter_and_lint(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            wiki = root / "wiki"
            wiki.mkdir()
            drive_page = wiki / "drive.md"
            drive_page.write_text(
                page("Drive", "module").replace(
                    "sources: []", "sources:\n  - C:/outside.py"
                ),
                encoding="utf-8",
            )

            self.assertTrue(
                any(
                    "source must stay inside" in error
                    for error in VALIDATE.validate_page(drive_page, wiki)
                )
            )
            result = LINT.lint_wiki(wiki, root)
            invalid = next(
                item for item in result["findings"] if item["code"] == "invalid_source"
            )
            self.assertEqual(invalid["details"]["sources"], ["C:/outside.py"])

    def test_stale_source_has_stable_json_details(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            wiki = root / "wiki"
            wiki.mkdir()
            source = root / "service.py"
            source.write_text("VERSION = 1\n", encoding="utf-8")
            (wiki / "index.md").write_text(
                page("Index", "index", "[[service]]"), encoding="utf-8"
            )
            (wiki / "log.md").write_text(page("Log", "log"), encoding="utf-8")
            service_page = page("Service", "module").replace(
                "sources: []", "sources:\n  - service.py"
            )
            (wiki / "service.md").write_text(service_page, encoding="utf-8")
            for command in (
                ["git", "init", "-q"],
                ["git", "config", "user.email", "tests@example.invalid"],
                ["git", "config", "user.name", "Wiki Tests"],
                ["git", "add", "."],
                ["git", "commit", "-q", "-m", "baseline"],
            ):
                subprocess.run(command, cwd=root, check=True, capture_output=True)
            source.write_text("VERSION = 2\n", encoding="utf-8")

            result = LINT.lint_wiki(wiki, root)
            stale = next(
                item for item in result["findings"] if item["code"] == "stale_source"
            )
            self.assertEqual(stale["severity"], "warning")
            self.assertEqual(stale["page"], "service.md")
            self.assertEqual(stale["details"]["sources"], ["service.py"])

    def test_rebuild_index_check_is_read_only(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            wiki = Path(directory) / "wiki"
            (wiki / "modules").mkdir(parents=True)
            (wiki / "modules/orders.md").write_text(
                page("Orders", "module"), encoding="utf-8"
            )
            index = wiki / "index.md"
            index.write_text(
                page("Index", "index", "## Modules\n\n[[orders]]"),
                encoding="utf-8",
            )
            before = index.read_bytes()

            output = io.StringIO()
            with redirect_stdout(output):
                exit_code = REBUILD.main([str(wiki), "--check"])

            self.assertEqual(exit_code, 0, output.getvalue())
            self.assertEqual(index.read_bytes(), before)

    def test_rebuild_index_preserves_content_outside_managed_region(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            wiki = Path(directory) / "wiki"
            (wiki / "modules").mkdir(parents=True)
            (wiki / "modules/orders.md").write_text(
                page("Orders", "module"), encoding="utf-8"
            )
            index = wiki / "index.md"
            index.write_text(
                page(
                    "Index",
                    "index",
                    "Manual introduction.\n\n"
                    f"{REBUILD.MANAGED_START}\n\n## Modules\n\n_old_\n\n"
                    f"{REBUILD.MANAGED_END}\n\n## Team notes\n\nKeep me.",
                ),
                encoding="utf-8",
            )

            rebuilt = REBUILD.rebuild_index(wiki)

            self.assertIn("Manual introduction.", rebuilt)
            self.assertIn("## Team notes\n\nKeep me.", rebuilt)
            self.assertIn("[[orders]]", rebuilt)
            self.assertNotIn("_old_", rebuilt)

    def test_rebuild_index_check_detects_wrong_type_section_without_writing(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            wiki = Path(directory) / "wiki"
            (wiki / "modules").mkdir(parents=True)
            (wiki / "modules/orders.md").write_text(
                page("Orders", "module"), encoding="utf-8"
            )
            index = wiki / "index.md"
            index.write_text(
                page("Index", "index", "## Guides\n\n[[orders]]"),
                encoding="utf-8",
            )
            before = index.read_bytes()

            output = io.StringIO()
            with redirect_stdout(output):
                exit_code = REBUILD.main([str(wiki), "--check"])

            self.assertEqual(exit_code, 1)
            self.assertIn("Wrong section for orders", output.getvalue())
            self.assertEqual(index.read_bytes(), before)

    def test_rebuild_index_rejects_reparse_tree_before_writing(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            wiki = Path(directory).resolve() / "wiki"
            wiki.mkdir()
            index = wiki / "index.md"
            index.write_text(page("Index", "index"), encoding="utf-8")
            before = index.read_bytes()
            with mock.patch.object(
                REBUILD,
                "_is_reparse_point",
                side_effect=lambda path: path == index,
            ):
                output = io.StringIO()
                with redirect_stderr(output):
                    exit_code = REBUILD.main([str(wiki)])

            self.assertEqual(exit_code, 2)
            self.assertIn("symlink or reparse point", output.getvalue())
            self.assertEqual(index.read_bytes(), before)

    def test_check_stale_cli_handles_invalid_sources(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            wiki = root / "wiki"
            wiki.mkdir()
            (wiki / "unsafe.md").write_text(
                "---\ntitle: Unsafe\ntype: module\nsources:\n"
                "  - ../outside.py\nlast_updated: 2026-07-29\n"
                "tags: [module]\nstatus: active\n---\n",
                encoding="utf-8",
            )

            result = subprocess.run(
                [sys.executable, str(SCRIPTS / "check-stale.py"), str(wiki), str(root)],
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                check=False,
            )

            self.assertEqual(result.returncode, 1)
            self.assertIn("invalid:", result.stdout)
            self.assertNotIn("Traceback", result.stderr)


if __name__ == "__main__":
    unittest.main()
