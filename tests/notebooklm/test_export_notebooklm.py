from __future__ import annotations

import contextlib
import hashlib
import importlib.util
import io
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest import mock


REPO_ROOT = Path(__file__).parents[2]
sys.path.insert(0, str(REPO_ROOT))
from tests.filesystem_fixtures import create_directory_reparse_point

SCRIPT = REPO_ROOT / ".agents" / "skills" / "codebase-wiki" / "scripts" / "export-notebooklm.py"


def load_exporter():
    scripts = str(SCRIPT.parent)
    import sys

    if scripts not in sys.path:
        sys.path.insert(0, scripts)
    spec = importlib.util.spec_from_file_location("export_notebooklm_under_test", SCRIPT)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def load_canonical_exporter():
    load_exporter()
    return sys.modules["notebooklm_exporter"]


def write_fixture(root: Path) -> None:
    (root / "wiki").mkdir(parents=True)
    (root / "src").mkdir()
    (root / "wiki/index.md").write_text(
        """---
title: Wiki Index
type: index
sources: []
last_updated: 2026-08-17
tags: [index]
status: active
---

# Wiki Index

[[overview]]
[[functional-requirement-catalog]]
[[business-process-catalog]]
[[business-rule-catalog]]
[[business-glossary]]
[[business-knowledge-gaps]]
[[codebase-functional-coverage]]
[[greeting-requirement]]
[[greeting]]
[[greeting-format]]
""",
        encoding="utf-8",
    )
    (root / "wiki/overview.md").write_text(
        """---
title: Project Overview
type: overview
notebooklm_group: business-core
notebooklm_role: business
notebooklm_terms: [greeting, customer]
sources:
  - src/service.py
last_updated: 2026-08-17
tags: [overview]
status: active
---

# Project Overview

The service returns a greeting.
""",
        encoding="utf-8",
    )
    (root / "src/service.py").write_text(
        "def greet(name: str) -> str:\n    return f\"hello {name}\"\n",
        encoding="utf-8",
    )
    (root / "wiki/log.md").write_text(
        """---
title: Wiki Activity Log
type: log
sources: []
last_updated: 2026-08-17
tags: [log]
status: active
---

# Activity Log
""",
        encoding="utf-8",
    )
    required = {
        "synthesis/functional-requirement-catalog.md": (
            "Functional Requirement Catalog",
            "functional-requirements",
            "[[greeting-requirement]] [[greeting]]",
        ),
        "synthesis/business-process-catalog.md": (
            "Business Process Catalog",
            "business-process-catalog",
            "[[greeting]]",
        ),
        "synthesis/business-rule-catalog.md": (
            "Business Rule Catalog",
            "business-rule-catalog",
            "[[greeting-format]] [[greeting]]",
        ),
        "synthesis/business-glossary.md": (
            "Business Glossary",
            "business-glossary",
            "Greeting means the customer-facing salutation.",
        ),
        "synthesis/business-knowledge-gaps.md": (
            "Business Knowledge Gaps",
            "business-knowledge-gaps",
            "No registered gaps.",
        ),
    }
    for relative, (title, tag, body) in required.items():
        path = root / "wiki" / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(
            "---\n"
            f"title: {title}\n"
            "type: synthesis\n"
            "notebooklm_group: business-core\n"
            "notebooklm_role: business\n"
            f"notebooklm_terms: [{tag}, greeting]\n"
            "sources: []\n"
            "derived_from: [\"[[overview]]\"]\n"
            "last_updated: 2026-08-17\n"
            f"tags: [synthesis, {tag}]\n"
            "status: active\n"
            "---\n\n"
            f"# {title}\n\n{body}\n\n[[overview]]\n",
            encoding="utf-8",
        )
    (root / "wiki/requirements").mkdir()
    (root / "wiki/requirements/greeting-requirement.md").write_text(
        """---
title: Customer Greeting Requirement
type: business-requirement
summary: The system returns a greeting for a named customer.
requirement_id: fr-customer-greeting
capability_id: cap-customer-greeting
applies_to: ["[[greeting]]"]
evidence_state: implementation-observed
notebooklm_group: business-greeting
notebooklm_role: business
notebooklm_terms: [greeting, customer, acceptance]
sources: [src/service.py]
derived_from: ["[[overview]]", "[[greeting]]"]
last_updated: 2026-08-17
tags: [business-requirement]
status: active
---

# Customer Greeting Requirement

<!-- codebase-wiki:managed:start -->
The system returns a greeting for a named customer.

## 驗收條件

- `AC-GREETING-001`: Given a name, when greeting is requested, then hello and the name are returned.
<!-- codebase-wiki:managed:end -->

<!-- codebase-wiki:user-notes:start -->
## BA Notes
<!-- codebase-wiki:user-notes:end -->
""",
        encoding="utf-8",
    )
    (root / "wiki/processes").mkdir()
    (root / "wiki/processes/greeting.md").write_text(
        """---
title: Customer Greeting
type: business-process
summary: The service returns a greeting to a customer.
process_id: bp-customer-greeting
actors: [customer]
coverage_status: covered
notebooklm_group: business-greeting
notebooklm_role: business
notebooklm_terms: [greeting, customer, salutation]
sources: [src/service.py]
derived_from: ["[[overview]]"]
last_updated: 2026-08-17
tags: [business-process]
status: active
---

# Customer Greeting

The customer requests and receives a greeting. Evidence state: implementation-observed.
""",
        encoding="utf-8",
    )
    (root / "wiki/rules").mkdir()
    (root / "wiki/rules/greeting-format.md").write_text(
        """---
title: Greeting Format
type: business-rule
summary: A greeting starts with hello and includes the supplied name.
rule_id: br-greeting-format
applies_to: ["[[greeting]]"]
evidence_state: implementation-observed
notebooklm_group: business-greeting
notebooklm_role: business
notebooklm_terms: [hello, name, greeting format]
sources: [src/service.py]
derived_from: ["[[greeting]]"]
last_updated: 2026-08-17
tags: [business-rule]
status: active
---

# Greeting Format

The observed implementation returns hello followed by the supplied name.
""",
        encoding="utf-8",
    )
    (root / "wiki/synthesis/codebase-functional-coverage.md").write_text(
        """---
title: Codebase Functional Coverage
type: synthesis
summary: Local-only complete disposition ledger.
notebooklm_group: local-governance
notebooklm_role: exclude
sources: []
derived_from: ["[[functional-requirement-catalog]]"]
last_updated: 2026-08-17
tags: [synthesis, coverage]
status: active
---

# Codebase Functional Coverage

| Path or prefix | Disposition | Functional requirements |
| --- | --- | --- |
| `src/` | functional-evidence | [[greeting-requirement]] |
| `tests/` | functional-evidence | [[greeting-requirement]] |
| `docs/` | supporting-technical | [[greeting-requirement]] |
| `business/` | functional-evidence | [[greeting-requirement]] |
| `notebooklm.toml` | supporting-technical | [[greeting-requirement]] |
| `README.md` | supporting-technical | [[greeting-requirement]] |
""",
        encoding="utf-8",
    )
    (root / "wiki/synthesis/cap-customer-greeting-ba.md").write_text(
        """---
title: Customer Greeting BA
type: synthesis
summary: 依目前程式碼整理客戶問候功能。
standards_profile: codebase-business-analysis-v1
coverage_status: covered
capability_id: cap-customer-greeting
notebooklm_document: ba
notebooklm_group: business-greeting
notebooklm_role: business
notebooklm_terms: [客戶問候, customer, greeting]
sources: [src/service.py]
source_locators: ["src/service.py:1"]
derived_from: ["[[greeting-requirement]]", "[[cap-customer-greeting-sa]]"]
last_updated: 2026-08-17
tags: [synthesis, business-analysis, codebase-as-is, notebooklm]
status: active
---

# Customer Greeting BA

客戶提供名稱時觸發問候，回傳 `hello` 與名稱。Codebase 未提供其他業務政策證據。

## 對應 SA

[[cap-customer-greeting-sa]]
""",
        encoding="utf-8",
    )
    (root / "wiki/synthesis/cap-customer-greeting-sa.md").write_text(
        """---
title: Customer Greeting SA
type: synthesis
summary: 依目前程式碼整理客戶問候系統行為。
standards_profile: codebase-system-analysis-v1
coverage_status: covered
capability_id: cap-customer-greeting
notebooklm_document: sa
notebooklm_group: business-greeting
notebooklm_role: analysis
notebooklm_terms: [客戶問候, greet, string]
sources: [src/service.py]
source_locators: ["src/service.py:1"]
derived_from: ["[[greeting-requirement]]", "[[cap-customer-greeting-ba]]"]
last_updated: 2026-08-17
tags: [synthesis, system-analysis, codebase-as-is, notebooklm]
status: active
---

# Customer Greeting SA

`greet(name)` 接收 `str` 並回傳 `str`。Codebase 未提供持久狀態或錯誤處理政策證據。

## 對應 BA

[[cap-customer-greeting-ba]]
""",
        encoding="utf-8",
    )
    add_index_links(root, "cap-customer-greeting-ba", "cap-customer-greeting-sa")
    sync_analyzed_discovery(root)


def sync_analyzed_discovery(root: Path, output: Path | None = None) -> None:
    """Model completed analysis in legacy exporter fixtures without weakening production."""

    try:
        module = load_canonical_exporter()
        settings = module.load_settings(root)
        if output is not None:
            settings = module.apply_output_override(root, settings, output)
        pages, _, _ = module.collect_wiki_pages(root)
        scan = module.scan_project(root, settings, pages)
        if module.coverage_summary(scan)["status"] != "complete":
            return
        _, discovery_id = module._discovery_identity(root, settings, scan)
    except (OSError, ValueError):
        return
    ledger = root / "wiki/synthesis/codebase-functional-coverage.md"
    text = ledger.read_text(encoding="utf-8")
    text = module.ANALYZED_DISCOVERY_PATTERN.sub("", text).rstrip()
    ledger.write_text(
        text + f"\n\nAnalyzed discovery ID: `{discovery_id}`\n", encoding="utf-8"
    )


