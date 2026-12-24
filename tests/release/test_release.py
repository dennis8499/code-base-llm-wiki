from __future__ import annotations

import importlib.util
import copy
import hashlib
import json
import os
import shutil
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest import mock
import zipfile


REPO_ROOT = Path(__file__).parents[2]
sys.path.insert(0, str(REPO_ROOT))
from tests.filesystem_fixtures import create_directory_reparse_point

RELEASE_PATH = REPO_ROOT / "tools" / "release.py"
TGREP_BINARY = REPO_ROOT / ".agents/skills/codebase-wiki/bin/windows-x64/tgrep.exe"
TGREP_SHA256 = "9b90e4446e2cbf05e1da086547501e35d7b32f0f6d5f687548cf270b07fbd9d7"
TGREP_LICENSE = REPO_ROOT / ".agents/skills/codebase-wiki/bin/windows-x64/LICENSE.txt"
TGREP_LICENSE_SHA256 = "968a3f0abba37c91bc9d62164072c706d07db794e38b804cf1fa519d90d3547c"
ARCHIFY_MANIFEST_SHA256 = "15c1b258d6958b964d4bf41f87e596e79ff5751cb438173c6b4f95bbad519509"
ARCHIFY_ARCHIVE_SHA256 = "70e210265c59f24dcbdf2a502ff671104b5454e7ee7d3554aecd86bad32384f5"


