"""Render business documents and verify their source fidelity."""
from __future__ import annotations

import re
from collections import Counter
from pathlib import Path, PurePosixPath
from typing import Any, Sequence

from frontmatter import parse_frontmatter_text
from notebooklm_analysis import (
    _clean_query_value, _frontmatter_strings, _meaningful_flow_text, _wiki_link_targets,
    _without_frontmatter, notebooklm_role, process_flow_quality, slugify,
)
from notebooklm_dlp import mask_dlp_inputs
from notebooklm_models import (
    CAPABILITY_DOCUMENT_PROFILES, CAPABILITY_ID_PATTERN, ExportError, GROUP_PATTERN,
    InputFile, LOCAL_ONLY_END, LOCAL_ONLY_START, MANAGED_END, MANAGED_START,
    SHARED_BUSINESS_CONTEXT_SOURCE_ID, USER_NOTES_END, USER_NOTES_START, Unit,
)


def wiki_page_group(page: InputFile) -> str:
    frontmatter = parse_frontmatter_text(page.text)
    explicit = frontmatter.get("notebooklm_group")
    if explicit not in (None, ""):
        if not isinstance(explicit, str) or not GROUP_PATTERN.fullmatch(explicit):
            raise ExportError(
                f"invalid notebooklm_group in {page.path}; expected a kebab-case string"
            )
        return explicit

    page_type = str(frontmatter.get("type", ""))
    tags = frontmatter.get("tags", [])
    stem = slugify(Path(page.path).stem)
    if page_type in {"index", "overview"}:
        return "project"
    if page_type == "architecture" or page_type in {"dependency", "pattern"}:
        return "architecture"
    if page_type == "synthesis" and isinstance(tags, list) and "system-analysis" in tags:
        return "system-analysis"
    if page.path == "wiki/synthesis/project-function-catalog.md":
        return "project"
    if page_type == "module":
        return f"function-{stem}"
    if page_type == "entity":
        parent = frontmatter.get("parent_module")
        return f"function-{slugify(parent if isinstance(parent, str) else stem)}"
    if page_type == "guide":
        return "project-guides"
    return "project-analysis"


def _remove_marked_blocks(text: str, start: str, end: str) -> str:
    pattern = re.compile(
        re.escape(start) + r".*?" + re.escape(end),
        re.DOTALL,
    )
    return pattern.sub("", text)


def _business_wikilink(match: re.Match[str]) -> str:
    raw = match.group(1)
    target_and_heading, separator, alias = raw.partition("|")
    target, heading_separator, heading = target_and_heading.partition("#")
    stem = PurePosixPath(target.strip().replace("\\", "/")).stem
    normalized = stem + (f"#{heading}" if heading_separator and heading else "")
    return f"[[{normalized}{separator}{alias}]]"


def _redact_inline_path(match: re.Match[str]) -> str:
    value = match.group(1).strip()
    # API method/path pairs are business-facing identifiers, not local file
    # paths.  Keep them readable in the portable BA/SA source while the DLP
    # pass continues to mask credentials and other sensitive values.
    if re.fullmatch(
        r"(?:GET|POST|PUT|PATCH|DELETE|HEAD|OPTIONS)\s+/[A-Za-z0-9._~!$&'()*+,;=:@%/-]+(?:\?[^\s]+)?",
        value,
        flags=re.IGNORECASE,
    ):
        return match.group(0)
    if (
        "/" in value
        or "\\" in value
        or value.startswith(".")
        or re.fullmatch(r"[A-Za-z]:.*", value)
    ):
        return "`[本機路徑已移除]`"
    return match.group(0)


def render_business_page(page: InputFile) -> str:
    """Render a BA-only view without local provenance or raw code blocks."""

    body = _without_frontmatter(page.text)
    body = _remove_marked_blocks(body, LOCAL_ONLY_START, LOCAL_ONLY_END)
    body = body.replace(MANAGED_START, "").replace(MANAGED_END, "")
    body = body.replace(USER_NOTES_START, "").replace(USER_NOTES_END, "")
    body = re.sub(
        r"(?ms)^(`{3,}|~{3,})[^\n]*\n.*?^\1\s*$",
        "[程式碼區塊已從 BA source 移除]",
        body,
    )
    body = re.sub(r"\[\[([^\]]+)\]\]", _business_wikilink, body)
    body = re.sub(
        r"\[([^\]]+)\]\((?!https?://|mailto:|#)[^)]+\)",
        lambda match: match.group(1),
        body,
        flags=re.IGNORECASE,
    )
    body = re.sub(r"`([^`\n]+)`", _redact_inline_path, body)
    return body.strip() + "\n"


