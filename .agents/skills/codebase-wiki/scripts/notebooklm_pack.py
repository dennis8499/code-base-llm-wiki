"""Materialize, fit and map the portable sources within export limits."""
from __future__ import annotations

import re
from pathlib import Path
from typing import Any, Iterable, Sequence

from frontmatter import parse_frontmatter_text
from notebooklm_dlp import _dlp_report, mask_dlp_inputs
from notebooklm_documents import (
    capability_document_units, process_source_integrity, shared_business_context_units,
)
from notebooklm_models import (
    DLP_PAYLOAD_ENFORCEMENT, ExportError, InputFile, MAX_PRIMARY_SOURCE_GROUPS,
    QUERY_INDEX_SOURCE_ID, Settings, Unit, estimate_words,
)
from transaction_io import sha256_bytes


def source_filename(logical_source_id: str) -> str:
    slug = re.sub(r"[^A-Za-z0-9._-]+", "-", logical_source_id).strip("-.")
    if not slug:
        slug = "source"
    return slug if slug.endswith(".md") else f"{slug}.md"


def split_text(text: str, max_bytes: int, max_words: int) -> list[str]:
    """Split on lines, with character chunks as a last resort."""

    if len(text.encode("utf-8")) <= max_bytes and estimate_words(text) <= max_words:
        return [text]

    chunks: list[str] = []
    current: list[str] = []
    current_bytes = 0
    current_words = 0

    def flush() -> None:
        nonlocal current, current_bytes, current_words
        if current:
            chunks.append("".join(current))
            current = []
            current_bytes = 0
            current_words = 0

    for line in text.splitlines(keepends=True):
        line_bytes = len(line.encode("utf-8"))
        line_words = estimate_words(line)
        if line_bytes > max_bytes or line_words > max_words:
            flush()
            remaining = line
            while remaining:
                low, high, best = 1, len(remaining), 0
                while low <= high:
                    middle = (low + high) // 2
                    candidate = remaining[:middle]
                    if len(candidate.encode("utf-8")) <= max_bytes and estimate_words(candidate) <= max_words:
                        best = middle
                        low = middle + 1
                    else:
                        high = middle - 1
                if best == 0:
                    raise ExportError(
                        "unable to split an oversized source within configured limits"
                    )
                piece = remaining[:best]
                chunks.append(piece)
                remaining = remaining[best:]
            continue
        if current and (
            current_bytes + line_bytes > max_bytes
            or current_words + line_words > max_words
        ):
            flush()
        current.append(line)
        current_bytes += line_bytes
        current_words += line_words
    flush()
    if not chunks:
        raise ExportError("unable to split an oversized source")
    return chunks


def materialize_units(units: Iterable[Unit], settings: Settings) -> list[tuple[Unit, str, str]]:
    materialized: list[tuple[Unit, str, str]] = []
    for unit in units:
        chunks = split_text(unit.content, settings.max_source_bytes, settings.max_source_words)
        base_filename = source_filename(unit.logical_source_id)
        base_path = Path("sources") / base_filename
        cursor = 0
        for index, chunk in enumerate(chunks, start=1):
            start = cursor
            end = start + len(chunk)
            if unit.content[start:end] != chunk:
                raise ExportError(
                    f"source splitting lost deterministic offsets: {unit.logical_source_id}"
                )
            cursor = end
            if len(chunks) == 1:
                logical_id = unit.logical_source_id
                filename = base_path
            else:
                logical_id = f"{unit.logical_source_id}#part-{index:03d}"
                filename = base_path.with_name(
                    f"{base_path.stem}.part-{index:03d}{base_path.suffix}"
                )
            part = Unit(
                logical_source_id=logical_id,
                kind=unit.kind,
                group=unit.group,
                title=unit.title,
                inputs=unit.inputs,
                content=chunk,
                priority=unit.priority,
                document_ids=tuple(
                    sorted(
                        {
                            document_id
                            for document_id, span_start, span_end in unit.document_spans
                            if start < span_end and end > span_start
                        }
                        | set(unit.document_ids)
                    )
                ),
            )
            output_sha = sha256_bytes(chunk.encode("utf-8"))
            materialized.append((part, filename.as_posix(), output_sha))
    return materialized


