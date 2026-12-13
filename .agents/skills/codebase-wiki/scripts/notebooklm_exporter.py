"""Public compatibility API and orchestration for NotebookLM preflight and apply."""
from __future__ import annotations

import argparse
import importlib.util
import json
import os
import re
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path, PurePosixPath
from typing import Any, Sequence

# Also support importlib callers outside the installed scripts directory.
if str(Path(__file__).resolve().parent) not in sys.path:
    sys.path.insert(0, str(Path(__file__).resolve().parent))

# Explicit re-exports keep existing automation using this module working.
from frontmatter import configure_utf8_stdio, parse_frontmatter_text
from notebooklm_analysis import (
    ANALYSIS_STATUS_ALIASES, CAPABILITY_SECTION_ALIASES, FLOW_ANALYSIS_STATUSES,
    FLOW_BLOCKING_STATUSES, FLOW_GAP_CLASSIFICATIONS, FLOW_REQUIRED_SECTIONS,
    FLOW_SECTION_ALIASES, FLOW_STRICT_STATUSES, _active_capability_ids, _clean_query_value,
    _flow_analysis_status, _flow_gap_classification, _flow_step_count,
    _flow_step_detail_present, _frontmatter_strings, _markdown_h2_sections,
    _meaningful_flow_text, _observed_capability_id, _requirement_capabilities,
    _section_for_key, _source_locator_issues, _wiki_link_targets, _without_frontmatter,
    analyzed_discovery_id, business_contract_coverage, capability_document_coverage,
    capability_document_quality, capability_preview, notebooklm_role, pages_for_role,
    process_flow_coverage, process_flow_quality, retrieval_contract_payload, slugify,
)
from notebooklm_dlp import (
    DLP_CREDIT_CARD_PATTERN, DLP_FINANCIAL_ACCOUNT_PATTERN, DLP_GCP_API_KEY_PATTERN,
    DLP_PASSWORD_PATTERN, DLP_PRIVATE_KEY_PATTERN, _dlp_findings, _dlp_fingerprint,
    _dlp_report, _finding_from_match, _iter_dlp_matches, _line_number, _line_text,
    _luhn_valid, _normalized_digits, _password_is_literal, dlp_warning, mask_dlp_inputs,
)
from notebooklm_documents import (
    _business_wikilink, _flow_anchor_lines, _materialized_part_key, _normalized_source_match,
    _portable_body_has_content, _redact_inline_path, _remove_marked_blocks,
    capability_document_units, flow_integrity_coverage, process_source_integrity,
    render_business_page, render_capability_document, shared_business_context_units,
    wiki_page_group,
)
from notebooklm_identity import _discovery_identity, _preflight_identity, _settings_fingerprint
from notebooklm_inventory import (
    collect_analysis_inputs, collect_wiki_pages, coverage_summary, declared_source_paths,
    excluded_root_warnings, exclusion_reason, expand_path, is_sensitive, read_text_file,
    required_document_coverage, scan_project, scan_summary, unsupported_document_warnings,
)
from notebooklm_models import (
    ANALYZED_DISCOVERY_PATTERN, AUDIENCE, CAPABILITY_DOCUMENT_PROFILES, CAPABILITY_ID_PATTERN,
    CJK_PATTERN, CONTENT_MODE, COVERAGE_LEDGER_PATH, DEFAULT_MAX_BYTES, DEFAULT_MAX_SOURCES,
    DEFAULT_MAX_WORDS, DISCOVERY_SCHEMA_VERSION, DLP_ANALYSIS_ENFORCEMENT, DLP_DETECTORS,
    DLP_FINGERPRINT_PATTERN, DLP_PAYLOAD_ENFORCEMENT, DLP_PROFILE, DLP_RULE_METADATA,
    DlpFinding, ENTERPRISE_MAX_BYTES, ENTERPRISE_MAX_SOURCES, ENTERPRISE_MAX_WORDS,
    EXPORT_SCHEMA_VERSION, EvidenceCandidate, ExportError,
    GROUP_PATTERN, InputFile, KNOWLEDGE_CONTRACT, LOCAL_ONLY_END, LOCAL_ONLY_START,
    MANAGED_END, MANAGED_START, MAX_PRIMARY_SOURCE_GROUPS, NON_CJK_TOKEN_PATTERN,
    OUTPUT_TRANSACTION_LOCK_SUFFIX, OUTPUT_TRANSACTION_SUFFIX, OUTPUT_TRANSACTION_VERSION,
    PREFLIGHT_SCHEMA_VERSION, PROFILE_NAME, QUERY_INDEX_SOURCE_ID, REQUIRED_BA_DOCUMENTS,
    REQUIRED_WIKI_DOCUMENTS, RETRIEVAL_CONTRACT, SHARED_BUSINESS_CONTEXT_SOURCE_ID,
    SOURCE_LOCATOR_PATTERN, SUPPORTED_MANIFEST_SCHEMAS, Settings, USER_NOTES_END,
    USER_NOTES_START, Unit, WIKI_LOG_PATH, WORD_COUNT_MODEL, estimate_words,
)
from notebooklm_output import (
    _OutputTransactionLock, _commit_output_unlocked, _json_bytes,
    _output_transaction_lock_path, _output_transaction_path, _output_transaction_sibling,
    _recover_pending_output, _recover_pending_output_unlocked,
    _remove_output_transaction_tree, _remove_output_tree, _validate_output_tree,
    _validate_pack_file_path, build_actions, commit_output, document_manifest_entry,
    git_revision, governance_content, load_previous_manifest, previous_by_id, readme_content,
    source_manifest_entry, upload_plan_content,
)
from notebooklm_pack import (
    _combined_capability_source, _document_source_mapping, capability_project_map_content,
    capability_query_index_content, capability_source_units, fit_capability_sources,
    mask_materialized_units, materialize_capability_documents, materialize_units,
    plan_ba_sa_sources, plan_ba_sources, source_filename, split_text,
)
from notebooklm_settings import (
    _config_values, _int_config, _is_reparse_point, _reject_symlink_components,
    _str_tuple_config, apply_output_override, limits_payload, load_settings, repo_relative,
    validate_relative_config_path,
)
from offline_git import ProcessLimitError, run_git
from project_scanner import (
    CONFIG_EXTENSIONS, CONFIG_NAMES, DATA_EXTENSIONS, DATA_PARTS, DEFAULT_DEPENDENCY_PARTS,
    DEFAULT_GENERATED_PARTS, DEFAULT_SENSITIVE_NAMES, DEFAULT_TEST_PARTS,
    DOCUMENTATION_EXTENSIONS, SENSITIVE_NAME_PATTERNS, SENSITIVE_SUFFIXES, ScanError, UNSUPPORTED_DOCUMENT_SUFFIXES,
    EXCLUDED_SUMMARY_ENTRY_LIMIT, TEST_CONFIG_NAMES, exclusion_reason as _exclusion_reason_for_relative,
    _is_transaction_artifact, classify_project_file, is_framework_adapter, parse_scan_settings,
    scan_project as shared_scan_project,
)
from transaction_io import (
    write_journal as _write_output_transaction, sha256_bytes, sha256_file,
)