def render_capability_document(page: InputFile) -> str:
    """Render one current-state BA or SA page as a complete portable document."""

    frontmatter = parse_frontmatter_text(page.text)
    role = str(frontmatter.get("notebooklm_document", "")).lower()
    capability_id = str(frontmatter.get("capability_id", ""))
    profile = str(frontmatter.get("standards_profile", ""))
    group = str(frontmatter.get("notebooklm_group", ""))
    title = _clean_query_value(
        str(frontmatter.get("title", f"{capability_id} {role.upper()}"))
    )
    sources = _frontmatter_strings(frontmatter.get("sources"))
    locators = _frontmatter_strings(frontmatter.get("source_locators"))
    body = _without_frontmatter(page.text)
    body = _remove_marked_blocks(body, LOCAL_ONLY_START, LOCAL_ONLY_END)
    body = body.replace(MANAGED_START, "").replace(MANAGED_END, "")
    body = body.replace(USER_NOTES_START, "").replace(USER_NOTES_END, "")
    body = re.sub(r"\[\[([^\]]+)\]\]", _business_wikilink, body)
    lines = [
        f"# {title}\n\n",
        f"- Capability ID：`{capability_id}`\n",
        f"- Document role：`{role}`\n",
        f"- Standards profile：`{profile}`\n",
        f"- Knowledge group：`{group}`\n",
        f"- Wiki page：`{page.path}`\n",
        "- Evidence rule：以當下 Codebase 為準；README、規格、測試或註解衝突時，以程式碼現況為主。\n",
        "\n## 來源\n\n",
    ]
    lines.extend(f"- `{source}`\n" for source in sources)
    if not sources:
        lines.append("- Codebase 未提供證據\n")
    lines.extend(["\n## 來源定位\n\n"])
    lines.extend(f"- `{locator}`\n" for locator in locators)
    if not locators:
        lines.append("- Codebase 未提供證據\n")
    lines.extend(["\n## 文件內容\n\n", body.strip(), "\n"])
    return "".join(lines)


def capability_document_units(pages: Sequence[InputFile]) -> list[Unit]:
    """Return exactly the validated BA/SA current-state document candidates."""

    selected: list[tuple[str, str, InputFile, dict[str, Any]]] = []
    for page in pages:
        frontmatter = parse_frontmatter_text(page.text)
        role = frontmatter.get("notebooklm_document")
        capability_id = frontmatter.get("capability_id")
        if (
            role in CAPABILITY_DOCUMENT_PROFILES
            and isinstance(capability_id, str)
            and CAPABILITY_ID_PATTERN.fullmatch(capability_id)
            and frontmatter.get("status") == "active"
        ):
            selected.append((capability_id, str(role), page, frontmatter))
    units: list[Unit] = []
    for capability_id, role, page, frontmatter in sorted(selected):
        units.append(
            Unit(
                logical_source_id=f"{capability_id}:{role}",
                kind=role,
                group=str(frontmatter.get("notebooklm_group", capability_id)),
                title=_clean_query_value(
                    str(frontmatter.get("title", f"{capability_id} {role.upper()}"))
                ),
                inputs=(page,),
                content=render_capability_document(page),
                priority=1_000_000,
            )
        )
    return units


