#!/usr/bin/env python3
"""Build and validate Codebase LLM Wiki release assets.

The release tool uses only the Python standard library so that the GitHub
release workflow has no project-specific dependency installation step.
"""

from __future__ import annotations

import argparse
import fnmatch
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import re
import subprocess
import stat
import sys
import zipfile
from typing import Iterable, Sequence


PRODUCT_ID = "codebase-llm-wiki"
INSTALLER_CONTRACT_VERSION = 9
VERSION_FILE = "VERSION"
VERSION_PATTERN = re.compile(r"^(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)$")
CODEX_UAT_SCHEMA = "CodeBaseWikiCodexUAT/v1"
CODEX_UAT_COUNTS = {
    "Interactive Ingest": 3,
    "Batch Ingest": 3,
    "Lint": 3,
    "Code Archaeology": 3,
    "Read-only Query": 1,
}
SHA256_PATTERN = re.compile(r"^[0-9a-f]{64}$")
GIT_SHA_PATTERN = re.compile(r"^[0-9a-f]{40}$")
SURFACES = ("codex", "copilot")
ARCHIVE_NAMES = tuple(f"{PRODUCT_ID}-{surface}.zip" for surface in SURFACES)
ARCHIVE_BY_SURFACE = dict(zip(SURFACES, ARCHIVE_NAMES))
MANIFEST_NAME = "update-manifest.json"
BUNDLED_TOOL_MANIFEST = ".agents/skills/codebase-wiki/bin/tgrep-manifest.json"
ARCHIFY_MANIFEST_PATH = ".agents/skills/codebase-wiki/vendor/archify-manifest.json"
ARCHIFY_ROOT = ".agents/skills/codebase-wiki/vendor/archify"
ARCHIFY_MANIFEST_SHA256 = "15c1b258d6958b964d4bf41f87e596e79ff5751cb438173c6b4f95bbad519509"
ARCHIFY_ARCHIVE_SHA256 = "70e210265c59f24dcbdf2a502ff671104b5454e7ee7d3554aecd86bad32384f5"
ARCHIFY_COMMIT = "208acba8d412335185b2056fedf54b3405df43fb"
EXPECTED_TGREP = {
    "tool": "tgrep",
    "version": "1.0.5",
    "platform": "windows-x86_64",
    "binary": "bin/windows-x64/tgrep.exe",
    "upstream_release": "https://github.com/microsoft/tgrep/releases/tag/v1.0.5",
    "path": ".agents/skills/codebase-wiki/bin/windows-x64/tgrep.exe",
    "sha256": "9b90e4446e2cbf05e1da086547501e35d7b32f0f6d5f687548cf270b07fbd9d7",
    "license": "MIT",
    "license_file": "bin/windows-x64/LICENSE.txt",
    "license_sha256": "968a3f0abba37c91bc9d62164072c706d07db794e38b804cf1fa519d90d3547c",
    "license_path": ".agents/skills/codebase-wiki/bin/windows-x64/LICENSE.txt",
}
CHECKSUMS_NAME = "SHA256SUMS"
EXCLUDED_PARTS = {
    ".git",
    ".venv",
    "__pycache__",
    ".mypy_cache",
    ".ruff_cache",
    "cache",
    ".codex-hook-logs",
    ".github-hook-logs",
    "dist",
    "logs",
    ".notebooklm",
    ".tgrep",
}
EXCLUDED_PARTS_LOWER = {value.lower() for value in EXCLUDED_PARTS}
GENERATED_SUFFIXES = (
    ".notebooklm-transaction.json",
    ".notebooklm-transaction.lock",
)
GENERATED_TRANSACTION_MARKERS = (
    ".codebase-wiki-install-transaction.",
    ".notebooklm-transaction.",
)
SENSITIVE_NAMES = {
    ".env",
    ".npmrc",
    "credentials.json",
    "service-account.json",
}
SENSITIVE_SUFFIXES = (".pem", ".p12", ".pfx", ".key")
SENSITIVE_PATTERNS = ("*.env", ".env.*", "*credential*", "*secret*", "id_rsa*")
REPO_ROOT = Path(__file__).resolve().parents[1]

SURFACE_ROOTS = {
    "codex": ("Codex.md", ".codex"),
    "copilot": (
        ".github/copilot-instructions.md",
        ".github/prompts",
        ".github/instructions",
        ".github/hooks",
    ),
}
COMMON_ROOTS = ("AGENTS.md", "VERSION", ".agents/skills/codebase-wiki")
PACKAGE_README_NAME = "README.md"


def configure_utf8_stdio() -> None:
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")


class ReleaseError(ValueError):
    """Raised when release metadata cannot be produced safely."""


