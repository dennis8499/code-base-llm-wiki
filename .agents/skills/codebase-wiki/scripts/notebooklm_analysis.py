"""Assess BA/SA requirements, capability pairs and process evidence."""
from __future__ import annotations

import re
from collections import Counter
from pathlib import Path, PurePosixPath
from typing import Any, Iterable, Sequence

from frontmatter import parse_frontmatter_text
from notebooklm_inventory import required_document_coverage
from notebooklm_models import (
    ANALYZED_DISCOVERY_PATTERN, AUDIENCE, CAPABILITY_DOCUMENT_PROFILES, CAPABILITY_ID_PATTERN,
    COVERAGE_LEDGER_PATH, DISCOVERY_SCHEMA_VERSION, ExportError, InputFile,
    KNOWLEDGE_CONTRACT, MAX_PRIMARY_SOURCE_GROUPS, QUERY_INDEX_SOURCE_ID,
    REQUIRED_BA_DOCUMENTS, RETRIEVAL_CONTRACT, SHARED_BUSINESS_CONTEXT_SOURCE_ID,
    SOURCE_LOCATOR_PATTERN,
)
from notebooklm_settings import validate_relative_config_path


# ``analysis_status`` is deliberately separate from ``coverage_status``.  The
# former says whether the analyst has completed the evidence trace; the latter
# says how much of the business baseline is supported.  Existing Wiki pages may
# omit the field and are treated as legacy pages during migration.  New pages
# created from the templates carry the field and therefore receive the strict
# flow checks below.
FLOW_ANALYSIS_STATUSES = {
    "untraced",
    "traced",
    "complete",  # accepted alias for hand-authored pages
    "evidence-gap",
    "business-confirmation",
}
FLOW_GAP_CLASSIFICATIONS = {
    "none",
    "analysis-gap",
    "evidence-gap",
    "business-confirmation",
}
FLOW_STRICT_STATUSES = {"traced", "complete", "evidence-gap", "business-confirmation"}
FLOW_BLOCKING_STATUSES = {"untraced"}
FLOW_SECTION_ALIASES = {
    "purpose_scope": ("業務目的與範圍", "業務目的", "功能目的"),
    "actors": ("角色", "角色與權限", "利害關係人與角色"),
    "trigger_preconditions": ("觸發與前置條件", "觸發、前置條件", "前置條件"),
    "main_flow": ("主流程", "主要流程", "端到端流程"),
    "alternate_exceptions": ("替代與例外流程", "替代流程與例外", "例外流程"),
    "rules": ("業務規則", "規則", "業務規則與例外"),
    "state_data": ("輸入、輸出與狀態轉換", "輸入、輸出與狀態", "資料、狀態與轉換"),
    "downstream": ("上下游影響", "下游影響", "跨功能影響"),
    "success": ("成功結果", "結果與例外", "業務結果"),
    "gaps": ("待確認事項", "缺口與待確認", "分析缺口"),
}
FLOW_REQUIRED_SECTIONS = tuple(FLOW_SECTION_ALIASES)
ANALYSIS_STATUS_ALIASES = {"complete": "traced"}