def shared_business_context_units(pages: Sequence[InputFile]) -> list[Unit]:
    """Build an independently readable glossary/process/rule source.

    A process page that only links to a rule page used to leave NotebookLM
    with the rule's title but none of its conditions or outcomes.  This source
    now embeds each active requirement and rule related to every selected
    process.  The original pages remain inputs so locators and hashes still
    describe the exact evidence used to build the source.
    """

    active_business = [
        page
        for page in pages
        if parse_frontmatter_text(page.text).get("status") == "active"
        and notebooklm_role(page) == "business"
    ]
    by_stem = {Path(page.path).stem: page for page in active_business}
    baseline_paths = {
        "wiki/synthesis/business-glossary.md",
        "wiki/synthesis/business-process-catalog.md",
        "wiki/synthesis/business-rule-catalog.md",
        "wiki/synthesis/functional-requirement-catalog.md",
        "wiki/synthesis/business-knowledge-gaps.md",
    }
    processes = [
        page
        for page in active_business
        if parse_frontmatter_text(page.text).get("type") == "business-process"
        and parse_frontmatter_text(page.text).get("coverage_status") in {"covered", "partial"}
        and (
            _frontmatter_strings(parse_frontmatter_text(page.text).get("sources"))
            or _frontmatter_strings(parse_frontmatter_text(page.text).get("derived_from"))
        )
    ]
    requirements = [
        page
        for page in active_business
        if parse_frontmatter_text(page.text).get("type") == "business-requirement"
    ]
    rules = [
        page
        for page in active_business
        if parse_frontmatter_text(page.text).get("type") == "business-rule"
    ]
    process_stems = {Path(page.path).stem for page in processes}

    def applies_to(page: InputFile, process_stem: str) -> bool:
        frontmatter = parse_frontmatter_text(page.text)
        values = _frontmatter_strings(frontmatter.get("applies_to"))
        return process_stem in _wiki_link_targets(" ".join(values))

    related_requirements = {
        Path(page.path).stem: page
        for page in requirements
        if any(applies_to(page, stem) for stem in process_stems)
    }
    related_rules = {
        Path(page.path).stem: page
        for page in rules
        if any(applies_to(page, stem) for stem in process_stems)
    }
    selected_by_path: dict[str, InputFile] = {
        page.path: page for page in active_business if page.path in baseline_paths
    }
    for page in processes:
        selected_by_path[page.path] = page
    # Keep active requirements/rules that are not attached to a process visible
    # as standalone business evidence, while related pages are embedded beside
    # the process that gives them meaning.
    embedded_paths = set(related_requirements) | set(related_rules)
    for page in [*requirements, *rules]:
        if Path(page.path).stem not in embedded_paths:
            selected_by_path[page.path] = page
    selected = list(selected_by_path.values())
    if not selected:
        return []
    priority = {
        "wiki/synthesis/business-glossary.md": 0,
        "wiki/synthesis/business-process-catalog.md": 1,
        "wiki/synthesis/business-rule-catalog.md": 2,
        "wiki/synthesis/functional-requirement-catalog.md": 3,
        "wiki/synthesis/business-knowledge-gaps.md": 4,
    }
    selected.sort(
        key=lambda page: (
            priority.get(page.path, 10 if parse_frontmatter_text(page.text).get("type") == "business-process" else 20),
            page.path,
        )
    )
    body = [
        "# 共用業務詞彙與跨功能流程\n\n",
        "> 本來源補足所有 capability BA／SA 共用的詞彙、需求、端到端流程與規則正文；",
        "內容只取自目前 Codebase 支持的 active Wiki evidence。每個流程段落會一併帶出其",
        "適用的需求與規則，避免只剩規則名稱或 Wiki 連結。\n\n",
        f"> Logical source ID: `{SHARED_BUSINESS_CONTEXT_SOURCE_ID}`\n\n",
    ]
    for page in selected:
        frontmatter = parse_frontmatter_text(page.text)
        title = _clean_query_value(str(frontmatter.get("title", Path(page.path).stem)))
        body.extend([f"## {title}\n\n", render_business_page(page).rstrip(), "\n\n"])
        if page in processes:
            process_stem = Path(page.path).stem
            for label, related in (
                ("功能需求正文", sorted(related_requirements.values(), key=lambda item: item.path)),
                ("業務規則正文", sorted(related_rules.values(), key=lambda item: item.path)),
            ):
                matches = [item for item in related if applies_to(item, process_stem)]
                if not matches:
                    continue
                body.append(f"### {label}（適用於 {title}）\n\n")
                for related_page in matches:
                    related_title = _clean_query_value(
                        str(parse_frontmatter_text(related_page.text).get("title", Path(related_page.path).stem))
                    )
                    body.extend(
                        [
                            f"#### {related_title}\n\n",
                            render_business_page(related_page).rstrip(),
                            "\n\n",
                        ]
                    )
    return [
        Unit(
            logical_source_id=SHARED_BUSINESS_CONTEXT_SOURCE_ID,
            kind="shared_business_context",
            group="business-core",
            title="共用業務詞彙與跨功能流程",
            inputs=tuple(
                selected
                + [
                    item
                    for item in [*related_requirements.values(), *related_rules.values()]
                    if item.path not in selected_by_path
                ]
            ),
            content="".join(body),
            priority=1_500_000,
        )
    ]


