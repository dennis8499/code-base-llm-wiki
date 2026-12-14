#!/usr/bin/env python3
"""Plan and atomically install or upgrade Codebase LLM Wiki surfaces."""

from __future__ import annotations

import argparse
import datetime as dt
import json
import os
from pathlib import Path, PurePosixPath
import re
import secrets
import shutil
import stat
import sys
import tempfile
from typing import Any, Sequence

try:
    from frontmatter import iter_tree_paths
except ModuleNotFoundError:  # The installer can also be loaded directly by path.
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from frontmatter import iter_tree_paths


sys.dont_write_bytecode = True
if str(Path(__file__).resolve().parent) not in sys.path:
    sys.path.insert(0, str(Path(__file__).resolve().parent))
from frontmatter import is_reparse_point as _is_reparse_point
from install_state import MANAGED_BLOCK_PATHS, RETIRED_ANALYSIS_PATHS, has_fingerprint_map
from transaction_io import (
    FileLock as _TransactionLock, sha256_bytes as _sha256, sha256_file,
    write_journal as _write_transaction,
)


CONTRACT_VERSION = 9
REPO_ROOT = Path(__file__).resolve().parents[4]
COMMON_SURFACE_PATHS = ("AGENTS.md", ".agents/skills/codebase-wiki")
SURFACE_PATHS = {
    "codex": ("Codex.md", ".codex"),
    "copilot": (".github",),
}
RELEASE_PACKAGE_MARKER = "surface of Codebase LLM Wiki"
TGREP_MANIFEST_RELATIVE = ".agents/skills/codebase-wiki/bin/tgrep-manifest.json"
TGREP_LICENSE_RELATIVE = ".agents/skills/codebase-wiki/bin/windows-x64/LICENSE.txt"
TGREP_LICENSE_SHA256 = "968a3f0abba37c91bc9d62164072c706d07db794e38b804cf1fa519d90d3547c"
RELEASE_PACKAGE_REQUIRED = {
    "codex": (
        "Codex.md",
        ".codex",
        ".agents/skills/codebase-wiki/scripts/wiki-visualize.py",
        ".agents/skills/codebase-wiki/vendor/archify-manifest.json",
        ".agents/skills/codebase-wiki/vendor/archify",
    ),
    "copilot": (
        ".github/copilot-instructions.md",
        ".github/prompts",
        ".github/instructions",
        ".github/hooks",
        ".agents/skills/codebase-wiki/scripts/wiki-visualize.py",
        ".agents/skills/codebase-wiki/vendor/archify-manifest.json",
        ".agents/skills/codebase-wiki/vendor/archify",
    ),
}
FRAMEWORK_ONLY_PATHS = {".github/workflows/release.yml"}
WIKI_STARTER_PATH = ".agents/skills/codebase-wiki/assets/wiki-starter"
TARGET_AGENTS_BLOCK_PATH = ".agents/skills/codebase-wiki/assets/target-agents-block.md"
EXCLUDED_PARTS = {"__pycache__", "logs", ".venv", "cache"}
TARGET_MODE_CONFIGS = {".codex/config.toml", ".github/hooks/config.toml"}
MANAGED_BEGIN = "<!-- codebase-wiki:managed:start -->"
MANAGED_END = "<!-- codebase-wiki:managed:end -->"
LEGACY_RUNTIME_PATH = ".codebase-wiki/"
VERSION_SOURCE_PATH = "VERSION"
INSTALLED_VERSION_PATH = ".agents/skills/codebase-wiki/VERSION"
INSTALL_STATE_PATH = ".agents/skills/codebase-wiki/install-state.json"
TRANSACTION_VERSION = 2
TRANSACTION_SUFFIX = ".codebase-wiki-install-transaction.json"
TRANSACTION_LOCK_SUFFIX = ".codebase-wiki-install-transaction.lock"
RETIRED_DEVELOPMENT_SPEC_PATHS = {
    ".agents/skills/codebase-wiki/references/development-spec-workflow.md",
    ".agents/skills/codebase-wiki/assets/development-spec-template.md",
    ".agents/skills/codebase-wiki/scripts/development_spec.py",
    ".agents/skills/codebase-wiki/scripts/validate-development-spec.py",
    ".github/prompts/development-spec.prompt.md",
}
RETIRED_MANAGED_PATHS = RETIRED_DEVELOPMENT_SPEC_PATHS | RETIRED_ANALYSIS_PATHS


def _validate_framework_source_path(root: Path, path: Path) -> None:
    if _is_reparse_point(path):
        raise OSError(f"framework source must not be a symlink or reparse point: {path}")
    try:
        path.resolve(strict=False).relative_to(root.resolve(strict=False))
    except ValueError as exc:
        raise OSError(f"framework source path escapes repository root: {path}") from exc