def validate_version(version: str) -> str:
    """Validate and return a stable X.Y.Z semantic version."""

    if not VERSION_PATTERN.fullmatch(version):
        raise ReleaseError(f"VERSION must use stable SemVer X.Y.Z, got {version!r}")
    return version


def read_version(root: Path = REPO_ROOT) -> str:
    path = root / VERSION_FILE
    if not path.is_file():
        raise ReleaseError(f"missing {VERSION_FILE}: {path}")
    lines = path.read_text(encoding="utf-8").splitlines()
    if len(lines) != 1 or lines[0] != lines[0].strip():
        raise ReleaseError(f"{VERSION_FILE} must contain exactly one version line")
    return validate_version(lines[0])


def expected_tag(version: str) -> str:
    return f"v{validate_version(version)}"


def validate_tag(tag: str, root: Path = REPO_ROOT) -> str:
    version = read_version(root)
    expected = expected_tag(version)
    if tag != expected:
        raise ReleaseError(f"tag {tag!r} does not match {VERSION_FILE} ({expected})")
    return version


def validate_release_readiness(root: Path = REPO_ROOT) -> None:
    """Require an owner-selected license before public release artifacts exist."""

    licenses = [root / name for name in ("LICENSE", "LICENSE.md", "LICENSE.txt")]
    if not any(path.is_file() and path.stat().st_size > 0 for path in licenses):
        raise ReleaseError(
            "public release is blocked until the project owner adds an explicit LICENSE"
        )
    history = root / "docs/history/llm-wiki.md"
    if history.is_file():
        text = history.read_text(encoding="utf-8")
        if "gist.github.com/karpathy/442a6bf555914893e9891c11519de94f" not in text:
            raise ReleaseError("upstream LLM Wiki attribution link is missing")


def _git_result(root: Path, *arguments: str) -> subprocess.CompletedProcess[bytes]:
    try:
        return subprocess.run(
            ["git", "-C", str(root), *arguments],
            capture_output=True,
            check=False,
            timeout=30,
        )
    except (OSError, subprocess.SubprocessError) as exc:
        raise ReleaseError("unable to inspect Git release evidence") from exc


def _git_output(root: Path, *arguments: str, label: str) -> bytes:
    result = _git_result(root, *arguments)
    if result.returncode != 0:
        raise ReleaseError(f"unable to read {label} from Git history")
    return result.stdout


def _release_target_commit(root: Path, tag: str) -> str:
    tag_ref = f"refs/tags/{tag}^{{commit}}"
    result = _git_result(root, "rev-parse", "--verify", tag_ref)
    if result.returncode == 0:
        target = result.stdout.decode("ascii", "strict").strip()
    else:
        # The documented local validation runs before the maintainer creates the
        # tag. In Actions, checkout resolves HEAD to the pushed tag target.
        target = _git_output(root, "rev-parse", "--verify", "HEAD^{commit}", label="release target").decode(
            "ascii", "strict"
        ).strip()
    if not GIT_SHA_PATTERN.fullmatch(target):
        raise ReleaseError("release target is not a full Git commit SHA")
    head = _git_output(root, "rev-parse", "--verify", "HEAD^{commit}", label="checked-out release target").decode(
        "ascii", "strict"
    ).strip()
    if head != target:
        raise ReleaseError("checked-out commit does not match the release tag target")
    status = _git_result(root, "status", "--porcelain", "--untracked-files=all")
    if status.returncode != 0:
        raise ReleaseError("unable to verify the release worktree state")
    if status.stdout.strip():
        raise ReleaseError("release UAT validation requires a clean Git worktree")
    return target


def _version_section(text: str, version: str) -> str:
    headings = list(re.finditer(r"(?m)^## ([^\r\n]+)\s*$", text))
    for index, heading in enumerate(headings):
        if re.match(rf"{re.escape(version)}\s+-", heading.group(1)):
            end = headings[index + 1].start() if index + 1 < len(headings) else len(text)
            return text[heading.start():end]
    raise ReleaseError(f"ChangeLog.md has no release section for {version}")


def _valid_evidence_reference(value: object) -> bool:
    if not isinstance(value, dict):
        return False
    filename = value.get("file")
    digest = value.get("sha256")
    return (
        isinstance(filename, str)
        and bool(filename)
        and len(filename) <= 255
        and "/" not in filename
        and "\\" not in filename
        and isinstance(digest, str)
        and SHA256_PATTERN.fullmatch(digest) is not None
    )