def add_index_links(root: Path, *stems: str) -> None:
    index = root / "wiki/index.md"
    index.write_text(
        index.read_text(encoding="utf-8").rstrip()
        + "\n"
        + "\n".join(f"[[{stem}]]" for stem in stems)
        + "\n",
        encoding="utf-8",
    )


def add_coverage_rows(root: Path, *rows: str) -> None:
    ledger = root / "wiki/synthesis/codebase-functional-coverage.md"
    ledger.write_text(
        ledger.read_text(encoding="utf-8").rstrip()
        + "\n"
        + "\n".join(rows)
        + "\n",
        encoding="utf-8",
    )


class NotebookLMExporterTests(unittest.TestCase):
    def test_unsupported_documents_do_not_block_a_complete_pack(self) -> None:
        module = load_canonical_exporter()
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory).resolve()
            write_fixture(root)
            paths = {"header.PDF": b"%PDF-1.7\n%\xe2\xe3\xcf\xd3\n%%EOF", "plain.pdf": b"%PDF-1.4",
                     "nul.pdf": b"\x00bad", "sales.doc": b"\xff", "report.docx": b"PK\xff",
                     "table.XLS": b"\xd0\xcf", "table.xlsx": b"PK\x00"}
            for name, data in paths.items():
                (root / name).write_bytes(data)
            (root / "notebooklm.toml").write_text('business_source_paths = ["header.PDF"]\n', encoding="utf-8")
            settings = module.load_settings(root)
            self.assertEqual(("header.PDF",), settings.business_source_paths)
            with mock.patch.object(Path, "open", autospec=True, side_effect=self.no_document_reads(paths)):
                scan = module.scan_project(root, settings, module.collect_wiki_pages(root)[0])
                for name in paths:
                    skipped = []
                    self.assertEqual([], module.expand_path(name, root, settings, skipped))
                    self.assertEqual("binary_or_unsupported_encoding", skipped[0]["reason"])
            self.assertFalse(scan["read_issues"])
            self.assertEqual(sorted(paths), sorted(x["path"] for x in scan["excluded"] if x["path"] in paths))
            # A config file is itself evidence. Remove it before using the unchanged fixture ledger.
            (root / "notebooklm.toml").unlink()
            sync_analyzed_discovery(root)
            _, report = self.run_preflight(module, root, sync=False)
            self.assertTrue(report["ready_to_export"], report["warnings"])
            self.assertTrue(any("header.PDF" in warning for warning in report["warnings"]))
            self.assertEqual(0, self.apply_ids(module, root, report)[0])
            folder = root / "data.pdf"
            folder.mkdir()
            (folder / "broken.py").write_bytes(b"\xff")
            _, report = self.run_preflight(module, root, sync=False)
            self.assertIn("data.pdf/broken.py", [row["path"] for row in report["coverage"]["read_issues"]])

    @staticmethod
    def no_document_reads(paths):
        original = Path.open

        def checked(path, *args, **kwargs):
            if path.name in paths:
                raise AssertionError(f"unsupported document opened: {path.name}")
            return original(path, *args, **kwargs)

        return checked

    def apply_ids(self, module, root, ids):
        stdout = io.StringIO()
        with contextlib.redirect_stdout(stdout):
            code = module.main(["--root", str(root), "--apply", "--discovery-id", ids["discovery_id"],
                                "--preflight-id", ids["preflight_id"], "--format", "json"])
        return code, json.loads(stdout.getvalue())

    def test_preflight_does_not_reopen_documents_for_wiki_digests(self):
        module = load_canonical_exporter()
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory).resolve()
            write_fixture(root)
            overview = root / "wiki/overview.md"
            sha = hashlib.sha256((root / "src/service.py").read_bytes()).hexdigest()
            digest = hashlib.sha256(b"src/service.py\0" + sha.encode("ascii") + b"\n").hexdigest()
            overview.write_text(overview.read_text(encoding="utf-8").replace(
                "  - src/service.py\n", f"  - src/\n  - direct.PDF\nsource_digest: sha256:{digest}\n"), encoding="utf-8")
            (root / "src/nested.xlsx").write_bytes(b"PK\xff")
            (root / "direct.PDF").write_bytes(b"%PDF\xfe")
            sync_analyzed_discovery(root)
            with mock.patch.object(Path, "open", autospec=True,
                                   side_effect=self.no_document_reads({"direct.PDF", "nested.xlsx"})):
                _, report = self.run_preflight(module, root, sync=False)
                self.assertTrue(report["ready_to_export"], report["warnings"])
                self.assertEqual(0, self.apply_ids(module, root, report)[0])
                overview.write_text(overview.read_text(encoding="utf-8").replace(digest, "0" * 64), encoding="utf-8")
                _, report = self.run_preflight(module, root, sync=False)
                self.assertFalse(report["ready_to_export"])
                self.assertTrue(any(x["code"] == "stale_source" for x in report["required_document_issues"]))

    def test_raw_preflight_does_not_refresh_stale_ids(self) -> None:
        module = load_canonical_exporter()
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory).resolve()
            write_fixture(root)
            output = root / ".notebooklm"
            self.assertEqual(0, self.run_export(module, root, output)[0])
            before = {p: p.read_bytes() for p in output.rglob("*") if p.is_file()}
            ledger = root / module.COVERAGE_LEDGER_PATH
            prior = ledger.read_bytes()
            _, fresh = self.run_preflight(module, root, sync=False)
            self.assertTrue(fresh["ready_to_export"])
            ledger.write_bytes(prior + b"\n")
            code, error = self.apply_ids(module, root, fresh)
            self.assertEqual(2, code)
            self.assertIn("preflight_id", error["error"])
            ledger.write_bytes(prior)
            (root / "notes.pdf").write_bytes(b"%PDF-1.7\n%\xfe")
            _, report = self.run_preflight(module, root, sync=False)
            self.assertEqual(prior, ledger.read_bytes())
            self.assertNotEqual(fresh["discovery_id"], report["discovery_id"])
            self.assertFalse(report["ready_to_export"])
            code, error = self.apply_ids(module, root, fresh)
            self.assertEqual(2, code)
            self.assertIn("discovery_id", error["error"])
            self.assertEqual(before, {p: p.read_bytes() for p in output.rglob("*") if p.is_file()})

    def test_unreadable_source_under_linked_temp_parent(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            parent = Path(tmp).resolve()
            actual = parent / "actual"
            actual.mkdir()
            alias = parent / "alias"
            create_directory_reparse_point(alias, actual)
            self.exercise_unreadable_source(alias)

    def test_unreadable_source_blocks_even_if_discovery_matches(self) -> None:
        self.exercise_unreadable_source(None)

    def exercise_unreadable_source(self, parent) -> None:
        module = load_canonical_exporter()
        with tempfile.TemporaryDirectory(dir=parent) as directory:
            root = Path(directory).resolve()
            write_fixture(root)
            output = root / ".notebooklm"
            self.assertEqual(0, self.run_export(module, root, output)[0])
            before = {p: p.read_bytes() for p in output.rglob("*") if p.is_file()}
            (root / "broken.py").write_bytes(b"\xffbad")
            settings = module.load_settings(root)
            scan = module.scan_project(root, settings, module.collect_wiki_pages(root)[0])
            discovery = module._discovery_identity(root, settings, scan)[1]
            ledger = root / module.COVERAGE_LEDGER_PATH
            text = module.ANALYZED_DISCOVERY_PATTERN.sub("", ledger.read_text(encoding="utf-8"))
            ledger.write_text(text.rstrip() + f"\n\nAnalyzed discovery ID: `{discovery}`\n", encoding="utf-8")
            _, preview = self.run_preflight(module, root, sync=False)
            self.assertTrue(preview["capability_coverage"]["discovery_id_matches"])
            self.assertFalse(preview["ready_to_export"])
            self.assertEqual("partial", preview["coverage"]["status"])
            self.assertEqual("broken.py", preview["coverage"]["read_issues"][0]["path"])
            self.assertEqual(2, self.apply_ids(module, root, preview)[0])
            self.assertEqual(before, {p: p.read_bytes() for p in output.rglob("*") if p.is_file()})

    def test_compatibility_wrapper_matches_canonical_cli(self) -> None:
        canonical = SCRIPT.with_name("notebooklm_exporter.py")
        wrapper_result = subprocess.run(
            [sys.executable, str(SCRIPT), "--help"],
            check=False,
            capture_output=True,
            text=True,
            encoding="utf-8",
        )
        canonical_result = subprocess.run(
            [sys.executable, str(canonical), "--help"],
            check=False,
            capture_output=True,
            text=True,
            encoding="utf-8",
        )
        self.assertEqual(wrapper_result.returncode, canonical_result.returncode)
        self.assertEqual(wrapper_result.stdout, canonical_result.stdout)

    def test_text_preview_exposes_both_confirmation_ids(self) -> None:
        module = load_canonical_exporter()
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            write_fixture(root)
            _, preview = self.run_preflight(module, root)
            with contextlib.redirect_stdout(io.StringIO()) as output:
                self.assertEqual(0, module.main(["--root", str(root), "--preflight"]))
            self.assertIn("Discovery ID: " + preview["discovery_id"], output.getvalue())
            self.assertIn("Preflight ID: " + preview["preflight_id"], output.getvalue())

    def test_estimate_words_adds_han_and_non_han_tokens(self) -> None:
        module = load_canonical_exporter()

        mixed = "中文NotebookLM\n"
        legacy_estimate = max(
            len(mixed.split()), len(module.CJK_PATTERN.findall(mixed))
        )

        self.assertEqual(module.estimate_words(mixed), 3)
        self.assertEqual(module.estimate_words("中文"), 2)
        self.assertEqual(module.estimate_words("def greet(name: str) -> str:"), 5)
        self.assertGreater(module.estimate_words(mixed), legacy_estimate)

    def test_mixed_content_is_split_using_additive_word_model(self) -> None:
        module = load_canonical_exporter()
        text = "中文NotebookLM\n"

        chunks = module.split_text(text, max_bytes=1024, max_words=2)

        self.assertEqual(len(chunks), 2)
        self.assertEqual("".join(chunks), text)
        self.assertTrue(all(module.estimate_words(chunk) <= 2 for chunk in chunks))

    def test_preflight_exposes_ba_sa_functional_contract(self) -> None:
        module = load_exporter()
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            write_fixture(root)

            code, result = self.run_preflight(module, root)

            self.assertEqual(code, 0)
            self.assertEqual(result["preflight_schema_version"], 6)
            self.assertEqual(
                result["retrieval"],
                {
                    "contract": "codebase-ba-sa-retrieval-v1",
                    "audience": "business-and-system-analyst",
                    "knowledge_contract": "codebase-ba-sa-v1",
                    "router_source": "query-index",
                    "navigation_source": "project-map",
                    "shared_context_source": "shared-business-context",
                    "max_primary_source_groups": 5,
                    "instructions_location": "README.md",
                    "document_roles": ["ba", "sa"],
                },
            )

    def test_business_source_paths_override_test_scope_and_are_mandatory(self) -> None:
        module = load_exporter()
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            write_fixture(root)
            acceptance = root / "tests/acceptance/greeting.feature"
            acceptance.parent.mkdir(parents=True)
            acceptance.write_text(
                "Feature: Customer greeting\n  Scenario: Greet a named customer\n",
                encoding="utf-8",
            )
            (root / "notebooklm.toml").write_text(
                'business_source_paths = ["tests/acceptance/greeting.feature"]\n'
                'content_mode = "ba_sa"\n',
                encoding="utf-8",
            )

            preflight_code, preflight = self.run_preflight(module, root)
            self.assertEqual(preflight_code, 0)
            self.assertTrue(preflight["ready_to_export"])
            self.assertEqual(preflight["inventory"]["business_source_count"], 1)
            included = {
                item["path"]: item["category"]
                for item in preflight["inventory"]["included"]
            }
            self.assertEqual(
                included["tests/acceptance/greeting.feature"],
                "business_documentation",
            )

            code, result = self.run_export(module, root, root / ".notebooklm")
            self.assertEqual(code, 0)
            kinds = {item["kind"] for item in result["manifest"]["sources"]}
            self.assertEqual(
                kinds,
                {
                    "router",
                    "navigation",
                    "shared_business_context",
                    "capability_documentation",
                },
            )
            self.assertNotIn("technical_traceability", kinds)
            self.assertFalse(result["manifest"]["source_policy"]["raw_source_content_included"])

    def test_legacy_raw_evidence_settings_are_rejected(self) -> None:
        module = load_exporter()
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            write_fixture(root)
            config = root / "notebooklm.toml"
            config.write_text("include_evidence = false\n", encoding="utf-8")

            code, result = self.run_preflight(module, root)
            self.assertEqual(code, 2)
            self.assertIn("no longer accepts include_evidence", result["error"])

            config.write_text(
                "include_traceability = true\ninclude_evidence = false\n",
                encoding="utf-8",
            )
            conflict_code, conflict = self.run_preflight(module, root)
            self.assertEqual(conflict_code, 2)
            self.assertIn("no longer accepts", conflict["error"])

    def test_business_contract_dangling_rule_keeps_preflight_not_ready(self) -> None:
        module = load_exporter()
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            write_fixture(root)
            rule = root / "wiki/rules/greeting-format.md"
            rule.write_text(
                rule.read_text(encoding="utf-8").replace(
                    'applies_to: ["[[greeting]]"]',
                    'applies_to: ["[[missing-process]]"]',
                ),
                encoding="utf-8",
            )

            code, result = self.run_preflight(module, root)
            self.assertEqual(code, 0)
            self.assertFalse(result["ready_to_export"])
            self.assertTrue(
                any(
                    "dangling applies_to" in item
                    for item in result["business_coverage"]["structural_issues"]
                )
            )

    def test_coverage_ledger_gap_and_dangling_requirement_block_export(self) -> None:
        module = load_exporter()
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            write_fixture(root)
            add_coverage_rows(
                root,
                "| `src/service.py` | analysis-gap | [[missing-requirement]] |",
            )

            code, result = self.run_preflight(module, root)

            self.assertEqual(code, 0)
            self.assertFalse(result["ready_to_export"])
            self.assertEqual(result["coverage"]["analysis_gap_paths"], ["src/service.py"])
            self.assertTrue(
                any(
                    "dangling requirement link" in issue
                    for issue in result["coverage"]["ledger_issues"]
                )
            )

    def test_dlp_masks_analysis_findings_without_secret_values(self) -> None:
        module = load_exporter()
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            write_fixture(root)
            config = root / "src/config.py"
            api_key = "AIza" + "A" * 35
            config.write_text(
                "API_KEY = %r\n"
                "password = 'p@ssword123!'\n"
                "credit_card = '4111 1111 1111 1111'\n"
                "bank_account = '123456789012'\n"
                "PRIVATE_KEY = '''-----BEGIN PRIVATE KEY-----\n"
                "example-key-material\n"
                "-----END PRIVATE KEY-----'''\n" % api_key,
                encoding="utf-8",
            )
            overview = root / "wiki/overview.md"
            overview.write_text(
                overview.read_text(encoding="utf-8").replace(
                    "  - src/service.py\n", "  - src/service.py\n  - src/config.py\n"
                ),
                encoding="utf-8",
            )

            code, result = self.run_preflight(module, root)

            self.assertEqual(code, 0)
            self.assertTrue(result["ready_to_export"])
            analysis = result["dlp"]["analysis"]
            self.assertEqual(analysis["status"], "passed_with_masking")
            self.assertEqual(analysis["masked_count"], 5)
            self.assertEqual(
                {item["rule"] for item in analysis["findings"]},
                {
                    "CREDIT_CARD_NUMBER",
                    "FINANCIAL_ACCOUNT_NUMBER",
                    "GCP_CREDENTIALS",
                    "GCP_API_KEY",
                    "PASSWORD",
                },
            )
            report = json.dumps(result, ensure_ascii=False)
            for secret in (
                api_key,
                "p@ssword123!",
                "4111 1111 1111 1111",
                "123456789012",
                "example-key-material",
            ):
                self.assertNotIn(secret, report)

    def test_dlp_masking_allows_ba_only_pack_without_raw_secret(self) -> None:
        module = load_exporter()
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            write_fixture(root)
            output = root / ".notebooklm"
            first_code, _ = self.run_export(module, root, output)
            self.assertEqual(first_code, 0)
            source = root / "src/service.py"
            source.write_text("password = 'p@ssword123!'\n", encoding="utf-8")
            code, result = self.run_export(module, root, output)

            self.assertEqual(code, 0)
            self.assertEqual(
                result["manifest"]["dlp"]["analysis"]["status"],
                "passed_with_masking",
            )
            self.assertNotIn("p@ssword123!", json.dumps(result, ensure_ascii=False))
            exported = "\n".join(
                path.read_text(encoding="utf-8")
                for path in (output / "sources").glob("*.md")
            )
            self.assertNotIn("p@ssword123!", exported)

    def test_dlp_allowlist_is_rejected_in_ba_only_mode(self) -> None:
        module = load_exporter()
        canonical = sys.modules["notebooklm_exporter"]
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            write_fixture(root)
            config = root / "src/config.py"
            api_key = "AIza" + "B" * 35
            config.write_text(f"API_KEY = {api_key!r}\n", encoding="utf-8")
            overview = root / "wiki/overview.md"
            overview.write_text(
                overview.read_text(encoding="utf-8").replace(
                    "  - src/service.py\n", "  - src/service.py\n  - src/config.py\n"
                ),
                encoding="utf-8",
            )
            fingerprint = canonical._dlp_fingerprint("GCP_API_KEY", api_key)
            (root / "notebooklm.toml").write_text(
                "dlp_allowlist = [\n"
                "  { path = \"src/config.py\", rule = \"GCP_API_KEY\", "
                f"fingerprint = \"{fingerprint}\" }}\n]\n",
                encoding="utf-8",
            )

            code, result = self.run_preflight(module, root)

            self.assertEqual(code, 2)
            self.assertIn("no longer accepts dlp_allowlist", result["error"])

    def test_capability_renderer_preserves_notes_and_identifiers_but_removes_local_only(self) -> None:
        module = load_exporter()
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            write_fixture(root)
            capability_ba = root / "wiki/synthesis/cap-customer-greeting-ba.md"
            capability_ba.write_text(
                capability_ba.read_text(encoding="utf-8")
                + """

<!-- codebase-wiki:user-notes:start -->
BA note must remain.
<!-- codebase-wiki:user-notes:end -->

Local link: [implementation](src/service.py) and `src/service.py`.

```python
def raw_implementation():
    return True
```

<!-- notebooklm:local-only:start -->
password = 'local-secret-value'
Evidence path: `src/service.py`
<!-- notebooklm:local-only:end -->
""",
                encoding="utf-8",
            )

            code, result = self.run_export(module, root, root / ".notebooklm")

            self.assertEqual(code, 0)
            exported = "\n".join(
                path.read_text(encoding="utf-8")
                for path in (root / ".notebooklm/sources").glob("*.md")
            )
            self.assertIn("BA note must remain.", exported)
            self.assertIn("src/service.py:1", exported)
            self.assertIn("raw_implementation", exported)
            self.assertNotIn("local-secret-value", exported)
            self.assertNotIn("notebooklm_role:", exported)
            self.assertEqual(
                result["manifest"]["dlp"]["documents"]["status"],
                "passed",
            )

    def test_standalone_ba_sa_and_sd_are_not_schema_v6_upload_candidates(self) -> None:
        module = load_exporter()
        canonical = load_canonical_exporter()
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            write_fixture(root)
            synthesis = root / "wiki/synthesis"
            documents = {
                "business-analysis.md": (
                    "Business Analysis",
                    "business-analysis-aligned-v1",
                    "business-core",
                    "business",
                    "BA_WORKFLOW_VISIBLE_9F1",
                ),
                "system-analysis.md": (
                    "System Analysis",
                    "system-analysis-aligned-v1",
                    "system-analysis",
                    "traceability",
                    "SA_TRACEABILITY_HIDDEN_9F1",
                ),
                "system-design.md": (
                    "System Design",
                    "system-design-aligned-v1",
                    "system-design",
                    "traceability",
                    "SD_TRACEABILITY_HIDDEN_9F1",
                ),
            }
            for filename, (title, profile, group, role, token) in documents.items():
                (synthesis / filename).write_text(
                    "---\n"
                    f"title: {title}\n"
                    "type: synthesis\n"
                    f"standards_profile: {profile}\n"
                    "coverage_status: partial\n"
                    f"notebooklm_group: {group}\n"
                    f"notebooklm_role: {role}\n"
                    + ("notebooklm_terms: [business analysis, requirements]\n" if role == "business" else "")
                    + "sources: []\n"
                    "derived_from: [\"[[overview]]\"]\n"
                    "last_updated: 2026-09-04\n"
                    f"tags: [synthesis, {filename.removesuffix('.md')}]\n"
                    "status: active\n"
                    "---\n\n"
                    f"# {title}\n\n{token}\n\n"
                    "<!-- notebooklm:local-only:start -->\n"
                    f"LOCAL_ONLY_HIDDEN_{filename}\n"
                    "<!-- notebooklm:local-only:end -->\n",
                    encoding="utf-8",
                )
            add_index_links(root, "business-analysis", "system-analysis", "system-design")

            code, result = self.run_export(module, root, root / ".notebooklm")

            self.assertEqual(code, 0)
            self.assertEqual(result["manifest"]["schema_version"], 6)
            self.assertEqual(
                canonical.REQUIRED_BA_DOCUMENTS,
                (
                    "wiki/overview.md",
                    "wiki/synthesis/functional-requirement-catalog.md",
                    "wiki/synthesis/business-process-catalog.md",
                    "wiki/synthesis/business-rule-catalog.md",
                    "wiki/synthesis/business-glossary.md",
                    "wiki/synthesis/business-knowledge-gaps.md",
                ),
            )
            exported = "\n".join(
                path.read_text(encoding="utf-8")
                for path in (root / ".notebooklm/sources").glob("*.md")
            )
            self.assertNotIn("BA_WORKFLOW_VISIBLE_9F1", exported)
            self.assertNotIn("SA_TRACEABILITY_HIDDEN_9F1", exported)
            self.assertNotIn("SD_TRACEABILITY_HIDDEN_9F1", exported)
            self.assertNotIn("LOCAL_ONLY_HIDDEN_", exported)

            (synthesis / "business-analysis.md").unlink()
            index = root / "wiki/index.md"
            index.write_text(
                index.read_text(encoding="utf-8").replace(
                    "[[business-analysis]]\n", ""
                ),
                encoding="utf-8",
            )
            preflight_code, without_standalone_ba = self.run_preflight(module, root)
            self.assertEqual(preflight_code, 0)
            self.assertTrue(without_standalone_ba["ready_to_export"])
            self.assertEqual(without_standalone_ba["preflight_schema_version"], 6)

    def test_preflight_pack_plan_matches_committed_source_hashes(self) -> None:
        module = load_exporter()
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            write_fixture(root)
            preflight_code, preflight = self.run_preflight(module, root)
            self.assertEqual(preflight_code, 0)
            self.assertEqual(preflight["pack_plan"]["status"], "ready")

            code, result = self.run_export(module, root, root / ".notebooklm")

            self.assertEqual(code, 0)
            expected = {
                item["logical_source_id"]: (
                    item["file"],
                    item["byte_count"],
                    item["estimated_words"],
                    item["output_sha256"],
                )
                for item in preflight["pack_plan"]["sources"]
            }
            actual = {
                item["logical_source_id"]: (
                    item["file"],
                    item["byte_count"],
                    item["estimated_words"],
                    item["output_sha256"],
                )
                for item in result["manifest"]["sources"]
            }
            self.assertEqual(actual, expected)

    def run_export(self, module, root: Path, output: Path) -> tuple[int, dict[str, object]]:
        preflight_code, preflight = self.run_preflight(module, root, output)
        if preflight_code != 0:
            return preflight_code, preflight
        stdout = io.StringIO()
        relative_output = output.relative_to(root).as_posix()
        with contextlib.redirect_stdout(stdout):
            code = module.main(
                [
                    "--root",
                    str(root),
                    "--apply",
                    "--discovery-id",
                    str(preflight["discovery_id"]),
                    "--preflight-id",
                    str(preflight["preflight_id"]),
                    "--output",
                    relative_output,
                    "--format",
                    "json",
                ]
            )
        return code, json.loads(stdout.getvalue())

    def run_preflight(
        self, module, root: Path, output: Path | None = None, *, sync: bool = True
    ) -> tuple[int, dict[str, object]]:
        if sync:
            sync_analyzed_discovery(root, output)
        arguments = ["--root", str(root), "--preflight", "--format", "json"]
        if output is not None:
            arguments[2:2] = ["--output", output.relative_to(root).as_posix()]
        stdout = io.StringIO()
        with contextlib.redirect_stdout(stdout):
            code = module.main(arguments)
        return code, json.loads(stdout.getvalue())

    def test_first_and_second_runs_produce_incremental_actions(self) -> None:
        module = load_exporter()
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            write_fixture(root)
            output = root / ".notebooklm"

            first_code, first = self.run_export(module, root, output)
            self.assertEqual(first_code, 0)
            self.assertEqual(first["source_count"], 4)
            self.assertEqual(
                first["manifest"]["limits"]["word_count_model"],
                "han_characters_plus_non_han_tokens",
            )
            self.assertEqual(first["manifest"]["dlp"]["payload"]["status"], "passed")
            self.assertEqual(len(first["actions"]["added"]), 4)
            self.assertTrue((output / "manifest.json").is_file())
            self.assertTrue((output / "sources/project-map.md").is_file())
            self.assertTrue((output / "sources/query-index.md").is_file())
            query_index = (output / "sources/query-index.md").read_text(encoding="utf-8")
            self.assertIn("回答契約", query_index)
            self.assertIn("cap-customer-greeting", query_index)
            self.assertIn("BA document", query_index)
            self.assertIn("SA document", query_index)
            self.assertEqual(
                first["manifest"]["retrieval"]["contract"],
                "codebase-ba-sa-retrieval-v1",
            )
            readme = (output / "README.md").read_text(encoding="utf-8")
            self.assertIn("NotebookLM Custom instructions", readme)
            self.assertIn("Codebase 未提供證據", readme)

            second_code, second = self.run_export(module, root, output)
            self.assertEqual(second_code, 0)
            self.assertEqual(len(second["actions"]["added"]), 0)
            self.assertEqual(len(second["actions"]["changed"]), 0)
            self.assertEqual(len(second["actions"]["deleted"]), 0)
            self.assertEqual(len(second["actions"]["unchanged"]), 4)

            (root / "src/service.py").write_text(
                "def greet(name: str) -> str:\n    return f\"welcome {name}\"\n",
                encoding="utf-8",
            )
            capability_ba = root / "wiki/synthesis/cap-customer-greeting-ba.md"
            capability_ba.write_text(
                capability_ba.read_text(encoding="utf-8")
                + "\nThe observed greeting now says welcome.\n",
                encoding="utf-8",
            )
            changed_code, changed = self.run_export(module, root, output)
            self.assertEqual(changed_code, 0)
            self.assertEqual(
                [item["logical_source_id"] for item in changed["actions"]["changed"]],
                ["capability:cap-customer-greeting"],
            )
            self.assertEqual(len(changed["actions"]["unchanged"]), 3)

    def test_add_and_delete_page_updates_project_map_and_source_plan(self) -> None:
        module = load_exporter()
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            write_fixture(root)
            output = root / ".notebooklm"
            self.run_export(module, root, output)

            new_page = root / "wiki/guides/usage.md"
            new_page.parent.mkdir()
            new_page.write_text(
                """---
title: Usage
type: guide
notebooklm_group: project-guides
notebooklm_role: business
notebooklm_terms: [usage]
sources: []
last_updated: 2026-08-17
tags: [guide]
status: active
---

# Usage

Call the service.
""",
                encoding="utf-8",
            )
            add_index_links(root, "usage")
            added_code, added = self.run_export(module, root, output)
            self.assertEqual(added_code, 0)
            added_ids = {item["logical_source_id"] for item in added["actions"]["added"]}
            changed_ids = {item["logical_source_id"] for item in added["actions"]["changed"]}
            self.assertEqual(added_ids, set())
            self.assertEqual(changed_ids, set())
            self.assertEqual(len(added["actions"]["unchanged"]), 4)

            new_page.unlink()
            index = root / "wiki/index.md"
            index.write_text(
                index.read_text(encoding="utf-8").replace("[[usage]]\n", ""),
                encoding="utf-8",
            )
            deleted_code, deleted = self.run_export(module, root, output)
            self.assertEqual(deleted_code, 0)
            deleted_ids = {item["logical_source_id"] for item in deleted["actions"]["deleted"]}
            self.assertEqual(deleted_ids, set())
            self.assertEqual(deleted["actions"]["changed"], [])

    def test_sensitive_and_generated_inputs_are_reported_and_not_exported(self) -> None:
        module = load_exporter()
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            write_fixture(root)
            for name in (".mypy_cache", ".ruff_cache"):
                (root / name).mkdir()
                (root / name / "cache.json").write_text("generated\n", encoding="utf-8")
            (root / ".env").write_text("TOKEN=do-not-export\n", encoding="utf-8")
            (root / ".github").mkdir()
            (root / ".github/private.md").write_text("internal\n", encoding="utf-8")
            # The full-project scanner keeps project-owned .github content in
            # scope, so the fixture must account for this newly discovered
            # source before export readiness can pass.
            add_coverage_rows(
                root,
                "| `.github/private.md` | supporting-technical | [[greeting-requirement]] |",
            )
            overview = root / "wiki/overview.md"
            overview.write_text(
                overview.read_text(encoding="utf-8").replace(
                    "  - src/service.py\n", "  - src/service.py\n  - .env\n  - .github/\n"
                ),
                encoding="utf-8",
            )
            output = root / ".notebooklm"
            preflight_code, preflight = self.run_preflight(module, root)
            self.assertEqual(preflight_code, 0)
            code, result = self.run_export(module, root, output)
            self.assertEqual(code, 0)
            excluded = {
                (item["path"], item["reason"])
                for item in preflight["inventory"]["excluded"]
            }
            excluded_roots = {
                (item["path"], item["reason"])
                for item in preflight["inventory"]["excluded_roots"]
            }
            for name in (".mypy_cache", ".ruff_cache"):
                self.assertIn((name, "binary_or_generated"), excluded_roots)
            self.assertNotIn((".github", "framework_adapter"), excluded_roots)
            self.assertIn(".github/private.md", {item["path"] for item in preflight["inventory"]["included"]})
            self.assertIn((".env", "sensitive_filename"), excluded)
            exported_text = "\n".join(
                path.read_text(encoding="utf-8")
                for path in (output / "sources").glob("*.md")
            )
            self.assertNotIn("do-not-export", exported_text)

    def test_sensitive_filter_ignores_repository_parent_directories(self) -> None:
        module = load_exporter()
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory) / "secrets" / "project"
            root.mkdir(parents=True)
            write_fixture(root)

            code, result = self.run_preflight(module, root)

            self.assertEqual(code, 0)
            included = {
                item["path"]: item["category"]
                for item in result["inventory"]["included"]
            }
            self.assertEqual(included["src/service.py"], "runtime_source")

    def test_limits_fail_before_replacing_existing_pack(self) -> None:
        module = load_exporter()
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            write_fixture(root)
            output = root / ".notebooklm"
            first_code, _ = self.run_export(module, root, output)
            self.assertEqual(first_code, 0)
            before = (output / "manifest.json").read_bytes()
            (root / "notebooklm.toml").write_text(
                "source_limit = 2\nreserved_source_slots = 1\n",
                encoding="utf-8",
            )
            failed_code, failed = self.run_export(module, root, output)
            self.assertEqual(failed_code, 2)
            self.assertIn("source slot", failed["error"])
            self.assertEqual((output / "manifest.json").read_bytes(), before)

    def test_source_parts_stay_within_configured_limits(self) -> None:
        module = load_exporter()
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            write_fixture(root)
            (root / "notebooklm.toml").write_text(
                "max_source_bytes = 220\nmax_source_words = 100\nsource_limit = 300\n",
                encoding="utf-8",
            )
            output = root / ".notebooklm"
            code, result = self.run_export(module, root, output)
            self.assertEqual(code, 0)
            self.assertGreater(result["source_count"], 4)
            manifest = json.loads((output / "manifest.json").read_text(encoding="utf-8"))
            for source in manifest["sources"]:
                self.assertLessEqual(source["byte_count"], 220)
                self.assertLessEqual(source["estimated_words"], 100)
            self.assertTrue(any("#part-" in item["logical_source_id"] for item in manifest["sources"]))

    def test_unsplittable_utf8_character_fails_before_output_commit(self) -> None:
        module = load_exporter()
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            write_fixture(root)
            (root / "notebooklm.toml").write_text(
                "max_source_bytes = 1\nmax_source_words = 10\n",
                encoding="utf-8",
            )
            output = root / ".notebooklm"

            code, result = self.run_export(module, root, output)

            self.assertEqual(code, 2)
            self.assertIn("unable to split", result["error"])
            self.assertFalse(output.exists())

    def test_invalid_parent_source_is_rejected_without_output(self) -> None:
        module = load_exporter()
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            write_fixture(root)
            overview = root / "wiki/overview.md"
            overview.write_text(
                overview.read_text(encoding="utf-8").replace(
                    "  - src/service.py", "  - ../outside.md"
                ),
                encoding="utf-8",
            )
            output = root / ".notebooklm"
            code, result = self.run_export(module, root, output)
            self.assertEqual(code, 2)
            self.assertIn("repo-relative", result["error"])
            self.assertFalse(output.exists())

    def test_explicit_missing_config_is_rejected(self) -> None:
        module = load_exporter()
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            write_fixture(root)
            stdout = io.StringIO()
            with contextlib.redirect_stdout(stdout):
                code = module.main(
                    [
                        "--root",
                        str(root),
                        "--config",
                        "missing.toml",
                        "--preflight",
                        "--format",
                        "json",
                    ]
                )

            self.assertEqual(code, 2)
            self.assertIn("config path does not exist", json.loads(stdout.getvalue())["error"])

    def test_invalid_utf8_config_is_rejected_without_traceback(self) -> None:
        module = load_exporter()
        with tempfile.TemporaryDirectory() as directory:
            lexical_root = Path(directory)
            root = lexical_root.resolve()
            write_fixture(root)
            config = lexical_root / "invalid.toml"
            config.write_bytes(b"\xff\xfe invalid utf-8")
            stdout = io.StringIO()
            with contextlib.redirect_stdout(stdout):
                code = module.main(
                    [
                        "--root",
                        str(root),
                        "--config",
                        str(config),
                        "--preflight",
                        "--format",
                        "json",
                    ]
                )

            self.assertEqual(code, 2)
            self.assertIn("unable to read config", json.loads(stdout.getvalue())["error"])

    def test_invalid_utf8_previous_manifest_is_rejected_without_traceback(self) -> None:
        module = load_exporter()
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            write_fixture(root)
            output = root / ".notebooklm"
            output.mkdir()
            (output / "manifest.json").write_bytes(b"\xff\xfe invalid utf-8")

            code, result = self.run_export(module, root, output)

            self.assertEqual(code, 2)
            self.assertIn("unable to read previous manifest", result["error"])

    def test_invalid_utf8_transaction_journal_is_rejected_without_traceback(self) -> None:
        load_exporter()
        module = sys.modules["notebooklm_exporter"]
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "pack"
            output.mkdir()
            module._output_transaction_path(output).write_bytes(b"\xff\xfe invalid utf-8")

            with self.assertRaisesRegex(
                module.ExportError, "unable to read NotebookLM transaction journal"
            ):
                module._recover_pending_output(output)

    def test_explicit_config_outside_repository_is_rejected_before_reading(self) -> None:
        module = load_exporter()
        with tempfile.TemporaryDirectory() as directory:
            base = Path(directory)
            root = base / "repo"
            root.mkdir()
            write_fixture(root)
            outside = base / "outside.toml"
            outside.write_text("this is not valid TOML =\n", encoding="utf-8")
            stdout = io.StringIO()
            with contextlib.redirect_stdout(stdout):
                code = module.main(
                    [
                        "--root",
                        str(root),
                        "--config",
                        str(outside),
                        "--preflight",
                        "--format",
                        "json",
                    ]
                )

            self.assertEqual(code, 2)
            self.assertIn(
                "config path must stay inside the repository",
                json.loads(stdout.getvalue())["error"],
            )

    def test_output_directory_must_be_a_child_directory(self) -> None:
        module = load_exporter()
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            write_fixture(root)
            (root / "notebooklm.toml").write_text(
                'output_directory = "."\n', encoding="utf-8"
            )
            stdout = io.StringIO()
            with contextlib.redirect_stdout(stdout):
                code = module.main(
                    ["--root", str(root), "--preflight", "--format", "json"]
                )

            self.assertEqual(code, 2)
            self.assertIn(
                "output_directory must be a child directory",
                json.loads(stdout.getvalue())["error"],
            )

    def test_output_root_symlink_is_rejected_before_export(self) -> None:
        module = load_exporter()
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            write_fixture(root)
            real_output = root / "real-pack"
            real_output.mkdir()
            link = root / "pack"
            try:
                create_directory_reparse_point(link, real_output)
            except (OSError, NotImplementedError) as exc:
                self.skipTest(f"symlink creation is unavailable: {exc}")

            code, result = self.run_preflight(module, root, link)

            self.assertEqual(code, 2)
            self.assertIn("must not contain symlink", result["error"])
            self.assertFalse((real_output / "manifest.json").exists())

    def test_output_tree_junction_is_rejected_before_copy(self) -> None:
        load_exporter()
        canonical = sys.modules["notebooklm_exporter"]
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            output = root / "pack"
            outside = root / "outside"
            output.mkdir()
            outside.mkdir()
            try:
                create_directory_reparse_point(output / "linked", outside)
            except (OSError, NotImplementedError) as exc:
                self.skipTest(f"directory reparse point unavailable: {exc}")

            with self.assertRaisesRegex(canonical.ExportError, "reparse point"):
                canonical.commit_output(output, {"manifest.json": b"{}\n"}, None)

    def test_output_override_is_bound_to_preflight_identity(self) -> None:
        module = load_exporter()
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            write_fixture(root)
            alternate = root / "alternate-pack"
            default_code, default = self.run_preflight(module, root)
            alternate_code, alternate_preflight = self.run_preflight(
                module, root, alternate
            )
            self.assertEqual(default_code, 0)
            self.assertEqual(alternate_code, 0)
            self.assertNotEqual(
                default["preflight_id"], alternate_preflight["preflight_id"]
            )

            stdout = io.StringIO()
            with contextlib.redirect_stdout(stdout):
                code = module.main(
                    [
                        "--root",
                        str(root),
                        "--output",
                        "alternate-pack",
                        "--apply",
                        "--discovery-id",
                        str(alternate_preflight["discovery_id"]),
                        "--preflight-id",
                        str(default["preflight_id"]),
                        "--format",
                        "json",
                    ]
                )

            self.assertEqual(code, 2)
            self.assertIn("preflight_id", json.loads(stdout.getvalue())["error"])
            self.assertFalse(alternate.exists())

    def test_preflight_scans_selected_project_evidence_without_writing(self) -> None:
        module = load_exporter()
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            write_fixture(root)
            (root / "docs").mkdir()
            (root / "docs/usage.md").write_text("# Usage\n", encoding="utf-8")
            (root / "config").mkdir()
            (root / "config/runtime.toml").write_text("port = 8080\n", encoding="utf-8")
            (root / "migrations").mkdir()
            (root / "migrations/001.sql").write_text("create table item(id int);\n", encoding="utf-8")
            (root / "tests").mkdir()
            (root / "tests/test_service.py").write_text("assert True\n", encoding="utf-8")
            (root / ".github/workflows").mkdir(parents=True)
            (root / ".github/workflows/ci.yml").write_text("name: ci\n", encoding="utf-8")
            (root / "infra").mkdir()
            (root / "infra/main.tf").write_text("resource {}\n", encoding="utf-8")
            (root / "tools").mkdir()
            (root / "tools/build.py").write_text("print('build')\n", encoding="utf-8")
            (root / "secrets").mkdir()
            (root / "secrets/runtime.toml").write_text(
                "token = 'do-not-export'\n", encoding="utf-8"
            )
            (root / ".codex-hook-logs").mkdir()
            (root / ".codex-hook-logs/audit.jsonl").write_text(
                "generated audit state\n", encoding="utf-8"
            )
            (root / ".github-hook-logs").mkdir()
            (root / ".github-hook-logs/audit.jsonl").write_text(
                "generated audit state\n", encoding="utf-8"
            )
            (root / ".agents/skills/codebase-wiki").mkdir(parents=True)
            (root / ".agents/skills/codebase-wiki/SKILL.md").write_text("framework\n", encoding="utf-8")
            (root / ".env").write_text("TOKEN=hidden\n", encoding="utf-8")
            (root / "logo.bin").write_bytes(b"\x00\x01")

            code, result = self.run_preflight(module, root)

            self.assertEqual(code, 0)
            self.assertEqual(result["mode"], "preflight")
            self.assertFalse((root / ".notebooklm").exists())
            included = {item["path"]: item["category"] for item in result["inventory"]["included"]}
            self.assertEqual(included["src/service.py"], "runtime_source")
            self.assertEqual(included["config/runtime.toml"], "runtime_config")
            self.assertEqual(included["migrations/001.sql"], "data_schema")
            self.assertEqual(included["docs/usage.md"], "documentation")
            self.assertEqual(included["tests/test_service.py"], "behavioral_test")
            excluded = {item["path"]: item["reason"] for item in result["inventory"]["excluded"]}
            excluded_roots = {
                item["path"]: item["reason"]
                for item in result["inventory"]["excluded_roots"]
            }
            self.assertNotIn(".github", excluded_roots)
            self.assertNotIn("infra", excluded_roots)
            self.assertNotIn("tools", excluded_roots)
            included_paths = {item["path"]: item["category"] for item in result["inventory"]["included"]}
            self.assertEqual(included_paths[".github/workflows/ci.yml"], "ci_cd")
            self.assertEqual(included_paths["infra/main.tf"], "iac")
            self.assertEqual(included_paths["tools/build.py"], "engineering_tooling")
            self.assertEqual(excluded_roots[".codex-hook-logs"], "binary_or_generated")
            self.assertEqual(excluded_roots[".github-hook-logs"], "binary_or_generated")
            self.assertEqual(
                excluded_roots[".agents/skills/codebase-wiki"], "framework_adapter"
            )
            self.assertEqual(excluded[".env"], "sensitive_filename")
            self.assertEqual(excluded_roots["secrets"], "sensitive_filename")
            self.assertEqual(excluded["logo.bin"], "binary_or_unsupported_encoding")
            self.assertEqual(result["limits"]["enterprise_max_bytes"], 500_000_000)
            self.assertEqual(result["limits"]["max_bytes"], 450_000_000)
            self.assertFalse(result["ready_to_export"])
            self.assertEqual(result["coverage"]["status"], "partial")
            self.assertGreater(result["coverage"]["uncovered_count"], 0)
            self.assertTrue(
                any("完整 codebase disposition 尚未完成" in warning for warning in result["warnings"])
            )
            self.assertRegex(result["preflight_id"], r"^sha256:[0-9a-f]{64}$")

    def test_preflight_uses_filesystem_root_without_git_state(self) -> None:
        load_exporter()
        module = sys.modules["notebooklm_exporter"]
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            write_fixture(root)
            (root / ".gitignore").write_text(
                "ignored-but-project-owned.py\n", encoding="utf-8"
            )
            (root / "ignored-but-project-owned.py").write_text(
                "VALUE = 2\n", encoding="utf-8"
            )
            nested = root / "nested-repository"
            (nested / ".git").mkdir(parents=True)
            (nested / ".git/config").write_text("repository metadata\n", encoding="utf-8")
            (nested / "src/feature.py").parent.mkdir(parents=True)
            (nested / "src/feature.py").write_text("def feature():\n    return True\n", encoding="utf-8")
            add_coverage_rows(
                root,
                "| `.gitignore` | no-observable-behavior | |",
                "| `ignored-but-project-owned.py` | functional-evidence | [[greeting-requirement]] |",
                "| `nested-repository/` | functional-evidence | [[greeting-requirement]] |",
            )

            with mock.patch.object(
                module.subprocess,
                "run",
                side_effect=AssertionError("NotebookLM preflight must not invoke Git"),
            ):
                code, result = self.run_preflight(module, root)

            self.assertEqual(code, 0)
            included = {item["path"] for item in result["inventory"]["included"]}
            self.assertIn("ignored-but-project-owned.py", included)
            self.assertIn("nested-repository/src/feature.py", included)
            excluded_roots = {
                (item["path"], item["reason"])
                for item in result["inventory"]["excluded_roots"]
            }
            self.assertIn(
                ("nested-repository/.git", "binary_or_generated"),
                excluded_roots,
            )

            output = root / ".notebooklm"
            export_code, exported = self.run_export(module, root, output)
            self.assertEqual(export_code, 0)
            self.assertIsNone(exported["manifest"]["git_revision"])

    def test_preflight_prunes_large_excluded_tree_with_bounded_summary(self) -> None:
        module = load_canonical_exporter()
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            write_fixture(root)
            generated = root / "node_modules"
            generated.mkdir()
            for index in range(module.EXCLUDED_SUMMARY_ENTRY_LIMIT + 8):
                (generated / f"package-{index:04d}.js").write_text(
                    "generated\n", encoding="utf-8"
                )
            (root / "src/main.py").write_text("def main():\n    return True\n", encoding="utf-8")

            code, result = self.run_preflight(module, root)

            self.assertEqual(code, 0)
            included = {item["path"] for item in result["inventory"]["included"]}
            self.assertIn("src/main.py", included)
            excluded_paths = {item["path"] for item in result["inventory"]["excluded"]}
            self.assertFalse(any(path.startswith("node_modules/") for path in excluded_paths))
            summary = next(
                item
                for item in result["inventory"]["excluded_roots"]
                if item["path"] == "node_modules"
            )
            self.assertEqual(summary["reason"], "binary_or_generated")
            self.assertEqual(
                summary["observed_entries"], module.EXCLUDED_SUMMARY_ENTRY_LIMIT
            )
            self.assertTrue(summary["truncated"])
            self.assertGreater(summary["observed_bytes"], 0)
            self.assertTrue(any("bounded metadata scan" in item for item in result["warnings"]))

            export_code, exported = self.run_export(module, root, root / ".notebooklm")
            self.assertEqual(export_code, 0)
            manifest_summary = next(
                item
                for item in exported["manifest"]["scan"]["excluded_roots"]
                if item["path"] == "node_modules"
            )
            self.assertEqual(manifest_summary, summary)

    def test_directory_evidence_uses_same_exclusion_aware_walker(self) -> None:
        module = load_exporter()
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            write_fixture(root)
            (root / "src/node_modules").mkdir(parents=True)
            (root / "src/node_modules/generated.py").write_text(
                "MUST_NOT_BE_EVIDENCE\n", encoding="utf-8"
            )
            overview = root / "wiki/overview.md"
            overview.write_text(
                overview.read_text(encoding="utf-8").replace(
                    "  - src/service.py\n", "  - src\n"
                ),
                encoding="utf-8",
            )
            output = root / ".notebooklm"

            preflight_code, preflight = self.run_preflight(module, root)
            self.assertEqual(preflight_code, 0)
            self.assertTrue(
                any(
                    item["path"] == "src/node_modules"
                    and item["reason"] == "binary_or_generated"
                    for item in preflight["inventory"]["excluded_roots"]
                )
            )

            export_code, exported = self.run_export(module, root, output)
            self.assertEqual(export_code, 0)
            exported_text = "\n".join(
                path.read_text(encoding="utf-8")
                for path in (output / "sources").glob("*.md")
            )
            self.assertNotIn("MUST_NOT_BE_EVIDENCE", exported_text)

    def test_preflight_rejects_symlinked_files_that_escape_repository(self) -> None:
        module = load_exporter()
        with tempfile.TemporaryDirectory() as directory:
            base = Path(directory)
            root = base / "repo"
            outside = base / "outside.md"
            write_fixture(root)
            outside.write_text("outside\n", encoding="utf-8")
            link = root / "src/linked.md"
            try:
                os.symlink(outside, link)
            except (OSError, NotImplementedError) as exc:
                self.skipTest(f"symlink creation is unavailable: {exc}")

            code, result = self.run_preflight(module, root)

            self.assertEqual(code, 0)
            excluded = {
                item["path"]: item["reason"] for item in result["inventory"]["excluded"]
            }
            self.assertEqual(excluded["src/linked.md"], "link_boundary")
            self.assertNotIn("src/linked.md", {item["path"] for item in result["inventory"]["included"]})

    def test_preflight_rejects_unsafe_wiki_tree_before_reading(self) -> None:
        module = load_exporter()
        with tempfile.TemporaryDirectory() as directory:
            base = Path(directory)
            root = base / "repo"
            outside = base / "outside"
            write_fixture(root)
            outside.mkdir()
            (outside / "rogue.md").write_bytes(b"\xff\xfe external content")
            link = root / "wiki/linked"
            try:
                create_directory_reparse_point(link, outside)
            except (OSError, NotImplementedError) as exc:
                self.skipTest(f"directory reparse point unavailable: {exc}")

            code, result = self.run_preflight(module, root)

            self.assertEqual(code, 2)
            self.assertIn("Wiki directory is unsafe to read", result["error"])
            self.assertIn("symlink or reparse point", result["error"])
            self.assertNotIn("unable to read Wiki page", result["error"])

    def test_preflight_rejects_reparse_root_before_resolving(self) -> None:
        load_exporter()
        module = sys.modules["notebooklm_exporter"]
        with tempfile.TemporaryDirectory() as directory:
            base = Path(directory)
            actual = base / "repo"
            write_fixture(actual)
            linked = base / "repo-link"
            try:
                create_directory_reparse_point(linked, actual)
            except (OSError, NotImplementedError) as exc:
                self.skipTest(f"directory reparse point unavailable: {exc}")

            with self.assertRaisesRegex(module.ExportError, "root must not be a symlink or reparse point"):
                module.collect_wiki_pages(linked)
            code, result = self.run_preflight(module, linked)
            self.assertEqual(code, 2)
            self.assertIn("root must not be a symlink or reparse point", result["error"])

    def test_direct_export_is_rejected_and_changed_input_invalidates_preflight(self) -> None:
        module = load_exporter()
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            write_fixture(root)
            stdout = io.StringIO()
            with contextlib.redirect_stdout(stdout):
                direct_code = module.main(
                    ["--root", str(root), "--output", ".notebooklm", "--format", "json"]
                )
            self.assertEqual(direct_code, 2)
            self.assertIn("direct export is disabled", json.loads(stdout.getvalue())["error"])

            preflight_code, preflight = self.run_preflight(module, root)
            self.assertEqual(preflight_code, 0)
            (root / "src/service.py").write_text("VALUE = 2\n", encoding="utf-8")
            stdout = io.StringIO()
            with contextlib.redirect_stdout(stdout):
                apply_code = module.main(
                    [
                        "--root",
                        str(root),
                        "--apply",
                        "--discovery-id",
                        str(preflight["discovery_id"]),
                        "--preflight-id",
                        str(preflight["preflight_id"]),
                        "--format",
                        "json",
                    ]
                )
            self.assertEqual(apply_code, 2)
            self.assertIn("no longer matches", json.loads(stdout.getvalue())["error"])
            self.assertFalse((root / ".notebooklm").exists())

    def test_missing_mandatory_document_keeps_preflight_not_ready(self) -> None:
        module = load_exporter()
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            write_fixture(root)
            (root / "wiki/synthesis/business-knowledge-gaps.md").unlink()
            index = root / "wiki/index.md"
            index.write_text(
                index.read_text(encoding="utf-8").replace(
                    "[[business-knowledge-gaps]]\n", ""
                ),
                encoding="utf-8",
            )

            code, result = self.run_preflight(module, root)

            self.assertEqual(code, 0)
            self.assertFalse(result["ready_to_export"])
            self.assertEqual(
                result["inventory"]["required_documents"][
                    "wiki/synthesis/business-knowledge-gaps.md"
                ],
                "missing",
            )

    def test_framework_scan_profile_includes_framework_adapters(self) -> None:
        module = load_exporter()
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            write_fixture(root)
            (root / ".agents/skills/codebase-wiki").mkdir(parents=True)
            (root / ".agents/skills/codebase-wiki/SKILL.md").write_text(
                "framework\n", encoding="utf-8"
            )
            (root / "notebooklm.toml").write_text(
                'scan_profile = "framework"\n', encoding="utf-8"
            )

            code, result = self.run_preflight(module, root)

            self.assertEqual(code, 0)
            included = {item["path"] for item in result["inventory"]["included"]}
            self.assertIn(".agents/skills/codebase-wiki/SKILL.md", included)

    def test_ba_documents_are_kept_without_raw_evidence_sources(self) -> None:
        module = load_exporter()
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            write_fixture(root)
            guide = root / "wiki/guides/usage.md"
            guide.parent.mkdir()
            guide.write_text(
                """---
title: Usage
type: guide
notebooklm_group: project-guides
notebooklm_role: business
notebooklm_terms: [usage]
sources: []
last_updated: 2026-08-20
tags: [guide]
status: active
---

# Usage
""",
                encoding="utf-8",
            )
            add_index_links(root, "usage")
            (root / "notebooklm.toml").write_text("source_limit = 5\n", encoding="utf-8")
            output = root / ".notebooklm"

            code, result = self.run_export(module, root, output)

            self.assertEqual(code, 0)
            self.assertEqual(result["source_count"], 4)
            self.assertEqual(result["manifest"]["omitted_evidence"], [])
            self.assertTrue(
                all(
                    item["kind"]
                    in {
                        "router",
                        "navigation",
                        "shared_business_context",
                        "capability_documentation",
                    }
                    for item in result["manifest"]["sources"]
                )
            )
            self.assertNotIn(
                "技術追溯",
                (output / "upload-plan.md").read_text(encoding="utf-8"),
            )

    def test_enterprise_byte_limit_is_500_mb(self) -> None:
        module = load_exporter()
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            write_fixture(root)
            (root / "notebooklm.toml").write_text(
                "max_source_bytes = 500000001\n",
                encoding="utf-8",
            )
            output = root / ".notebooklm"

            code, result = self.run_export(module, root, output)

            self.assertEqual(code, 2)
            self.assertIn("500000000", result["error"])
            self.assertFalse(output.exists())

    def test_schema_v1_manifest_is_migrated_to_v6(self) -> None:
        module = load_exporter()
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            write_fixture(root)
            output = root / ".notebooklm"
            first_code, _ = self.run_export(module, root, output)
            self.assertEqual(first_code, 0)
            manifest_path = output / "manifest.json"
            previous = json.loads(manifest_path.read_text(encoding="utf-8"))
            previous["schema_version"] = 1
            manifest_path.write_text(json.dumps(previous), encoding="utf-8")

            code, result = self.run_export(module, root, output)

            self.assertEqual(code, 0)
            self.assertEqual(result["manifest"]["schema_version"], 6)
            self.assertEqual(len(result["actions"]["unchanged"]), 4)

    def test_legacy_retrieval_contract_requires_full_rebuild(self) -> None:
        module = load_exporter()
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            write_fixture(root)
            output = root / ".notebooklm"
            first_code, _ = self.run_export(module, root, output)
            self.assertEqual(first_code, 0)
            manifest_path = output / "manifest.json"
            previous = json.loads(manifest_path.read_text(encoding="utf-8"))
            previous["schema_version"] = 3
            previous["retrieval"] = {"contract": "wiki-first-direct-lookup-v1"}
            manifest_path.write_text(json.dumps(previous), encoding="utf-8")

            code, result = self.run_export(module, root, output)

            self.assertEqual(code, 0)
            self.assertTrue(result["manifest"]["migration"]["requires_full_rebuild"])
            self.assertIn(
                "必須一次性完整重建",
                (output / "upload-plan.md").read_text(encoding="utf-8"),
            )

    def test_previous_manifest_path_traversal_is_rejected_without_deletion(self) -> None:
        module = load_exporter()
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            write_fixture(root)
            output = root / ".notebooklm"
            first_code, _ = self.run_export(module, root, output)
            self.assertEqual(first_code, 0)

            victim = root / "victim.txt"
            victim.write_text("must survive\n", encoding="utf-8")
            add_coverage_rows(
                root,
                "| `victim.txt` | no-observable-behavior | |",
            )
            manifest_path = output / "manifest.json"
            previous = json.loads(manifest_path.read_text(encoding="utf-8"))
            previous["sources"][0]["file"] = "../victim.txt"
            manifest_path.write_text(json.dumps(previous), encoding="utf-8")

            code, result = self.run_export(module, root, output)

            self.assertEqual(code, 2)
            self.assertIn("output directory", result["error"])
            self.assertTrue(victim.is_file())
            self.assertEqual(victim.read_text(encoding="utf-8"), "must survive\n")

    def test_commit_output_rejects_path_traversal_without_writing_outside(self) -> None:
        load_exporter()
        canonical = sys.modules["notebooklm_exporter"]
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            output = root / "pack"
            victim = root / "victim.txt"

            with self.assertRaisesRegex(canonical.ExportError, "inside the output directory"):
                canonical.commit_output(output, {"../victim.txt": b"must not write\n"}, None)

            self.assertFalse(victim.exists())
            self.assertFalse(output.exists())

    def test_commit_output_rejects_symlinked_output_tree(self) -> None:
        load_exporter()
        canonical = sys.modules["notebooklm_exporter"]
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            output = root / "pack"
            outside = root / "outside"
            outside.mkdir()
            (outside / "private.txt").write_text("private\n", encoding="utf-8")
            output.mkdir()
            try:
                os.symlink(outside / "private.txt", output / "managed.md")
            except (OSError, NotImplementedError) as exc:
                self.skipTest(f"symlink creation is unavailable: {exc}")

            with self.assertRaisesRegex(canonical.ExportError, "must not contain symlink"):
                canonical.commit_output(output, {"manifest.json": b"{}\n"}, None)

            self.assertTrue((outside / "private.txt").is_file())
            self.assertTrue((output / "managed.md").is_symlink())

    def test_commit_output_restores_previous_pack_after_replacement_failure(self) -> None:
        load_exporter()
        canonical = sys.modules["notebooklm_exporter"]
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            output = root / "pack"
            output.mkdir()
            (output / "manifest.json").write_text('{"version": 1}\n', encoding="utf-8")
            (output / "old.md").write_text("old source\n", encoding="utf-8")
            original_replace = canonical.os.replace
            injected = False

            def fail_stage_replacement(source, destination):
                nonlocal injected
                if not injected and ".staging-" in str(source) and destination == output:
                    injected = True
                    raise OSError("injected output replacement failure")
                return original_replace(source, destination)

            with mock.patch.object(
                canonical.os, "replace", side_effect=fail_stage_replacement
            ):
                with self.assertRaisesRegex(
                    canonical.ExportError, "unable to commit NotebookLM output"
                ):
                    canonical.commit_output(
                        output,
                        {
                            "manifest.json": b'{"version": 2}\n',
                            "new.md": b"new source\n",
                        },
                        {"sources": [{"file": "old.md"}]},
                    )

            self.assertTrue(injected)
            self.assertEqual(
                (output / "manifest.json").read_text(encoding="utf-8"),
                '{"version": 1}\n',
            )
            self.assertEqual(
                (output / "old.md").read_text(encoding="utf-8"), "old source\n"
            )
            self.assertFalse((output / "new.md").exists())
            self.assertEqual(list(root.glob("pack.staging-*")), [])
            self.assertEqual(list(root.glob("pack.backup-*")), [])

    def test_commit_output_recovers_after_process_kill(self) -> None:
        load_exporter()
        canonical = sys.modules["notebooklm_exporter"]
        canonical_path = SCRIPT.with_name("notebooklm_exporter.py")
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            output = root / "pack"
            output.mkdir()
            (output / "manifest.json").write_text('{"version": 1}\n', encoding="utf-8")
            (output / "old.md").write_text("old source\n", encoding="utf-8")
            canonical_path_literal = repr(str(canonical_path))
            output_path_literal = repr(str(output))
            child = f"""
import importlib.util
import os
from pathlib import Path
import sys

spec = importlib.util.spec_from_file_location("notebooklm_exporter_child", {canonical_path_literal})
assert spec and spec.loader
module = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = module
spec.loader.exec_module(module)
output = Path({output_path_literal})
original_replace = module.os.replace

def crash_after_new_pack_is_visible(source, destination):
    result = original_replace(source, destination)
    if ".staging-" in str(source) and Path(destination) == output:
        os._exit(92)
    return result

module.os.replace = crash_after_new_pack_is_visible
module.commit_output(
    output,
    {{"manifest.json": bytes('{{"version": 2}}\\n', "utf-8"), "new.md": b"new source\\n"}},
    {{"sources": [{{"file": "old.md"}}]}},
)
"""
            result = subprocess.run(
                [sys.executable, "-c", child],
                check=False,
                capture_output=True,
            )
            child_stderr = result.stderr.decode("utf-8", errors="replace")
            self.assertEqual(result.returncode, 92, child_stderr)
            self.assertTrue(canonical._output_transaction_path(output).is_file())

            self.assertTrue(canonical._recover_pending_output(output))
            self.assertEqual(
                (output / "manifest.json").read_text(encoding="utf-8"),
                '{"version": 1}\n',
            )
            self.assertEqual(
                (output / "old.md").read_text(encoding="utf-8"), "old source\n"
            )
            self.assertFalse((output / "new.md").exists())
            self.assertFalse(canonical._output_transaction_path(output).exists())
            self.assertEqual(list(root.glob("pack.staging-*")), [])
            self.assertEqual(list(root.glob("pack.backup-*")), [])

    def test_commit_output_rejects_concurrent_writer(self) -> None:
        load_exporter()
        canonical = sys.modules["notebooklm_exporter"]
        canonical_path = SCRIPT.with_name("notebooklm_exporter.py")
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            output = root / "pack"
            canonical_path_literal = repr(str(canonical_path))
            lock_path_literal = repr(str(canonical._output_transaction_lock_path(output)))
            child = f"""
import importlib.util
from pathlib import Path
import sys

spec = importlib.util.spec_from_file_location("notebooklm_exporter_lock_child", {canonical_path_literal})
assert spec and spec.loader
module = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = module
spec.loader.exec_module(module)
with module._OutputTransactionLock(Path({lock_path_literal})):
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
                with self.assertRaises(canonical.ExportError):
                    canonical.commit_output(
                        output, {"manifest.json": b"{}\n"}, None
                    )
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

    def test_output_transaction_journal_is_excluded_from_inventory(self) -> None:
        load_exporter()
        module = sys.modules["notebooklm_exporter"]
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            write_fixture(root)
            settings = module.load_settings(root)
            journal = root / ".notebooklm.notebooklm-transaction.json"
            lock = root / ".notebooklm.notebooklm-transaction.lock"
            stage = root / "pack.staging-crashed"
            backup = root / "pack.backup-crashed"
            journal_temp = root / ".pack.notebooklm-transaction.json.tmp-crashed"
            journal.write_text('{"phase": "active"}\n', encoding="utf-8")
            lock.write_bytes(b"\0")
            stage.mkdir()
            backup.mkdir()
            journal_temp.write_text("partial\n", encoding="utf-8")
            try:
                self.assertEqual(
                    module.exclusion_reason(journal, root, settings),
                    "binary_or_generated",
                )
                self.assertEqual(
                    module.exclusion_reason(lock, root, settings),
                    "binary_or_generated",
                )
                self.assertEqual(
                    module.exclusion_reason(stage / "source.md", root, settings),
                    "binary_or_generated",
                )
                self.assertEqual(
                    module.exclusion_reason(backup / "source.md", root, settings),
                    "binary_or_generated",
                )
                self.assertEqual(
                    module.exclusion_reason(journal_temp, root, settings),
                    "binary_or_generated",
                )
            finally:
                journal.unlink()
                lock.unlink()
                journal_temp.unlink()
                stage.rmdir()
                backup.rmdir()

    def test_product_history_is_a_normal_discovery_input(self) -> None:
        module = load_canonical_exporter()
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            write_fixture(root)
            settings = module.load_settings(root)
            before = module.build_preflight(root, settings)
            history = root / "docs/history/changes"
            history.mkdir(parents=True)
            change = history / "2026-01-01-example.md"
            change.write_text("# Product change\n", encoding="utf-8")

            after = module.build_preflight(root, settings)

            self.assertNotEqual(before["discovery_id"], after["discovery_id"])
            self.assertIn(
                "docs/history/changes/2026-01-01-example.md",
                {item["path"] for item in after["inventory"]["included"]},
            )

    def test_shared_glossary_and_evidence_backed_processes_are_uploadable(self) -> None:
        module = load_exporter()
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            write_fixture(root)
            process_page = root / "wiki/processes/orders.md"
            process_page.write_text(
                """---
