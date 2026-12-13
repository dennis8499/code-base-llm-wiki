"""Bind discovery to raw files and preflight to reviewed Wiki and payload."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Sequence

from notebooklm_analysis import retrieval_contract_payload
from notebooklm_models import (
    DISCOVERY_SCHEMA_VERSION, InputFile, KNOWLEDGE_CONTRACT, PREFLIGHT_SCHEMA_VERSION,
    RETRIEVAL_CONTRACT, Settings,
)
from notebooklm_settings import repo_relative
from project_scanner import _is_transaction_artifact
from transaction_io import sha256_bytes


def _settings_fingerprint(settings: Settings, root: Path) -> dict[str, Any]:
    return {
        "profile": settings.profile,
        "scan_profile": settings.scan_profile,
        "content_mode": settings.content_mode,
        "analysis_include_tests": settings.analysis_include_tests,
        "output_directory": settings.output_directory,
        "source_limit": settings.source_limit,
        "reserved_source_slots": settings.reserved_source_slots,
        "max_source_bytes": settings.max_source_bytes,
        "max_source_words": settings.max_source_words,
        "scan_max_file_bytes": settings.scan_max_file_bytes,
        "scan_max_total_bytes": settings.scan_max_total_bytes,
        "business_source_paths": list(settings.business_source_paths),
        "extra_paths": list(settings.extra_paths),
        "exclude_paths": list(settings.exclude_paths),
        "dlp_profile": settings.dlp_profile,
        "config": repo_relative(settings.config_path, root) if settings.config_path else None,
    }


def _discovery_identity(
    root: Path, settings: Settings, scan: dict[str, Any]
) -> tuple[str, str]:
    """Bind confirmation to the raw safe source inventory."""

    def is_volatile(item: dict[str, Any]) -> bool:
        reason = str(item.get("reason", ""))
        path = str(item.get("path", "")).replace("\\", "/")
        return reason in {"binary_or_generated", "export_output", "wiki_knowledge_layer"} or (
            path == ".test-tmp" or path.startswith(".test-tmp/")
        )

    def is_export_artifact(item: dict[str, Any]) -> bool:
        path = str(item.get("path", ""))
        return item.get("reason") == "export_output" or _is_transaction_artifact(path)

    material = {
        "schema_version": DISCOVERY_SCHEMA_VERSION,
        "scan_schema_version": scan.get("scan_schema_version", DISCOVERY_SCHEMA_VERSION),
        "snapshot_id": scan.get("snapshot_id"),
        "knowledge_contract": KNOWLEDGE_CONTRACT,
        "retrieval_contract": RETRIEVAL_CONTRACT,
        "settings": _settings_fingerprint(settings, root),
        "inventory": [
            {
                "path": item["path"],
                "category": item["category"],
                "byte_count": item["byte_count"],
                "sha256": item["sha256"],
            }
            for item in scan["included"]
        ],
        "excluded": [
            {"path": item["path"], "reason": item["reason"]}
            for item in scan["excluded"]
            if not is_export_artifact(item) and not is_volatile(item)
        ],
        # Directory counts and byte totals intentionally stay out of the ID.
        "excluded_roots": [
            {"path": item["path"], "reason": item["reason"]}
            for item in scan["excluded_roots"]
            if not is_export_artifact(item) and not is_volatile(item)
        ],
        "skipped": [
            item for item in scan.get("skipped", []) if not is_volatile(item)
        ],
        "read_issues": [
            item for item in scan.get("read_issues", []) if not is_volatile(item)
        ],
        "entrypoint_candidates": scan.get("entrypoint_candidates", []),
    }
    digest = sha256_bytes(
        json.dumps(
            material, ensure_ascii=False, sort_keys=True, separators=(",", ":")
        ).encode("utf-8")
    )
    return digest, f"sha256:{digest}"


def _preflight_identity(
    root: Path,
    settings: Settings,
    pages: Sequence[InputFile],
    scan: dict[str, Any],
    lint_result: dict[str, Any],
    dlp: dict[str, Any],
    pack_plan: dict[str, Any],
) -> tuple[str, str]:
    material = {
        "schema_version": PREFLIGHT_SCHEMA_VERSION,
        "retrieval": retrieval_contract_payload(),
        "settings": _settings_fingerprint(settings, root),
        "wiki": [{"path": page.path, "sha256": page.digest} for page in pages],
        "inventory": [
            {"path": item["path"], "sha256": item["sha256"]}
            for item in scan["included"]
        ],
        "scan_schema_version": scan.get("scan_schema_version", DISCOVERY_SCHEMA_VERSION),
        "scan_snapshot_id": scan.get("snapshot_id"),
        "read_issues": scan.get("read_issues", []),
        "entrypoint_candidates": scan.get("entrypoint_candidates", []),
        "required_documents": scan["required_documents"],
        "deterministic_findings": lint_result.get("findings", []),
        "dlp": dlp,
        "pack_plan": pack_plan,
    }
    inventory_hash = sha256_bytes(
        json.dumps(material, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode(
            "utf-8"
        )
    )
    return inventory_hash, f"sha256:{inventory_hash}"
