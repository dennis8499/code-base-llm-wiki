#!/usr/bin/env python3
"""Validate Codebase LLM Wiki frontmatter.

Usage:
    python .agents/skills/codebase-wiki/scripts/validate-frontmatter.py [wiki_dir]

The check intentionally validates schema shape and enum/date values. Source
existence is covered by check-stale.py.
"""

from __future__ import annotations

import datetime as _dt
import argparse
import pathlib
import re
import sys
from typing import Any

from frontmatter import configure_utf8_stdio, parse_frontmatter_text, validate_regular_tree


REQUIRED_FIELDS = {"title", "type", "sources", "last_updated", "tags", "status"}
ALLOWED_TYPES = {
    "business-process",
    "business-requirement",
    "business-rule",
    "module",
    "entity",
    "pattern",
    "decision",
    "dependency",
    "guide",
    "synthesis",
    "overview",
    "architecture",
    "index",
    "log",
}
ALLOWED_STATUS = {"active", "stale", "placeholder"}
ALLOWED_DECISION_STATUS = {"proposed", "accepted", "deprecated", "superseded"}
ALLOWED_NOTEBOOKLM_ROLES = {"business", "analysis", "traceability", "exclude"}
ALLOWED_COVERAGE_STATUS = {"covered", "partial", "gap"}
ALLOWED_EVIDENCE_STATES = {
    "business-confirmed",
    "implementation-observed",
    "inference",
    "gap",
}
ALLOWED_ANALYSIS_STATUSES = {
    "untraced",
    "traced",
    "complete",
    "evidence-gap",
    "business-confirmation",
}
ALLOWED_GAP_CLASSIFICATIONS = {
    "none",
    "analysis-gap",
    "evidence-gap",
    "business-confirmation",
}
NOTEBOOKLM_GROUP_PATTERN = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
STANDARDS_PROFILE_PATTERN = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
SOURCE_DIGEST_PATTERN = re.compile(r"^sha256:[0-9a-f]{64}$")
DERIVED_FROM_PATTERN = re.compile(r"^\[\[[^\[\]]+\]\]$")

TYPE_PATHS = {
    "business-process": pathlib.PurePosixPath("processes"),
    "business-requirement": pathlib.PurePosixPath("requirements"),
    "business-rule": pathlib.PurePosixPath("rules"),
    "module": pathlib.PurePosixPath("modules"),
    "entity": pathlib.PurePosixPath("entities"),
    "pattern": pathlib.PurePosixPath("patterns"),
    "decision": pathlib.PurePosixPath("decisions"),
    "dependency": pathlib.PurePosixPath("dependencies"),
    "guide": pathlib.PurePosixPath("guides"),
    "synthesis": pathlib.PurePosixPath("synthesis"),
    "architecture": pathlib.PurePosixPath("architecture"),
}


def is_non_empty_string(value: Any) -> bool:
    return isinstance(value, str) and bool(value.strip())


def is_valid_date(value: Any) -> bool:
    if not isinstance(value, str):
        return False
    try:
        parsed = _dt.date.fromisoformat(value)
    except ValueError:
        return False
    return parsed.isoformat() == value


def valid_enum(value: Any, choices: set[str]) -> bool:
    return isinstance(value, str) and value in choices


def is_list(value: Any) -> bool:
    return isinstance(value, list)


def is_non_empty_string_list(value: Any, *, allow_empty: bool = False) -> bool:
    return (
        isinstance(value, list)
        and (allow_empty or bool(value))
        and all(is_non_empty_string(item) for item in value)
    )


def relative_posix(path: pathlib.Path, root: pathlib.Path) -> pathlib.PurePosixPath:
    return pathlib.PurePosixPath(path.relative_to(root).as_posix())


