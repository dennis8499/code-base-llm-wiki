"""Small frontmatter parser for the wiki maintenance scripts.

This intentionally supports only the YAML subset used by the wiki templates:
plain scalars, quoted scalars, inline arrays, and simple block arrays.
Keeping it dependency-free lets the helper scripts run in a clean Codex
environment without requiring PyYAML.
"""

from __future__ import annotations

import os
from pathlib import Path
import re
import stat
import sys
from typing import Any


FRONTMATTER_PATTERN = re.compile(r"^---\s*\n(.*?)\n---", re.DOTALL)


def is_reparse_point(path: Path) -> bool:
    """Detect symlinks and Windows reparse points without following them."""

    try:
        if path.is_symlink():
            return True
    except OSError:
        return True
    if os.name != "nt":
        return False
    try:
        attributes = os.stat(path, follow_symlinks=False).st_file_attributes
    except FileNotFoundError:
        return False
    except OSError:
        return True
    return bool(attributes & getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0x400))


def checked_directory(path: Path) -> Path:
    """Reject links before folding parent navigation, including the first relative component."""
    path = path.absolute()
    current = Path(path.anchor)
    for part in path.parts[1:]:
        current = current.parent if part == ".." else current / part
        if is_reparse_point(current):
            raise ValueError(f"link boundary at {current}")
        if not current.is_dir():
            raise NotADirectoryError(f"directory not found: {current}")
    return current.resolve(strict=True)


def iter_tree_paths(root: Path):
    """Walk without following links or silently ignoring filesystem errors.

    A path that the host Python cannot inspect, including a Windows path over
    its supported limit, must fail the operation instead of disappearing from
    the subsequent Wiki inventory.
    """
    pending = [Path(root)]
    while pending:
        directory = pending.pop()
        with os.scandir(directory) as entries:
            for entry in entries:
                path = Path(entry.path)
                try:
                    info = os.stat(path, follow_symlinks=False)
                except OSError as exc:
                    raise OSError(f"unable to inspect directory tree path: {path}: {exc}") from exc
                yield path
                reparse = getattr(info, "st_file_attributes", 0) & getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0x400)
                if stat.S_ISDIR(info.st_mode) and not reparse:
                    pending.append(path)


def iter_regular_tree_files(root: Path, *, link_check=None):
    """Yield regular files while validating the same traversal being consumed."""
    root = Path(root)
    check = link_check or is_reparse_point
    if check(root):
        raise OSError(f"directory must not be a symlink or reparse point: {root}")
    if not root.is_dir():
        raise OSError(f"directory is not a directory: {root}")
    for path in iter_tree_paths(root):
        info = os.stat(path, follow_symlinks=False)
        reparse = getattr(info, "st_file_attributes", 0) & getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0x400)
        if check(path) or stat.S_ISLNK(info.st_mode) or reparse:
            raise OSError(f"directory tree must not contain symlink or reparse point: {path}")
        if stat.S_ISREG(info.st_mode):
            yield path


def validate_regular_tree(root: Path) -> None:
    """Reject a directory tree containing links or Windows reparse points."""
    for _ in iter_regular_tree_files(root):
        pass


def _strip_quotes(value: str) -> str:
    if len(value) >= 2 and value[0] == value[-1] and value[0] in {"'", '"'}:
        return value[1:-1]
    return value


def _parse_scalar(value: str) -> Any:
    value = value.strip()
    if value == "[]":
        return []
    if value.startswith("[") and value.endswith("]"):
        inner = value[1:-1].strip()
        if not inner:
            return []
        return [_strip_quotes(item.strip()) for item in inner.split(",") if item.strip()]
    return _strip_quotes(value)


def parse_frontmatter_text(text: str) -> dict[str, Any]:
    match = FRONTMATTER_PATTERN.match(text)
    if not match:
        return {}

    frontmatter: dict[str, Any] = {}
    current_list_key: str | None = None

    for raw_line in match.group(1).splitlines():
        if not raw_line.strip() or raw_line.lstrip().startswith("#"):
            continue

        if raw_line.startswith((" ", "\t")):
            line = raw_line.strip()
            if current_list_key and line.startswith("- "):
                value = _parse_scalar(line[2:])
                frontmatter.setdefault(current_list_key, [])
                if isinstance(frontmatter[current_list_key], list):
                    frontmatter[current_list_key].append(value)
            continue

        current_list_key = None
        if ":" not in raw_line:
            continue

        key, value = raw_line.split(":", 1)
        key = key.strip()
        value = value.strip()

        if not key:
            continue
        if value == "":
            frontmatter[key] = []
            current_list_key = key
        else:
            frontmatter[key] = _parse_scalar(value)

    return frontmatter


def configure_utf8_stdio() -> None:
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")
