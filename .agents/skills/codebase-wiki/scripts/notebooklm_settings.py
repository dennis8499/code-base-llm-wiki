"""Configuration, budgets and output path boundaries."""
from __future__ import annotations

import os
import re
import stat
import tomllib
from dataclasses import replace
from pathlib import Path, PurePosixPath
from typing import Any

from notebooklm_models import (
    CONTENT_MODE, DEFAULT_MAX_BYTES, DEFAULT_MAX_SOURCES, DEFAULT_MAX_WORDS, DLP_PROFILE,
    ENTERPRISE_MAX_BYTES, ENTERPRISE_MAX_SOURCES, ENTERPRISE_MAX_WORDS, ExportError,
    PROFILE_NAME, Settings, WORD_COUNT_MODEL,
)
from project_scanner import ScanError, parse_scan_settings


def repo_relative(path: Path, root: Path) -> str:
    try:
        return path.resolve().relative_to(root.resolve()).as_posix()
    except ValueError as exc:
        raise ExportError(f"path escapes repository root: {path}") from exc


def validate_relative_config_path(value: str, root: Path, field: str) -> str:
    candidate = PurePosixPath(value.replace("\\", "/"))
    if (
        candidate.is_absolute()
        or ".." in candidate.parts
        or re.fullmatch(r"[A-Za-z]:.*", candidate.as_posix())
    ):
        raise ExportError(f"{field} must be a repo-relative path: {value!r}")
    path = root / Path(*candidate.parts)
    repo_relative(path, root)
    return candidate.as_posix().rstrip("/") or "."


def _reject_symlink_components(root: Path, candidate: Path, field: str) -> None:
    """Reject a path that reaches its destination through a symlink."""

    lexical_root = Path(os.path.abspath(root))
    lexical_candidate = Path(os.path.abspath(candidate))

    # Windows can expose the same directory through an 8.3 short path or its
    # Unicode long-path spelling.  Scan the caller-provided spellings first so
    # symlink/reparse boundaries remain visible, then compare their resolved
    # identities so equivalent spellings are accepted.
    for path in (lexical_root, lexical_candidate):
        current = Path(path.anchor) if path.anchor else Path()
        for component in path.parts:
            if component == path.anchor:
                continue
            current /= component
            if _is_reparse_point(current):
                raise ExportError(
                    f"{field} must not contain symlink or reparse point: {candidate}"
                )

    try:
        lexical_candidate.resolve(strict=False).relative_to(
            lexical_root.resolve(strict=False)
        )
    except ValueError as exc:
        raise ExportError(f"{field} must stay inside the repository: {candidate}") from exc


def _is_reparse_point(path: Path) -> bool:
    """Detect symlinks and Windows junction/reparse points without following them."""

    if path.is_symlink():
        return True
    if os.name != "nt":
        return False
    try:
        attributes = os.stat(path, follow_symlinks=False).st_file_attributes
    except FileNotFoundError:
        return False
    except OSError as exc:
        raise ExportError(f"unable to inspect path boundary: {path}: {exc}") from exc
    return bool(attributes & getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0x400))


def _config_values(raw: dict[str, Any]) -> dict[str, Any]:
    nested = raw.get("notebooklm")
    if nested is None:
        return raw
    if not isinstance(nested, dict):
        raise ExportError("[notebooklm] must be a TOML table")
    return nested


def _int_config(values: dict[str, Any], key: str, default: int) -> int:
    value = values.get(key, default)
    if isinstance(value, bool) or not isinstance(value, int):
        raise ExportError(f"{key} must be an integer")
    if value < 0:
        raise ExportError(f"{key} must not be negative")
    return value


def _str_tuple_config(values: dict[str, Any], key: str) -> tuple[str, ...]:
    value = values.get(key, [])
    if not isinstance(value, list) or not all(isinstance(item, str) for item in value):
        raise ExportError(f"{key} must be an array of strings")
    return tuple(value)