def mask_materialized_units(
    materialized: Sequence[tuple[Unit, str, str]], *, phase: str = "sources"
) -> tuple[list[tuple[Unit, str, str]], dict[str, Any]]:
    payload_inputs = tuple(
        InputFile(path=filename, text=unit.content, digest=output_sha)
        for unit, filename, output_sha in materialized
    )
    masked_inputs, report = mask_dlp_inputs(payload_inputs, phase=phase)
    by_path = {item.path: item for item in masked_inputs}
    masked_materialized: list[tuple[Unit, str, str]] = []
    for unit, filename, _ in materialized:
        content = by_path[filename].text
        masked_unit = Unit(
            logical_source_id=unit.logical_source_id,
            kind=unit.kind,
            group=unit.group,
            title=unit.title,
            inputs=unit.inputs,
            content=content,
            priority=unit.priority,
            document_spans=unit.document_spans,
            document_ids=unit.document_ids,
        )
        masked_materialized.append(
            (masked_unit, filename, sha256_bytes(content.encode("utf-8")))
        )
    residual = _dlp_report(
        (
            InputFile(path=filename, text=unit.content, digest=output_sha)
            for unit, filename, output_sha in masked_materialized
        ),
        phase=f"{phase}_residual",
        enforcement=DLP_PAYLOAD_ENFORCEMENT,
        blocked=True,
    )
    report["residual_status"] = residual["status"]
    report["residual_finding_count"] = residual["finding_count"]
    if residual["status"] == "blocked":
        raise ExportError(
            f"DLP {phase} masking left {residual['finding_count']} residual findings"
        )
    return masked_materialized, report


def materialize_capability_documents(
    units: Sequence[Unit],
) -> tuple[list[tuple[Unit, str, str]], dict[str, dict[str, Any]]]:
    materialized: list[tuple[Unit, str, str]] = []
    metadata: dict[str, dict[str, Any]] = {}
    for unit in units:
        capability_id, role = unit.logical_source_id.rsplit(":", 1)
        filename = f"documents/{capability_id}-{role}.md"
        digest = sha256_bytes(unit.content.encode("utf-8"))
        materialized.append((unit, filename, digest))
        frontmatter = parse_frontmatter_text(unit.inputs[0].text)
        metadata[unit.logical_source_id] = {
            "capability_id": capability_id,
            "role": role,
            "profile": frontmatter.get("standards_profile"),
            "source_locators": list(frontmatter.get("source_locators", [])),
        }
    return materialized, metadata


def capability_source_units(document_units: Sequence[Unit]) -> list[Unit]:
    grouped: dict[str, list[Unit]] = {}
    for unit in document_units:
        capability_id, _ = unit.logical_source_id.rsplit(":", 1)
        grouped.setdefault(capability_id, []).append(unit)
    result: list[Unit] = []
    for capability_id in sorted(grouped):
        members = sorted(grouped[capability_id], key=lambda item: item.kind)
        sections: list[str] = [
            f"# {capability_id} — 現況 BA／SA\n\n",
            "> 本來源由相同 capability 的完整 BA 與 SA 文件組成；內容只依據當下 Codebase。\n\n",
            f"> Logical source ID: `capability:{capability_id}`\n\n",
        ]
        cursor = sum(len(section) for section in sections)
        spans: list[tuple[str, int, int]] = []
        for member in members:
            heading = f"## {member.kind.upper()} 文件：`{member.logical_source_id}`\n\n"
            content = member.content.rstrip()
            sections.append(heading)
            cursor += len(heading)
            start = cursor
            sections.append(content)
            cursor += len(content)
            spans.append((member.logical_source_id, start, cursor))
            sections.append("\n\n")
            cursor += 2
        inputs = {item.path: item for member in members for item in member.inputs}
        result.append(
            Unit(
                logical_source_id=f"capability:{capability_id}",
                kind="capability_documentation",
                group=members[0].group,
                title=f"{capability_id} 現況 BA／SA",
                inputs=tuple(inputs[path] for path in sorted(inputs)),
                content="".join(sections),
                priority=1_000_000,
                document_spans=tuple(spans),
            )
        )
    return result


def _combined_capability_source(units: Sequence[Unit]) -> Unit:
    body = [
        "# 全專案現況 BA／SA 文件\n\n",
        "> 因單一 Notebook source-slot 額度合併；每個 capability 與 BA／SA 邊界均完整保留。\n\n",
        "> Logical source ID: `capability:combined`\n\n",
    ]
    cursor = sum(len(section) for section in body)
    spans: list[tuple[str, int, int]] = []
    for unit in units:
        heading = f"## Capability source：`{unit.logical_source_id}`\n\n"
        content = unit.content.rstrip()
        body.append(heading)
        cursor += len(heading)
        content_start = cursor
        body.append(content)
        cursor += len(content)
        for document_id, start, end in unit.document_spans:
            spans.append(
                (document_id, content_start + start, content_start + end)
            )
        body.append("\n\n")
        cursor += 2
    inputs = {item.path: item for unit in units for item in unit.inputs}
    return Unit(
        logical_source_id="capability:combined",
        kind="capability_documentation",
        group="combined",
        title="全專案現況 BA／SA 文件",
        inputs=tuple(inputs[path] for path in sorted(inputs)),
        content="".join(body),
        priority=1_000_000,
        document_spans=tuple(spans),
    )