def validate_codex_uat_evidence(version: str, root: Path = REPO_ROOT) -> dict[str, str]:
    """Validate the per-release Codex UAT summary and its tested source commit."""

    tag = expected_tag(version)
    target = _release_target_commit(root, tag)
    evidence_path = f"docs/operations/releases/evidence/v{version}-codex-uat.json"
    evidence_bytes = _git_output(root, "show", f"{target}:{evidence_path}", label="Codex UAT manifest")
    changelog_bytes = _git_output(root, "show", f"{target}:ChangeLog.md", label="release ChangeLog")
    try:
        manifest = json.loads(evidence_bytes)
        changelog = changelog_bytes.decode("utf-8")
    except (UnicodeError, json.JSONDecodeError) as exc:
        raise ReleaseError("Codex UAT manifest or ChangeLog is not valid UTF-8 JSON/text") from exc
    if not isinstance(manifest, dict) or manifest.get("schema") != CODEX_UAT_SCHEMA:
        raise ReleaseError(f"Codex UAT manifest must use {CODEX_UAT_SCHEMA}")

    candidate = manifest.get("candidate_commit")
    if not isinstance(candidate, str) or not GIT_SHA_PATTERN.fullmatch(candidate):
        raise ReleaseError("Codex UAT candidate_commit must be a full lowercase Git SHA")
    ancestor = _git_result(root, "merge-base", "--is-ancestor", candidate, target)
    if ancestor.returncode != 0:
        raise ReleaseError("Codex UAT candidate commit is not an ancestor of the release target")

    candidate_version = _git_output(root, "show", f"{candidate}:VERSION", label="candidate VERSION").decode(
        "utf-8"
    ).splitlines()
    target_version = _git_output(root, "show", f"{target}:VERSION", label="release VERSION").decode(
        "utf-8"
    ).splitlines()
    if candidate_version != [version] or target_version != [version]:
        raise ReleaseError("Codex UAT candidate and release target VERSION must match the tag")

    changed = _git_output(
        root, "diff", "--name-only", "-z", candidate, target, label="candidate-to-release diff"
    ).decode("utf-8").split("\0")
    changed_paths = {path for path in changed if path}
    allowed_paths = {"ChangeLog.md", evidence_path}
    if changed_paths != allowed_paths:
        unexpected = sorted(changed_paths - allowed_paths)
        missing = sorted(allowed_paths - changed_paths)
        details = []
        if unexpected:
            details.append("unexpected=" + ", ".join(unexpected))
        if missing:
            details.append("missing=" + ", ".join(missing))
        raise ReleaseError("only the versioned UAT manifest and ChangeLog may change after UAT (" + "; ".join(details) + ")")

    if not isinstance(manifest.get("codex_cli"), str) or not manifest["codex_cli"].strip():
        raise ReleaseError("Codex UAT manifest is missing codex_cli")
    if not isinstance(manifest.get("model"), str) or not manifest["model"].strip():
        raise ReleaseError("Codex UAT manifest is missing model")
    if manifest.get("all_passed") is not True:
        raise ReleaseError("Codex UAT did not pass all required cases")

    counts = manifest.get("counts")
    if not isinstance(counts, dict) or set(counts) != set(CODEX_UAT_COUNTS):
        raise ReleaseError("Codex UAT counts do not match the required scenario set")
    for operation, required in CODEX_UAT_COUNTS.items():
        row = counts.get(operation)
        if not isinstance(row, dict) or type(row.get("passed")) is not int or type(row.get("required")) is not int:
            raise ReleaseError(f"Codex UAT count is invalid for {operation}")
        if row["passed"] != required or row["required"] != required:
            raise ReleaseError(f"Codex UAT requires {operation} {required}/{required}")

    cases = manifest.get("cases")
    if not isinstance(cases, list) or len(cases) != sum(CODEX_UAT_COUNTS.values()):
        raise ReleaseError("Codex UAT must contain exactly 13 case records")
    case_ids: set[str] = set()
    observed_counts = {operation: 0 for operation in CODEX_UAT_COUNTS}
    for case in cases:
        if not isinstance(case, dict):
            raise ReleaseError("Codex UAT case record is invalid")
        case_id = case.get("id")
        operation = case.get("operation")
        if not isinstance(case_id, str) or not case_id or case_id in case_ids:
            raise ReleaseError("Codex UAT case IDs must be non-empty and unique")
        case_ids.add(case_id)
        if not isinstance(operation, str) or operation not in observed_counts or case.get("passed") is not True:
            raise ReleaseError("Codex UAT contains an unknown or failed case")
        observed_counts[operation] += 1
        if not _valid_evidence_reference(case.get("deterministic_evidence")):
            raise ReleaseError(f"Codex UAT deterministic evidence is invalid for {case_id}")
        transcripts = case.get("transcripts")
        if not isinstance(transcripts, list) or not transcripts or not all(
            _valid_evidence_reference(item) for item in transcripts
        ):
            raise ReleaseError(f"Codex UAT transcript evidence is invalid for {case_id}")
    if observed_counts != CODEX_UAT_COUNTS:
        raise ReleaseError("Codex UAT case records do not match the required scenario counts")

    evidence_digest = hashlib.sha256(evidence_bytes).hexdigest()
    section = _version_section(changelog, version)
    digest_match = re.search(
        rf"\[UAT manifest\]\({re.escape(evidence_path)}\), SHA-256 `([0-9a-f]{{64}})`",
        section,
    )
    if digest_match is None or digest_match.group(1) != evidence_digest:
        raise ReleaseError("ChangeLog UAT manifest path or SHA-256 does not match the committed evidence")
    return {"evidence": evidence_path, "sha256": evidence_digest, "candidate_commit": candidate}


