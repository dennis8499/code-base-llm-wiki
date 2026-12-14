"""Shared installed-state format. Upgrade baselines may differ from local content."""
from __future__ import annotations

from pathlib import PurePosixPath
import re

MANAGED_BLOCK_PATHS = {"AGENTS.md", ".github/copilot-instructions.md"}

# Only exact, previously managed file paths are eligible for transactional retirement.
RETIRED_ANALYSIS_PATHS = frozenset({
    ".agents/skills/codebase-wiki/assets/business-analysis-template.md",
    ".agents/skills/codebase-wiki/assets/business-glossary-template.md",
    ".agents/skills/codebase-wiki/assets/business-knowledge-gaps-template.md",
    ".agents/skills/codebase-wiki/assets/business-process-catalog-template.md",
    ".agents/skills/codebase-wiki/assets/business-rule-catalog-template.md",
    ".agents/skills/codebase-wiki/assets/codebase-functional-coverage-template.md",
    ".agents/skills/codebase-wiki/assets/functional-requirement-catalog-template.md",
    ".agents/skills/codebase-wiki/assets/notebooklm-ba-template.md",
    ".agents/skills/codebase-wiki/assets/notebooklm-sa-template.md",
    ".agents/skills/codebase-wiki/assets/notebooklm.toml",
    ".agents/skills/codebase-wiki/assets/system-analysis-template.md",
    ".agents/skills/codebase-wiki/assets/system-design-template.md",
    ".agents/skills/codebase-wiki/references/analysis-document-standards.md",
    ".agents/skills/codebase-wiki/references/ba-model.md",
    ".agents/skills/codebase-wiki/references/ba-verification-workflow.md",
    ".agents/skills/codebase-wiki/references/business-analysis-workflow.md",
    ".agents/skills/codebase-wiki/references/notebooklm-export-workflow.md",
    ".agents/skills/codebase-wiki/references/system-analysis-workflow.md",
    ".agents/skills/codebase-wiki/references/system-design-workflow.md",
    ".agents/skills/codebase-wiki/scripts/ba_verification.py",
    ".agents/skills/codebase-wiki/scripts/export-notebooklm.py",
    ".agents/skills/codebase-wiki/scripts/notebooklm_analysis.py",
    ".agents/skills/codebase-wiki/scripts/notebooklm_dlp.py",
    ".agents/skills/codebase-wiki/scripts/notebooklm_documents.py",
    ".agents/skills/codebase-wiki/scripts/notebooklm_exporter.py",
    ".agents/skills/codebase-wiki/scripts/notebooklm_identity.py",
    ".agents/skills/codebase-wiki/scripts/notebooklm_inventory.py",
    ".agents/skills/codebase-wiki/scripts/notebooklm_models.py",
    ".agents/skills/codebase-wiki/scripts/notebooklm_output.py",
    ".agents/skills/codebase-wiki/scripts/notebooklm_pack.py",
    ".agents/skills/codebase-wiki/scripts/notebooklm_settings.py",
    ".agents/skills/codebase-wiki/scripts/verify-ba.py",
    ".github/prompts/business-analysis-doc.prompt.md",
    ".github/prompts/export-notebooklm.prompt.md",
    ".github/prompts/system-analysis-doc.prompt.md",
    ".github/prompts/system-design-doc.prompt.md",
    ".github/prompts/verify-ba.prompt.md",
})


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