def fit_capability_sources(
    document_units: Sequence[Unit], settings: Settings, max_slots: int
) -> tuple[list[tuple[Unit, str, str]], bool]:
    if max_slots <= 0:
        raise ExportError("no NotebookLM source slot remains for mandatory BA/SA documentation")
    units = capability_source_units(document_units)
    normal = materialize_units(units, settings)
    if len(normal) <= max_slots:
        return normal, False
    compacted = materialize_units([_combined_capability_source(units)], settings)
    if len(compacted) <= max_slots:
        return compacted, True
    raise ExportError(
        f"mandatory BA/SA documentation needs {len(compacted)} sources after compaction "
        f"but only {max_slots} slots are available"
    )


def capability_query_index_content(
    root: Path,
    documents: Sequence[tuple[Unit, str, str]],
    source_mapping: dict[str, list[str]],
    shared_sources: Sequence[tuple[Unit, str, str]],
    settings: Settings,
) -> str:
    lines = [
        f"# {root.name} — BA／SA 功能查詢索引\n\n",
        "> 此來源只負責把問題導向現況 BA／SA 文件；所有結論必須回到 capability source。\n\n",
        "## 回答契約\n\n",
        "1. 業務目的、角色、觸發、流程、規則、結果與例外先查 BA。\n",
        "2. 系統邊界、輸入輸出、資料、狀態、介面與錯誤處理先查 SA。\n",
        "3. 衝突時以程式碼現況為準，並保留 README、規格、測試或註解的差異。\n",
        "4. 沒有來源支持時回答「Codebase 未提供證據」，不得推測目標需求。\n",
        f"5. 一次選最相關的 1–{MAX_PRIMARY_SOURCE_GROUPS} 個 capability sources。\n",
        "6. 完整流程問題必須依序列出觸發、前置條件、每一步行為、資料／狀態變更、結果與失敗分支；不得只給四步摘要。\n",
        "7. 共用詞彙或跨 capability 流程先查 shared business context，再回到相關 BA／SA 驗證；該來源包含相關規則正文。\n\n",
        "## 共用知識路由\n\n",
        "- 共用詞彙與有證據支持的跨功能流程："
        + ", ".join(f"`{filename}`" for _, filename, _ in shared_sources)
        + "\n\n",
        "## Capability 路由\n\n",
        "| Capability | BA document | SA document | Upload sources |\n",
        "| --- | --- | --- | --- |\n",
    ]
    by_capability: dict[str, dict[str, tuple[Unit, str, str]]] = {}
    for item in documents:
        unit = item[0]
        capability_id, role = unit.logical_source_id.rsplit(":", 1)
        by_capability.setdefault(capability_id, {})[role] = item
    for capability_id in sorted(by_capability):
        pair = by_capability[capability_id]
        source_files = sorted(
            set(source_mapping.get(f"{capability_id}:ba", []))
            | set(source_mapping.get(f"{capability_id}:sa", []))
        )
        lines.append(
            f"| `{capability_id}` | `{pair['ba'][1]}` | `{pair['sa'][1]}` | "
            + ", ".join(f"`{path}`" for path in source_files)
            + " |\n"
        )
    lines.extend(
        [
            "\n## 單一 Notebook 容量\n\n",
            f"- 可用 sources：`{settings.available_source_slots}`\n",
            f"- 每 source safety limit：`{settings.max_source_bytes}` bytes／`{settings.max_source_words}` estimated words\n",
        ]
    )
    return "".join(lines)


def capability_project_map_content(
    root: Path,
    documents: Sequence[tuple[Unit, str, str]],
    upload_sources: Sequence[tuple[Unit, str, str]],
) -> str:
    capabilities = sorted(
        {unit.logical_source_id.rsplit(":", 1)[0] for unit, _, _ in documents}
    )
    lines = [
        f"# {root.name} — 現況 BA／SA 專案導覽\n\n",
        "> 只上傳 `sources/*.md`；`documents/*.md` 是本機可稽核的完整文件。\n\n",
        "## 文件範圍\n\n",
        "- 來源只包含當下 Codebase、既有 README、規格與註解所支持的現況。\n",
        "- 程式碼與其他描述衝突時，以程式碼為準。\n",
        "- BA 與 SA 皆為每個 capability 的必要配對。\n\n",
        "## Capability catalog\n\n",
    ]
    lines.extend(f"- `{capability_id}`\n" for capability_id in capabilities)
    lines.extend(["\n## Upload source catalog\n\n"])
    lines.extend(
        f"- `{unit.logical_source_id}` — `{filename}` — group `{unit.group}`\n"
        for unit, filename, _ in upload_sources
    )
    return "".join(lines)