def _repository_from_git(root: Path) -> str:
    try:
        remote = subprocess.run(
            ["git", "config", "--get", "remote.origin.url"],
            cwd=root,
            check=True,
            capture_output=True,
            text=True,
        ).stdout.strip()
    except (OSError, subprocess.CalledProcessError) as exc:
        raise ReleaseError("repository is required when origin cannot be read") from exc

    if remote.startswith("git@github.com:"):
        remote = remote.removeprefix("git@github.com:")
    elif remote.startswith("https://github.com/"):
        remote = remote.removeprefix("https://github.com/")
    elif remote.startswith("http://github.com/"):
        remote = remote.removeprefix("http://github.com/")
    else:
        raise ReleaseError(f"unsupported GitHub origin URL: {remote!r}")
    return _normalize_repository(remote)


def _normalize_repository(repository: str) -> str:
    normalized = repository.strip().strip("/").removesuffix(".git")
    parts = normalized.split("/")
    component_pattern = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_.-]*$")
    if (
        len(parts) != 2
        or any(part in {".", ".."} or not component_pattern.fullmatch(part) for part in parts)
    ):
        raise ReleaseError(f"repository must be OWNER/NAME, got {repository!r}")
    return normalized


def repository_name(root: Path = REPO_ROOT, repository: str | None = None) -> str:
    value = repository or os.environ.get("GITHUB_REPOSITORY")
    return _normalize_repository(value) if value else _repository_from_git(root)


def _is_sensitive_path(relative_parts: Sequence[str]) -> bool:
    for part in relative_parts:
        component = part.lower()
        if component in SENSITIVE_NAMES or component.endswith(SENSITIVE_SUFFIXES):
            return True
        if any(fnmatch.fnmatch(component, pattern) for pattern in SENSITIVE_PATTERNS):
            return True
    return False


def _is_generated_transaction_path(relative_parts: Sequence[str]) -> bool:
    for part in relative_parts:
        component = part.lower()
        if component.startswith(("codebase-wiki-stage-", "codebase-wiki-backup-")):
            return True
        if ".staging-" in component or ".backup-" in component:
            return True
        if any(marker in component for marker in GENERATED_TRANSACTION_MARKERS):
            return True
    return False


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
        raise ReleaseError(f"unable to inspect release path boundary: {path}: {exc}") from exc
    return bool(attributes & getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0x400))


def _validate_output_path(output: Path) -> None:
    """Reject output paths that reach their destination through a link."""

    lexical = Path(os.path.abspath(output))
    current = Path(lexical.anchor) if lexical.anchor else Path()
    for component in lexical.parts:
        if component == lexical.anchor:
            continue
        current /= component
        if _is_reparse_point(current):
            raise ReleaseError(
                f"release output must not contain symlink or reparse point: {current}"
            )


def _validate_output_tree(output: Path) -> None:
    """Reject existing output entries that could redirect artifact writes."""

    if _is_reparse_point(output):
        raise ReleaseError(f"release output must not be a symlink or reparse point: {output}")
    if not output.exists():
        return
    if not output.is_dir():
        raise ReleaseError(f"release output is not a directory: {output}")
    for path in output.rglob("*"):
        if _is_reparse_point(path):
            raise ReleaseError(
                f"release output must not contain symlink or reparse point: {path}"
            )