def _load_wiki_lint():
    path = Path(__file__).with_name("lint-wiki.py")
    spec = importlib.util.spec_from_file_location("codebase_wiki_notebooklm_lint", path)
    if spec is None or spec.loader is None:
        raise ExportError(f"unable to load Wiki lint implementation: {path}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _not_run_dlp(phase: str) -> dict[str, Any]:
    return {
        "profile": DLP_PROFILE,
        "phase": phase,
        "enforcement": DLP_PAYLOAD_ENFORCEMENT,
        "status": "not_run",
        "detectors": list(DLP_DETECTORS),
        "scanned_input_count": 0,
        "finding_count": 0,
        "masked_count": 0,
        "findings_by_rule": {},
        "findings": [],
    }


def _normalized_lint_page(item: dict[str, Any]) -> str:
    return re.sub(r"/+", "/", str(item.get("page", "")).replace("\\", "/"))


def _pack_plan_payload(plan: dict[str, Any] | None, error: str | None) -> dict[str, Any]:
    if plan is None:
        return {
            "status": "blocked",
            "error": error,
            "documents": [],
            "sources": [],
            "document_source_mapping": {},
            "flow_integrity": {
                "status": "not_run",
                "process_count": 0,
                "checked_processes": [],
                "embedded_requirement_count": 0,
                "embedded_rule_count": 0,
                "gap_classifications": {},
                "issues": [],
                "blocking_analysis_issues": [],
            },
        }
    return {
        "status": "ready",
        "source_count": plan["source_count"],
        "remaining_source_slots": plan["remaining_source_slots"],
        "documents": [
            {
                "logical_document_id": unit.logical_source_id,
                "file": filename,
                "byte_count": unit.byte_count,
                "estimated_words": unit.estimated_words,
                "output_sha256": output_sha,
            }
            for unit, filename, output_sha in plan["documents"]
        ],
        "sources": [
            {
                "logical_source_id": unit.logical_source_id,
                "file": filename,
                "byte_count": unit.byte_count,
                "estimated_words": unit.estimated_words,
                "output_sha256": output_sha,
            }
            for unit, filename, output_sha in plan["materialized"]
        ],
        "document_source_mapping": plan["document_source_mapping"],
        "flow_integrity": plan.get("flow_integrity", {}),
    }


def _coverage_requirement_issues(
    scan: dict[str, Any], pages: Sequence[InputFile]
) -> list[str]:
    requirement_stems = {
        Path(page.path).stem
        for page in pages
        if parse_frontmatter_text(page.text).get("type") == "business-requirement"
    }
    issues: list[str] = []
    for item in scan["coverage_dispositions"]:
        for requirement in item["requirements"]:
            if requirement not in requirement_stems:
                issues.append(
                    f"coverage ledger has dangling requirement link: {item['path']} -> [[{requirement}]]"
                )
    return sorted(set(issues))


def build_preflight(
    root: Path,
    settings: Settings,
    *,
    _capture: dict[str, Any] | None = None,
) -> dict[str, Any]:
    pages, skipped, warnings = collect_wiki_pages(root)
    business_coverage = business_contract_coverage(pages)
    source_texts: dict[str, str] = {}
    scan = scan_project(root, settings, pages, source_texts=source_texts)
    capability_coverage = capability_document_coverage(pages, root, scan)
    if business_coverage["unclassified_pages"]:
        warnings.append(
            "未標示 notebooklm_role 的 Wiki pages 不會進入 BA／SA 文件化範圍："
            + ", ".join(
                f"`{path}`" for path in business_coverage["unclassified_pages"]
            )
        )
    discovery_hash, discovery_id = _discovery_identity(root, settings, scan)
    analyzed_id = analyzed_discovery_id(pages)
    capability_coverage["analyzed_discovery_id"] = analyzed_id
    capability_coverage["discovery_id_matches"] = analyzed_id == discovery_id
    scan["coverage_ledger_issues"].extend(
        _coverage_requirement_issues(scan, pages)
    )
    scan["coverage_ledger_issues"] = sorted(set(scan["coverage_ledger_issues"]))
    warnings.extend(excluded_root_warnings(scan))
    warnings.extend(unsupported_document_warnings(scan))
    coverage = coverage_summary(scan)
    for issue in coverage["read_issues"][:10]:
        warnings.append(f"無法完整讀取 {issue['path']} ({issue['reason']})，請確認編碼、讀取權限或掃描預算後重試。")
    _, analysis_dlp = mask_dlp_inputs(
        collect_analysis_inputs(root, scan, source_texts=source_texts), phase="analysis"
    )
    dlp_message = dlp_warning(analysis_dlp)
    if dlp_message:
        warnings.append(dlp_message)
    if capability_coverage["unsafe_source_issues"]:
        lint_result = {
            "deterministic_status": "critical",
            "semantic_status": "review_required",
            "overall_status": "critical",
            "summary": {
                "pages": len(pages),
                "critical": len(capability_coverage["unsafe_source_issues"]),
                "warning": 0,
                "info": 0,
            },
            "findings": [
                {
                    "severity": "critical",
                    "code": "unsafe_source",
                    "message": issue,
                    "page": "",
                }
                for issue in capability_coverage["unsafe_source_issues"]
            ],
        }
    else:
        lint_result = _load_wiki_lint().lint_wiki(
            root / "wiki", root, use_git=False,
            page_texts={root / page.path: page.text for page in pages},
            excluded_suffixes=UNSUPPORTED_DOCUMENT_SUFFIXES,
            source_hashes={root / item["path"]: item["sha256"] for item in scan["included"]})
    capability_paths = {
        PurePosixPath(document["path"]).relative_to("wiki").as_posix()
        for capability in capability_coverage["capabilities"]
        for document in capability["documents"].values()
    }
    capability_source_issues = [
        item
        for item in lint_result.get("findings", [])
        if _normalized_lint_page(item) in capability_paths
        and item.get("code")
        in {"frontmatter", "invalid_source", "missing_source", "stale_source"}
    ]
    capability_coverage["source_issues"] = capability_source_issues
    capability_coverage["stale_documents"] = sorted(
        {
            f"wiki/{_normalized_lint_page(item)}"
            for item in capability_source_issues
            if item.get("code") == "stale_source" and _normalized_lint_page(item)
        }
    )
    if capability_source_issues:
        capability_coverage["status"] = "gap"
    missing = [path for path, status in scan["required_documents"].items() if status != "active"]
    warnings.extend(f"必要文件尚未完成：{path} ({scan['required_documents'][path]})" for path in missing)
    warnings.extend(
        f"BA 知識契約問題：{issue}"
        for issue in business_coverage["structural_issues"]
    )
    warnings.extend(
        f"BA／SA 功能文件問題：{issue}"
        for issue in capability_coverage["structural_issues"]
    )
    warnings.extend(
        f"尚未完成 BA／SA 分析：{path}"
        for path in capability_coverage["analysis_gaps"]
    )
    warnings.extend(
        f"BA／SA 功能文件來源尚未同步：wiki/{_normalized_lint_page(item)} ({item['code']})"
        for item in capability_source_issues
    )
    if analyzed_id != discovery_id:
        warnings.append(
            "coverage ledger 的 analyzed discovery ID 尚未對應目前完整安全來源快照"
        )
    if coverage["status"] != "complete":
        warnings.append(
            "完整 codebase disposition 尚未完成："
            f"uncovered={coverage['uncovered_count']}、"
            f"analysis_gap={coverage['analysis_gap_count']}、"
            f"ledger_issues={len(coverage['ledger_issues'])}、"
            f"read_issues={len(coverage['read_issues'])}"
        )
    required_relatives = {
        PurePosixPath(path).relative_to("wiki").as_posix() for path in REQUIRED_WIKI_DOCUMENTS
    }
    required_document_issues = [
        item
        for item in lint_result.get("findings", [])
        if _normalized_lint_page(item) in required_relatives
        and item.get("code")
        in {"frontmatter", "invalid_source", "missing_source", "stale_source"}
    ]
    critical_count = int(lint_result.get("summary", {}).get("critical", 0))
    prerequisites_ready = (
        not missing
        and not business_coverage["structural_issues"]
        and not capability_coverage["structural_issues"]
        and not capability_coverage["analysis_gaps"]
        and not capability_source_issues
        and analyzed_id == discovery_id
        and not required_document_issues
        and critical_count == 0
        and coverage["status"] == "complete"
    )
    pack_plan: dict[str, Any] | None = None
    pack_error: str | None = None
    if prerequisites_ready:
        try:
            pack_plan = plan_ba_sources(
                root, pages, settings, business_coverage, coverage
            )
        except ExportError as exc:
            pack_error = str(exc)
            warnings.append(f"BA／SA source pack 尚未可產生：{pack_error}")
    else:
        pack_error = "mandatory documents, BA structure, coverage, or deterministic lint is incomplete"
    documents_dlp = (
        pack_plan["documents_dlp"] if pack_plan else _not_run_dlp("documents")
    )
    sources_dlp = pack_plan["sources_dlp"] if pack_plan else _not_run_dlp("sources")
    dlp = {
        "profile": DLP_PROFILE,
        "analysis": analysis_dlp,
        "documents": documents_dlp,
        "sources": sources_dlp,
        # Schema-v5 names remain aliases for one migration cycle.
        "managed_wiki": documents_dlp,
        "payload": sources_dlp,
    }
    plan_payload = _pack_plan_payload(pack_plan, pack_error)
    ready = prerequisites_ready and pack_plan is not None and all(
        report["status"] in {"passed", "passed_with_masking"}
        for report in (documents_dlp, sources_dlp)
    )
    flow_integrity = (
        pack_plan.get("flow_integrity", {})
        if pack_plan
        else {
            "status": "blocked" if business_coverage["process_quality"]["blocking_issues"] else "not_run",
            "process_count": 0,
            "checked_processes": [],
            "embedded_requirement_count": 0,
            "embedded_rule_count": 0,
            "gap_classifications": {},
            "issues": [],
            "blocking_analysis_issues": business_coverage["process_quality"]["blocking_issues"],
        }
    )
    inventory_hash, preflight_id = _preflight_identity(
        root, settings, pages, scan, lint_result, dlp, plan_payload
    )
    result = {
        "ok": True,
        "mode": "preflight",
        "preflight_schema_version": PREFLIGHT_SCHEMA_VERSION,
        "audience": AUDIENCE,
        "knowledge_contract": KNOWLEDGE_CONTRACT,
        "retrieval": retrieval_contract_payload(),
        "discovery_schema_version": DISCOVERY_SCHEMA_VERSION,
        "discovery_id": discovery_id,
        "discovery_hash": discovery_hash,
        "scan_schema_version": scan.get("scan_schema_version", DISCOVERY_SCHEMA_VERSION),
        "scan_snapshot_id": scan.get("snapshot_id"),
        "capability_preview": capability_preview(
            pages, scan, discovery_id, capability_coverage
        ),
        "preflight_id": preflight_id,
        "inventory_hash": inventory_hash,
        "ready_to_export": ready,
        "scan_profile": settings.scan_profile,
        "source_policy": {
            "business_source_paths": list(settings.business_source_paths),
            "content_mode": settings.content_mode,
            "raw_source_content_included": False,
            "analysis_include_tests": settings.analysis_include_tests,
        },
        "scope": {
            "included": [
                "business_documentation",
                "runtime_source",
                "runtime_config",
                "data_schema",
                "documentation",
                "behavioral_test",
                "ci_cd",
                "iac",
                "engineering_tooling",
            ],
            "excluded": [
                "dependencies",
                "generated",
                "binary",
                "credentials",
            ]
            + (["framework_adapters"] if settings.scan_profile == "target" else []),
            "project_owned": [
                "runtime_source",
                "runtime_config",
                "data_schema",
                "documentation",
                "behavioral_test",
                "ci_cd",
                "iac",
                "engineering_tooling",
            ],
        },
        "inventory": scan,
        "coverage": coverage,
        "business_coverage": business_coverage,
        "capability_coverage": capability_coverage,
        "flow_integrity": flow_integrity,
        "limits": limits_payload(settings),
        "dlp": dlp,
        "pack_plan": plan_payload,
        "wiki_pages": len(pages),
        "lint": {
            "deterministic_status": lint_result.get("deterministic_status"),
            "semantic_status": lint_result.get("semantic_status"),
            "overall_status": lint_result.get("overall_status"),
            "summary": lint_result.get("summary", {}),
            "findings": lint_result.get("findings", []),
        },
        "required_document_issues": required_document_issues,
        "skipped": skipped,
        "warnings": warnings,
    }
    if _capture is not None:
        _capture.clear()
        _capture.update(
            {
                "settings_fingerprint": _settings_fingerprint(settings, root),
                "pages": tuple(pages),
                "skipped": tuple(dict(item) for item in skipped),
                "warnings": tuple(warnings),
                "scan": scan,
                "business_coverage": business_coverage,
                "capability_coverage": capability_coverage,
                "code_coverage": coverage,
                "analysis_dlp": analysis_dlp,
                "plan_result": pack_plan,
                "preflight": result,
            }
        )
    return result


def build_pack(
    root: Path,
    output: Path,
    settings: Settings,
    *,
    prepared: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Build from the exact in-memory bytes validated by one readiness pass."""

    captured: dict[str, Any] = {} if prepared is None else prepared
    if prepared is None:
        build_preflight(root, settings, _capture=captured)
    if captured.get("settings_fingerprint") != _settings_fingerprint(settings, root):
        raise ExportError("prepared export settings do not match apply settings")
    preflight = captured.get("preflight")
    if not isinstance(preflight, dict) or not preflight.get("ready_to_export"):
        raise ExportError("preflight is not ready to export")
    plan_result = captured.get("plan_result")
    if not isinstance(plan_result, dict):
        raise ExportError("prepared export has no complete BA/SA source plan")

    _recover_pending_output(output)
    pages = list(captured["pages"])
    skipped = [dict(item) for item in captured["skipped"]]
    warnings = list(captured["warnings"])
    scan = captured["scan"]
    business_coverage = captured["business_coverage"]
    capability_coverage = captured["capability_coverage"]
    code_coverage = captured["code_coverage"]
    analysis_dlp = captured["analysis_dlp"]
    materialized = plan_result["materialized"]
    documents = plan_result["documents"]

    entries = [source_manifest_entry(unit, filename, output_sha) for unit, filename, output_sha in materialized]
    document_entries = [
        document_manifest_entry(
            unit,
            filename,
            output_sha,
            plan_result["document_metadata"][unit.logical_source_id],
        )
        for unit, filename, output_sha in documents
    ]
    previous_manifest = load_previous_manifest(output)
    previous = previous_by_id(previous_manifest, output)
    actions = build_actions(entries, previous)
    previous_schema = previous_manifest.get("schema_version") if previous_manifest else None
    previous_contract = (
        previous_manifest.get("retrieval", {}).get("contract")
        if previous_manifest and isinstance(previous_manifest.get("retrieval"), dict)
        else None
    )
    requires_full_rebuild = bool(
        previous_manifest
        and (
            previous_schema != EXPORT_SCHEMA_VERSION
            or previous_contract != RETRIEVAL_CONTRACT
        )
    )
    migration = {
        "requires_full_rebuild": requires_full_rebuild,
        "from_schema_version": previous_schema,
        "reason": (
            "previous source pack is not schema v6 codebase-ba-sa-retrieval-v1; replace all BA-only or legacy static sources in the same Notebook"
            if requires_full_rebuild
            else None
        ),
    }
    output_relative = repo_relative(output, root)
    config_relative = repo_relative(settings.config_path, root) if settings.config_path else None
    manifest = {
        "schema_version": EXPORT_SCHEMA_VERSION,
        "audience": AUDIENCE,
        "knowledge_contract": KNOWLEDGE_CONTRACT,
        "discovery_id": preflight["discovery_id"],
        "preflight_id": preflight["preflight_id"],
        "scan_schema_version": preflight.get("scan_schema_version", DISCOVERY_SCHEMA_VERSION),
        "scan_snapshot_id": preflight.get("scan_snapshot_id"),
        "generated_at": datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z"),
        "git_revision": git_revision(root),
        "profile": settings.profile,
        "project": root.name,
        "output_directory": output_relative,
        "config": config_relative,
        "source_policy": {
            "business_source_paths": list(settings.business_source_paths),
            "content_mode": settings.content_mode,
            "raw_source_content_included": False,
            "analysis_include_tests": settings.analysis_include_tests,
        },
        "retrieval": retrieval_contract_payload(),
        "migration": migration,
        "limits": limits_payload(settings),
        "dlp": {
            "profile": DLP_PROFILE,
            "analysis": analysis_dlp,
            "documents": plan_result["documents_dlp"],
            "sources": plan_result["sources_dlp"],
            # Schema-v5 names remain aliases for one migration cycle.
            "managed_wiki": plan_result["managed_wiki_dlp"],
            "payload": plan_result["payload_dlp"],
        },
        "scan": scan_summary(scan),
        "coverage": {
            **code_coverage,
            "documentation_groups": sorted(
                {
                    unit.group
                    for unit, _, _ in materialized
                    if unit.kind == "capability_documentation"
                }
            ),
        },
        "business_coverage": business_coverage,
        "capability_coverage": capability_coverage,
        "document_count": len(document_entries),
        "documents": document_entries,
        "document_source_mapping": plan_result["document_source_mapping"],
        "flow_integrity": plan_result.get("flow_integrity", {}),
        "source_count": len(entries),
        "sources": entries,
        "omitted_evidence": [],
        "omitted_traceability": [],
        "skipped": skipped,
        "warnings": warnings,
    }
    plan = upload_plan_content(
        len(entries),
        settings.available_source_slots,
        actions,
        [],
        warnings,
        migration,
        plan_result.get("flow_integrity"),
    )
    files: dict[str, bytes] = {
        "manifest.json": _json_bytes(manifest),
        "upload-plan.md": plan.encode("utf-8"),
        "README.md": readme_content().encode("utf-8"),
        "governance.md": governance_content().encode("utf-8"),
    }
    files.update({filename: unit.content.encode("utf-8") for unit, filename, _ in documents})
    files.update({filename: unit.content.encode("utf-8") for unit, filename, _ in materialized})
    return {
        "manifest": manifest,
        "actions": actions,
        "files": files,
        "output": output_relative,
        "source_count": len(entries),
        "warnings": warnings,
        "skipped_count": len(skipped),
        "omitted_evidence_count": 0,
    }


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="export-notebooklm.py")
    parser.add_argument("--root", type=Path, default=Path("."))
    parser.add_argument("--output", type=Path)
    parser.add_argument("--config", type=Path)
    action = parser.add_mutually_exclusive_group()
    action.add_argument("--preflight", action="store_true")
    action.add_argument("--apply", action="store_true")
    parser.add_argument("--preflight-id")
    parser.add_argument("--discovery-id")
    parser.add_argument("--format", choices=("json", "text"), default="text")
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    configure_utf8_stdio()
    args = build_parser().parse_args(argv)
    try:
        # Keep the caller-provided root lexical long enough to reject a root
        # symlink/reparse point before resolve() can hide that boundary.
        if _is_reparse_point(args.root):
            raise ExportError(f"root must not be a symlink or reparse point: {args.root}")
        root = args.root.resolve()
        if not root.is_dir():
            raise ExportError(f"root is not a directory: {root}")
        config_path = None
        if args.config:
            config_path = args.config if args.config.is_absolute() else root / args.config
        settings = load_settings(root, config_path)
        settings = apply_output_override(root, settings, args.output)
        if args.preflight:
            if args.preflight_id or args.discovery_id:
                raise ExportError(
                    "--preflight-id and --discovery-id are valid only with --apply"
                )
            result = build_preflight(root, settings)
        else:
            if not args.apply:
                raise ExportError(
                    "direct export is disabled; run --preflight, then use "
                    "--apply --discovery-id <confirmed-id> --preflight-id <latest-id>"
                )
            if not args.preflight_id:
                raise ExportError("--apply requires --preflight-id from the latest preflight")
            if not args.discovery_id:
                raise ExportError(
                    "--apply requires --discovery-id from the user-confirmed discovery preview"
                )
            prepared: dict[str, Any] = {}
            preflight = build_preflight(root, settings, _capture=prepared)
            if args.discovery_id != preflight["discovery_id"]:
                raise ExportError(
                    "discovery_id no longer matches the current raw source scope or configuration; "
                    "run discovery preview and obtain confirmation again"
                )
            if args.preflight_id != preflight["preflight_id"]:
                raise ExportError(
                    "preflight_id no longer matches the current Wiki, inventory, or configuration; "
                    "run --preflight again"
                )
            if not preflight["ready_to_export"]:
                plan_error = preflight.get("pack_plan", {}).get("error")
                raise ExportError(
                    "preflight is not ready to export; complete mandatory baselines and BA/SA pairs, full "
                    "codebase disposition, and deterministic lint requirements"
                    + (f"; payload plan: {plan_error}" if plan_error else "")
                )
            output = root / Path(*PurePosixPath(settings.output_directory).parts)
            _reject_symlink_components(root, output, "output")
            output = output.resolve()
            output_relative = repo_relative(output, root)
            if output == root or output_relative == ".":
                raise ExportError("output must be a child directory of repository root")
            result = build_pack(root, output, settings, prepared=prepared)

            def verify_unchanged_apply_snapshot() -> None:
                try:
                    latest_settings = load_settings(root, config_path)
                    latest_settings = apply_output_override(root, latest_settings, args.output)
                except (ExportError, OSError) as exc:
                    raise ExportError(
                        f"configuration changed during apply; prior output was preserved: {exc}"
                    ) from exc
                if _settings_fingerprint(latest_settings, root) != _settings_fingerprint(
                    settings, root
                ):
                    raise ExportError(
                        "configuration changed during apply; prior output was preserved"
                    )
                # Revalidate all input bytes and scope under the output lock.
                # Lint, DLP and BA/SA planning are deterministic for those exact
                # bytes and settings; rebuilding them cannot detect extra drift.
                latest_pages, _, _ = collect_wiki_pages(root)
                latest_scan = scan_project(root, latest_settings, latest_pages)
                if (_discovery_identity(root, latest_settings, latest_scan)[1] != preflight["discovery_id"]
                    or [(page.path, page.digest) for page in latest_pages] !=
                       [(page.path, page.digest) for page in prepared["pages"]]):
                    raise ExportError(
                        "repository inputs changed during apply; prior output was preserved"
                    )

            commit_output(
                output,
                result.pop("files"),
                load_previous_manifest(output),
                pre_commit_check=verify_unchanged_apply_snapshot,
            )
            result["ok"] = True
            result["mode"] = "apply"
            result["preflight_id"] = preflight["preflight_id"]
            result["discovery_id"] = preflight["discovery_id"]
    except (ExportError, OSError) as exc:
        result = {"ok": False, "error": str(exc)}
        if args.format == "json":
            print(json.dumps(result, ensure_ascii=False, indent=2))
        else:
            print(f"NotebookLM export failed: {exc}")
        return 2

    if args.format == "json":
        print(json.dumps(result, ensure_ascii=False, indent=2, sort_keys=True))
    elif args.preflight:
        inventory = result["inventory"]
        print(
            "NotebookLM preflight: "
            f"included={inventory['included_count']}, "
            f"excluded_files={inventory['excluded_count']}, "
            f"excluded_roots={inventory['excluded_root_count']}, "
            f"uncovered={len(inventory['uncovered_paths'])}, "
            f"ready={str(result['ready_to_export']).lower()}"
        )
        print(f"Discovery ID: {result['discovery_id']}")
        print(f"Preflight ID: {result['preflight_id']}")
        dlp = result["dlp"]
        for phase in ("analysis", "managed_wiki", "payload"):
            phase_report = dlp[phase]
            print(
                "DLP: "
                f"phase={phase}, profile={dlp['profile']}, "
                f"status={phase_report['status']}, "
                f"findings={phase_report['finding_count']}, "
                f"masked={phase_report['masked_count']}"
            )
        for warning in result["warnings"]:
            print(f"Warning: {warning}")
    else:
        actions = result["actions"]
        print(
            "NotebookLM export: "
            f"{result['source_count']} sources; "
            + ", ".join(f"{key}={len(actions[key])}" for key in actions)
        )
        print(f"Output: {result['output']}")
        for warning in result["warnings"]:
            print(f"Warning: {warning}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