def validate_page(path: pathlib.Path, wiki_dir: pathlib.Path, *, text: str | None = None,
                  frontmatter: dict | None = None) -> list[str]:
    errors: list[str] = []
    text = path.read_text(encoding="utf-8") if text is None else text
    fm = parse_frontmatter_text(text) if frontmatter is None else frontmatter
    rel = relative_posix(path, wiki_dir)

    if not fm:
        return [f"{rel}: missing YAML frontmatter"]

    missing = sorted(REQUIRED_FIELDS - set(fm))
    if missing:
        errors.append(f"{rel}: missing required field(s): {', '.join(missing)}")

    if "title" in fm and not is_non_empty_string(fm.get("title")):
        errors.append(f"{rel}: title must be a non-empty string")

    page_type = fm.get("type")
    if not valid_enum(page_type, ALLOWED_TYPES):
        errors.append(
            f"{rel}: type must be one of {', '.join(sorted(ALLOWED_TYPES))}; got {page_type!r}"
        )

    if "sources" in fm and not is_list(fm.get("sources")):
        errors.append(f"{rel}: sources must be an array")
    elif "sources" in fm:
        for source in fm.get("sources", []):
            if not isinstance(source, str) or not source.strip():
                errors.append(f"{rel}: every sources entry must be a non-empty repo-relative string")
                continue
            source_path = pathlib.PurePosixPath(source.replace("\\", "/"))
            if (
                source_path.is_absolute()
                or ".." in source_path.parts
                or re.fullmatch(r"[A-Za-z]:.*", source_path.as_posix())
            ):
                errors.append(f"{rel}: source must stay inside the repository: {source!r}")
            elif source_path.parts and source_path.parts[0].lower() == "wiki":
                errors.append(
                    f"{rel}: sources must reference raw repository evidence; "
                    "use derived_from for Wiki pages"
                )

    if "last_updated" in fm and not is_valid_date(fm.get("last_updated")):
        errors.append(f"{rel}: last_updated must be a valid YYYY-MM-DD date")

    if "tags" in fm and not is_list(fm.get("tags")):
        errors.append(f"{rel}: tags must be an array")

    status = fm.get("status")
    if not valid_enum(status, ALLOWED_STATUS):
        errors.append(
            f"{rel}: status must be one of {', '.join(sorted(ALLOWED_STATUS))}; got {status!r}"
        )

    notebooklm_group = fm.get("notebooklm_group")
    if notebooklm_group is not None and (
        not isinstance(notebooklm_group, str)
        or not NOTEBOOKLM_GROUP_PATTERN.fullmatch(notebooklm_group)
    ):
        errors.append(f"{rel}: notebooklm_group must be a non-empty kebab-case string")

    notebooklm_role = fm.get("notebooklm_role")
    if notebooklm_role is not None and not valid_enum(notebooklm_role, ALLOWED_NOTEBOOKLM_ROLES):
        errors.append(
            f"{rel}: notebooklm_role must be one of "
            f"{', '.join(sorted(ALLOWED_NOTEBOOKLM_ROLES))}; got {notebooklm_role!r}"
        )
    if notebooklm_role is not None and notebooklm_group is None:
        errors.append(f"{rel}: notebooklm_role requires notebooklm_group")

    notebooklm_terms = fm.get("notebooklm_terms")
    if notebooklm_terms is not None and not is_non_empty_string_list(notebooklm_terms):
        errors.append(f"{rel}: notebooklm_terms must be a non-empty array of strings")
    if notebooklm_role == "business" and notebooklm_terms is None:
        errors.append(f"{rel}: business NotebookLM pages require notebooklm_terms")

    standards_profile = fm.get("standards_profile")
    if standards_profile is not None and (
        not isinstance(standards_profile, str)
        or not STANDARDS_PROFILE_PATTERN.fullmatch(standards_profile)
    ):
        errors.append(f"{rel}: standards_profile must be a non-empty kebab-case string")

    coverage_status = fm.get("coverage_status")
    if coverage_status is not None and (
        not isinstance(coverage_status, str)
        or coverage_status not in ALLOWED_COVERAGE_STATUS
    ):
        errors.append(
            f"{rel}: coverage_status must be one of "
            f"{', '.join(sorted(ALLOWED_COVERAGE_STATUS))}; got {coverage_status!r}"
        )

    analysis_status = fm.get("analysis_status")
    if analysis_status is not None and not valid_enum(analysis_status, ALLOWED_ANALYSIS_STATUSES):
        errors.append(
            f"{rel}: analysis_status must be one of "
            f"{', '.join(sorted(ALLOWED_ANALYSIS_STATUSES))}; got {analysis_status!r}"
        )
    gap_classification = fm.get("gap_classification")
    if gap_classification is not None and not valid_enum(gap_classification, ALLOWED_GAP_CLASSIFICATIONS):
        errors.append(
            f"{rel}: gap_classification must be one of "
            f"{', '.join(sorted(ALLOWED_GAP_CLASSIFICATIONS))}; got {gap_classification!r}"
        )

    audit_report_version = fm.get("audit_report_version")
    if audit_report_version is not None and str(audit_report_version).strip() not in {"2", "3", "4"}:
        errors.append(f"{rel}: audit_report_version must be 2, 3, or 4 when present")

    summary = fm.get("summary")
    if summary is not None and not is_non_empty_string(summary):
        errors.append(f"{rel}: summary must be a non-empty string when present")

    source_digest = fm.get("source_digest")
    if source_digest is not None and (
        not isinstance(source_digest, str)
        or not SOURCE_DIGEST_PATTERN.fullmatch(source_digest)
    ):
        errors.append(f"{rel}: source_digest must use sha256:<64 lowercase hex>")

    derived_from = fm.get("derived_from")
    if derived_from is not None:
        if not is_list(derived_from):
            errors.append(f"{rel}: derived_from must be an array")
        else:
            for value in derived_from:
                if not isinstance(value, str) or not DERIVED_FROM_PATTERN.fullmatch(value):
                    errors.append(
                        f"{rel}: every derived_from entry must be a [[wiki-page]] wikilink"
                    )

    notebooklm_document = fm.get("notebooklm_document")
    source_locators = fm.get("source_locators")
    if notebooklm_document is not None:
        expected = {
            "ba": ("codebase-business-analysis-v1", "business"),
            "sa": ("codebase-system-analysis-v1", "analysis"),
        }
        if not isinstance(notebooklm_document, str) or notebooklm_document not in expected:
            errors.append(f"{rel}: notebooklm_document must be ba or sa")
        else:
            expected_profile, expected_role = expected[notebooklm_document]
            capability_id = fm.get("capability_id")
            if (
                page_type != "synthesis"
                or not isinstance(capability_id, str)
                or not capability_id.startswith("cap-")
                or not NOTEBOOKLM_GROUP_PATTERN.fullmatch(capability_id)
            ):
                errors.append(
                    f"{rel}: BA/SA export documents require type synthesis and a cap-* capability_id"
                )
            elif rel != pathlib.PurePosixPath(
                f"synthesis/{capability_id}-{notebooklm_document}.md"
            ):
                errors.append(f"{rel}: BA/SA export document path does not match capability_id")
            if standards_profile != expected_profile:
                errors.append(
                    f"{rel}: {notebooklm_document.upper()} export document requires standards_profile: {expected_profile}"
                )
            if notebooklm_role != expected_role:
                errors.append(
                    f"{rel}: {notebooklm_document.upper()} export document requires notebooklm_role: {expected_role}"
                )
            if coverage_status is None:
                errors.append(f"{rel}: BA/SA export documents require coverage_status")
            if not isinstance(source_locators, list) or not all(
                is_non_empty_string(item) for item in source_locators
            ):
                errors.append(f"{rel}: BA/SA export documents require a source_locators array")

    if page_type == "decision":
        if not is_valid_date(fm.get("decision_date")):
            errors.append(f"{rel}: decision_date must be a valid YYYY-MM-DD date")
        decision_status = fm.get("decision_status")
        if not valid_enum(decision_status, ALLOWED_DECISION_STATUS):
            errors.append(
                f"{rel}: decision_status must be one of "
                f"{', '.join(sorted(ALLOWED_DECISION_STATUS))}; got {decision_status!r}"
            )

    if page_type == "dependency":
        if not is_non_empty_string(fm.get("package_name")):
            errors.append(f"{rel}: dependency pages require non-empty package_name")
        if not is_non_empty_string(fm.get("version")):
            errors.append(f"{rel}: dependency pages require non-empty version")

    if page_type == "business-process":
        process_id = fm.get("process_id")
        if not isinstance(process_id, str) or not NOTEBOOKLM_GROUP_PATTERN.fullmatch(
            process_id
        ):
            errors.append(f"{rel}: business-process pages require kebab-case process_id")
        if notebooklm_role != "business":
            errors.append(f"{rel}: business-process pages require notebooklm_role: business")
        if notebooklm_group is None:
            errors.append(f"{rel}: business-process pages require notebooklm_group")
        actors = fm.get("actors")
        if not is_non_empty_string_list(actors, allow_empty=True):
            errors.append(f"{rel}: business-process pages require an actors array")
        if coverage_status is None:
            errors.append(
                f"{rel}: business-process pages require coverage_status"
            )

    if page_type == "business-requirement":
        requirement_id = fm.get("requirement_id")
        if not isinstance(requirement_id, str) or not NOTEBOOKLM_GROUP_PATTERN.fullmatch(
            requirement_id
        ):
            errors.append(
                f"{rel}: business-requirement pages require kebab-case requirement_id"
            )
        capability_id = fm.get("capability_id")
        if not isinstance(capability_id, str) or not NOTEBOOKLM_GROUP_PATTERN.fullmatch(
            capability_id
        ):
            errors.append(
                f"{rel}: business-requirement pages require kebab-case capability_id"
            )
        if notebooklm_role != "business":
            errors.append(
                f"{rel}: business-requirement pages require notebooklm_role: business"
            )
        if notebooklm_group is None:
            errors.append(f"{rel}: business-requirement pages require notebooklm_group")
        applies_to = fm.get("applies_to")
        if not isinstance(applies_to, list) or not applies_to:
            errors.append(
                f"{rel}: business-requirement pages require a non-empty applies_to array"
            )
        else:
            for value in applies_to:
                if not isinstance(value, str) or not DERIVED_FROM_PATTERN.fullmatch(value):
                    errors.append(
                        f"{rel}: every applies_to entry must be a [[business-process]] wikilink"
                    )
        evidence_state = fm.get("evidence_state")
        if not valid_enum(evidence_state, ALLOWED_EVIDENCE_STATES):
            errors.append(
                f"{rel}: evidence_state must be one of "
                f"{', '.join(sorted(ALLOWED_EVIDENCE_STATES))}; got {evidence_state!r}"
            )
        if not re.search(r"(?m)^## 驗收條件\s*$", text):
            errors.append(f"{rel}: business-requirement pages require a '## 驗收條件' section")
        if not re.search(r"(?mi)^\s*[-*]\s+`?AC-[A-Za-z0-9][A-Za-z0-9-]*`?\s*[:：]", text):
            errors.append(
                f"{rel}: business-requirement pages require at least one stable AC-* acceptance ID"
            )

    if page_type == "business-rule":
        rule_id = fm.get("rule_id")
        if not isinstance(rule_id, str) or not NOTEBOOKLM_GROUP_PATTERN.fullmatch(rule_id):
            errors.append(f"{rel}: business-rule pages require kebab-case rule_id")
        if notebooklm_role != "business":
            errors.append(f"{rel}: business-rule pages require notebooklm_role: business")
        if notebooklm_group is None:
            errors.append(f"{rel}: business-rule pages require notebooklm_group")
        applies_to = fm.get("applies_to")
        if not isinstance(applies_to, list) or not applies_to:
            errors.append(f"{rel}: business-rule pages require a non-empty applies_to array")
        else:
            for value in applies_to:
                if not isinstance(value, str) or not DERIVED_FROM_PATTERN.fullmatch(value):
                    errors.append(
                        f"{rel}: every applies_to entry must be a [[business-process]] wikilink"
                    )
        evidence_state = fm.get("evidence_state")
        if not valid_enum(evidence_state, ALLOWED_EVIDENCE_STATES):
            errors.append(
                f"{rel}: evidence_state must be one of "
                f"{', '.join(sorted(ALLOWED_EVIDENCE_STATES))}; got {evidence_state!r}"
            )

    expected_dir = TYPE_PATHS.get(str(page_type))
    if expected_dir and rel.parent != expected_dir:
        errors.append(f"{rel}: type {page_type!r} must live under wiki/{expected_dir}/")
    elif page_type == "overview" and rel != pathlib.PurePosixPath("overview.md"):
        errors.append(f"{rel}: type 'overview' must be wiki/overview.md")
    elif page_type == "index" and rel != pathlib.PurePosixPath("index.md"):
        errors.append(f"{rel}: type 'index' must be wiki/index.md")
    elif page_type == "log" and rel != pathlib.PurePosixPath("log.md"):
        errors.append(f"{rel}: type 'log' must be wiki/log.md")

    return errors