def slugify(value: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", value.lower()).strip("-")
    return slug or "project"


def retrieval_contract_payload() -> dict[str, Any]:
    """Describe the source-side query contract exposed by the exporter."""

    return {
        "contract": RETRIEVAL_CONTRACT,
        "audience": AUDIENCE,
        "knowledge_contract": KNOWLEDGE_CONTRACT,
        "router_source": QUERY_INDEX_SOURCE_ID,
        "navigation_source": "project-map",
        "shared_context_source": SHARED_BUSINESS_CONTEXT_SOURCE_ID,
        "max_primary_source_groups": MAX_PRIMARY_SOURCE_GROUPS,
        "instructions_location": "README.md",
        "document_roles": ["ba", "sa"],
    }


def _active_capability_ids(pages: Sequence[InputFile]) -> list[str]:
    """Return stable capabilities declared by active code-backed requirements."""

    values = {
        str(frontmatter.get("capability_id"))
        for page in pages
        if (frontmatter := parse_frontmatter_text(page.text)).get("status") == "active"
        and frontmatter.get("type") == "business-requirement"
        and isinstance(frontmatter.get("capability_id"), str)
        and str(frontmatter.get("capability_id")).startswith("cap-")
    }
    return sorted(values)


def _observed_capability_id(path: str) -> str:
    """Create a stable preview-only ID for raw evidence awaiting analysis."""

    without_suffix = PurePosixPath(path).with_suffix("").as_posix()
    return f"cap-observed-{slugify(without_suffix)}"


def _requirement_capabilities(pages: Sequence[InputFile]) -> dict[str, str]:
    result: dict[str, str] = {}
    for page in pages:
        frontmatter = parse_frontmatter_text(page.text)
        capability_id = frontmatter.get("capability_id")
        if (
            frontmatter.get("type") == "business-requirement"
            and frontmatter.get("status") == "active"
            and isinstance(capability_id, str)
            and CAPABILITY_ID_PATTERN.fullmatch(capability_id)
        ):
            result[Path(page.path).stem] = capability_id
    return result


def capability_preview(
    pages: Sequence[InputFile],
    scan: dict[str, Any],
    discovery_id: str,
    capability_coverage: dict[str, Any],
) -> dict[str, Any]:
    """Describe every known capability and every safe input still needing analysis."""

    coverage_by_id = {
        item["capability_id"]: item
        for item in capability_coverage.get("capabilities", [])
    }
    requirement_capabilities = _requirement_capabilities(pages)
    observed_by_capability: dict[str, set[str]] = {
        capability_id: set() for capability_id in _active_capability_ids(pages)
    }
    for item in scan.get("coverage_dispositions", []):
        for requirement in item.get("requirements", []):
            capability_id = requirement_capabilities.get(requirement)
            if capability_id:
                observed_by_capability.setdefault(capability_id, set()).add(item["path"])

    pending = sorted(
        set(scan.get("uncovered_paths", [])) | set(scan.get("analysis_gap_paths", []))
    )
    for path in pending:
        observed_by_capability.setdefault(_observed_capability_id(path), set()).add(path)

    capabilities: list[dict[str, Any]] = []
    active_ids = set(_active_capability_ids(pages))
    for capability_id in sorted(observed_by_capability):
        coverage_item = coverage_by_id.get(capability_id, {})
        documents = coverage_item.get("documents", {})
        document_coverage = {
            role: (
                str(documents[role].get("coverage_status") or "active")
                if role in documents
                else "missing"
            )
            for role in ("ba", "sa")
        }
        capabilities.append(
            {
                "capability_id": capability_id,
                "discovery_status": (
                    "documented" if capability_id in active_ids else "pending-analysis"
                ),
                "observed_sources": sorted(observed_by_capability[capability_id]),
                "ba_document": f"wiki/synthesis/{capability_id}-ba.md",
                "sa_document": f"wiki/synthesis/{capability_id}-sa.md",
                "document_coverage": document_coverage,
            }
        )

    unreadable = sorted(
        item["path"]
        for item in scan.get("excluded", [])
        if item.get("reason") == "unreadable"
    )
    included_paths = sorted(item["path"] for item in scan.get("included", []))
    declared_missing = sorted(
        source
        for source in scan.get("declared_source_paths", [])
        if not any(path == source or path.startswith(source.rstrip("/") + "/") for path in included_paths)
    )
    return {
        "discovery_id": discovery_id,
        "capabilities": capabilities,
        "pending_analysis": pending,
        "evidence_gaps": list(capability_coverage.get("evidence_gaps", [])),
        "source_differences": {
            "uncovered": sorted(scan.get("uncovered_paths", [])),
            "analysis_gaps": sorted(scan.get("analysis_gap_paths", [])),
            "declared_not_in_safe_inventory": declared_missing,
        },
        "included_sources": included_paths,
        "entrypoint_candidates": list(scan.get("entrypoint_candidates", [])),
        "entrypoint_count": int(scan.get("entrypoint_count", 0)),
        "scan_snapshot_id": scan.get("snapshot_id"),
        "scan_schema_version": scan.get("scan_schema_version", DISCOVERY_SCHEMA_VERSION),
        "coverage_schema_version": scan.get("coverage_schema_version", 1),
        "legacy_prefix_paths": list(scan.get("legacy_prefix_paths", [])),
        "read_issues": list(scan.get("read_issues", [])),
        "excluded": [
            {"path": item["path"], "reason": item["reason"]}
            for item in scan.get("excluded", [])
        ],
        "excluded_roots": [
            {"path": item["path"], "reason": item["reason"]}
            for item in scan.get("excluded_roots", [])
        ],
        "unreadable": unreadable,
    }


def analyzed_discovery_id(pages: Sequence[InputFile]) -> str | None:
    ledger = next((page for page in pages if page.path == COVERAGE_LEDGER_PATH), None)
    if ledger is None:
        return None
    matches = ANALYZED_DISCOVERY_PATTERN.findall(ledger.text)
    return matches[0] if len(set(matches)) == 1 else None


def _clean_query_value(value: str) -> str:
    return " ".join(value.replace("`", "'").split())


def _frontmatter_strings(value: Any) -> list[str]:
    if isinstance(value, str):
        return [_clean_query_value(value)] if value.strip() else []
    if isinstance(value, list):
        return [
            _clean_query_value(item)
            for item in value
            if isinstance(item, str) and item.strip()
        ]
    return []


def notebooklm_role(page: InputFile) -> str | None:
    value = parse_frontmatter_text(page.text).get("notebooklm_role")
    return value if value in {"business", "analysis", "traceability", "exclude"} else None


def pages_for_role(pages: Iterable[InputFile], role: str) -> list[InputFile]:
    return [page for page in pages if notebooklm_role(page) == role]


def _wiki_link_targets(text: str) -> set[str]:
    return {
        PurePosixPath(raw.split("|", 1)[0].split("#", 1)[0].strip()).stem
        for raw in re.findall(r"\[\[([^\]]+)\]\]", text)
        if raw.split("|", 1)[0].split("#", 1)[0].strip()
    }


def _markdown_h2_sections(text: str) -> dict[str, str]:
    """Collect level-two Markdown sections while retaining nested content."""

    sections: dict[str, list[str]] = {}
    current: str | None = None
    for line in text.splitlines():
        match = re.match(r"^##\s+(.+?)\s*$", line)
        if match:
            current = _clean_query_value(match.group(1))
            sections.setdefault(current, [])
            continue
        if current is not None:
            sections[current].append(line)
    return {heading: "\n".join(lines).strip() for heading, lines in sections.items()}


def _section_for_key(sections: dict[str, str], key: str) -> tuple[str, str] | None:
    aliases = FLOW_SECTION_ALIASES[key]
    for heading, content in sections.items():
        normalized = re.sub(r"[：:、，,\s]", "", heading).lower()
        for alias in aliases:
            alias_normalized = re.sub(r"[：:、，,\s]", "", alias).lower()
            if normalized == alias_normalized or alias_normalized in normalized:
                return heading, content
    return None


def _meaningful_flow_text(text: str) -> bool:
    """Return whether a section contains analysis rather than a blank template."""

    if not text:
        return False
    value = re.sub(r"<!--.*?-->", "", text, flags=re.DOTALL)
    value = re.sub(r"^\s*\|?\s*:?-{2,}:?\s*\|.*$", "", value, flags=re.MULTILINE)
    value = re.sub(r"^\s*(?:保留|請填寫|待填寫|TODO|TBD)\b.*$", "", value, flags=re.MULTILINE | re.IGNORECASE)
    value = re.sub(r"^\s*[-*]?\s*\[\[[^\]]+\]\]\s*$", "", value, flags=re.MULTILINE)
    value = re.sub(r"\{[^}\n]+\}", "", value)
    value = re.sub(r"^\s*[-*]\s*$", "", value, flags=re.MULTILINE)
    return bool(value.strip())


def _flow_step_count(text: str) -> int:
    """Count concrete process rows or numbered/listed steps in a flow section."""

    table_rows = 0
    for line in text.splitlines():
        stripped = line.strip()
        if not (stripped.startswith("|") and stripped.endswith("|")):
            continue
        cells = [cell.strip() for cell in stripped.strip("|").split("|")]
        if not cells or all(re.fullmatch(r":?-{2,}:?", cell) for cell in cells):
            continue
        first = cells[0].lower()
        if first in {"步驟", "step", "序號", "#"}:
            continue
        concrete = [cell for cell in cells if cell and not re.fullmatch(r"\{[^}]+\}", cell)]
        if len(cells) >= 3 and len(concrete) >= 3:
            table_rows += 1
    if table_rows:
        return table_rows
    return sum(
        1
        for line in text.splitlines()
        if re.match(r"^\s*(?:\d+[.)]|[-*])\s+\S+", line)
    )


def _flow_step_detail_present(text: str) -> bool:
    """Require step-level evidence fields instead of accepting a short outline."""

    detail_lines: list[str] = []
    data_rows: list[list[str]] = []
    for line in text.splitlines():
        stripped = line.strip()
        if stripped.startswith("|") and stripped.endswith("|"):
            cells = [cell.strip() for cell in stripped.strip("|").split("|")]
            if not cells or cells[0].lower() in {"步驟", "step", "序號", "#"}:
                continue
            if all(re.fullmatch(r":?-{2,}:?", cell) for cell in cells):
                continue
            data_rows.append(cells)
        detail_lines.append(line)
    detail_signals = (
        ("觸發", "條件", "前置"),
        ("資料", "讀取", "寫入", "輸入", "輸出"),
        ("狀態", "轉換", "前狀態", "後狀態"),
        ("成功", "結果", "回傳"),
        ("失敗", "例外", "阻擋", "重試", "回復", "回滾"),
        ("來源", "定位", "evidence", "`"),
    )
    normalized = "\n".join(detail_lines).lower()
    signal_count = sum(
        1
        for signals in detail_signals
        if any(signal.lower() in normalized for signal in signals)
    )
    if signal_count >= 4:
        return True
    for cells in data_rows:
        concrete = [cell for cell in cells[1:] if cell and not re.fullmatch(r"\{[^}]+\}", cell)]
        if len(cells) >= 7 and len(concrete) >= 4:
            return True
    return False


def _flow_analysis_status(frontmatter: dict[str, Any]) -> str:
    value = frontmatter.get("analysis_status")
    if value is None:
        return "legacy"
    if not isinstance(value, str):
        return "invalid"
    normalized = ANALYSIS_STATUS_ALIASES.get(value, value)
    return normalized if normalized in FLOW_ANALYSIS_STATUSES else "invalid"


def _flow_gap_classification(frontmatter: dict[str, Any], status: str) -> str:
    value = frontmatter.get("gap_classification")
    if isinstance(value, str) and value in FLOW_GAP_CLASSIFICATIONS:
        return value
    if status == "untraced":
        return "analysis-gap"
    if status == "evidence-gap":
        return "evidence-gap"
    if status == "business-confirmation":
        return "business-confirmation"
    return "none"


def process_flow_quality(page: InputFile) -> dict[str, Any]:
    """Assess the depth of one business-process page.

    Legacy pages without ``analysis_status`` remain readable and do not block
    an existing pack.  Pages produced from the updated template opt into the
    strict contract: every flow section must be present, the main flow must
    contain a concrete step, and an unfinished trace is a processing gap.
    """

    frontmatter = parse_frontmatter_text(page.text)
    status = _flow_analysis_status(frontmatter)
    classification = _flow_gap_classification(frontmatter, status)
    sections = _markdown_h2_sections(_without_frontmatter(page.text))
    missing_sections: list[str] = []
    section_headings: dict[str, str] = {}
    section_content: dict[str, str] = {}
    for key in FLOW_REQUIRED_SECTIONS:
        match = _section_for_key(sections, key)
        if match is None or not _meaningful_flow_text(match[1]):
            missing_sections.append(key)
            continue
        section_headings[key] = match[0]
        section_content[key] = match[1]

    step_count = _flow_step_count(section_content.get("main_flow", ""))
    issues: list[str] = []
    if status == "invalid":
        issues.append(f"invalid analysis_status in business process: {page.path}")
    elif status in FLOW_BLOCKING_STATUSES:
        issues.append(f"flow analysis not completed: {page.path}")
    elif status in FLOW_STRICT_STATUSES:
        if classification == "analysis-gap":
            issues.append(f"analysis-gap classification conflicts with completed flow: {page.path}")
        if missing_sections:
            issues.append(
                f"flow is incomplete: {page.path}; missing sections: "
                + ", ".join(missing_sections)
            )
        if step_count < 1:
            issues.append(f"flow has no concrete main-flow step: {page.path}")
        elif not _flow_step_detail_present(section_content.get("main_flow", "")):
            issues.append(
                f"flow lacks step-level trigger/data/state/failure detail: {page.path}"
            )

    return {
        "path": page.path,
        "analysis_status": status,
        "gap_classification": classification,
        "strict": status in FLOW_STRICT_STATUSES or status in FLOW_BLOCKING_STATUSES,
        "missing_sections": missing_sections,
        "step_count": step_count,
        "section_headings": section_headings,
        "blocking_issues": sorted(set(issues)),
    }


def process_flow_coverage(pages: Sequence[InputFile]) -> dict[str, Any]:
    """Return process-depth coverage and the distinct reasons for any gap."""

    active = [
        page
        for page in pages
        if parse_frontmatter_text(page.text).get("type") == "business-process"
        and parse_frontmatter_text(page.text).get("status") == "active"
    ]
    items = [process_flow_quality(page) for page in active]
    blocking = sorted(
        {
            issue
            for item in items
            for issue in item["blocking_issues"]
        }
    )
    by_status = Counter(item["analysis_status"] for item in items)
    analysis_gaps = sorted(
        item["path"]
        for item in items
        if item["gap_classification"] == "analysis-gap"
    )
    evidence_gaps = sorted(
        item["path"]
        for item in items
        if item["gap_classification"] == "evidence-gap"
    )
    business_confirmation_gaps = sorted(
        item["path"]
        for item in items
        if item["gap_classification"] == "business-confirmation"
    )
    if blocking:
        status = "gap"
    elif analysis_gaps or evidence_gaps or business_confirmation_gaps or by_status.get("legacy"):
        status = "partial"
    else:
        status = "covered"
    return {
        "status": status,
        "total": len(
            [
                page
                for page in pages
                if parse_frontmatter_text(page.text).get("type") == "business-process"
            ]
        ),
        "active": len(active),
        "by_analysis_status": dict(sorted(by_status.items())),
        "items": items,
        "blocking_issues": blocking,
        "analysis_gaps": analysis_gaps,
        "evidence_gaps": evidence_gaps,
        "business_confirmation_gaps": business_confirmation_gaps,
    }


def business_contract_coverage(pages: Sequence[InputFile]) -> dict[str, Any]:
    """Validate the structural BA knowledge contract without judging semantics."""

    by_path = {page.path: page for page in pages}
    processes = [
        page
        for page in pages
        if parse_frontmatter_text(page.text).get("type") == "business-process"
    ]
    rules = [
        page
        for page in pages
        if parse_frontmatter_text(page.text).get("type") == "business-rule"
    ]
    requirements = [
        page
        for page in pages
        if parse_frontmatter_text(page.text).get("type") == "business-requirement"
    ]
    issues: list[str] = []
    process_quality = process_flow_coverage(pages)
    issues.extend(process_quality["blocking_issues"])
    analysis_gaps = list(process_quality["analysis_gaps"])
    evidence_gaps = list(process_quality["evidence_gaps"])
    business_confirmation_gaps = list(process_quality["business_confirmation_gaps"])

    # Requirements and rules use the same optional trace markers as process
    # pages.  Legacy pages without a marker remain compatible, while a new
    # page explicitly marked unfinished must stop readiness as well.
    for page in [*requirements, *rules]:
        frontmatter = parse_frontmatter_text(page.text)
        trace_status = _flow_analysis_status(frontmatter)
        classification = _flow_gap_classification(frontmatter, trace_status)
        if trace_status in {"invalid", "untraced"} or classification == "analysis-gap":
            analysis_gaps.append(page.path)
            issues.append(f"business evidence analysis not completed: {page.path}")
        elif classification == "evidence-gap":
            evidence_gaps.append(page.path)
        elif classification == "business-confirmation":
            business_confirmation_gaps.append(page.path)

    for path in REQUIRED_BA_DOCUMENTS:
        page = by_path.get(path)
        if page is not None and notebooklm_role(page) != "business":
            issues.append(f"required business baseline lacks notebooklm_role business: {path}")
    ledger = by_path.get(COVERAGE_LEDGER_PATH)
    if ledger is not None and notebooklm_role(ledger) != "exclude":
        issues.append(f"coverage ledger must use notebooklm_role exclude: {COVERAGE_LEDGER_PATH}")

    process_ids = [
        str(parse_frontmatter_text(page.text).get("process_id", "")) for page in processes
    ]
    rule_ids = [
        str(parse_frontmatter_text(page.text).get("rule_id", "")) for page in rules
    ]
    requirement_ids = [
        str(parse_frontmatter_text(page.text).get("requirement_id", ""))
        for page in requirements
    ]
    for label, values in (
        ("process_id", process_ids),
        ("rule_id", rule_ids),
        ("requirement_id", requirement_ids),
    ):
        duplicates = sorted(value for value, count in Counter(values).items() if value and count > 1)
        if duplicates:
            issues.append(f"duplicate {label}: {', '.join(duplicates)}")

    active_processes = [
        page
        for page in processes
        if parse_frontmatter_text(page.text).get("status") == "active"
    ]
    active_rules = [
        page for page in rules if parse_frontmatter_text(page.text).get("status") == "active"
    ]
    active_requirements = [
        page
        for page in requirements
        if parse_frontmatter_text(page.text).get("status") == "active"
    ]
    if not active_processes:
        issues.append("no active business-process page")
    if not active_requirements:
        issues.append("no active business-requirement page")

    process_catalog = by_path.get("wiki/synthesis/business-process-catalog.md")
    process_catalog_links = _wiki_link_targets(process_catalog.text) if process_catalog else set()
    for page in active_processes:
        if Path(page.path).stem not in process_catalog_links:
            issues.append(f"business process missing from catalog: {page.path}")

    rule_catalog = by_path.get("wiki/synthesis/business-rule-catalog.md")
    rule_catalog_links = _wiki_link_targets(rule_catalog.text) if rule_catalog else set()
    process_stems = {Path(page.path).stem for page in processes}
    for page in active_rules:
        frontmatter = parse_frontmatter_text(page.text)
        if Path(page.path).stem not in rule_catalog_links:
            issues.append(f"business rule missing from catalog: {page.path}")
        for value in _frontmatter_strings(frontmatter.get("applies_to")):
            target = value[2:-2] if value.startswith("[[") and value.endswith("]]") else value
            if PurePosixPath(target).stem not in process_stems:
                issues.append(f"business rule has dangling applies_to: {page.path} -> {value}")

    requirement_catalog = by_path.get(
        "wiki/synthesis/functional-requirement-catalog.md"
    )
    requirement_catalog_links = (
        _wiki_link_targets(requirement_catalog.text) if requirement_catalog else set()
    )
    for page in active_requirements:
        frontmatter = parse_frontmatter_text(page.text)
        if Path(page.path).stem not in requirement_catalog_links:
            issues.append(f"functional requirement missing from catalog: {page.path}")
        for value in _frontmatter_strings(frontmatter.get("applies_to")):
            target = value[2:-2] if value.startswith("[[") and value.endswith("]]") else value
            if PurePosixPath(target).stem not in process_stems:
                issues.append(
                    f"functional requirement has dangling applies_to: {page.path} -> {value}"
                )
        if not re.search(r"(?mi)^##\s+驗收條件\s*$", page.text):
            issues.append(f"functional requirement lacks acceptance criteria heading: {page.path}")
        if not re.search(r"\bAC-[a-z0-9]+(?:-[a-z0-9]+)*\b", page.text, re.IGNORECASE):
            issues.append(f"functional requirement lacks stable acceptance criterion ID: {page.path}")

    business_pages = pages_for_role(pages, "business")
    term_count = len(
        {
            term
            for page in business_pages
            for term in _frontmatter_strings(
                parse_frontmatter_text(page.text).get("notebooklm_terms")
            )
        }
    )
    process_statuses = Counter(
        str(parse_frontmatter_text(page.text).get("coverage_status", "gap"))
        for page in processes
    )
    rule_evidence_states = Counter(
        str(parse_frontmatter_text(page.text).get("evidence_state", "gap"))
        for page in rules
    )
    requirement_evidence_states = Counter(
        str(parse_frontmatter_text(page.text).get("evidence_state", "gap"))
        for page in requirements
    )
    gaps_page = by_path.get("wiki/synthesis/business-knowledge-gaps.md")
    gap_ids = sorted(
        set(re.findall(r"\bgap-[a-z0-9]+(?:-[a-z0-9]+)*\b", gaps_page.text.lower()))
        if gaps_page
        else set()
    )
    if issues:
        status = "gap"
    elif (
        process_statuses.get("partial", 0)
        or process_statuses.get("gap", 0)
        or rule_evidence_states.get("inference", 0)
        or rule_evidence_states.get("gap", 0)
        or requirement_evidence_states.get("inference", 0)
        or requirement_evidence_states.get("gap", 0)
        or gap_ids
    ):
        status = "partial"
    else:
        status = "covered"

    return {
        "status": status,
        "required_documents": required_document_coverage(pages),
        "process_quality": process_quality,
        "analysis_gaps": sorted(set(analysis_gaps)),
        "evidence_gaps": sorted(set(evidence_gaps)),
        "business_confirmation_gaps": sorted(set(business_confirmation_gaps)),
        "processes": {
            "total": len(processes),
            "active": len(active_processes),
            "by_coverage_status": dict(sorted(process_statuses.items())),
        },
        "rules": {
            "total": len(rules),
            "active": len(active_rules),
            "by_evidence_state": dict(sorted(rule_evidence_states.items())),
        },
        "requirements": {
            "total": len(requirements),
            "active": len(active_requirements),
            "by_evidence_state": dict(sorted(requirement_evidence_states.items())),
        },
        "notebooklm_term_count": term_count,
        "gap_count": len(gap_ids),
        "gap_ids": gap_ids,
        "structural_issues": sorted(set(issues)),
        "unclassified_pages": sorted(
            page.path for page in pages if notebooklm_role(page) is None
        ),
    }


def _source_locator_issues(
    page: InputFile,
    frontmatter: dict[str, Any],
    root: Path,
    safe_inventory: dict[str, dict[str, Any]],
) -> tuple[list[str], list[str]]:
    sources = frontmatter.get("sources", [])
    locators = frontmatter.get("source_locators", [])
    if not isinstance(sources, list) or not all(isinstance(item, str) for item in sources):
        issue = f"invalid sources in capability document: {page.path}"
        return [issue], [issue]
    if not isinstance(locators, list) or not all(isinstance(item, str) for item in locators):
        issue = f"invalid source_locators in capability document: {page.path}"
        return [issue], [issue]
    if sources and not locators:
        return [f"missing source locator in capability document: {page.path}"], []
    issues: list[str] = []
    unsafe: list[str] = []
    normalized_sources: set[str] = set()
    for source in sources:
        try:
            relative = validate_relative_config_path(
                source, root, "capability document source"
            )
        except ExportError:
            issue = f"unsafe capability source path in {page.path}: {source}"
            issues.append(issue)
            unsafe.append(issue)
            continue
        normalized_sources.add(relative)
        if relative not in safe_inventory:
            issue = (
                f"capability source is not in the safe included inventory: "
                f"{page.path} -> {relative}"
            )
            issues.append(issue)
            unsafe.append(issue)
    for locator in locators:
        match = SOURCE_LOCATOR_PATTERN.fullmatch(locator)
        if match is None:
            issues.append(f"invalid source locator in {page.path}: {locator}")
            continue
        try:
            relative = validate_relative_config_path(
                match.group("path"), root, "source locator"
            )
        except ExportError:
            issues.append(f"invalid source locator in {page.path}: {locator}")
            continue
        if relative not in normalized_sources:
            issues.append(
                f"invalid source locator in {page.path}: {locator} is not declared in sources"
            )
            continue
        source_metadata = safe_inventory.get(relative)
        if source_metadata is None:
            continue
        line = int(match.group("line"))
        line_count = int(source_metadata["line_count"])
        if line > line_count:
            issues.append(
                f"invalid source locator in {page.path}: {locator} exceeds {line_count} lines"
            )
    return sorted(set(issues)), sorted(set(unsafe))


CAPABILITY_SECTION_ALIASES = {
    "ba": {
        "purpose": ("功能目的、角色與觸發", "功能目的", "業務目的"),
        "flow": ("前置條件、流程與規則", "前置條件與完整流程", "流程與規則", "逐步業務流程", "主流程"),
        "outcome": ("結果與例外", "結果、例外與治理", "結果與例外", "結果、狀態與例外"),
        "state": ("輸入、輸出與狀態", "狀態與資料變更", "資料、狀態與轉換", "結果、狀態與例外"),
    },
    "sa": {
        "boundary": ("系統邊界、輸入與輸出", "系統邊界", "邊界、輸入輸出與狀態"),
        "data": ("資料、狀態與轉換", "資料、狀態與轉換"),
        "interface": ("介面、依賴與錯誤處理", "介面、依賴與錯誤處理", "資料、介面與錯誤處理"),
        "failure": ("失敗、例外與重試", "失敗與例外處理", "逐步執行與失敗分支", "錯誤處理"),
    },
}


def capability_document_quality(page: InputFile, role: str) -> dict[str, Any]:
    """Check the depth marker and minimum independent-reading sections."""

    frontmatter = parse_frontmatter_text(page.text)
    status = _flow_analysis_status(frontmatter)
    sections = _markdown_h2_sections(_without_frontmatter(page.text))
    aliases = CAPABILITY_SECTION_ALIASES[role]
    missing: list[str] = []
    for key, values in aliases.items():
        match = None
        for heading, content in sections.items():
            normalized = re.sub(r"[：:、，,\s]", "", heading).lower()
            if any(
                re.sub(r"[：:、，,\s]", "", alias).lower() in normalized
                for alias in values
            ) and _meaningful_flow_text(content):
                match = heading
                break
        if match is None:
            missing.append(key)
    issues: list[str] = []
    if status == "invalid":
        issues.append(f"invalid analysis_status in capability document: {page.path}")
    elif status == "untraced":
        issues.append(f"capability document analysis not completed: {page.path}")
    elif status in FLOW_STRICT_STATUSES:
        if _flow_gap_classification(frontmatter, status) == "analysis-gap":
            issues.append(f"analysis-gap classification conflicts with completed capability document: {page.path}")
        if missing:
            issues.append(
                f"capability document is incomplete: {page.path}; missing sections: "
                + ", ".join(missing)
            )
    return {
        "path": page.path,
        "role": role,
        "analysis_status": status,
        "gap_classification": _flow_gap_classification(frontmatter, status),
        "missing_sections": missing,
        "blocking_issues": sorted(set(issues)),
    }


def capability_document_coverage(
    pages: Sequence[InputFile], root: Path, scan: dict[str, Any]
) -> dict[str, Any]:
    """Validate one current-state BA/SA pair for every active capability."""

    capability_ids = _active_capability_ids(pages)
    indexed: dict[tuple[str, str], list[tuple[InputFile, dict[str, Any]]]] = {}
    issues: list[str] = []
    analysis_gaps: list[str] = []
    evidence_gaps: list[str] = []
    business_confirmation_gaps: list[str] = []
    unsafe_source_issues: list[str] = []
    document_quality: list[dict[str, Any]] = []
    safe_inventory = {item["path"]: item for item in scan.get("included", [])}
    for page in pages:
        frontmatter = parse_frontmatter_text(page.text)
        document_role = frontmatter.get("notebooklm_document")
        if document_role is None:
            continue
        capability_id = frontmatter.get("capability_id")
        if not isinstance(document_role, str) or document_role not in CAPABILITY_DOCUMENT_PROFILES:
            issues.append(f"invalid notebooklm_document in {page.path}: {document_role}")
            continue
        if not isinstance(capability_id, str) or not CAPABILITY_ID_PATTERN.fullmatch(
            capability_id
        ):
            issues.append(f"invalid capability_id in capability document: {page.path}")
            continue
        indexed.setdefault((capability_id, document_role), []).append((page, frontmatter))
        if capability_id not in capability_ids:
            issues.append(f"capability document has no active requirement: {page.path}")

    capabilities: list[dict[str, Any]] = []
    for capability_id in capability_ids:
        documents: dict[str, Any] = {}
        groups: set[str] = set()
        for document_role in ("ba", "sa"):
            matches = indexed.get((capability_id, document_role), [])
            label = document_role.upper()
            if not matches:
                issues.append(f"missing {label} document for {capability_id}")
                continue
            if len(matches) > 1:
                issues.append(f"duplicate {label} document for {capability_id}")
                continue
            page, frontmatter = matches[0]
            profile, expected_role = CAPABILITY_DOCUMENT_PROFILES[document_role]
            expected_path = f"wiki/synthesis/{capability_id}-{document_role}.md"
            if page.path != expected_path:
                issues.append(
                    f"invalid {label} document path for {capability_id}: {page.path}"
                )
            if frontmatter.get("type") != "synthesis":
                issues.append(f"capability document must use type synthesis: {page.path}")
            if frontmatter.get("standards_profile") != profile:
                issues.append(f"invalid {label} standards_profile: {page.path}")
            if frontmatter.get("notebooklm_role") != expected_role:
                issues.append(f"invalid {label} notebooklm_role: {page.path}")
            if frontmatter.get("status") != "active":
                issues.append(f"stale capability document: {page.path}")
            group = frontmatter.get("notebooklm_group")
            if isinstance(group, str):
                groups.add(group)
            else:
                issues.append(f"capability document lacks notebooklm_group: {page.path}")
            other = "sa" if document_role == "ba" else "ba"
            other_stem = f"{capability_id}-{other}"
            if other_stem not in _wiki_link_targets(page.text):
                issues.append(f"capability document lacks {other.upper()} link: {page.path}")
            locator_issues, unsafe_issues = _source_locator_issues(
                page, frontmatter, root, safe_inventory
            )
            issues.extend(locator_issues)
            unsafe_source_issues.extend(unsafe_issues)
            explicit_no_evidence = "Codebase 未提供證據" in page.text
            if not frontmatter.get("sources") and not explicit_no_evidence:
                analysis_gaps.append(page.path)
            elif explicit_no_evidence:
                evidence_gaps.append(page.path)
            if frontmatter.get("coverage_status") == "gap":
                analysis_gaps.append(page.path)
            quality = capability_document_quality(page, document_role)
            document_quality.append(quality)
            if quality["analysis_status"] in {"invalid", "untraced"}:
                analysis_gaps.append(page.path)
            if quality["blocking_issues"]:
                analysis_gaps.append(page.path)
                issues.extend(quality["blocking_issues"])
            elif quality["gap_classification"] == "evidence-gap":
                evidence_gaps.append(page.path)
            elif quality["gap_classification"] == "business-confirmation":
                business_confirmation_gaps.append(page.path)
            documents[document_role] = {
                "path": page.path,
                "profile": profile,
                "role": expected_role,
                "group": group,
                "coverage_status": frontmatter.get("coverage_status"),
                "sources": list(frontmatter.get("sources", [])),
                "source_locators": list(frontmatter.get("source_locators", [])),
            }
        if len(groups) > 1:
            issues.append(f"BA and SA groups differ for {capability_id}")
        capabilities.append(
            {
                "capability_id": capability_id,
                "documents": documents,
                "group": next(iter(groups)) if len(groups) == 1 else None,
            }
        )

    if not capability_ids:
        issues.append("no active codebase capability was identified")
    if issues or analysis_gaps:
        status = "gap"
    elif evidence_gaps:
        status = "partial"
    else:
        status = "covered"
    return {
        "status": status,
        "capabilities": capabilities,
        "capability_count": len(capability_ids),
        "pair_count": sum(
            1 for item in capabilities if set(item["documents"]) == {"ba", "sa"}
        ),
        "structural_issues": sorted(set(issues)),
        "analysis_gaps": sorted(set(analysis_gaps)),
        "evidence_gaps": sorted(set(evidence_gaps)),
        "business_confirmation_gaps": sorted(set(business_confirmation_gaps)),
        "document_quality": sorted(document_quality, key=lambda item: item["path"]),
        "unsafe_source_issues": sorted(set(unsafe_source_issues)),
    }


def _without_frontmatter(text: str) -> str:
    match = re.match(r"\A---\s*\r?\n.*?\r?\n---\s*(?:\r?\n|\Z)", text, re.DOTALL)
    return text[match.end() :] if match else text