def _files(root: Path, relative_root: str) -> list[tuple[Path, str]]:
    source = root / relative_root
    _validate_framework_source_path(root, source)
    if source.is_file():
        return [(source, relative_root.replace("\\", "/"))]
    if not source.exists():
        return []
    files: list[tuple[Path, str]] = []
    for path in sorted(iter_tree_paths(source)):
        _validate_framework_source_path(root, path)
        relative = path.relative_to(root).as_posix()
        if (
            stat.S_ISREG(os.stat(path, follow_symlinks=False).st_mode)
            and not any(part in EXCLUDED_PARTS for part in path.relative_to(root).parts)
            and path.suffix != ".pyc"
            and relative != INSTALL_STATE_PATH
            and relative not in FRAMEWORK_ONLY_PATHS
            and relative not in RETIRED_MANAGED_PATHS
        ):
            files.append((path, relative))
    return files


def _framework_version(root: Path) -> str | None:
    version_path = root / VERSION_SOURCE_PATH
    _validate_framework_source_path(root, version_path)
    if not version_path.is_file():
        return None
    return version_path.read_text(encoding="utf-8").strip()


def _surface_files(root: Path, surface: str, action: str = "install") -> list[tuple[Path, str]]:
    files: list[tuple[Path, str]] = []
    for relative_root in (*COMMON_SURFACE_PATHS, *SURFACE_PATHS[surface]):
        files.extend(_files(root, relative_root))
    version_path = root / VERSION_SOURCE_PATH
    _validate_framework_source_path(root, version_path)
    if version_path.is_file():
        files.append((version_path, INSTALLED_VERSION_PATH))
    if action == "install":
        for source, relative in _files(root, WIKI_STARTER_PATH):
            starter_relative = Path(relative).relative_to(WIKI_STARTER_PATH)
            files.append((source, (Path("wiki") / starter_relative).as_posix()))
    unique: dict[str, Path] = {}
    for source, relative in files:
        unique[relative] = source
    return [(source, relative) for relative, source in sorted(unique.items())]


def _validate_release_package_source(root: Path, surface: str) -> None:
    """Fail before writes when a generated single-surface package is incomplete."""

    readme = root / "README.md"
    if not readme.is_file():
        return
    try:
        is_release_package = RELEASE_PACKAGE_MARKER in readme.read_text(encoding="utf-8")
    except (OSError, UnicodeError) as exc:
        raise OSError(f"unable to inspect release package README: {readme}") from exc
    if not is_release_package:
        return

    # Traverse the actual framework and selected adapter first so symlink and
    # reparse-point failures retain the existing fail-closed boundary behavior.
    for relative_root in (*COMMON_SURFACE_PATHS, *SURFACE_PATHS[surface]):
        _files(root, relative_root)
    _validate_archify_bundle(root)
    _validate_tgrep_license(root)

    required = (
        "AGENTS.md",
        "VERSION",
        ".agents/skills/codebase-wiki/SKILL.md",
        ".agents/skills/codebase-wiki/scripts/install-framework.py",
        ".agents/skills/codebase-wiki/assets/wiki-starter",
        TGREP_LICENSE_RELATIVE,
        *RELEASE_PACKAGE_REQUIRED[surface],
    )
    for relative in required:
        path = root / relative
        _validate_framework_source_path(root, path)
        if not path.exists():
            raise OSError(
                f"release package is incomplete for {surface}: missing {relative}"
            )
        if path.is_dir() and not _files(root, relative):
            raise OSError(
                f"release package is incomplete for {surface}: {relative} is empty"
            )
        if path.is_file() and path.stat().st_size == 0:
            raise OSError(
                f"release package is incomplete for {surface}: {relative} is empty"
            )
    if not any(
        (root / name).is_file()
        and not _is_reparse_point(root / name)
        and (root / name).stat().st_size > 0
        for name in ("LICENSE", "LICENSE.md", "LICENSE.txt")
    ):
        raise OSError(
            f"release package is incomplete for {surface}: missing a non-empty LICENSE file"
        )