def load_settings(root: Path, config_path: Path | None = None) -> Settings:
    if config_path is None:
        selected_config = root / "notebooklm.toml"
    elif config_path.is_absolute():
        _reject_symlink_components(root, config_path, "config path")
        try:
            relative = repo_relative(config_path, root)
        except ExportError as exc:
            raise ExportError(
                f"config path must stay inside the repository root: {config_path}"
            ) from exc
        selected_config = root / Path(*PurePosixPath(relative).parts)
    else:
        relative = validate_relative_config_path(config_path.as_posix(), root, "config path")
        selected_config = root / Path(*PurePosixPath(relative).parts)
    _reject_symlink_components(root, selected_config, "config path")
    raw: dict[str, Any] = {}
    if config_path is not None and not selected_config.exists():
        raise ExportError(f"config path does not exist: {selected_config}")
    if selected_config.exists():
        if not selected_config.is_file():
            raise ExportError(f"config path is not a file: {selected_config}")
        try:
            raw = _config_values(tomllib.loads(selected_config.read_text(encoding="utf-8")))
        except (OSError, UnicodeError, tomllib.TOMLDecodeError) as exc:
            raise ExportError(f"unable to read config: {selected_config}: {exc}") from exc

    profile = raw.get("profile", PROFILE_NAME)
    if not isinstance(profile, str) or not profile.strip():
        raise ExportError("profile must be a non-empty string")
    try:
        scan_settings = parse_scan_settings(root, raw)
    except ScanError as exc:
        raise ExportError(str(exc)) from exc
    scan_profile = scan_settings.scan_profile
    analysis_include_tests = scan_settings.analysis_include_tests
    output_directory = scan_settings.output_directory
    content_mode = raw.get("content_mode", CONTENT_MODE)
    if content_mode == "ba_only":
        raise ExportError(
            "content_mode 'ba_only' is a legacy schema v5 setting; remove it or "
            "set content_mode = 'ba_sa', rebuild every BA/SA document, and replace "
            "all sources in the same Notebook"
        )
    if content_mode != CONTENT_MODE:
        raise ExportError(f"content_mode must be {CONTENT_MODE!r}")
    _reject_symlink_components(
        root,
        root / Path(*PurePosixPath(output_directory).parts),
        "output_directory",
    )

    source_limit = _int_config(raw, "source_limit", DEFAULT_MAX_SOURCES)
    reserved = _int_config(raw, "reserved_source_slots", 0)
    max_bytes = _int_config(raw, "max_source_bytes", DEFAULT_MAX_BYTES)
    max_words = _int_config(raw, "max_source_words", DEFAULT_MAX_WORDS)
    deprecated = [
        key
        for key in ("include_traceability", "include_evidence", "dlp_allowlist")
        if key in raw
    ]
    if deprecated:
        raise ExportError(
            "schema v6 no longer accepts "
            + ", ".join(deprecated)
            + "; these are legacy BA-only keys; remove them because raw evidence is never uploaded and DLP findings are masked"
        )

    if source_limit > ENTERPRISE_MAX_SOURCES:
        raise ExportError(
            f"source_limit {source_limit} exceeds Enterprise maximum {ENTERPRISE_MAX_SOURCES}"
        )
    if max_bytes > ENTERPRISE_MAX_BYTES:
        raise ExportError(
            f"max_source_bytes {max_bytes} exceeds Enterprise maximum {ENTERPRISE_MAX_BYTES}"
        )
    if max_words > ENTERPRISE_MAX_WORDS:
        raise ExportError(
            f"max_source_words {max_words} exceeds Enterprise maximum {ENTERPRISE_MAX_WORDS}"
        )
    if reserved > source_limit:
        raise ExportError("reserved_source_slots cannot exceed source_limit")
    if source_limit == 0 or max_bytes == 0 or max_words == 0:
        raise ExportError("source and size limits must be greater than zero")

    dlp_profile = raw.get("dlp_profile", DLP_PROFILE)
    if dlp_profile != DLP_PROFILE:
        raise ExportError(f"dlp_profile must be {DLP_PROFILE!r}")

    extra_paths = tuple(
        validate_relative_config_path(value, root, "extra_paths")
        for value in _str_tuple_config(raw, "extra_paths")
    )
    return Settings(
        profile=profile,
        scan_profile=scan_profile,
        content_mode=content_mode,
        analysis_include_tests=analysis_include_tests,
        output_directory=output_directory,
        source_limit=source_limit,
        reserved_source_slots=reserved,
        max_source_bytes=max_bytes,
        max_source_words=max_words,
        business_source_paths=scan_settings.business_source_paths,
        extra_paths=extra_paths,
        exclude_paths=scan_settings.exclude_paths,
        dlp_profile=dlp_profile,
        config_path=selected_config if selected_config.is_file() else None,
        scan_max_file_bytes=scan_settings.scan_max_file_bytes,
        scan_max_total_bytes=scan_settings.scan_max_total_bytes,
    )


def limits_payload(settings: Settings) -> dict[str, Any]:
    return {
        "enterprise_max_bytes": ENTERPRISE_MAX_BYTES,
        "enterprise_max_sources": ENTERPRISE_MAX_SOURCES,
        "enterprise_max_words": ENTERPRISE_MAX_WORDS,
        "max_bytes": settings.max_source_bytes,
        "max_sources": settings.source_limit,
        "max_words": settings.max_source_words,
        "word_count_model": WORD_COUNT_MODEL,
        "reserved_source_slots": settings.reserved_source_slots,
        "available_sources": settings.available_source_slots,
    }


def apply_output_override(root: Path, settings: Settings, output: Path | None) -> Settings:
    """Bind a CLI output override into the preflight configuration identity."""

    if output is None:
        return settings
    if output.is_absolute():
        candidate = output
    else:
        output_directory = validate_relative_config_path(output.as_posix(), root, "output")
        candidate = root / Path(*PurePosixPath(output_directory).parts)
    _reject_symlink_components(root, candidate, "output")
    output_directory = repo_relative(candidate, root)
    if output_directory == ".":
        raise ExportError("output must be a child directory of repository root")
    return replace(settings, output_directory=output_directory)