title: Order Processing
type: business-process
summary: A customer submits an order for processing.
process_id: bp-order-processing
actors: [customer]
coverage_status: covered
notebooklm_group: business-orders
notebooklm_role: business
notebooklm_terms: [order, submit order]
sources: [src/service.py]
last_updated: 2026-08-20
tags: [business-process, orders]
status: active
---

# Order Processing

ORDER-CROSS-FUNCTIONAL-SENTINEL
""",
                encoding="utf-8",
            )
            rule_page = root / "wiki/rules/order-eligibility.md"
            rule_page.write_text(
                """---
title: Order Eligibility
type: business-rule
summary: Only an eligible request may create an order.
rule_id: br-order-eligibility
applies_to: ["[[orders]]"]
evidence_state: implementation-observed
notebooklm_group: business-orders
notebooklm_role: business
notebooklm_terms: [eligible order, order request]
sources: []
last_updated: 2026-08-20
tags: [business-rule, orders]
status: active
---

# Order Eligibility
""",
                encoding="utf-8",
            )
            process_catalog = root / "wiki/synthesis/business-process-catalog.md"
            process_catalog.write_text(
                process_catalog.read_text(encoding="utf-8") + "\n[[orders]]\n",
                encoding="utf-8",
            )
            rule_catalog = root / "wiki/synthesis/business-rule-catalog.md"
            rule_catalog.write_text(
                rule_catalog.read_text(encoding="utf-8")
                + "\n[[order-eligibility]] [[orders]]\n",
                encoding="utf-8",
            )
            add_index_links(root, "orders", "order-eligibility")
            output = root / ".notebooklm"
            first_code, first = self.run_export(module, root, output)
            self.assertEqual(first_code, 0)
            ids = [item["logical_source_id"] for item in first["manifest"]["sources"]]
            self.assertEqual(
                ids,
                [
                    "query-index",
                    "project-map",
                    "shared-business-context",
                    "capability:cap-customer-greeting",
                ],
            )
            shared = (output / "sources/shared-business-context.md").read_text(
                encoding="utf-8"
            )
            self.assertIn(
                "Greeting means the customer-facing salutation.",
                shared,
            )
            self.assertIn("ORDER-CROSS-FUNCTIONAL-SENTINEL", shared)

            process_page.write_text(
                process_page.read_text(encoding="utf-8") + "\nUpdated outcome.\n",
                encoding="utf-8",
            )
            changed_code, changed = self.run_export(module, root, output)
            self.assertEqual(changed_code, 0)
            self.assertEqual(
                [item["logical_source_id"] for item in changed["actions"]["changed"]],
                ["shared-business-context"],
            )
            self.assertEqual(len(changed["actions"]["unchanged"]), 3)

    def test_preflight_and_apply_handle_500_wiki_pages(self) -> None:
        module = load_exporter()
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            write_fixture(root)
            modules = root / "wiki/modules"
            modules.mkdir(parents=True)
            stems = [f"scale-{index:03d}" for index in range(500)]
            for index, stem in enumerate(stems):
                next_stem = stems[(index + 1) % len(stems)]
                (modules / f"{stem}.md").write_text(
                    "---\n"
                    f"title: Scale {index:03d}\n"
                    "type: module\n"
                    "sources: []\n"
                    "last_updated: 2026-08-17\n"
                    "tags: [module]\n"
                    "status: active\n"
                    "---\n\n"
                    f"# Scale {index:03d}\n\n[[{next_stem}]]\n",
                    encoding="utf-8",
                )
            add_index_links(root, *stems)
            output = root / ".notebooklm"

            preflight_code, preflight = self.run_preflight(module, root, output)
            self.assertEqual(preflight_code, 0)
            self.assertTrue(preflight["ready_to_export"])
            self.assertEqual(preflight["required_document_issues"], [])
            self.assertEqual(preflight["wiki_pages"], 513)

            export_code, exported = self.run_export(module, root, output)
            self.assertEqual(export_code, 0)
            self.assertEqual(exported["manifest"]["schema_version"], 6)
            self.assertLessEqual(exported["manifest"]["source_count"], 300)
            self.assertTrue((output / "manifest.json").is_file())

    def test_invalid_notebooklm_group_is_rejected(self) -> None:
        module = load_exporter()
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            write_fixture(root)
            page = root / "wiki/modules/orders.md"
            page.parent.mkdir()
            page.write_text(
                """---
title: Orders
type: module
notebooklm_group: Function Orders
sources: []
last_updated: 2026-08-20
tags: [orders]
status: active
---

# Orders
""",
                encoding="utf-8",
            )
            add_index_links(root, "orders")
            output = root / ".notebooklm"

            code, result = self.run_preflight(module, root)

            self.assertEqual(code, 0)
            self.assertFalse(result["ready_to_export"])
            self.assertTrue(
                any(
                    "notebooklm_group" in item["message"]
                    for item in result["lint"]["findings"]
                )
            )
            self.assertFalse(output.exists())


if __name__ == "__main__":
    unittest.main()