def release_files(root: Path = REPO_ROOT, output: Path | None = None) -> list[Path]:
    """Return deterministic release files while excluding generated state."""

    root = root.resolve()
    output_root: Path | None = None
    if output is not None:
        output_root = output.resolve(strict=False)
        if output_root == root:
            raise ReleaseError("release output must be outside the repository root")
        try:
            output_root.relative_to(root)
        except ValueError:
            output_root = None

    files: list[Path] = []
    for path in sorted(root.rglob("*")):
        relative_parts = path.relative_to(root).parts
        if output_root is not None:
            try:
                path.relative_to(output_root)
            except ValueError:
                pass
            else:
                continue
        if any(part.lower() in EXCLUDED_PARTS_LOWER for part in relative_parts):
            continue
        if _is_generated_transaction_path(relative_parts):
            continue
        if path.name.lower().endswith(GENERATED_SUFFIXES):
            continue
        if _is_sensitive_path(relative_parts):
            continue
        if _is_reparse_point(path):
            relative = path.relative_to(root).as_posix()
            raise ReleaseError(
                f"release source must not contain symlink or reparse point: {relative}"
            )
        if not path.is_file():
            continue
        files.append(path)
    return files


def _license_name(root: Path) -> str:
    for name in ("LICENSE", "LICENSE.md", "LICENSE.txt"):
        path = root / name
        if path.is_file() and path.stat().st_size > 0:
            return name
    raise ReleaseError("public release is blocked until the project owner adds an explicit LICENSE")


def _collect_package_path(
    root: Path,
    relative_root: str,
    output_root: Path | None = None,
) -> list[Path]:
    """Collect one explicitly allowed package path with the normal boundary checks."""

    source = root / relative_root
    if not source.exists():
        raise ReleaseError(f"required {relative_root} is missing from the release source")
    if _is_reparse_point(source):
        raise ReleaseError(f"release source must not contain symlink or reparse point: {relative_root}")
    if source.is_file():
        return [source]

    files: list[Path] = []
    for path in sorted(source.rglob("*")):
        if output_root is not None:
            try:
                path.relative_to(output_root)
            except ValueError:
                pass
            else:
                continue
        relative_parts = path.relative_to(root).parts
        if any(part.lower() in EXCLUDED_PARTS_LOWER for part in relative_parts):
            continue
        if _is_generated_transaction_path(relative_parts):
            continue
        if path.name.lower().endswith(GENERATED_SUFFIXES):
            continue
        if _is_sensitive_path(relative_parts):
            continue
        if _is_reparse_point(path):
            relative = path.relative_to(root).as_posix()
            raise ReleaseError(f"release source must not contain symlink or reparse point: {relative}")
        if path.is_file():
            files.append(path)
    return files


def package_files(
    root: Path = REPO_ROOT,
    surface: str = "",
    output: Path | None = None,
) -> list[Path]:
    """Return the deterministic, surface-specific release allowlist."""

    if surface not in SURFACES:
        raise ReleaseError(f"unknown release surface: {surface!r}")
    root = root.resolve()
    output_root: Path | None = None
    if output is not None:
        output_root = output.resolve(strict=False)
        if output_root == root:
            raise ReleaseError("release output must be outside the repository root")
        try:
            output_root.relative_to(root)
        except ValueError:
            output_root = None
    license_name = _license_name(root)
    relative_roots = (*COMMON_ROOTS[:1], VERSION_FILE, license_name, COMMON_ROOTS[2], *SURFACE_ROOTS[surface])
    required = (
        "AGENTS.md",
        VERSION_FILE,
        ".agents/skills/codebase-wiki/SKILL.md",
        ".agents/skills/codebase-wiki/scripts/install-framework.py",
        ".agents/skills/codebase-wiki/assets/wiki-starter",
        *SURFACE_ROOTS[surface],
    )
    files: dict[str, Path] = {}
    for relative in required:
        if not _collect_package_path(root, relative, output_root):
            raise ReleaseError(f"required {relative} is empty in the release source")
    for relative in relative_roots:
        for path in _collect_package_path(root, relative, output_root):
            files[path.relative_to(root).as_posix()] = path
    return [files[relative] for relative in sorted(files)]


def package_readme(surface: str, version: str) -> bytes:
    """Render the small README shipped in each platform installer package."""

    label = "OpenAI Codex" if surface == "codex" else "GitHub Copilot"
    command = (
        f"python .agents/skills/codebase-wiki/scripts/install-framework.py "
        f"install --target C:\\path\\to\\your-repo --surface {surface} "
        "--guard-mode wiki-only --format json"
    )
    apply_command = command.replace(" --format json", " --apply --format json")
    upgrade_command = command.replace(" install ", " upgrade ")
    return (
        f"# Codebase LLM Wiki — {label} package\n\n"
        f"This is the {label} surface of Codebase LLM Wiki, version {version}. "
        "It contains the shared codebase-wiki skill and only the selected platform adapter.\n\n"
        "## Install\n\n"
        "From this package directory, preview the installation first:\n\n"
        f"```powershell\n{command}\n```\n\n"
        "Review the JSON plan, then apply it:\n\n"
        f"```powershell\n{apply_command}\n```\n\n"
        "For an existing installation, use the same command with `upgrade`:\n\n"
        f"```powershell\n{upgrade_command}\n```\n\n"
        "The installer preserves target Wiki content and reports conflicts before writing. "
        "The framework is based on the upstream LLM Wiki method; see "
        "https://gist.github.com/karpathy/442a6bf555914893e9891c11519de94f.\n"
    ).encode("utf-8")