def _validate_archify_bundle(root: Path) -> None:
    """Reject an incomplete or drifted Archify vendor bundle before install."""

    manifest_relative = ".agents/skills/codebase-wiki/vendor/archify-manifest.json"
    vendor_relative = ".agents/skills/codebase-wiki/vendor/archify"
    manifest_path = root / manifest_relative
    if not manifest_path.is_file() or _is_reparse_point(manifest_path):
        raise OSError("missing or unsafe bundled Archify manifest")
    manifest_bytes = manifest_path.read_bytes()
    expected_manifest_hash = "15c1b258d6958b964d4bf41f87e596e79ff5751cb438173c6b4f95bbad519509"
    if _sha256(manifest_bytes) != expected_manifest_hash:
        raise OSError("bundled Archify manifest SHA-256 mismatch")
    try:
        manifest = json.loads(manifest_bytes.decode("utf-8"))
    except (UnicodeError, json.JSONDecodeError) as exc:
        raise OSError("bundled Archify manifest is invalid JSON") from exc
    expected = {
        "schema_version": 1, "tool": "archify", "version": "3.2.0",
        "commit": "208acba8d412335185b2056fedf54b3405df43fb",
        "archive_sha256": "70e210265c59f24dcbdf2a502ff671104b5454e7ee7d3554aecd86bad32384f5",
        "license": "MIT", "node_requirement": ">=18", "file_count": 200,
        "cli": vendor_relative + "/bin/archify.mjs",
    }
    if not isinstance(manifest, dict) or any(manifest.get(key) != value for key, value in expected.items()):
        raise OSError("bundled Archify manifest metadata mismatch")
    inventory = manifest.get("files")
    if not isinstance(inventory, dict) or len(inventory) != manifest["file_count"]:
        raise OSError("bundled Archify file inventory is incomplete")
    prefix = vendor_relative + "/"
    expected_files: dict[str, str] = {}
    for relative, digest in inventory.items():
        pure = PurePosixPath(relative) if isinstance(relative, str) else PurePosixPath(".")
        if (not isinstance(relative, str) or not relative.startswith(prefix) or pure.is_absolute() or
            any(part in {".", ".."} for part in pure.parts) or
            not re.fullmatch(r"[0-9a-f]{64}", str(digest))):
            raise OSError("bundled Archify manifest has an unsafe file entry")
        expected_files[relative[len(prefix):]] = digest
    vendor_root = root / vendor_relative
    _validate_framework_source_path(root, vendor_root)
    actual_files: dict[str, str] = {}
    for path in sorted(vendor_root.rglob("*")):
        _validate_framework_source_path(root, path)
        if path.is_file():
            actual_files[path.relative_to(vendor_root).as_posix()] = _sha256(path.read_bytes())
    if set(actual_files) != set(expected_files):
        raise OSError("bundled Archify file set differs from its pinned inventory")
    for relative, digest in expected_files.items():
        if actual_files[relative] != digest:
            raise OSError(f"bundled Archify file SHA-256 mismatch: {relative}")


def _validate_tgrep_license(root: Path) -> None:
    """Reject a missing, misidentified, or modified bundled tgrep license."""

    manifest_path = root / TGREP_MANIFEST_RELATIVE
    _validate_framework_source_path(root, manifest_path)
    if not manifest_path.is_file():
        raise OSError("missing bundled tgrep manifest")
    try:
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        raise OSError("bundled tgrep manifest is invalid") from exc
    expected = {
        "schema_version": 1,
        "tool": "tgrep",
        "version": "1.0.5",
        "license": "MIT",
        "license_file": "bin/windows-x64/LICENSE.txt",
        "license_sha256": TGREP_LICENSE_SHA256,
    }
    if not isinstance(manifest, dict) or any(
        manifest.get(key) != value for key, value in expected.items()
    ):
        raise OSError("bundled tgrep license metadata mismatch")
    license_path = root / TGREP_LICENSE_RELATIVE
    _validate_framework_source_path(root, license_path)
    if not license_path.is_file() or license_path.stat().st_size == 0:
        raise OSError("missing or empty bundled tgrep license")
    if _sha256(license_path.read_bytes()) != TGREP_LICENSE_SHA256:
        raise OSError("bundled tgrep license SHA-256 mismatch")


def _managed_block(source_root: Path, source: Path, relative: str) -> bytes:
    selected = source
    if relative == "AGENTS.md":
        target_asset = source_root / TARGET_AGENTS_BLOCK_PATH
        if target_asset.is_file():
            selected = target_asset
    text = selected.read_text(encoding="utf-8").strip()
    if MANAGED_BEGIN in text and MANAGED_END in text:
        text = text.split(MANAGED_BEGIN, 1)[1].split(MANAGED_END, 1)[0].strip()
    return (text + "\n").encode("utf-8")


def _render_managed_document(existing: bytes | None, block: bytes) -> bytes:
    current = existing.decode("utf-8") if existing is not None else ""
    managed = f"{MANAGED_BEGIN}\n{block.decode('utf-8').rstrip()}\n{MANAGED_END}"
    if MANAGED_BEGIN in current and MANAGED_END in current:
        before, remainder = current.split(MANAGED_BEGIN, 1)
        _, after = remainder.split(MANAGED_END, 1)
        if not before.strip() and not after.strip():
            return (managed + "\n").encode("utf-8")
        return (before.rstrip() + "\n\n" + managed + after).encode("utf-8")
    if current.strip():
        return (current.rstrip() + "\n\n" + managed + "\n").encode("utf-8")
    return (managed + "\n").encode("utf-8")


