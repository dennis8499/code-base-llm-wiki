"""Shared installed-state format. Upgrade baselines may differ from local content."""
from __future__ import annotations

from pathlib import PurePosixPath
import re

MANAGED_BLOCK_PATHS = {"AGENTS.md", ".github/copilot-instructions.md"}


def has_fingerprint_map(state: object) -> bool:
    """Keep the installer's existing fallback for absent or unreadable state."""
    return isinstance(state, dict) and isinstance(state.get("files"), dict)


def validate_fingerprints(state: dict, required: set[str]) -> None:
    """Check structure without interpreting paths as instructions to open files."""
    if not has_fingerprint_map(state) or not state["files"]:
        raise ValueError("install-state.json files must be a non-empty fingerprint map")
    files = state["files"]
    for name, entry in files.items():
        path = PurePosixPath(name)
        if (not path.parts or path.is_absolute() or ".." in path.parts or "\\" in name
                or path.as_posix() != name or re.match(r"^[A-Za-z]:", name)):
            raise ValueError(f"invalid install-state.json files path {name!r}")
        kind = "managed_block" if name in MANAGED_BLOCK_PATHS else "file"
        if not isinstance(entry, dict) or entry.get("kind") != kind:
            raise ValueError(f"invalid install-state.json files kind for {name}")
        digest = entry.get("sha256")
        if not isinstance(digest, str) or not re.fullmatch(r"[0-9a-f]{64}", digest):
            raise ValueError(f"invalid install-state.json files sha256 for {name}")
    # Upgrades omit the starter Wiki. Never compare upstream digests to local edits.
    missing = required.difference(files)
    if missing:
        raise ValueError(f"install-state.json files missing baseline for {min(missing)}")
