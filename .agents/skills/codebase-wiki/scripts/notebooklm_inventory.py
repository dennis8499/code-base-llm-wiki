"""Adapt the shared scanner and Wiki inventory for export readiness."""
from __future__ import annotations

from collections import Counter
from pathlib import Path, PurePosixPath
from typing import Any, Iterable

from frontmatter import parse_frontmatter_text, validate_regular_tree
from notebooklm_models import (
    DISCOVERY_SCHEMA_VERSION, ExportError, InputFile, REQUIRED_WIKI_DOCUMENTS, Settings,
    WIKI_LOG_PATH,
)
from notebooklm_settings import (
    _is_reparse_point, _reject_symlink_components, repo_relative,
    validate_relative_config_path,
)
from project_scanner import (
    SourceReadBudget, UNSUPPORTED_DOCUMENT_SUFFIXES, file_exclusion_reason as _exclusion_reason_for_relative,
    _is_sensitive,
    _iter_project_files, read_source, scan_project as shared_scan_project,
)
from transaction_io import sha256_bytes


def declared_source_paths(pages: Iterable[InputFile], root: Path) -> tuple[str, ...]:
    values: set[str] = set()
    for page in pages:
        sources = parse_frontmatter_text(page.text).get("sources", [])
        if sources in (None, []):
            continue
        if not isinstance(sources, list) or not all(isinstance(item, str) for item in sources):
            raise ExportError(f"invalid sources list in Wiki page: {page.path}")
        for source in sources:
            values.add(validate_relative_config_path(source, root, "frontmatter.sources"))
    return tuple(sorted(values))


def required_document_coverage(pages: Iterable[InputFile]) -> dict[str, str]:
    by_path = {page.path: page for page in pages}
    result: dict[str, str] = {}
    for path in REQUIRED_WIKI_DOCUMENTS:
        page = by_path.get(path)
        if page is None:
            result[path] = "missing"
            continue
        status = str(parse_frontmatter_text(page.text).get("status", "missing"))
        result[path] = status if status in {"active", "stale", "placeholder"} else "invalid"
    return result


def scan_project(root: Path, settings: Settings, pages: Iterable[InputFile], *,
                 source_texts: dict[str, str] | None = None) -> dict[str, Any]:
    """Return the canonical source-first inventory used by all export paths.

    The scanner owns filesystem boundaries and entrypoint candidates.  The
    exporter still owns Wiki-specific document validation, so
    we add those derived fields here for backwards-compatible callers.
    """

    page_list = list(pages)
    scan = shared_scan_project(root, settings, page_list, source_texts=source_texts)
    scan["declared_source_paths"] = list(declared_source_paths(page_list, root))
    status_counts = Counter(
        str(parse_frontmatter_text(page.text).get("status", "missing")) for page in page_list
    )
    scan["wiki_status_counts"] = dict(sorted(status_counts.items()))
    scan["required_documents"] = required_document_coverage(page_list)
    return scan


def scan_summary(scan: dict[str, Any]) -> dict[str, Any]:
    return {
        "scan_schema_version": scan.get("scan_schema_version", DISCOVERY_SCHEMA_VERSION),
        "snapshot_id": scan.get("snapshot_id"),
        "included_count": scan["included_count"],
        "excluded_count": scan["excluded_count"],
        "excluded_root_count": scan["excluded_root_count"],
        "included_by_category": scan["included_by_category"],
        "business_source_paths": scan["business_source_paths"],
        "business_source_count": scan["business_source_count"],
        "excluded_by_reason": scan["excluded_by_reason"],
        "excluded_roots_by_reason": scan["excluded_roots_by_reason"],
        "excluded_roots": scan["excluded_roots"],
        "skipped": scan.get("skipped", []),
        "uncovered_paths": scan["uncovered_paths"],
        "coverage_disposition_counts": scan["coverage_disposition_counts"],
        "coverage_ledger_issues": scan["coverage_ledger_issues"],
        "coverage_schema_version": scan.get("coverage_schema_version", 1),
        "legacy_prefix_paths": scan.get("legacy_prefix_paths", []),
        "analysis_gap_paths": scan["analysis_gap_paths"],
        "entrypoint_count": scan.get("entrypoint_count", 0),
        "entrypoint_candidates": scan.get("entrypoint_candidates", []),
        "read_issues": scan.get("read_issues", []),
        "required_documents": scan["required_documents"],
    }


def collect_analysis_inputs(root: Path, scan: dict[str, Any], *,
                            source_texts: dict[str, str] | None = None) -> tuple[InputFile, ...]:
    inputs: list[InputFile] = []
    for item in scan["included"]:
        if source_texts is not None and item["path"] in source_texts:
            inputs.append(InputFile(path=item["path"], text=source_texts[item["path"]], digest=item["sha256"]))
            continue
        path = root / Path(*PurePosixPath(item["path"]).parts)
        try:
            _reject_symlink_components(root, path, "analysis input")
            text, digest, _ = read_source(path, item["byte_count"])
        except (OSError, ValueError) as exc:
            raise ExportError(f"analysis input changed or became unreadable: {item['path']}") from exc
        if digest != item["sha256"]:
            raise ExportError(f"analysis input changed during preflight: {item['path']}")
        inputs.append(InputFile(path=item["path"], text=text, digest=digest))
    return tuple(inputs)