def _target_bytes(
    source_root: Path,
    source: Path,
    relative: str,
    guard_mode: str,
    install_date: dt.date,
) -> bytes:
    data = source.read_bytes()
    if relative in TARGET_MODE_CONFIGS:
        text = data.decode("utf-8")
        text = text.replace('mode = "framework"', f'mode = "{guard_mode}"')
        text = text.replace('mode = "target"', f'mode = "{guard_mode}"')
        data = text.encode("utf-8")
    if relative.startswith("wiki/"):
        data = data.replace(b"2026-07-22", install_date.isoformat().encode("ascii"))
    return data


def _load_state(target_root: Path) -> dict[str, Any] | None:
    if not _target_path_is_safe(target_root, INSTALL_STATE_PATH):
        return None
    path = target_root / INSTALL_STATE_PATH
    if not path.is_file():
        return None
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError):
        return None
    if not has_fingerprint_map(value):
        return None
    return value


def _existing_bytes(path: Path) -> bytes | None:
    if path.is_file():
        return path.read_bytes()
    return None


def _transaction_path(target_root: Path) -> Path:
    absolute = target_root.absolute()
    name = absolute.name or "root"
    return absolute.parent / f".{name}{TRANSACTION_SUFFIX}"


def _transaction_lock_path(target_root: Path) -> Path:
    absolute = target_root.absolute()
    name = absolute.name or "root"
    return absolute.parent / f".{name}{TRANSACTION_LOCK_SUFFIX}"


def _transaction_sibling(
    parent: Path, value: object, prefix: str, label: str
) -> Path:
    if not isinstance(value, str) or Path(value).name != value or not value.startswith(prefix):
        raise OSError(f"invalid installer transaction {label}")
    candidate = parent / value
    if candidate.parent != parent:
        raise OSError(f"installer transaction {label} escapes its parent")
    return candidate


def _remove_transaction_tree(path: Path, label: str) -> None:
    if _is_reparse_point(path):
        raise OSError(f"installer transaction {label} is a symlink or reparse point")
    if not path.exists():
        return
    if not path.is_dir():
        raise OSError(f"installer transaction {label} is not a directory")
    shutil.rmtree(path)


def _remove_target_file(path: Path) -> None:
    if _is_reparse_point(path):
        raise OSError(f"installer transaction target is a symlink or reparse point: {path}")
    if not path.exists():
        return
    if not path.is_file():
        raise OSError(f"installer transaction target is not a regular file: {path}")
    path.unlink()


def _fingerprint(path: Path) -> str | None:
    """Hash the full file, including text outside any managed block."""
    try:
        mode = path.lstat().st_mode
    except FileNotFoundError:
        return None
    if not stat.S_ISREG(mode) or _is_reparse_point(path):
        raise OSError(f"installer transaction requires a regular file: {path}")
    return sha256_file(path)


def _validate_rollback(
    target: Path, stage: Path, backup: Path, payload: dict[str, Any],
) -> dict[str, tuple[str | None, str | None]]:
    """Preflight the entire rollback before changing any user file.

    A saved original with the replacement still staged is the brief window
    between two renames. After the replacement was installed, its unexpected
    absence could be a user deletion and must be preserved for review.
    """
    verified = {}
    originals = set(payload["originals"])
    paths = (*payload["originals"], *payload["created"])
    before, after = payload.get("before"), payload.get("after")
    if (not isinstance(before, dict) or not isinstance(after, dict)
            or set(paths) != before.keys() or set(paths) != after.keys()
            or len(set(paths)) != len(paths)):
        raise OSError("invalid transaction fingerprints; journal and backups retained")
    for relative in paths:
        if not _target_path_is_safe(backup, relative) or not _target_path_is_safe(stage, relative):
            raise OSError(f"unsafe installer transaction recovery path: {relative}")
        old, new = before[relative], after[relative]
        if (any(v is not None and (not isinstance(v, str) or not re.fullmatch(r"[0-9a-f]{64}", v))
                for v in (old, new))
                or (old is not None) != (relative in originals)
                or (new is None and relative not in RETIRED_MANAGED_PATHS)):
            raise OSError(f"invalid installer transaction fingerprint: {relative}")
        current = _fingerprint(target / relative)
        saved = _fingerprint(backup / relative)
        staged = _fingerprint(stage / relative)
        if old is None:
            valid = saved is None and (current is None or (staged is None and current == new))
        elif saved is None:
            # Not yet moved, or already restored by an interrupted rollback.
            valid = current == old
        else:
            valid = saved == old and (current == old or current == (new if staged is None else None))
        if not valid or staged not in (None, new):
            raise OSError(f"installer recovery conflict: {relative}; journal and backups retained")
        verified[relative] = current, saved
    return verified