def add_bundled_tgrep(root: Path) -> None:
    binary = root / ".agents/skills/codebase-wiki/bin/windows-x64/tgrep.exe"
    binary.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(TGREP_BINARY, binary)
    shutil.copyfile(TGREP_LICENSE, binary.parent / "LICENSE.txt")
    (root / ".agents/skills/codebase-wiki/bin/tgrep-manifest.json").write_text(
        json.dumps(
            {
                "schema_version": 1,
                "tool": "tgrep",
                "version": "1.0.5",
                "platform": "windows-x86_64",
                "binary": "bin/windows-x64/tgrep.exe",
                "sha256": TGREP_SHA256,
                "upstream_release": "https://github.com/microsoft/tgrep/releases/tag/v1.0.5",
                "license": "MIT",
                "license_file": "bin/windows-x64/LICENSE.txt",
                "license_sha256": TGREP_LICENSE_SHA256,
            },
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )


def add_release_package_surfaces(root: Path) -> None:
    """Create the minimal two-surface source expected by the release builder."""

    skill = root / ".agents/skills/codebase-wiki"
    (skill / "assets/wiki-starter").mkdir(parents=True, exist_ok=True)
    (skill / "scripts").mkdir(parents=True, exist_ok=True)
    (skill / "SKILL.md").write_text("shared skill\n", encoding="utf-8")
    shutil.copyfile(
        REPO_ROOT / ".agents/skills/codebase-wiki/scripts/install-framework.py",
        skill / "scripts/install-framework.py",
    )
    shutil.copyfile(
        REPO_ROOT / ".agents/skills/codebase-wiki/scripts/wiki-visualize.py",
        skill / "scripts/wiki-visualize.py",
    )
    for filename in (
        "bounded_process.py", "install_state.py", "transaction_io.py", "wiki_transaction.py",
        "frontmatter.py", "wiki_links.py", "rebuild-index.py",
    ):
        shutil.copyfile(
            REPO_ROOT / ".agents/skills/codebase-wiki/scripts" / filename,
            skill / "scripts" / filename,
        )
    (skill / "references").mkdir(parents=True, exist_ok=True)
    shutil.copyfile(
        REPO_ROOT / ".agents/skills/codebase-wiki/references/visualization-workflow.md",
        skill / "references/visualization-workflow.md",
    )
    shutil.copyfile(
        REPO_ROOT / ".agents/skills/codebase-wiki/assets/target-agents-block.md",
        skill / "assets/target-agents-block.md",
    )
    (skill / "assets/wiki-starter/overview.md").write_text("starter\n", encoding="utf-8")
    (skill / "vendor").mkdir(parents=True, exist_ok=True)
    shutil.copytree(
        REPO_ROOT / ".agents/skills/codebase-wiki/vendor/archify",
        skill / "vendor/archify",
    )
    shutil.copyfile(
        REPO_ROOT / ".agents/skills/codebase-wiki/vendor/archify-manifest.json",
        skill / "vendor/archify-manifest.json",
    )
    (root / "AGENTS.md").write_text("framework rules\n", encoding="utf-8")
    (root / "Codex.md").write_text("codex adapter\n", encoding="utf-8")
    (root / ".codex").mkdir(exist_ok=True)
    (root / ".codex/config.toml").write_text("[wiki_guard]\nmode = 'framework'\n", encoding="utf-8")
    (root / ".github/prompts").mkdir(parents=True, exist_ok=True)
    (root / ".github/instructions").mkdir(parents=True, exist_ok=True)
    (root / ".github/hooks").mkdir(parents=True, exist_ok=True)
    (root / ".github/copilot-instructions.md").write_text("copilot adapter\n", encoding="utf-8")
    (root / ".github/prompts/query-wiki.prompt.md").write_text("query\n", encoding="utf-8")
    shutil.copyfile(
        REPO_ROOT / ".github/prompts/visualize-wiki.prompt.md",
        root / ".github/prompts/visualize-wiki.prompt.md",
    )
    (root / ".github/instructions/wiki-pages.instructions.md").write_text("pages\n", encoding="utf-8")
    (root / ".github/hooks/config.toml").write_text("[wiki_guard]\nmode = 'framework'\n", encoding="utf-8")


def load_release():
    spec = importlib.util.spec_from_file_location("release_tool", RELEASE_PATH)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Unable to load release tool: {RELEASE_PATH}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def run_git(root: Path, *arguments: str) -> str:
    result = subprocess.run(
        ["git", "-C", str(root), *arguments],
        capture_output=True,
        check=True,
        text=True,
        encoding="utf-8",
    )
    return result.stdout.strip()


def init_git_repo(root: Path) -> str:
    run_git(root, "init", "--quiet")
    run_git(root, "config", "core.autocrlf", "false")
    run_git(root, "config", "user.name", "Release Test")
    run_git(root, "config", "user.email", "release-test@example.invalid")
    run_git(root, "add", "-A")
    run_git(root, "commit", "--quiet", "-m", "release candidate")
    return run_git(root, "rev-parse", "HEAD")


def valid_uat_manifest(candidate: str) -> dict:
    operations = {
        "Interactive Ingest": 3,
        "Batch Ingest": 3,
        "Lint": 3,
        "Code Archaeology": 3,
        "Read-only Query": 1,
    }
    cases = []
    for operation, count in operations.items():
        prefix = {
            "Interactive Ingest": "interactive",
            "Batch Ingest": "batch",
            "Lint": "lint",
            "Code Archaeology": "archaeology",
            "Read-only Query": "query",
        }[operation]
        for number in range(1, count + 1):
            case_id = f"{prefix}-{number}"
            cases.append(
                {
                    "id": case_id,
                    "operation": operation,
                    "passed": True,
                    "deterministic_evidence": {"file": case_id + "-deterministic.json", "sha256": "a" * 64},
                    "transcripts": [{"file": case_id + "-run.jsonl", "sha256": "b" * 64}],
                }
            )
    return {
        "schema": "CodeBaseWikiCodexUAT/v1",
        "candidate_commit": candidate,
        "codex_cli": "0.179.0",
        "model": "gpt-6.3-astra",
        "reasoning_effort": "max",
        "counts": {operation: {"passed": count, "required": count} for operation, count in operations.items()},
        "all_passed": True,
        "cases": cases,
    }


def commit_uat_record(
    root: Path,
    version: str,
    manifest: dict,
    *,
    pin_digest: bool = True,
    extra_change: bool = False,
    omit_manifest: bool = False,
) -> None:
    relative = f"docs/operations/releases/evidence/v{version}-codex-uat.json"
    evidence_path = root / relative
    evidence_bytes = json.dumps(manifest, ensure_ascii=False, indent=2).encode("utf-8") + b"\n"
    evidence_digest = hashlib.sha256(evidence_bytes).hexdigest()
    if omit_manifest:
        evidence_path.unlink(missing_ok=True)
        evidence_digest = "0" * 64
    else:
        evidence_path.parent.mkdir(parents=True, exist_ok=True)
        evidence_path.write_bytes(evidence_bytes)
    pinned_digest = evidence_digest if pin_digest else "0" * 64
    changelog = (
        "# Changelog\n\n## Unreleased\n\n## " + version + " - 2026-12-23\n\n"
        "- Codex CLI 0.179.0 host UAT passed: Interactive Ingest 3/3, Batch Ingest 3/3, "
        "Lint 3/3, Code Archaeology 3/3, and read-only Query 1/1. Evidence: "
        f"[UAT manifest]({relative}), SHA-256 `{pinned_digest}`.\n"
    )
    (root / "ChangeLog.md").write_text(changelog, encoding="utf-8", newline="\n")
    if extra_change:
        extra = root / "src/implementation.py"
        extra.parent.mkdir(parents=True, exist_ok=True)
        extra.write_text("changed after UAT\n", encoding="utf-8", newline="\n")
    run_git(root, "add", "-A")
    run_git(root, "commit", "--quiet", "-m", "record release UAT evidence")
    run_git(root, "tag", "-f", f"v{version}")


class CodexUatGateTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temporary = tempfile.TemporaryDirectory()
        self.root = Path(self.temporary.name) / "repo"
        self.root.mkdir()
        self.version = "1.2.3"
        (self.root / "VERSION").write_text(self.version + "\n", encoding="utf-8", newline="\n")
        source = self.root / "src/implementation.py"
        source.parent.mkdir(parents=True)
        source.write_text("candidate\n", encoding="utf-8", newline="\n")
        self.candidate = init_git_repo(self.root)
        self.manifest = valid_uat_manifest(self.candidate)
        commit_uat_record(self.root, self.version, self.manifest)
        self.release = load_release()

    def tearDown(self) -> None:
        self.temporary.cleanup()

    def record(self, manifest: dict, **kwargs) -> None:
        commit_uat_record(self.root, self.version, manifest, **kwargs)

    def test_valid_manifest_is_bound_to_tag_version_and_committed_digest(self) -> None:
        result = self.release.validate_codex_uat_evidence(self.version, self.root)
        self.assertEqual(result["candidate_commit"], self.candidate)
        self.assertEqual(result["evidence"], "docs/operations/releases/evidence/v1.2.3-codex-uat.json")
        self.assertEqual(len(result["sha256"]), 64)
        run_git(self.root, "tag", "-d", f"v{self.version}")
        self.assertEqual(
            self.release.validate_codex_uat_evidence(self.version, self.root)["candidate_commit"], self.candidate
        )

    def test_missing_manifest_blocks_release(self) -> None:
        self.record(self.manifest, omit_manifest=True)
        with self.assertRaisesRegex(self.release.ReleaseError, "Codex UAT manifest"):
            self.release.validate_codex_uat_evidence(self.version, self.root)

    def test_schema_counts_cases_and_evidence_references_are_required(self) -> None:
        invalid_manifests = []
        wrong_schema = copy.deepcopy(self.manifest)
        wrong_schema["schema"] = "CodeBaseWikiCodexUAT/v0"
        invalid_manifests.append((wrong_schema, "must use"))
        no_model = copy.deepcopy(self.manifest)
        no_model["model"] = ""
        invalid_manifests.append((no_model, "missing model"))
        not_all_passed = copy.deepcopy(self.manifest)
        not_all_passed["all_passed"] = False
        invalid_manifests.append((not_all_passed, "did not pass"))
        incomplete = copy.deepcopy(self.manifest)
        incomplete["counts"]["Lint"]["passed"] = 2
        invalid_manifests.append((incomplete, "Lint 3/3"))
        missing_case = copy.deepcopy(self.manifest)
        missing_case["cases"].pop()
        invalid_manifests.append((missing_case, "exactly 13"))
        failed_case = copy.deepcopy(self.manifest)
        failed_case["cases"][0]["passed"] = False
        invalid_manifests.append((failed_case, "failed case"))
        duplicate_case = copy.deepcopy(self.manifest)
        duplicate_case["cases"][1]["id"] = duplicate_case["cases"][0]["id"]
        invalid_manifests.append((duplicate_case, "unique"))
        missing_hash = copy.deepcopy(self.manifest)
        missing_hash["cases"][0]["transcripts"][0]["sha256"] = "bad"
        invalid_manifests.append((missing_hash, "transcript evidence"))

        for manifest, message in invalid_manifests:
            with self.subTest(message=message):
                self.record(manifest)
                with self.assertRaisesRegex(self.release.ReleaseError, message):
                    self.release.validate_codex_uat_evidence(self.version, self.root)

    def test_candidate_must_be_a_full_ancestor_and_match_release_version(self) -> None:
        invalid_sha = copy.deepcopy(self.manifest)
        invalid_sha["candidate_commit"] = "b" * 40
        self.record(invalid_sha)
        with self.assertRaisesRegex(self.release.ReleaseError, "not an ancestor"):
            self.release.validate_codex_uat_evidence(self.version, self.root)

        base_branch = run_git(self.root, "branch", "--show-current")
        run_git(self.root, "checkout", "--quiet", "-b", "unrelated")
        run_git(self.root, "commit", "--quiet", "--allow-empty", "-m", "unrelated source")
        unrelated_sha = run_git(self.root, "rev-parse", "HEAD")
        run_git(self.root, "checkout", "--quiet", base_branch)
        invalid_ancestor = copy.deepcopy(self.manifest)
        invalid_ancestor["candidate_commit"] = unrelated_sha
        self.record(invalid_ancestor)
        with self.assertRaisesRegex(self.release.ReleaseError, "not an ancestor"):
            self.release.validate_codex_uat_evidence(self.version, self.root)

    def test_candidate_to_release_diff_is_limited_to_evidence_and_changelog(self) -> None:
        self.record(self.manifest, extra_change=True)
        with self.assertRaisesRegex(self.release.ReleaseError, "only the versioned UAT manifest and ChangeLog"):
            self.release.validate_codex_uat_evidence(self.version, self.root)

    def test_release_target_version_must_match_the_uat_candidate(self) -> None:
        (self.root / "VERSION").write_text("1.2.4\n", encoding="utf-8", newline="\n")
        run_git(self.root, "add", "VERSION")
        run_git(self.root, "commit", "--quiet", "-m", "change release version after UAT")
        run_git(self.root, "tag", "-f", f"v{self.version}")
        with self.assertRaisesRegex(self.release.ReleaseError, "VERSION must match"):
            self.release.validate_codex_uat_evidence(self.version, self.root)

    def test_release_validation_requires_the_tag_checkout_and_clean_worktree(self) -> None:
        run_git(self.root, "commit", "--quiet", "--allow-empty", "-m", "move past release tag")
        with self.assertRaisesRegex(self.release.ReleaseError, "does not match the release tag target"):
            self.release.validate_codex_uat_evidence(self.version, self.root)
        run_git(self.root, "tag", "-f", f"v{self.version}")
        (self.root / "local-change.txt").write_text("uncommitted\n", encoding="utf-8", newline="\n")
        with self.assertRaisesRegex(self.release.ReleaseError, "requires a clean Git worktree"):
            self.release.validate_codex_uat_evidence(self.version, self.root)

    def test_changelog_must_pin_committed_manifest_digest(self) -> None:
        self.record(self.manifest, pin_digest=False)
        with self.assertRaisesRegex(self.release.ReleaseError, "SHA-256 does not match"):
            self.release.validate_codex_uat_evidence(self.version, self.root)


class ReleaseTests(unittest.TestCase):
    def test_zip_bytes_have_portable_fixed_metadata(self) -> None:
        release = load_release()
        with tempfile.TemporaryDirectory() as directory:
            first, second = Path(directory) / "first.zip", Path(directory) / "second.zip"
            entries = [("example.py", b"print('example')\n")]
            release._write_zip(first, entries, "0.5.0", "codex")
            release._write_zip(second, entries, "0.5.0", "codex")
            self.assertEqual(first.read_bytes(), second.read_bytes())
            with zipfile.ZipFile(first) as archive:
                info = archive.infolist()[0]
                self.assertEqual(info.create_system, 3)
                self.assertEqual(info.compress_type, zipfile.ZIP_STORED)
                self.assertEqual(info.date_time, (1980, 1, 1, 0, 0, 0))
                self.assertEqual(info.external_attr >> 16, 0o100644)

    def test_release_cli_validate_and_build_contract(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory) / "source"
            output = Path(directory) / "dist"
            (root / "docs/history").mkdir(parents=True)
            (root / "VERSION").write_text("0.2.0\n", encoding="utf-8")
            (root / "LICENSE").write_text("Test fixture license\n", encoding="utf-8")
            (root / "README.md").write_text("Fixture\n", encoding="utf-8")
            (root / "docs/history/llm-wiki.md").write_text(
                "https://gist.github.com/karpathy/442a6bf555914893e9891c11519de94f\n",
                encoding="utf-8",
            )
            add_bundled_tgrep(root)
            add_release_package_surfaces(root)
            cli_path = root / "tools/release.py"
            cli_path.parent.mkdir(parents=True)
            cli_path.write_text(RELEASE_PATH.read_text(encoding="utf-8"), encoding="utf-8")
            candidate = init_git_repo(root)
            commit_uat_record(root, "0.2.0", valid_uat_manifest(candidate))

            validated = subprocess.run(
                [
                    sys.executable,
                    str(cli_path),
                    "validate",
                    "--tag",
                    "v0.2.0",
                    "--format",
                    "json",
                ],
                cwd=root,
                capture_output=True,
                text=True,
                encoding="utf-8",
                check=False,
            )
            self.assertEqual(validated.returncode, 0, validated.stderr)
            validated_payload = json.loads(validated.stdout)
            self.assertEqual(validated_payload["tag"], "v0.2.0")
            self.assertEqual(validated_payload["codex_uat"]["candidate_commit"], candidate)

            built = subprocess.run(
                [
                    sys.executable,
                    str(cli_path),
                    "build",
                    "--output",
                    str(output),
                    "--repository",
                    "owner/example",
                    "--format",
                    "json",
                ],
                cwd=root,
                capture_output=True,
                text=True,
                encoding="utf-8",
                check=False,
            )
            self.assertEqual(built.returncode, 0, built.stderr)
            payload = json.loads(built.stdout)
            self.assertEqual(payload["tag"], "v0.2.0")
            self.assertEqual(payload["bundled_tools"][0]["tool"], "tgrep")
            self.assertEqual(payload["bundled_tools"][0]["sha256"], TGREP_SHA256)
            self.assertEqual(
                set(payload["files"]),
                {
                    "codebase-llm-wiki-codex.zip",
                    "codebase-llm-wiki-copilot.zip",
                    "update-manifest.json",
                    "SHA256SUMS",
                },
            )
            self.assertTrue((output / "SHA256SUMS").is_file())

            invalid_tag = subprocess.run(
                [
                    sys.executable,
                    str(cli_path),
                    "validate",
                    "--tag",
                    "v0.1.0",
                ],
                cwd=root,
                capture_output=True,
                text=True,
                encoding="utf-8",
                check=False,
            )
            self.assertEqual(invalid_tag.returncode, 2)
            self.assertIn("release validation failed", invalid_tag.stdout)

    def test_release_guide_names_the_exact_release_assets(self) -> None:
        guide = (REPO_ROOT / "docs" / "operations" / "releases" / "README.md").read_text(
            encoding="utf-8"
        )
        for required in (
            "python tools/release.py validate --tag",
            "python tools/release.py build --output dist",
            "gh release create",
            "dist/codebase-llm-wiki-codex.zip",
            "dist/codebase-llm-wiki-copilot.zip",
            "dist/update-manifest.json",
            "dist/SHA256SUMS",
            "bundled_tools",
            ".tgrep/",
            "--verify-tag",
            "--generate-notes",
        ):
            with self.subTest(required=required):
                self.assertIn(required, guide)

    def test_version_is_stable_semver_and_tag_matches(self) -> None:
        release = load_release()
        version = (REPO_ROOT / "VERSION").read_text(encoding="utf-8").strip()
        self.assertEqual(release.read_version(REPO_ROOT), version)
        self.assertEqual(release.validate_tag("v" + version, REPO_ROOT), version)
        self.assertEqual(release.repository_name(REPO_ROOT, "owner/example.git"), "owner/example")
        with self.assertRaises(release.ReleaseError):
            release.validate_tag("0.2.0", REPO_ROOT)
        with self.assertRaises(release.ReleaseError):
            release.validate_version("0.1.0-rc.1")
        for invalid in ("owner/name?query", "owner/../name", "owner/name/extra"):
            with self.subTest(invalid=invalid), self.assertRaises(release.ReleaseError):
                release.repository_name(REPO_ROOT, invalid)

    def test_build_creates_manifest_archives_and_checksums(self) -> None:
        release = load_release()
        with tempfile.TemporaryDirectory() as directory:
            temporary = Path(directory)
            source_root = temporary / "source"
            output = temporary / "output"
            (source_root / "tools").mkdir(parents=True)
            (source_root / "docs/history").mkdir(parents=True)
            (source_root / "VERSION").write_text("0.2.0\n", encoding="utf-8")
            (source_root / "LICENSE").write_text("Test fixture license\n", encoding="utf-8")
            (source_root / "README.md").write_text("Fixture\n", encoding="utf-8")
            (source_root / "tools/release.py").write_text("# fixture\n", encoding="utf-8")
            (source_root / "docs/history/llm-wiki.md").write_text(
                "https://gist.github.com/karpathy/442a6bf555914893e9891c11519de94f\n",
                encoding="utf-8",
            )
            add_bundled_tgrep(source_root)
            add_release_package_surfaces(source_root)
            (source_root / ".agents/skills/codebase-wiki/VERSION").write_bytes(b"0.0.1\n")
            with mock.patch.object(release, "sha256", wraps=release.sha256) as hash_file:
                payload = release.build_release(
                    output,
                    root=source_root,
                    repository="owner/example",
                )

            self.assertEqual(payload["version"], "0.2.0")
            self.assertEqual(payload["tag"], "v0.2.0")
            manifest = json.loads((output / "update-manifest.json").read_text(encoding="utf-8"))
            self.assertEqual(
                set(manifest),
                {
                    "schema_version",
                    "product",
                    "version",
                    "tag",
                    "channel",
                    "installer_contract_version",
                    "release_url",
                    "assets",
                    "bundled_tools",
                },
            )
            self.assertEqual(manifest["schema_version"], 2)
            self.assertEqual(manifest["installer_contract_version"], 9)
            self.assertEqual(manifest["release_url"], "https://github.com/owner/example/releases/tag/v0.2.0")
            self.assertEqual(
                manifest["bundled_tools"],
                [
                    {
                        "tool": "tgrep",
                        "version": "1.0.5",
                        "platform": "windows-x86_64",
                        "path": ".agents/skills/codebase-wiki/bin/windows-x64/tgrep.exe",
                        "sha256": TGREP_SHA256,
                        "source_url": "https://github.com/microsoft/tgrep/releases/tag/v1.0.5",
                    },
                    {
                        "tool": "archify",
                        "version": "3.2.0",
                        "platform": "node.js-cross-platform",
                        "path": ".agents/skills/codebase-wiki/vendor/archify/bin/archify.mjs",
                        "sha256": json.loads((source_root / ".agents/skills/codebase-wiki/vendor/archify-manifest.json").read_text(encoding="utf-8"))["files"][".agents/skills/codebase-wiki/vendor/archify/bin/archify.mjs"],
                        "source_url": "https://github.com/tt-a1i/archify/releases/tag/v3.2.0",
                        "source_commit": "208acba8d412335185b2056fedf54b3405df43fb",
                        "archive_sha256": ARCHIFY_ARCHIVE_SHA256,
                        "manifest_path": ".agents/skills/codebase-wiki/vendor/archify-manifest.json",
                        "manifest_sha256": ARCHIFY_MANIFEST_SHA256,
                        "license": "MIT",
                        "node_requirement": ">=18",
                        "file_count": 200,
                    },
                ],
            )
            self.assertEqual(
                [(asset["surface"], asset["name"]) for asset in manifest["assets"]],
                [
                    ("codex", "codebase-llm-wiki-codex.zip"),
                    ("copilot", "codebase-llm-wiki-copilot.zip"),
                ],
            )

            checksum_lines = (output / "SHA256SUMS").read_text(encoding="utf-8").splitlines()
            self.assertEqual(len(checksum_lines), 3)
            for index, asset in enumerate(manifest["assets"]):
                asset_path = output / asset["name"]
                self.assertTrue(asset_path.is_file())
                matching_hash_calls = [
                    call
                    for call in hash_file.call_args_list
                    if Path(call.args[0]).resolve() == asset_path.resolve()
                ]
                self.assertEqual(1, len(matching_hash_calls))
                self.assertEqual(asset["sha256"], release.sha256(asset_path))
                self.assertEqual(f"{asset['sha256']}  {asset['name']}", checksum_lines[index])
                self.assertIn(
                    "https://github.com/owner/example/releases/download/v0.2.0/",
                    asset["download_url"],
                )
            self.assertEqual(f"{release.sha256(output / 'update-manifest.json')}  update-manifest.json",
                             checksum_lines[2])

            zip_names_by_surface = {
                surface: zipfile.ZipFile(output / f"codebase-llm-wiki-{surface}.zip").namelist()
                for surface in ("codex", "copilot")
            }
            for surface, names in zip_names_by_surface.items():
                self.assertTrue(any(name.endswith(f"codebase-llm-wiki-{surface}-0.2.0/README.md") for name in names))
                self.assertTrue(any(name.endswith("/AGENTS.md") for name in names))
                prefix = f"codebase-llm-wiki-{surface}-{manifest['version']}/"
                with zipfile.ZipFile(output / f"codebase-llm-wiki-{surface}.zip") as archive:
                    for filepath in ("VERSION", ".agents/skills/codebase-wiki/VERSION"):
                        self.assertEqual(1, names.count(prefix + filepath))
                        self.assertEqual(manifest["version"], archive.read(prefix + filepath).decode().strip())
                self.assertFalse(any("/docs/" in name for name in names))
                self.assertFalse(any("/tests/" in name for name in names))
                self.assertFalse(any("/wiki/" in name for name in names))
                self.assertFalse(any("/.git/" in name for name in names))
                self.assertFalse(any("/__pycache__/" in name for name in names))
                self.assertFalse(any("/logs/" in name for name in names))
                if surface == "codex":
                    self.assertTrue(any(name.endswith("/Codex.md") for name in names))
                    self.assertTrue(any("/.codex/" in name for name in names))
                    self.assertFalse(any("/.github/" in name for name in names))
                else:
                    self.assertTrue(any(name.endswith("/.github/copilot-instructions.md") for name in names))
                    self.assertTrue(any("/.github/prompts/" in name for name in names))
                    self.assertFalse(any("/.codex/" in name for name in names))
                self.assertTrue(
                    any(
                        name.endswith(
                            "/.agents/skills/codebase-wiki/bin/windows-x64/tgrep.exe"
                        )
                        for name in names
                    )
                )
                self.assertTrue(
                    any(
                        name.endswith(
                            "/.agents/skills/codebase-wiki/bin/windows-x64/LICENSE.txt"
                        )
                        for name in names
                    )
                )
                self.assertTrue(any(name.endswith("/vendor/archify/bin/archify.mjs") for name in names))
                self.assertTrue(any(name.endswith("/vendor/archify-manifest.json") for name in names))

    def test_public_release_readiness_passes_with_the_selected_license(self) -> None:
        release = load_release()
        release.validate_release_readiness(REPO_ROOT)

    def test_surface_archives_install_and_reject_the_wrong_surface_before_writes(self) -> None:
        release = load_release()
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory) / "source"
            output = Path(directory) / "dist"
            (root / "docs/history").mkdir(parents=True)
            (root / "VERSION").write_text("0.2.0\n", encoding="utf-8")
            (root / "LICENSE").write_text("Test fixture license\n", encoding="utf-8")
            (root / "docs/history/llm-wiki.md").write_text(
                "https://gist.github.com/karpathy/442a6bf555914893e9891c11519de94f\n",
                encoding="utf-8",
            )
            add_bundled_tgrep(root)
            add_release_package_surfaces(root)
            release.build_release(output, root=root, repository="owner/example")

            with tempfile.TemporaryDirectory() as extracted_directory:
                extracted = Path(extracted_directory)
                with zipfile.ZipFile(output / "codebase-llm-wiki-codex.zip") as archive:
                    archive.extractall(extracted)
                package_root = extracted / "codebase-llm-wiki-codex-0.2.0"
                installer = package_root / ".agents/skills/codebase-wiki/scripts/install-framework.py"
                target = Path(directory) / "target"
                target.mkdir()

                preview = subprocess.run(
                    [
                        sys.executable,
                        str(installer),
                        "install",
                        "--target",
                        str(target),
                        "--surface",
                        "codex",
                        "--format",
                        "json",
                    ],
                    capture_output=True,
                    text=True,
                    encoding="utf-8",
                    check=False,
                )
                self.assertEqual(preview.returncode, 0, preview.stdout + preview.stderr)
                self.assertEqual(list(target.iterdir()), [])

                applied = subprocess.run(
                    [
                        sys.executable,
                        str(installer),
                        "install",
                        "--target",
                        str(target),
                        "--surface",
                        "codex",
                        "--apply",
                        "--format",
                        "json",
                    ],
                    capture_output=True,
                    text=True,
                    encoding="utf-8",
                    check=False,
                )
                self.assertEqual(applied.returncode, 0, applied.stdout + applied.stderr)
                self.assertEqual("0.2.0", (target / ".agents/skills/codebase-wiki/VERSION").read_text().strip())
                local_note = target / "wiki/local-note.md"
                local_note.write_text("keep me\n", encoding="utf-8")
                upgraded = subprocess.run(
                    [
                        sys.executable,
                        str(installer),
                        "upgrade",
                        "--target",
                        str(target),
                        "--surface",
                        "codex",
                        "--apply",
                        "--format",
                        "json",
                    ],
                    capture_output=True,
                    text=True,
                    encoding="utf-8",
                    check=False,
                )
                self.assertEqual(upgraded.returncode, 0, upgraded.stdout + upgraded.stderr)
                self.assertEqual(local_note.read_text(encoding="utf-8"), "keep me\n")

                wrong_surface_target = Path(directory) / "wrong-surface-target"
                wrong_surface_target.mkdir()
                wrong = subprocess.run(
                    [
                        sys.executable,
                        str(installer),
                        "install",
                        "--target",
                        str(wrong_surface_target),
                        "--surface",
                        "copilot",
                        "--apply",
                        "--format",
                        "json",
                    ],
                    capture_output=True,
                    text=True,
                    encoding="utf-8",
                    check=False,
                )
                self.assertEqual(wrong.returncode, 2)
                self.assertEqual(list(wrong_surface_target.iterdir()), [])

                copilot_extracted = Path(extracted_directory) / "copilot"
                copilot_extracted.mkdir()
                with zipfile.ZipFile(output / "codebase-llm-wiki-copilot.zip") as archive:
                    archive.extractall(copilot_extracted)
                copilot_root = copilot_extracted / "codebase-llm-wiki-copilot-0.2.0"
                copilot_installer = copilot_root / ".agents/skills/codebase-wiki/scripts/install-framework.py"
                copilot_target = Path(directory) / "copilot-target"
                copilot_target.mkdir()
                for action, apply_flag in (("install", False), ("install", True), ("upgrade", True)):
                    arguments = [
                        sys.executable,
                        str(copilot_installer),
                        action,
                        "--target",
                        str(copilot_target),
                        "--surface",
                        "copilot",
                    ]
                    if apply_flag:
                        arguments.append("--apply")
                    arguments.append("--format")
                    arguments.append("json")
                    result = subprocess.run(
                        arguments,
                        capture_output=True,
                        text=True,
                        encoding="utf-8",
                        check=False,
                    )
                    self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
                self.assertTrue((copilot_target / ".github/copilot-instructions.md").exists())

    def test_release_rejects_bundled_tgrep_metadata_or_hash_drift(self) -> None:
        release = load_release()
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            add_bundled_tgrep(root)
            manifest_path = root / ".agents/skills/codebase-wiki/bin/tgrep-manifest.json"
            metadata = json.loads(manifest_path.read_text(encoding="utf-8"))

            metadata["version"] = "1.0.4"
            manifest_path.write_text(json.dumps(metadata), encoding="utf-8")
            with self.assertRaisesRegex(release.ReleaseError, "manifest mismatch for version"):
                release.bundled_tool_metadata(root)

            metadata["version"] = "1.0.5"
            manifest_path.write_text(json.dumps(metadata), encoding="utf-8")
            binary = root / ".agents/skills/codebase-wiki/bin/windows-x64/tgrep.exe"
            binary.write_bytes(binary.read_bytes() + b"drift")
            with self.assertRaisesRegex(release.ReleaseError, "SHA-256 mismatch"):
                release.bundled_tool_metadata(root)

    def test_release_rejects_missing_mispointed_or_modified_tgrep_license(self) -> None:
        release = load_release()
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            add_bundled_tgrep(root)
            license_path = root / ".agents/skills/codebase-wiki/bin/windows-x64/LICENSE.txt"
            license_path.unlink()
            with self.assertRaisesRegex(release.ReleaseError, "missing bundled tgrep license"):
                release.bundled_tool_metadata(root)

            add_bundled_tgrep(root)
            manifest_path = root / ".agents/skills/codebase-wiki/bin/tgrep-manifest.json"
            metadata = json.loads(manifest_path.read_text(encoding="utf-8"))
            metadata["license_file"] = "../LICENSE.txt"
            manifest_path.write_text(json.dumps(metadata), encoding="utf-8")
            with self.assertRaisesRegex(release.ReleaseError, "manifest mismatch for license_file"):
                release.bundled_tool_metadata(root)

            metadata["license_file"] = "bin/windows-x64/LICENSE.txt"
            manifest_path.write_text(json.dumps(metadata), encoding="utf-8")
            license_path.write_text("tampered license\n", encoding="utf-8")
            with self.assertRaisesRegex(release.ReleaseError, "tgrep license SHA-256 mismatch"):
                release.bundled_tool_metadata(root)

    def test_release_cli_rejects_invalid_utf8_history_without_traceback(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory) / "source"
            (root / "docs/history").mkdir(parents=True)
            (root / "VERSION").write_text("0.2.0\n", encoding="utf-8")
            (root / "LICENSE").write_text("Test fixture license\n", encoding="utf-8")
            (root / "docs/history/llm-wiki.md").write_bytes(b"\xff\xfe invalid utf-8")
            cli_path = root / "tools/release.py"
            cli_path.parent.mkdir(parents=True)
            cli_path.write_text(RELEASE_PATH.read_text(encoding="utf-8"), encoding="utf-8")

            result = subprocess.run(
                [sys.executable, str(cli_path), "validate", "--tag", "v0.2.0"],
                cwd=root,
                capture_output=True,
                text=True,
                encoding="utf-8",
                check=False,
            )

            self.assertEqual(result.returncode, 2)
            self.assertIn("release validation failed", result.stdout)
            self.assertNotIn("Traceback", result.stdout + result.stderr)

    def test_release_files_exclude_local_notebooklm_exports(self) -> None:
        release = load_release()
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "VERSION").write_text("0.1.0\n", encoding="utf-8")
            (root / ".notebooklm/sources").mkdir(parents=True)
            (root / ".notebooklm/sources/private.md").write_text(
                "private\n", encoding="utf-8"
            )
            (root / ".codex-hook-logs").mkdir()
            (root / ".codex-hook-logs/audit.jsonl").write_text(
                "private audit\n", encoding="utf-8"
            )
            (root / ".github-hook-logs").mkdir()
            (root / ".github-hook-logs/audit.jsonl").write_text(
                "private audit\n", encoding="utf-8"
            )
            (root / ".tgrep/index/state.bin").parent.mkdir(parents=True)
            (root / ".tgrep/index/state.bin").write_bytes(b"generated index\n")
            (root / "..notebooklm.notebooklm-transaction.json").write_text(
                "crash journal\n", encoding="utf-8"
            )
            (root / "..notebooklm.notebooklm-transaction.lock").write_bytes(b"\0")
            (root / ".target.codebase-wiki-install-transaction.json").write_text(
                "crash journal\n", encoding="utf-8"
            )
            (root / ".target.codebase-wiki-install-transaction.lock").write_bytes(b"\0")
            (root / ".target.codebase-wiki-install-transaction.json.tmp-crashed").write_text(
                "partial\n", encoding="utf-8"
            )
            for name in (
                "codebase-wiki-stage-crashed",
                "codebase-wiki-backup-crashed",
                "pack.staging-crashed",
                "pack.backup-crashed",
            ):
                (root / name).mkdir()
                (root / name / "private.md").write_text("private\n", encoding="utf-8")
            for name in (".mypy_cache", ".ruff_cache"):
                (root / name).mkdir()
                (root / name / "cache.json").write_text("generated\n", encoding="utf-8")
            (root / "README.md").write_text("readme\n", encoding="utf-8")
            files = release.release_files(root)
            self.assertEqual(
                [path.relative_to(root.resolve()).as_posix() for path in files],
                ["README.md", "VERSION"],
            )

    def test_release_builder_excludes_sensitive_paths_and_nested_output(self) -> None:
        release = load_release()
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            output = root / "artifacts"
            (root / "docs/history").mkdir(parents=True)
            (root / "VERSION").write_text("0.2.0\n", encoding="utf-8")
            (root / "LICENSE").write_text("Test fixture license\n", encoding="utf-8")
            (root / "README.md").write_text("Fixture\n", encoding="utf-8")
            (root / "docs/history/llm-wiki.md").write_text(
                "https://gist.github.com/karpathy/442a6bf555914893e9891c11519de94f\n",
                encoding="utf-8",
            )
            add_bundled_tgrep(root)
            add_release_package_surfaces(root)
            (root / ".env").write_text("TOKEN=private\n", encoding="utf-8")
            (root / "secrets").mkdir()
            (root / "secrets/runtime.toml").write_text("token='private'\n", encoding="utf-8")
            (root / "private.pem").write_text("private key\n", encoding="utf-8")
            output.mkdir()
            (output / "old.txt").write_text("old artifact\n", encoding="utf-8")

            payload = release.build_release(output, root=root, repository="owner/example")
            self.assertTrue(payload["manifest"])
            names_by_surface = {
                surface: zipfile.ZipFile(output / f"codebase-llm-wiki-{surface}.zip").namelist()
                for surface in ("codex", "copilot")
            }
            for names in names_by_surface.values():
                self.assertFalse(any(name.endswith("/.env") for name in names))
                self.assertFalse(any("/secrets/" in name for name in names))
                self.assertFalse(any(name.endswith("/private.pem") for name in names))
                self.assertFalse(any("/artifacts/" in name for name in names))
                self.assertTrue(
                    any(
                        name.endswith(
                            "/.agents/skills/codebase-wiki/bin/windows-x64/tgrep.exe"
                        )
                        for name in names
                    )
                )

            release.build_release(output, root=root, repository="owner/example")
            for surface, names in names_by_surface.items():
                names_after_repeat = zipfile.ZipFile(
                    output / f"codebase-llm-wiki-{surface}.zip"
                ).namelist()
                self.assertEqual(names, names_after_repeat)

    def test_release_builder_rejects_symlinked_output_without_overwriting_victim(self) -> None:
        release = load_release()
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            output = root / "artifacts"
            victim = root / "victim.txt"
            (root / "docs/history").mkdir(parents=True)
            (root / "VERSION").write_text("0.2.0\n", encoding="utf-8")
            (root / "LICENSE").write_text("Test fixture license\n", encoding="utf-8")
            (root / "docs/history/llm-wiki.md").write_text(
                "https://gist.github.com/karpathy/442a6bf555914893e9891c11519de94f\n",
                encoding="utf-8",
            )
            output.mkdir()
            victim.write_text("must survive\n", encoding="utf-8")
            try:
                os.symlink(victim, output / "codebase-llm-wiki-codex.zip")
            except (OSError, NotImplementedError) as exc:
                self.skipTest(f"symlink creation unavailable: {exc}")

            with self.assertRaisesRegex(release.ReleaseError, "symlink"):
                release.build_release(output, root=root, repository="owner/example")

            self.assertEqual(victim.read_text(encoding="utf-8"), "must survive\n")

    def test_release_files_reject_symlink_sources(self) -> None:
        release = load_release()
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            outside = root / "outside.txt"
            outside.write_text("not a release source\n", encoding="utf-8")
            link = root / "README.md"
            try:
                os.symlink(outside, link)
            except (OSError, NotImplementedError) as exc:
                self.skipTest(f"symlink creation unavailable: {exc}")

            with self.assertRaisesRegex(release.ReleaseError, "symlink"):
                release.release_files(root)

    def test_release_files_reject_directory_reparse_sources(self) -> None:
        release = load_release()
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            outside = root / "outside"
            outside.mkdir()
            (outside / "private.txt").write_text("not a release source\n", encoding="utf-8")
            try:
                create_directory_reparse_point(root / "linked", outside)
            except (OSError, NotImplementedError) as exc:
                self.skipTest(f"directory reparse point unavailable: {exc}")

            with self.assertRaisesRegex(release.ReleaseError, "reparse point"):
                release.release_files(root)


if __name__ == "__main__":
    unittest.main()