def _materialized_part_key(item: tuple[Unit, str, str]) -> tuple[str, int]:
    """Sort split source parts numerically instead of lexicographically."""

    logical_id = item[0].logical_source_id
    match = re.search(r"#part-(\d+)$", logical_id)
    return (logical_id.split("#part-", 1)[0], int(match.group(1)) if match else 0)


def _normalized_source_match(text: str) -> str:
    """Normalize Markdown enough to compare content across source wrappers."""

    value = re.sub(r"\[\[([^|#\]]+)(?:#[^|\]]+)?(?:\|[^\]]+)?\]\]", r"\1", text)
    value = re.sub(r"[`*_]", "", value)
    return re.sub(r"\s+", "", value).lower()


def _flow_anchor_lines(page: InputFile) -> list[str]:
    """Return headings and substantive lines used by the final-source oracle."""

    rendered = render_business_page(page)
    anchors: list[str] = []
    for line in rendered.splitlines():
        stripped = line.strip()
        if not stripped or stripped.startswith(">") or stripped.startswith("<!--"):
            continue
        if re.fullmatch(r"\|?\s*:?-{2,}:?\s*(?:\|\s*:?-{2,}:?\s*)+\|?", stripped):
            continue
        if stripped.startswith("#") or stripped.startswith("|") or re.match(r"^\d+[.)]\s", stripped):
            anchors.append(stripped)
            continue
        if len(stripped) >= 12 and not stripped.startswith("[程式碼區塊"):
            anchors.append(stripped)
    return anchors


def _portable_body_has_content(page: InputFile) -> bool:
    """Reject a source that contains only a title, headings, or Wiki links."""

    lines = render_business_page(page).splitlines()
    for index, line in enumerate(lines):
        stripped = line.strip()
        if not stripped or stripped.startswith("#"):
            continue
        if re.fullmatch(
            r"\|?\s*:?-{2,}:?\s*(?:\|\s*:?-{2,}:?\s*)+\|?", stripped
        ):
            continue
        if re.fullmatch(r"[-*]?\s*\[\[[^\]]+\]\]\s*", stripped):
            continue
        if stripped.startswith("|") and stripped.endswith("|"):
            cells = [cell.strip() for cell in stripped.strip("|").split("|")]
            if index + 1 < len(lines) and re.fullmatch(
                r"\|?\s*:?-{2,}:?\s*(?:\|\s*:?-{2,}:?\s*)+\|?",
                lines[index + 1].strip(),
            ):
                continue
            concrete = [
                cell for cell in cells if cell and not re.fullmatch(r"\{[^}]+\}", cell)
            ]
            if len(concrete) >= 2:
                return True
            continue
        if stripped.startswith(">"):
            stripped = stripped.lstrip("> ")
        if _meaningful_flow_text(stripped):
            return True
    return False