def _document_source_mapping(
    documents: Sequence[tuple[Unit, str, str]],
    sources: Sequence[tuple[Unit, str, str]],
    compacted: bool,
) -> dict[str, list[str]]:
    mapping: dict[str, list[str]] = {}
    for unit, _, _ in documents:
        matching = [
            filename
            for source, filename, _ in sources
            if unit.logical_source_id in source.document_ids
        ]
        if not matching:
            raise ExportError(
                f"BA/SA document has no upload source containing its bytes: "
                f"{unit.logical_source_id}"
            )
        mapping[unit.logical_source_id] = sorted(matching)
    return dict(sorted(mapping.items()))


def plan_ba_sa_sources(
    root: Path,
    pages: Sequence[InputFile],
    settings: Settings,
    business_coverage: dict[str, Any],
    code_coverage: dict[str, Any],
) -> dict[str, Any]:
    """Build complete masked BA/SA documents and one-Notebook upload sources."""

    available = settings.available_source_slots
    if available < 4:
        raise ExportError(
            "at least four source slots are required for query index, project map, "
            "shared business context, and BA/SA documentation"
        )
    raw_document_units = capability_document_units(pages)
    raw_documents, document_metadata = materialize_capability_documents(raw_document_units)
    documents, documents_dlp = mask_materialized_units(raw_documents, phase="documents")
    masked_document_units = [unit for unit, _, _ in documents]
    raw_shared_units = shared_business_context_units(pages)
    if not raw_shared_units:
        raise ExportError(
            "shared business context requires an active business glossary and process catalog"
        )
    shared_sources = materialize_units(raw_shared_units, settings)
    if len(shared_sources) > available - 3:
        raise ExportError(
            f"shared business context needs {len(shared_sources)} sources but only "
            f"{available - 3} slots remain after mandatory navigation and BA/SA sources"
        )
    capability_sources, compacted = fit_capability_sources(
        masked_document_units, settings, available - 2 - len(shared_sources)
    )
    mapping = _document_source_mapping(documents, capability_sources, compacted)
    navigation_inputs = {
        item.path: item
        for unit in [*masked_document_units, *raw_shared_units]
        for item in unit.inputs
    }
    query_unit = Unit(
        logical_source_id=QUERY_INDEX_SOURCE_ID,
        kind="router",
        group="query",
        title="BA／SA 功能查詢索引",
        inputs=tuple(navigation_inputs[path] for path in sorted(navigation_inputs)),
        content=capability_query_index_content(
            root, documents, mapping, shared_sources, settings
        ),
        priority=2_100_000,
    )
    query_parts = materialize_units([query_unit], settings)
    project_unit = Unit(
        logical_source_id="project-map",
        kind="navigation",
        group="business-core",
        title="BA／SA 現況專案導覽",
        inputs=query_unit.inputs,
        content=capability_project_map_content(
            root, documents, [*shared_sources, *capability_sources]
        ),
        priority=2_000_000,
    )
    project_parts = materialize_units([project_unit], settings)
    materialized = query_parts + project_parts + shared_sources + capability_sources
    if len(materialized) > available:
        raise ExportError(
            f"BA/SA source pack needs {len(materialized)} sources but only {available} slots are available"
        )
    masked_materialized, sources_dlp = mask_materialized_units(
        materialized, phase="sources"
    )
    for unit, _, _ in masked_materialized:
        if (
            unit.byte_count > settings.max_source_bytes
            or unit.estimated_words > settings.max_source_words
        ):
            raise ExportError(
                f"source still exceeds limits after splitting: {unit.logical_source_id}"
            )
    flow_integrity = process_source_integrity(
        pages, masked_materialized, business_coverage
    )
    if flow_integrity["status"] == "blocked":
        details = flow_integrity["issues"] + flow_integrity["blocking_analysis_issues"]
        raise ExportError(
            "process flow source integrity failed: " + "; ".join(details)
        )
    return {
        "materialized": masked_materialized,
        "documents": documents,
        "document_metadata": document_metadata,
        "document_source_mapping": mapping,
        "documents_dlp": documents_dlp,
        "sources_dlp": sources_dlp,
        # Compatibility names remain readable for callers during schema migration.
        "managed_wiki_dlp": documents_dlp,
        "payload_dlp": sources_dlp,
        "source_count": len(masked_materialized),
        "remaining_source_slots": available - len(masked_materialized),
        "flow_integrity": flow_integrity,
    }


def plan_ba_sources(
    root: Path,
    pages: Sequence[InputFile],
    settings: Settings,
    business_coverage: dict[str, Any],
    code_coverage: dict[str, Any],
) -> dict[str, Any]:
    """Compatibility alias for the schema-v6 BA/SA planner."""

    return plan_ba_sa_sources(root, pages, settings, business_coverage, code_coverage)