def _check_recovery_file(root: Path, relative: str, expected: str | None) -> None:
    if not _target_path_is_safe(root, relative) or _fingerprint(root / relative) != expected:
        raise OSError(f"installer recovery conflict: {relative}; journal and backups retained")


def _recover_pending_transaction_unlocked(target_root: Path) -> bool:
    """Recover or finish an install transaction left by a killed process."""

    journal = _transaction_path(target_root)
    if _is_reparse_point(journal):
        raise OSError(f"installer transaction journal is a symlink or reparse point: {journal}")
    if not journal.exists():
        return False
    if _is_reparse_point(target_root):
        raise OSError(f"target root is a symlink or reparse point: {target_root}")
    try:
        payload = json.loads(journal.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        raise OSError(f"unable to read installer transaction journal: {journal}") from exc
    if not isinstance(payload, dict) or payload.get("version") not in (1, TRANSACTION_VERSION):
        raise OSError(f"unsupported installer transaction journal: {journal}")
    absolute = target_root.absolute()
    if payload.get("target_name") != (absolute.name or "root"):
        raise OSError(f"installer transaction target mismatch: {journal}")
    parent = absolute.parent
    stage = _transaction_sibling(parent, payload.get("stage"), "codebase-wiki-stage-", "stage")
    backup = _transaction_sibling(parent, payload.get("backup"), "codebase-wiki-backup-", "backup")
    phase = payload.get("phase")
    if phase not in {"active", "committed"}:
        raise OSError(f"unsupported installer transaction phase: {phase!r}")
    originals = payload.get("originals")
    created = payload.get("created")
    if not isinstance(originals, list) or not isinstance(created, list):
        raise OSError(f"invalid installer transaction file lists: {journal}")
    original_paths = [item for item in originals if isinstance(item, str)]
    created_paths = [item for item in created if isinstance(item, str)]
    if len(original_paths) != len(originals) or len(created_paths) != len(created):
        raise OSError(f"invalid installer transaction file paths: {journal}")
    for relative in (*original_paths, *created_paths):
        if not _target_path_is_safe(target_root, relative):
            raise OSError(f"unsafe installer transaction path: {relative}")

    if phase == "active":
        if payload["version"] == 1:
            raise OSError("active v1 installer transaction lacks fingerprints; journal and backups retained for manual recovery")
        verified = _validate_rollback(target_root, stage, backup, payload)
        # A non-cooperating editor can change a later path while we restore
        # earlier ones. Recheck immediately before each destructive operation.
        for relative in original_paths:
            current, saved = verified[relative]
            if saved is not None:
                destination = target_root / relative
                _check_recovery_file(backup, relative, saved)
                _check_recovery_file(target_root, relative, current)
                destination.parent.mkdir(parents=True, exist_ok=True)
                os.replace(backup / relative, destination)
        for relative in created_paths:
            current, _ = verified[relative]
            if current is not None:
                _check_recovery_file(target_root, relative, current)
                _remove_target_file(target_root / relative)

    _remove_transaction_tree(stage, "stage")
    _remove_transaction_tree(backup, "backup")
    journal.unlink()
    return True


def _recover_pending_transaction(target_root: Path) -> bool:
    target_root.absolute().parent.mkdir(parents=True, exist_ok=True)
    with _TransactionLock(_transaction_lock_path(target_root)):
        return _recover_pending_transaction_unlocked(target_root)


def _target_path_is_safe(target_root: Path, relative: str) -> bool:
    """Return whether a target path stays within the selected target root."""

    if not isinstance(relative, str):
        return False
    normalized = relative.replace("\\", "/")
    relative_path = Path(*PurePosixPath(normalized).parts)
    if (
        relative_path.is_absolute()
        or relative_path == Path(".")
        or ".." in relative_path.parts
        or re.fullmatch(r"[A-Za-z]:.*", normalized)
    ):
        return False
    if _is_reparse_point(target_root):
        return False
    target_base = target_root.resolve(strict=False)
    lexical_path = target_root
    for component in relative_path.parts:
        lexical_path = lexical_path / component
        if _is_reparse_point(lexical_path):
            return False
    target_path = lexical_path.resolve(strict=False)
    try:
        target_path.relative_to(target_base)
    except ValueError:
        return False
    return True


def _block_fingerprint(data: bytes | None) -> str | None:
    if data is None:
        return None
    try:
        text = data.decode("utf-8")
    except UnicodeDecodeError:
        return None
    if MANAGED_BEGIN not in text or MANAGED_END not in text:
        return None
    block = text.split(MANAGED_BEGIN, 1)[1].split(MANAGED_END, 1)[0].strip()
    return _sha256((block + "\n").encode("utf-8"))


def _obsolete_paths(target_root: Path, state: dict[str, Any] | None, expected: set[str]) -> list[str]:
    values = [LEGACY_RUNTIME_PATH] if (target_root / LEGACY_RUNTIME_PATH).exists() else []
    if state:
        values.extend(
            sorted(
                path
                for path in set(state.get("files", {})) - expected
                if not path.startswith("wiki/")
            )
        )
    return sorted(set(values))


def _prepare_plan(
    source_root: Path,
    target_root: Path,
    surface: str,
    action: str,
    guard_mode: str,
    install_date: dt.date,
) -> tuple[dict[str, Any], dict[str, bytes | None], dict[str, str | None]]:
    if surface not in SURFACE_PATHS:
        raise ValueError(f"unknown surface: {surface}")
    if action not in {"install", "upgrade"}:
        raise ValueError(f"unknown action: {action}")
    if guard_mode not in {"wiki-only", "coexist"}:
        raise ValueError(f"unknown guard mode: {guard_mode}")

    _validate_release_package_source(source_root, surface)
    if (source_root / ".agents/skills/codebase-wiki/vendor/archify-manifest.json").exists():
        _validate_archify_bundle(source_root)

    before: dict[str, str | None] = {}
    if _target_path_is_safe(target_root, INSTALL_STATE_PATH):
        before[INSTALL_STATE_PATH] = _fingerprint(target_root / INSTALL_STATE_PATH)
    state = _load_state(target_root)
    state_files = state.get("files", {}) if state else {}
    files: list[str] = []
    managed: list[str] = []
    preserved: list[str] = []
    conflicts: list[str] = []
    changes: list[str] = []
    writes: dict[str, bytes | None] = {}
    next_state_files: dict[str, dict[str, str]] = {}

    for source, relative in _surface_files(source_root, surface, action):
        files.append(relative)
        managed.append(relative)
        if not _target_path_is_safe(target_root, relative):
            conflicts.append(relative)
            continue
        target = target_root / relative
        if target.exists() and not target.is_file():
            conflicts.append(relative)
            continue
        existing = _existing_bytes(target)
        kind = "managed_block" if relative in MANAGED_BLOCK_PATHS else "file"
        if kind == "managed_block":
            block = _managed_block(source_root, source, relative)
            expected = _render_managed_document(existing, block)
            expected_fingerprint = _sha256(block)
            actual_fingerprint = _block_fingerprint(existing)
        else:
            expected = _target_bytes(
                source_root, source, relative, guard_mode, install_date
            )
            expected_fingerprint = _sha256(expected)
            actual_fingerprint = _sha256(existing) if existing is not None else None

        baseline_entry = state_files.get(relative)
        baseline = (
            baseline_entry.get("sha256")
            if isinstance(baseline_entry, dict) and baseline_entry.get("kind") == kind
            else None
        )
        if baseline is None:
            if kind == "managed_block":
                local_changed = False
                upstream_changed = True
            else:
                local_changed = existing is not None and actual_fingerprint != expected_fingerprint
                upstream_changed = True
        else:
            local_changed = actual_fingerprint != baseline
            upstream_changed = expected_fingerprint != baseline

        if local_changed and upstream_changed:
            # Both independently reached the same managed content. Advance
            # the baseline only, preserving the entire local document.
            if actual_fingerprint != expected_fingerprint:
                conflicts.append(relative)
        elif local_changed:
            preserved.append(relative)
        elif existing != expected and (baseline is None or actual_fingerprint != expected_fingerprint):
            changes.append(relative)
            writes[relative] = expected
            before[relative] = _sha256(existing) if existing is not None else None
        next_state_files[relative] = {
            "kind": kind,
            "sha256": expected_fingerprint,
        }

    for relative in sorted(RETIRED_MANAGED_PATHS):
        if relative.startswith(".github/") and surface != "copilot" and relative not in state_files:
            continue
        if not _target_path_is_safe(target_root, relative):
            conflicts.append(relative)
            continue
        target = target_root / relative
        if not target.exists():
            continue
        baseline = state_files.get(relative)
        if (not target.is_file() or not isinstance(baseline, dict)
                or baseline.get("kind") != "file"
                or _sha256(target.read_bytes()) != baseline.get("sha256")):
            conflicts.append(relative)
        else:
            writes[relative] = None
            before[relative] = baseline["sha256"]
            changes.append(relative)

    expected_paths = set(files)
    state_payload = {
        "contract_version": CONTRACT_VERSION,
        "framework_version": _framework_version(source_root),
        "surface": surface,
        "guard_mode": guard_mode,
        "files": dict(sorted(next_state_files.items())),
    }
    state_bytes = (
        json.dumps(state_payload, ensure_ascii=False, indent=2, sort_keys=True) + "\n"
    ).encode("utf-8")
    if not _target_path_is_safe(target_root, INSTALL_STATE_PATH):
        conflicts.append(INSTALL_STATE_PATH)
        state_existing = None
    else:
        state_existing = _existing_bytes(target_root / INSTALL_STATE_PATH)
        if before.get(INSTALL_STATE_PATH) != (_sha256(state_existing) if state_existing is not None else None):
            conflicts.append(INSTALL_STATE_PATH)
    if not conflicts and state_existing != state_bytes:
        writes[INSTALL_STATE_PATH] = state_bytes
        changes.append(INSTALL_STATE_PATH)

    plan = {
        "surface": surface,
        "guard_mode": guard_mode,
        "framework_version": _framework_version(source_root),
        "files": sorted(set(files) | {INSTALL_STATE_PATH}),
        "managed": sorted(set(managed)),
        "changes": sorted(set(changes)),
        "preserved": sorted(set(preserved)),
        "conflicts": sorted(set(conflicts)),
        "obsolete_paths": _obsolete_paths(target_root, state, expected_paths),
    }
    return plan, writes, {path: before[path] for path in writes}


def plan_install(
    source_root: Path,
    target_root: Path,
    surface: str,
    action: str = "install",
    guard_mode: str = "wiki-only",
    install_date: dt.date | None = None,
) -> dict[str, object]:
    plan, _, _ = _prepare_plan(
        source_root,
        target_root,
        surface,
        action,
        guard_mode,
        install_date or dt.date.today(),
    )
    return plan


def _create_stage_directory(parent: Path) -> Path:
    """Create staging storage whose files retain target-parent access on Windows."""
    if os.name != "nt":
        return Path(tempfile.mkdtemp(prefix="codebase-wiki-stage-", dir=parent))

    # Python 3.13+ gives tempfile.mkdtemp() a Windows mode-0700 DACL. Files
    # created below that directory keep the owner-only DACL after os.replace(),
    # which prevents Codex's sandbox account from reading an installed surface.
    # An atomic mkdir with any other mode keeps the destination parent's ACL.
    for _ in range(100):
        candidate = parent / f"codebase-wiki-stage-{secrets.token_hex(8)}"
        try:
            candidate.mkdir(mode=0o777)
        except FileExistsError:
            continue
        return candidate
    raise FileExistsError(f"unable to allocate installer stage under {parent}")


def _atomic_write_unlocked(
    target_root: Path, writes: dict[str, bytes | None], before: dict[str, str | None] | None = None,
) -> None:
    _recover_pending_transaction_unlocked(target_root)
    state = _load_state(target_root) if any(value is None for value in writes.values()) else None
    removal_hashes = {}
    for relative in writes:
        if not _target_path_is_safe(target_root, relative):
            raise OSError(f"unsafe target path: {relative}")
        if writes[relative] is None:
            baseline = (state or {}).get("files", {}).get(relative, {})
            target = target_root / relative
            if (relative not in RETIRED_MANAGED_PATHS or baseline.get("kind") != "file"
                    or not target.is_file() or _sha256(target.read_bytes()) != baseline.get("sha256")):
                raise OSError(f"retired managed file changed before apply: {relative}")
            removal_hashes[relative] = baseline["sha256"]
    if not writes:
        return
    if before is None:
        before = {name: _fingerprint(target_root / name) for name in writes}
    after = {name: _sha256(data) if data is not None else None for name, data in writes.items()}
    target_root.mkdir(parents=True, exist_ok=True)
    stage = _create_stage_directory(target_root.parent)
    backup = Path(tempfile.mkdtemp(prefix="codebase-wiki-backup-", dir=target_root.parent))
    originals: list[str] = []
    created: list[str] = []
    journal = _transaction_path(target_root)
    journal_created = False
    try:
        for relative, data in writes.items():
            if data is None:
                continue
            staged = stage / relative
            staged.parent.mkdir(parents=True, exist_ok=True)
            staged.write_bytes(data)
        for relative in sorted(writes):
            destination = target_root / relative
            if _fingerprint(destination) != before[relative]:
                raise OSError(f"installer target changed before apply: {relative}")
            (created if before[relative] is None else originals).append(relative)
        transaction = {
            "version": TRANSACTION_VERSION,
            "target_name": target_root.absolute().name or "root",
            "phase": "active",
            "stage": stage.name,
            "backup": backup.name,
            "originals": originals,
            "created": created,
            "before": before,
            "after": after,
        }
        _write_transaction(journal, transaction)
        journal_created = True
        for relative in sorted(writes):
            destination = target_root / relative
            if relative in removal_hashes and (
                    not destination.is_file() or _sha256(destination.read_bytes()) != removal_hashes[relative]):
                raise OSError(f"retired managed file changed during apply: {relative}")
            if not _target_path_is_safe(target_root, relative) or _fingerprint(destination) != before[relative]:
                raise OSError(f"installer target changed during apply: {relative}")
            destination.parent.mkdir(parents=True, exist_ok=True)
            if relative in originals:
                saved = backup / relative
                saved.parent.mkdir(parents=True, exist_ok=True)
                os.replace(destination, saved)
                if _fingerprint(saved) != before[relative]:
                    raise OSError(f"installer original changed during apply: {relative}")
            if writes[relative] is not None:
                if _fingerprint(destination) is not None:
                    raise OSError(f"installer target appeared during apply: {relative}")
                os.replace(stage / relative, destination)
        _write_transaction(journal, {**transaction, "phase": "committed"})
        _recover_pending_transaction_unlocked(target_root)
        journal_created = False
    except OSError:
        if journal_created:
            _recover_pending_transaction_unlocked(target_root)
            journal_created = False
        raise
    finally:
        if not journal_created:
            shutil.rmtree(stage, ignore_errors=True)
            shutil.rmtree(backup, ignore_errors=True)


def _atomic_write(target_root: Path, writes: dict[str, bytes]) -> None:
    target_root.absolute().parent.mkdir(parents=True, exist_ok=True)
    with _TransactionLock(_transaction_lock_path(target_root)):
        _atomic_write_unlocked(target_root, writes)


def apply_install(
    source_root: Path,
    target_root: Path,
    surface: str,
    action: str = "install",
    guard_mode: str = "wiki-only",
    install_date: dt.date | None = None,
) -> dict[str, object]:
    target_root.absolute().parent.mkdir(parents=True, exist_ok=True)
    with _TransactionLock(_transaction_lock_path(target_root)):
        _recover_pending_transaction_unlocked(target_root)
        plan, writes, before = _prepare_plan(
            source_root,
            target_root,
            surface,
            action,
            guard_mode,
            install_date or dt.date.today(),
        )
        if plan["conflicts"]:
            raise FileExistsError("Installation conflicts: " + ", ".join(plan["conflicts"]))
        _atomic_write_unlocked(target_root, writes, before)
        return plan


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="install-framework.py")
    subparsers = parser.add_subparsers(dest="action", required=True)
    for action in ("install", "upgrade"):
        command = subparsers.add_parser(action)
        command.add_argument("--target", type=Path, required=True)
        command.add_argument("--surface", choices=tuple(SURFACE_PATHS), required=True)
        command.add_argument(
            "--guard-mode", choices=("wiki-only", "coexist"), default="wiki-only"
        )
        command.add_argument("--apply", action="store_true")
        command.add_argument("--format", choices=("json", "text"), default="text")
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    # Keep the lexical target boundary long enough for _target_path_is_safe to
    # reject a target root that is itself a symlink or Windows reparse point.
    target_root = args.target.absolute()
    try:
        if args.apply:
            _recover_pending_transaction(target_root)
        plan = plan_install(
            REPO_ROOT, target_root, args.surface, args.action, args.guard_mode
        )
        applied = False
        if args.apply and not plan["conflicts"]:
            plan = apply_install(
                REPO_ROOT, target_root, args.surface, args.action, args.guard_mode
            )
            applied = True

        payload = {
            "contract_version": CONTRACT_VERSION,
            "ok": not bool(plan["conflicts"]),
            "action": args.action,
            **plan,
            "applied": applied,
        }
    except (OSError, UnicodeError) as exc:
        payload = {
            "contract_version": CONTRACT_VERSION,
            "ok": False,
            "action": args.action,
            "surface": args.surface,
            "guard_mode": args.guard_mode,
            "framework_version": None,
            "files": [],
            "managed": [],
            "changes": [],
            "preserved": [],
            "conflicts": [],
            "obsolete_paths": [],
            "applied": False,
            "error": str(exc),
        }
    if args.format == "json":
        print(json.dumps(payload, ensure_ascii=True, sort_keys=True))
    else:
        print(json.dumps(payload, ensure_ascii=False, indent=2))
    return 0 if payload["ok"] else 2


if __name__ == "__main__":
    raise SystemExit(main())