def process_source_integrity(
    pages: Sequence[InputFile],
    materialized: Sequence[tuple[Unit, str, str]],
    business_coverage: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Verify that complete process/requirement/rule content survives into upload sources.

    This is intentionally a payload check rather than a structural Wiki check:
    it operates on the exact (already masked) source units that will be written
    under ``sources/``.  A process may be linked from a catalog and still fail
    here if only its title or a short summary made it into the payload.
    """

    active_business = [
        page
        for page in pages
        if parse_frontmatter_text(page.text).get("status") == "active"
        and notebooklm_role(page) == "business"
    ]
    processes = [
        page
        for page in active_business
        if parse_frontmatter_text(page.text).get("type") == "business-process"
        and parse_frontmatter_text(page.text).get("coverage_status") in {"covered", "partial"}
        and (
            _frontmatter_strings(parse_frontmatter_text(page.text).get("sources"))
            or _frontmatter_strings(parse_frontmatter_text(page.text).get("derived_from"))
        )
    ]
    requirements = [
        page
        for page in active_business
        if parse_frontmatter_text(page.text).get("type") == "business-requirement"
    ]
    rules = [
        page
        for page in active_business
        if parse_frontmatter_text(page.text).get("type") == "business-rule"
    ]

    shared_parts = sorted(
        [
            item
            for item in materialized
            if item[0].kind == "shared_business_context"
        ],
        key=_materialized_part_key,
    )
    shared_text = "".join(unit.content for unit, _, _ in shared_parts)
    normalized_shared = _normalized_source_match(shared_text)
    shared_inputs = {
        input_file.path
        for unit, _, _ in shared_parts
        for input_file in unit.inputs
    }
    issues: list[str] = []
    checked: list[dict[str, Any]] = []
    embedded_requirements: set[str] = set()
    embedded_rules: set[str] = set()
    blocking: list[str] = []

    def applies_to(page: InputFile, process_stem: str) -> bool:
        values = _frontmatter_strings(parse_frontmatter_text(page.text).get("applies_to"))
        return process_stem in _wiki_link_targets(" ".join(values))

    def rendered_variants(page: InputFile) -> tuple[str, ...]:
        variants = [_normalized_source_match(render_business_page(page))]
        masked_pages, _ = mask_dlp_inputs((page,), phase="source_integrity")
        if masked_pages:
            variants.append(_normalized_source_match(render_business_page(masked_pages[0])))
        return tuple(value for value in variants if value)

    for process in processes:
        process_stem = Path(process.path).stem
        quality = process_flow_quality(process)
        blocking.extend(quality["blocking_issues"])
        item: dict[str, Any] = {
            "path": process.path,
            "analysis_status": quality["analysis_status"],
            "gap_classification": quality["gap_classification"],
            "step_count": quality["step_count"],
            "source_present": process.path in shared_inputs,
            "missing_requirements": [],
            "missing_rules": [],
            "content_present": False,
        }
        if process.path not in shared_inputs:
            issues.append(f"process missing from shared upload source: {process.path}")
        normalized_rendered = rendered_variants(process)
        item["content_present"] = bool(
            any(value in normalized_shared for value in normalized_rendered)
        )
        if quality["strict"] and not _portable_body_has_content(process):
            issues.append(f"process has no substantive body: {process.path}")
        if not item["content_present"]:
            missing_anchors = [
                anchor
                for anchor in _flow_anchor_lines(process)
                if _normalized_source_match(anchor) not in normalized_shared
            ]
            issues.append(
                f"process content missing from shared upload source: {process.path}"
            )
            item["missing_anchors"] = missing_anchors[:8]
        related_requirements = [
            requirement
            for requirement in requirements
            if applies_to(requirement, process_stem)
        ]
        for requirement in related_requirements:
            embedded_requirements.add(requirement.path)
            if requirement.path not in shared_inputs:
                item["missing_requirements"].append(requirement.path)
                issues.append(
                    f"requirement missing from shared upload source: {requirement.path} (for {process.path})"
                )
                continue
            if not any(value in normalized_shared for value in rendered_variants(requirement)):
                item["missing_requirements"].append(requirement.path)
                issues.append(
                    f"requirement body missing from shared upload source: {requirement.path}"
                )
            elif quality["strict"] and not _portable_body_has_content(requirement):
                item["missing_requirements"].append(requirement.path)
                issues.append(
                    f"requirement body has no substantive content: {requirement.path}"
                )
        related_rules = [rule for rule in rules if applies_to(rule, process_stem)]
        for rule in related_rules:
            embedded_rules.add(rule.path)
            if rule.path not in shared_inputs:
                item["missing_rules"].append(rule.path)
                issues.append(
                    f"rule missing from shared upload source: {rule.path} (for {process.path})"
                )
                continue
            if not any(value in normalized_shared for value in rendered_variants(rule)):
                item["missing_rules"].append(rule.path)
                issues.append(f"rule body missing from shared upload source: {rule.path}")
            elif quality["strict"] and not _portable_body_has_content(rule):
                item["missing_rules"].append(rule.path)
                issues.append(f"rule body has no substantive content: {rule.path}")
        checked.append(item)

    quality = (business_coverage or {}).get("process_quality", {})
    blocking.extend(quality.get("blocking_issues", []))
    status = "blocked" if issues or blocking else "complete"
    classifications = Counter(
        str(item.get("gap_classification", "none"))
        for item in checked
    )
    return {
        "status": status,
        "process_count": len(processes),
        "checked_processes": checked,
        "embedded_requirement_count": len(embedded_requirements),
        "embedded_rule_count": len(embedded_rules),
        "gap_classifications": dict(sorted(classifications.items())),
        "issues": sorted(set(issues)),
        "blocking_analysis_issues": sorted(set(blocking)),
    }


# Descriptive alias for callers that use the coverage terminology used by the
# preflight report.
flow_integrity_coverage = process_source_integrity
