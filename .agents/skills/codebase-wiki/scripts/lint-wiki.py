#!/usr/bin/env python3
"""Aggregate deterministic Wiki checks without changing repository state."""

from __future__ import annotations

import argparse
from collections import Counter
import importlib.util
import json
from pathlib import Path
import re
import sys
from typing import Any

from frontmatter import configure_utf8_stdio, iter_regular_tree_files, parse_frontmatter_text, validate_regular_tree
from wiki_links import WIKILINK_PATTERN, WikiLinks, normalized_target


SKIP_ORPHAN = {"index.md", "log.md", "overview.md"}


def load_script(name: str, filename: str):
    path = Path(__file__).with_name(filename)
    spec = importlib.util.spec_from_file_location(name, path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Unable to load {path}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def wikilinks(text: str) -> list[str]:
    visible = re.sub(r"```.*?```", "", text, flags=re.DOTALL)
    visible = re.sub(r"`[^`\n]*`", "", visible)
    return WIKILINK_PATTERN.findall(visible)


def finding(
    severity: str,
    code: str,
    message: str,
    page: str | None = None,
    details: dict[str, Any] | None = None,
) -> dict[str, Any]:
    result: dict[str, Any] = {
        "severity": severity,
        "code": code,
        "message": message,
    }
    if page:
        result["page"] = page
    if details:
        result["details"] = details
    return result


def process_link_findings(
    wiki_dir: Path, frontmatters: dict[Path, dict[str, Any]], pages: WikiLinks,
) -> list[dict[str, Any]]:
    """Check the meaning of applies_to without restricting ordinary historical links."""
    findings = []
    for path, fields in frontmatters.items():
        if fields.get("type") not in ("business-rule", "business-requirement") or fields.get("status") == "retired":
            continue
        links = fields.get("applies_to")
        if not isinstance(links, list):
            continue  # Frontmatter validation handles missing or malformed fields.
        for link in links:
            match = WIKILINK_PATTERN.fullmatch(link) if isinstance(link, str) else None
            if not match:
                continue
            target = normalized_target(match.group(1))
            matches = pages.matches(target)
            if target and len(matches) != 1:
                continue  # The general link checks report missing and ambiguous targets.
            process = frontmatters[matches[0]] if matches else {}
            if process.get("type") != "business-process" or process.get("status") == "retired":
                findings.append(finding(
                    "critical", "invalid_process_link",
                    f"applies_to must reference a non-retired business process: {link}",
                    path.relative_to(wiki_dir).as_posix(), {"link": link},
                ))
    return findings


def lint_wiki(
    wiki_dir: Path, repo_root: Path, *, use_git: bool = True,
    components: dict[str, Any] | None = None,
    precomputed: dict[str, Any] | None = None,
    page_texts: dict[Path, str] | None = None,
    source_hashes: dict[Path, str] | None = None,
    excluded_suffixes: frozenset[str] = frozenset(),
) -> dict[str, Any]:
    """Run Wiki checks, optionally disabling Git freshness/baseline checks."""

    pages = sorted(path for path in iter_regular_tree_files(wiki_dir) if path.match("*.md"))
    texts = {path: page_texts[path] if page_texts is not None and path in page_texts
             else path.read_text(encoding="utf-8") for path in pages}
    frontmatters = {path: parse_frontmatter_text(text) for path, text in texts.items()}
    findings: list[dict[str, Any]] = []
    validate = load_script("validate_frontmatter_for_lint", "validate-frontmatter.py")
    stale = load_script("check_stale_for_lint", "check-stale.py")
    log_validator = load_script("validate_log_for_lint", "validate-log.py")

    frontmatter_errors: list[str] = []
    for path in pages:
        relative = path.relative_to(wiki_dir).as_posix()
        errors = (precomputed["frontmatter"]["by_page"][relative] if precomputed is not None
                  else validate.validate_page(path, wiki_dir, text=texts[path], frontmatter=frontmatters[path]))
        frontmatter_errors.extend(errors)
        for error in errors:
            findings.append(finding("critical", "frontmatter", error, relative))

    stale_results = (precomputed["stale"] if precomputed is not None
                     else stale.check_stale(wiki_dir, repo_root, use_git=use_git,
                                            page_frontmatter=frontmatters, source_hashes=source_hashes,
                                            excluded_suffixes=excluded_suffixes))
    for item in stale_results["critical"]:
        page = str(item["page"])
        if "invalid_sources" in item:
            values = item["invalid_sources"]
            sources = values if isinstance(values, list) else [values]
            findings.append(
                finding(
                    "critical",
                    "invalid_source",
                    "frontmatter.sources contains an invalid path or value",
                    page,
                    {"sources": sources},
                )
            )
        if "all_missing" in item:
            findings.append(
                finding(
                    "critical",
                    "missing_source",
                    "All listed source paths are missing",
                    page,
                    {"sources": item["all_missing"]},
                )
            )
    for item in stale_results["warning"]:
        page = str(item["page"])
        if item.get("missing"):
            findings.append(
                finding(
                    "warning",
                    "missing_source",
                    "One or more source paths are missing",
                    page,
                    {"sources": item["missing"]},
                )
            )
        if item.get("stale") or item.get("digest_mismatch"):
            details: dict[str, Any] = {"sources": item.get("stale", [])}
            if item.get("digest_mismatch"):
                details["source_digest"] = item["digest_mismatch"]
            findings.append(
                finding(
                    "warning",
                    "stale_source",
                    "One or more source paths changed after the Wiki page or source digest",
                    page,
                    details,
                )
            )

    log_result = (precomputed["log"] if precomputed is not None
                  else log_validator.validate_log(wiki_dir / "log.md", repo_root, use_git=use_git,
                                                  wiki_root=wiki_dir))
    if components is not None:
        components.update(frontmatter={"errors": frontmatter_errors, "pages": len(pages)},
                          stale=stale_results, log=log_result)
    for message in log_result["errors"]:
        findings.append(finding("critical", "log_integrity", message, "log.md"))
    for message in log_result["warnings"]:
        findings.append(finding("info", "log_legacy", message, "log.md"))

    links = WikiLinks(wiki_dir, pages)
    for stem, matches in links.by_stem.items():
        if len(matches) > 1:
            findings.append(
                finding(
                    "critical",
                    "ambiguous_wikilink",
                    f"Multiple pages share wikilink target {stem!r}",
                )
            )

    findings.extend(process_link_findings(wiki_dir, frontmatters, links))
    inbound: Counter[Path] = Counter()
    index_targets: set[Path] = set()
    for path in pages:
        text = texts[path]
        for raw in wikilinks(text):
            target = normalized_target(raw)
            if not target:
                continue
            matches = links.matches(target)
            if not matches:
                findings.append(
                    finding(
                        "critical",
                        "broken_wikilink",
                        f"Missing target [[{target}]]",
                        path.relative_to(wiki_dir).as_posix(),
                    )
                )
                continue
            if len(matches) != 1:
                continue  # Already reported as ambiguous.
            linked = matches[0]
            if path.name not in {"index.md", "log.md"} and path != linked:
                inbound[linked] += 1
            if path.name == "index.md":
                index_targets.add(linked)

    for path in pages:
        if path.name not in SKIP_ORPHAN and inbound[path] == 0:
            findings.append(
                finding(
                    "warning",
                    "orphan",
                    "Page has no inbound wikilink",
                    path.relative_to(wiki_dir).as_posix(),
                )
            )
        if path.name not in {"index.md", "log.md"} and path not in index_targets:
            findings.append(
                finding(
                    "critical",
                    "index_missing",
                    "Page is not linked from wiki/index.md",
                    path.relative_to(wiki_dir).as_posix(),
                )
            )

    type_counts: Counter[str] = Counter()
    status_counts: Counter[str] = Counter()
    for path in pages:
        fm = frontmatters[path]
        type_counts[str(fm.get("type", "unknown"))] += 1
        status_counts[str(fm.get("status", "unknown"))] += 1
        sources = fm.get("sources", [])
        if fm.get("status") == "active" and isinstance(sources, list) and sources:
            missing_metadata = [
                key for key in ("summary", "source_digest") if not fm.get(key)
            ]
            if missing_metadata:
                findings.append(
                    finding(
                        "info",
                        "evidence_metadata",
                        "Active evidence page is missing recommended provenance metadata",
                        path.relative_to(wiki_dir).as_posix(),
                        {"missing": missing_metadata},
                    )
                )
            if len(sources) > 5:
                findings.append(
                    finding(
                        "info",
                        "broad_source_scope",
                        "Page lists more than five core sources; consider splitting its evidence scope",
                        path.relative_to(wiki_dir).as_posix(),
                        {"source_count": len(sources)},
                    )
                )

    review_required = [
        {
            "check": "missing_module_coverage",
            "status": "agent_review_required",
            "reason": "Importance and module boundaries require source interpretation.",
        },
        {
            "check": "semantic_contradictions",
            "status": "agent_review_required",
            "reason": "Cross-page factual equivalence requires semantic review.",
        },
    ]
    severities = Counter(item["severity"] for item in findings)
    deterministic_status = (
        "critical"
        if severities["critical"]
        else "warning"
        if severities["warning"]
        else "pass"
    )
    semantic_status = "review_required" if review_required else "complete"
    overall_status = (
        deterministic_status
        if deterministic_status != "pass"
        else semantic_status
        if semantic_status != "complete"
        else "pass"
    )
    return {
        # Deprecated compatibility field: this covers deterministic Critical and
        # Warning findings only. Consumers should use the explicit status fields.
        "ok": deterministic_status == "pass",
        "deterministic_status": deterministic_status,
        "semantic_status": semantic_status,
        "overall_status": overall_status,
        "wiki_dir": wiki_dir.as_posix(),
        "summary": {
            "pages": len(pages),
            "critical": severities["critical"],
            "warning": severities["warning"],
            "info": severities["info"],
            "types": dict(sorted(type_counts.items())),
            "statuses": dict(sorted(status_counts.items())),
        },
        "findings": findings,
        "agent_review_required": review_required,
    }


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser()
    parser.add_argument("wiki_dir", nargs="?", type=Path, default=Path("wiki"))
    parser.add_argument("--repo-root", type=Path, default=Path("."))
    parser.add_argument("--format", choices=("text", "json"), default="text")
    return parser


def main(argv: list[str] | None = None) -> int:
    configure_utf8_stdio()
    args = build_parser().parse_args(argv)
    requested_wiki_dir = args.wiki_dir
    if not requested_wiki_dir.is_dir():
        print(f"Wiki directory not found: {requested_wiki_dir}", file=sys.stderr)
        return 2
    try:
        # Validate the caller-provided lexical root before canonicalization;
        # resolving first would let a symlink/reparse Wiki tree bypass the
        # regular-tree boundary enforced by lint_wiki().
        validate_regular_tree(requested_wiki_dir)
        wiki_dir = requested_wiki_dir.resolve()
        repo_root = args.repo_root.resolve()
        result = lint_wiki(wiki_dir, repo_root)
    except (OSError, RuntimeError, ValueError) as exc:
        print(json.dumps({"ok": False, "error": str(exc)}, ensure_ascii=False))
        return 2
    if args.format == "json":
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        summary = result["summary"]
        print(
            "Wiki lint: "
            f"{summary['critical']} critical, {summary['warning']} warning, "
            f"{summary.get('info', 0)} info, {summary['pages']} pages; "
            f"semantic={result['semantic_status']}"
        )
        for item in result["findings"]:
            page = f" [{item['page']}]" if "page" in item else ""
            print(f"- {item['severity'].upper()} {item['code']}{page}: {item['message']}")
        for item in result["agent_review_required"]:
            print(f"- REVIEW {item['check']}: {item['reason']}")
    if result["summary"]["critical"]:
        return 2
    if result["summary"]["warning"]:
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