def coverage_summary(scan: dict[str, Any]) -> dict[str, Any]:
    """Require every safe input to have a non-gap functional disposition."""
    uncovered = list(scan["uncovered_paths"])
    analysis_gaps = list(scan["analysis_gap_paths"])
    issues = list(scan["coverage_ledger_issues"])
    read_issues = list(scan.get("read_issues", []))
    status = "partial" if uncovered or analysis_gaps or issues or read_issues else "complete"
    if not scan.get("coverage_evaluated", True):
        status = "not_evaluated"
    return {
        "status": status,
        "read_issues": read_issues,
        "uncovered_count": len(uncovered),
        "uncovered_paths": uncovered,
        "analysis_gap_count": len(analysis_gaps),
        "analysis_gap_paths": analysis_gaps,
        "ledger_issues": issues,
        "disposition_counts": scan["coverage_disposition_counts"],
    }


def unsupported_document_warnings(scan: dict[str, Any]) -> list[str]:
    documents = [item["path"] for item in scan["excluded"]
                 if item["reason"] == "binary_or_unsupported_encoding"
                 and PurePosixPath(item["path"]).suffix.lower() in UNSUPPORTED_DOCUMENT_SUFFIXES]
    if not documents:
        return []
    examples = ", ".join(documents[:10])
    return [f"未解析的 PDF、Word 或 Excel 文件共 {len(documents)} 份。若需納入分析，請提供 UTF-8 文字版本。{examples}"]


def excluded_root_warnings(scan: dict[str, Any]) -> list[str]:
    """Describe bounded or partially unreadable excluded-tree summaries."""

    warnings: list[str] = []
    truncated = [
        item["path"] for item in scan["excluded_roots"] if item.get("truncated")
    ]
    if truncated:
        warnings.append(
            "排除目錄摘要採 bounded metadata scan，以下路徑超過統計上限："
            + ", ".join(f"`{path}`" for path in truncated)
        )
    unreadable = [
        item["path"] for item in scan["excluded_roots"] if item.get("errors")
    ]
    if unreadable:
        warnings.append(
            "部分排除目錄只能取得不完整 metadata："
            + ", ".join(f"`{path}`" for path in unreadable)
        )
    return warnings


def is_sensitive(path: Path) -> bool:
    return _is_sensitive(path.as_posix())


def exclusion_reason(path: Path, root: Path, settings: Settings) -> str | None:
    """Classify a path after enforcing its repository boundary."""

    return _exclusion_reason_for_relative(repo_relative(path, root), settings)


def read_text_file(
    path: Path,
    root: Path,
    settings: Settings,
    skipped: list[dict[str, str]],
    *,
    relative: str | None = None,
    business_override: bool = False,
    budget: SourceReadBudget | None = None,
) -> InputFile | None:
    try:
        _reject_symlink_components(root, path, "source path")
        relative = repo_relative(path, root)
    except ExportError:
        skipped.append({"path": relative or path.name, "reason": "path_escape"})
        return None
    reason = _exclusion_reason_for_relative(relative, settings, business_override=business_override)
    if reason or not path.is_file():
        skipped.append({"path": relative, "reason": reason or "not_a_file"})
        return None
    try:
        text, digest, _ = read_source(path, settings.scan_max_file_bytes, budget=budget)
    except ValueError:
        skipped.append({"path": relative, "reason": "binary_or_unsupported_encoding"})
        return None
    except OSError:
        skipped.append({"path": relative, "reason": "unreadable"})
        return None
    return InputFile(path=relative, text=text, digest=digest)


def expand_path(
    value: str,
    root: Path,
    settings: Settings,
    skipped: list[dict[str, str]],
    *,
    business_override: bool = False,
) -> list[InputFile]:
    relative = validate_relative_config_path(value, root, "source path")
    path = root / Path(*PurePosixPath(relative).parts)
    _reject_symlink_components(root, path, "source path")
    if not path.exists():
        raise ExportError(f"referenced source does not exist: {relative}")
    files: list[InputFile] = []
    if path.is_file():
        paths: Iterable[tuple[Path, str]] = ((path, relative),)
    else:
        paths = _iter_project_files(
            root,
            settings,
            start=path, excluded=[], excluded_roots=[],
            skipped=skipped,
            business_override=business_override,
        )
    budget = SourceReadBudget(settings.scan_max_total_bytes)
    for item, item_relative in paths:
        if item.is_file() or item.is_symlink():
            content = read_text_file(
                item,
                root,
                settings,
                skipped,
                relative=item_relative, budget=budget,
                business_override=business_override,
            )
            if content is not None:
                files.append(content)
    return files


def collect_wiki_pages(root: Path) -> tuple[list[InputFile], list[dict[str, str]], list[str]]:
    if _is_reparse_point(root):
        raise ExportError(f"root must not be a symlink or reparse point: {root}")
    if not root.is_dir():
        raise ExportError(f"root is not a directory: {root}")
    wiki = root / "wiki"
    if not wiki.is_dir():
        raise ExportError(f"Wiki directory not found: {wiki}")
    try:
        validate_regular_tree(wiki)
    except (OSError, UnicodeError) as exc:
        raise ExportError(f"Wiki directory is unsafe to read: {wiki}: {exc}") from exc
    pages: list[InputFile] = []
    skipped: list[dict[str, str]] = []
    warnings: list[str] = []
    for path in sorted(wiki.rglob("*.md")):
        relative = repo_relative(path, root)
        if relative == WIKI_LOG_PATH:
            skipped.append({"path": relative, "reason": "wiki_log_disabled"})
            continue
        try:
            data = path.read_bytes()
            text = data.decode("utf-8")
        except (OSError, UnicodeDecodeError) as exc:
            raise ExportError(f"unable to read Wiki page: {path}: {exc}") from exc
        frontmatter = parse_frontmatter_text(text)
        status = str(frontmatter.get("status", ""))
        if status in {"stale", "placeholder"}:
            warnings.append(f"{relative} 的 Wiki status 為 {status}")
        pages.append(InputFile(relative, text, sha256_bytes(data)))
    if not pages:
        raise ExportError("Wiki contains no Markdown pages to export")
    return pages, skipped, warnings