def main(argv: list[str] | None = None) -> None:
    configure_utf8_stdio()
    parser = argparse.ArgumentParser(
        prog="validate-frontmatter.py",
        description="Validate frontmatter and Wiki page placement.",
    )
    parser.add_argument("wiki_dir", nargs="?", type=pathlib.Path, default=pathlib.Path("wiki"))
    args = parser.parse_args(argv)
    wiki_dir = args.wiki_dir
    if not wiki_dir.is_dir():
        print(f"Error: wiki directory not found: {wiki_dir}", file=sys.stderr)
        sys.exit(1)

    try:
        validate_regular_tree(wiki_dir)
    except (OSError, UnicodeError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        sys.exit(2)

    all_errors: list[str] = []
    try:
        for path in sorted(wiki_dir.rglob("*.md")):
            all_errors.extend(validate_page(path, wiki_dir))
    except (OSError, UnicodeError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        sys.exit(2)

    if all_errors:
        print("Wiki Frontmatter Validation Report")
        print("=" * 40)
        for error in all_errors:
            print(f"- {error}")
        print(f"\nFAILED: {len(all_errors)} issue(s)")
        sys.exit(1)

    print(f"OK: validated {len(list(wiki_dir.rglob('*.md')))} wiki page(s)")


if __name__ == "__main__":
    main()