def package_entries(
    root: Path,
    files: Iterable[Path],
    surface: str,
    version: str,
) -> list[tuple[str, bytes]]:
    """Build archive entries, replacing the framework AGENTS file with its target template."""

    root = root.resolve()
    entries: list[tuple[str, bytes]] = []
    target_agents = root / ".agents/skills/codebase-wiki/assets/target-agents-block.md"
    if not target_agents.is_file():
        raise ReleaseError("missing target AGENTS template in the shared skill")
    installed_version = ".agents/skills/codebase-wiki/VERSION"
    for source in files:
        relative = source.relative_to(root).as_posix()
        if relative == installed_version:
            continue  # Older checkouts may still contain a stale installed copy.
        data = target_agents.read_bytes() if relative == "AGENTS.md" else source.read_bytes()
        entries.append((relative, data))
    entries.append((installed_version, (version + "\n").encode("utf-8")))
    entries.append((PACKAGE_README_NAME, package_readme(surface, version)))
    return sorted(entries, key=lambda entry: entry[0])


def _archive_member(relative: str, version: str, surface: str) -> str:
    return f"{PRODUCT_ID}-{surface}-{version}/{relative}"


def _write_zip(
    path: Path,
    entries: Iterable[tuple[str, bytes]],
    version: str,
    surface: str,
) -> None:
    # Avoid producer OS and zlib differences in the hashes pinned by consumers.
    with zipfile.ZipFile(path, "w", compression=zipfile.ZIP_STORED) as archive:
        for relative, data in entries:
            info = zipfile.ZipInfo(_archive_member(relative, version, surface))
            info.date_time = (1980, 1, 1, 0, 0, 0)
            info.create_system = 3
            info.compress_type = zipfile.ZIP_STORED
            info.external_attr = 0o100644 << 16
            archive.writestr(info, data)


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as source:
        for chunk in iter(lambda: source.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _safe_repo_relative_path(root: Path, relative: str, label: str) -> Path:
    """Resolve a manifest path without allowing links or root escapes."""

    if not isinstance(relative, str) or not relative:
        raise ReleaseError(f"{label} must be a non-empty relative path")
    normalized = relative.replace("\\", "/")
    parsed = PurePosixPath(normalized)
    if (
        parsed.is_absolute()
        or any(part in {"", ".", ".."} for part in parsed.parts)
        or re.fullmatch(r"[A-Za-z]:.*", normalized)
    ):
        raise ReleaseError(f"{label} must stay within the repository: {relative!r}")

    candidate = root
    for component in parsed.parts:
        candidate = candidate / component
        if _is_reparse_point(candidate):
            raise ReleaseError(f"{label} must not traverse a symlink or reparse point")
    try:
        candidate.resolve(strict=False).relative_to(root.resolve(strict=False))
    except ValueError as exc:
        raise ReleaseError(f"{label} escapes the repository: {relative!r}") from exc
    return candidate


def bundled_tool_metadata(root: Path = REPO_ROOT) -> list[dict[str, object]]:
    """Validate pinned tgrep and Archify bundles and return release metadata."""

    root = root.resolve()
    manifest_path = _safe_repo_relative_path(
        root, BUNDLED_TOOL_MANIFEST, "bundled tool manifest"
    )
    if not manifest_path.is_file():
        raise ReleaseError(f"missing bundled tool manifest: {BUNDLED_TOOL_MANIFEST}")
    try:
        metadata = json.loads(manifest_path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        raise ReleaseError(f"unable to read bundled tool manifest: {manifest_path}") from exc
    if not isinstance(metadata, dict):
        raise ReleaseError("bundled tool manifest must contain an object")
    if metadata.get("schema_version") != 1:
        raise ReleaseError("bundled tool manifest schema_version must be 1")
    for field, expected in EXPECTED_TGREP.items():
        if field in {"path", "license_path"}:
            continue
        if metadata.get(field) != expected:
            raise ReleaseError(f"bundled tgrep manifest mismatch for {field}")

    skill_root = PurePosixPath(".agents/skills/codebase-wiki")
    binary_relative = skill_root / metadata["binary"]
    binary_path = _safe_repo_relative_path(
        root, binary_relative.as_posix(), "bundled tgrep binary"
    )
    binary_repo_path = binary_path.relative_to(root).as_posix()
    if binary_repo_path != EXPECTED_TGREP["path"]:
        raise ReleaseError("bundled tgrep binary path is not the pinned release path")
    if not binary_path.is_file():
        raise ReleaseError(f"missing bundled tgrep binary: {binary_path}")
    actual_hash = sha256(binary_path)
    if actual_hash != EXPECTED_TGREP["sha256"]:
        raise ReleaseError(
            "bundled tgrep SHA-256 mismatch: "
            f"expected {EXPECTED_TGREP['sha256']}, got {actual_hash}"
        )
    license_relative = skill_root / metadata["license_file"]
    license_path = _safe_repo_relative_path(
        root, license_relative.as_posix(), "bundled tgrep license"
    )
    license_repo_path = license_path.relative_to(root).as_posix()
    if license_repo_path != EXPECTED_TGREP["license_path"]:
        raise ReleaseError("bundled tgrep license path is not the pinned license path")
    if not license_path.is_file():
        raise ReleaseError(f"missing bundled tgrep license: {license_path}")
    actual_license_hash = sha256(license_path)
    if actual_license_hash != EXPECTED_TGREP["license_sha256"]:
        raise ReleaseError(
            "bundled tgrep license SHA-256 mismatch: "
            f"expected {EXPECTED_TGREP['license_sha256']}, got {actual_license_hash}"
        )
    tools: list[dict[str, object]] = [
        {
            "tool": metadata["tool"],
            "version": metadata["version"],
            "platform": metadata["platform"],
            "path": binary_repo_path,
            "sha256": actual_hash,
            "source_url": metadata["upstream_release"],
        }
    ]
    archify_manifest_path = _safe_repo_relative_path(root, ARCHIFY_MANIFEST_PATH, "bundled Archify manifest")
    if not archify_manifest_path.is_file():
        raise ReleaseError(f"missing bundled Archify manifest: {ARCHIFY_MANIFEST_PATH}")
    manifest_hash = sha256(archify_manifest_path)
    if manifest_hash != ARCHIFY_MANIFEST_SHA256:
        raise ReleaseError(
            f"bundled Archify manifest SHA-256 mismatch: expected {ARCHIFY_MANIFEST_SHA256}, got {manifest_hash}"
        )
    try:
        archify = json.loads(archify_manifest_path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        raise ReleaseError("unable to read bundled Archify manifest") from exc
    expected_archify = {
        "schema_version": 1, "tool": "archify", "version": "3.2.0",
        "commit": ARCHIFY_COMMIT, "archive_sha256": ARCHIFY_ARCHIVE_SHA256,
        "license": "MIT", "node_requirement": ">=18", "file_count": 200,
        "cli": f"{ARCHIFY_ROOT}/bin/archify.mjs",
    }
    if not isinstance(archify, dict) or any(archify.get(key) != value for key, value in expected_archify.items()):
        raise ReleaseError("bundled Archify manifest metadata does not match the pinned release")
    inventory = archify.get("files")
    if not isinstance(inventory, dict) or len(inventory) != archify["file_count"]:
        raise ReleaseError("bundled Archify file inventory is incomplete")
    vendor_root = _safe_repo_relative_path(root, ARCHIFY_ROOT, "bundled Archify directory")
    expected_prefix = ARCHIFY_ROOT + "/"
    expected_files: dict[str, str] = {}
    for relative, expected_hash in inventory.items():
        pure = PurePosixPath(relative) if isinstance(relative, str) else PurePosixPath(".")
        if (not isinstance(relative, str) or not relative.startswith(expected_prefix) or
            pure.is_absolute() or any(part in {".", ".."} for part in pure.parts) or
            not re.fullmatch(r"[0-9a-f]{64}", str(expected_hash))):
            raise ReleaseError("bundled Archify manifest contains an unsafe file entry")
        expected_files[relative[len(expected_prefix):]] = expected_hash
    if not vendor_root.is_dir():
        raise ReleaseError("bundled Archify directory is missing")
    actual_files: dict[str, str] = {}
    for path in sorted(vendor_root.rglob("*")):
        _safe_repo_relative_path(root, path.relative_to(root).as_posix(), "bundled Archify file")
        if path.is_file():
            actual_files[path.relative_to(vendor_root).as_posix()] = sha256(path)
    if set(actual_files) != set(expected_files):
        raise ReleaseError("bundled Archify file set differs from the pinned inventory")
    for relative, expected_hash in expected_files.items():
        if actual_files[relative] != expected_hash:
            raise ReleaseError(f"bundled Archify file SHA-256 mismatch: {relative}")
    tools.append({
        "tool": "archify", "version": archify["version"], "platform": archify["platform"],
        "path": archify["cli"], "sha256": actual_files["bin/archify.mjs"],
        "source_url": "https://github.com/tt-a1i/archify/releases/tag/v3.2.0",
        "source_commit": ARCHIFY_COMMIT, "archive_sha256": ARCHIFY_ARCHIVE_SHA256,
        "manifest_path": ARCHIFY_MANIFEST_PATH, "manifest_sha256": manifest_hash,
        "license": archify["license"], "node_requirement": archify["node_requirement"],
        "file_count": archify["file_count"],
    })
    return tools


def build_release(
    output: Path,
    root: Path = REPO_ROOT,
    repository: str | None = None,
) -> dict[str, object]:
    validate_release_readiness(root)
    root = root.resolve()
    _validate_output_path(output)
    output = Path(os.path.abspath(output))
    _validate_output_tree(output)
    output = output.resolve(strict=False)
    if output == root:
        raise ReleaseError("release output must be outside the repository root")
    version = read_version(root)
    tag = expected_tag(version)
    repo = repository_name(root, repository)
    bundled_tools = bundled_tool_metadata(root)
    output.mkdir(parents=True, exist_ok=True)

    archive_paths: dict[str, Path] = {}
    for surface in SURFACES:
        files = package_files(root, surface, output)
        entries = package_entries(root, files, surface, version)
        archive_path = output / ARCHIVE_BY_SURFACE[surface]
        _write_zip(archive_path, entries, version, surface)
        archive_paths[surface] = archive_path

    base_url = f"https://github.com/{repo}/releases/download/{tag}"
    release_url = f"https://github.com/{repo}/releases/tag/{tag}"
    assets = [
        {
            "name": ARCHIVE_BY_SURFACE[surface],
            "surface": surface,
            "format": "zip",
            "download_url": f"{base_url}/{ARCHIVE_BY_SURFACE[surface]}",
            "sha256": sha256(archive_paths[surface]),
        }
        for surface in SURFACES
    ]
    manifest = {
        "schema_version": 2,
        "product": PRODUCT_ID,
        "version": version,
        "tag": tag,
        "channel": "stable",
        "installer_contract_version": INSTALLER_CONTRACT_VERSION,
        "release_url": release_url,
        "assets": assets,
        "bundled_tools": bundled_tools,
    }
    manifest_path = output / MANIFEST_NAME
    manifest_path.write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
        newline="\n",
    )

    checksum_text = "".join(f"{asset['sha256']}  {asset['name']}\n" for asset in assets)
    checksum_text += f"{sha256(manifest_path)}  {manifest_path.name}\n"
    (output / CHECKSUMS_NAME).write_text(checksum_text, encoding="utf-8", newline="\n")
    return {
        "product": PRODUCT_ID,
        "version": version,
        "tag": tag,
        "repository": repo,
        "output": output.as_posix(),
        "files": [name for name in (*ARCHIVE_NAMES, MANIFEST_NAME, CHECKSUMS_NAME)],
        "bundled_tools": bundled_tools,
        "manifest": manifest,
    }


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="release.py")
    subparsers = parser.add_subparsers(dest="action", required=True)

    validate = subparsers.add_parser("validate", help="validate VERSION against a release tag")
    validate.add_argument("--tag", required=True)
    validate.add_argument("--format", choices=("json", "text"), default="text")

    build = subparsers.add_parser("build", help="build release archives and update metadata")
    build.add_argument("--output", type=Path, default=Path("dist"))
    build.add_argument("--repository")
    build.add_argument("--format", choices=("json", "text"), default="text")
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    configure_utf8_stdio()
    args = build_parser().parse_args(argv)
    try:
        if args.action == "validate":
            version = validate_tag(args.tag)
            codex_uat = validate_codex_uat_evidence(version)
            validate_release_readiness()
            bundled_tools = bundled_tool_metadata()
            for surface in SURFACES:
                package_files(REPO_ROOT, surface)
            payload = {
                "ok": True,
                "version": version,
                "tag": args.tag,
                "codex_uat": codex_uat,
                "surfaces": list(SURFACES),
                "bundled_tools": bundled_tools,
            }
        else:
            payload = build_release(args.output.absolute(), repository=args.repository)
    except (ReleaseError, OSError, UnicodeError) as exc:
        print(f"release validation failed: {exc}")
        return 2

    if getattr(args, "format", "text") == "json":
        print(json.dumps(payload, ensure_ascii=False, sort_keys=True))
    else:
        print(json.dumps(payload, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
