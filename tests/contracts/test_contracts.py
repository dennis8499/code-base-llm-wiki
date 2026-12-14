from __future__ import annotations

import json
import re
import shutil
import subprocess
import sys
import tempfile
import tomllib
import unittest
from pathlib import Path


REPO_ROOT = Path(__file__).parents[2]


class ContractTests(unittest.TestCase):
    def test_primary_skill_does_not_implicitly_invoke_optional_output_style(self) -> None:
        skill = (REPO_ROOT / ".agents/skills/codebase-wiki/SKILL.md").read_text(encoding="utf-8")
        self.assertNotIn("$output-style", skill)
        self.assertNotIn("output-style/SKILL.md", skill)

    def test_capability_manifest_declares_installer_contract_v9(self) -> None:
        manifest = json.loads(
            (REPO_ROOT / ".agents" / "skills" / "codebase-wiki" / "capabilities.json").read_text(
                encoding="utf-8"
            )
        )

        self.assertEqual(manifest["contract_version"], 9)
        self.assertEqual(manifest["guard_modes"]["default"], "wiki-only")
        self.assertEqual(manifest["guard_modes"]["installed"], ["wiki-only", "coexist"])
        self.assertEqual(manifest["surfaces"], ["copilot", "codex"])
        self.assertIn("query", manifest["intents"])
        self.assertFalse(manifest["intents"]["query"]["writes_by_default"])
        self.assertEqual(manifest["intents"]["query"]["authorization_policy"], "read_only")
        self.assertNotIn("guide", manifest["intents"])
        self.assertNotIn("delegation", manifest["intents"])
        self.assertEqual(set(manifest["intents"]), {
            "install", "ingest", "query", "lint", "functional_exploration",
            "code_audit", "archaeology", "adr", "synthesis", "visualize",
        })
        self.assertEqual(len(manifest["intent_groups"]), 10)
        self.assertEqual(manifest["intents"]["visualize"]["authorization_policy"], "explicit_request")
        self.assertEqual(manifest["intents"]["visualize"]["publish_gates"], ["validate", "deliver", "check", "browser-check"])
        grouped = [
            operation
            for operations in manifest["intent_groups"].values()
            for operation in operations
        ]
        self.assertEqual(len(grouped), len(set(grouped)))
        self.assertEqual(set(grouped), set(manifest["intents"]))
        for operation in (
            "adr",
            "synthesis",
            "code_audit",
        ):
            self.assertTrue(manifest["intents"][operation]["writes_by_default"])
            self.assertFalse(manifest["intents"][operation]["requires_confirmation"])
            self.assertEqual(
                manifest["intents"][operation]["authorization_policy"],
                "explicit_request",
            )
        for surface in manifest["entrypoints"].values():
            self.assertNotIn("guide", surface)
            self.assertNotIn("delegation", surface)
        self.assertEqual(set(manifest["cli"]), {"install", "upgrade"})
        self.assertIn("install-framework.py install", manifest["cli"]["install"])
        self.assertIn("install-framework.py upgrade", manifest["cli"]["upgrade"])
        tgrep = manifest["integrations"]["source_discovery"]
        self.assertEqual(tgrep["provider"], "tgrep")
        self.assertEqual(tgrep["version"], "1.0.5")
        self.assertEqual(tgrep["license"], "MIT")
        self.assertEqual(
            tgrep["license_file"],
            ".agents/skills/codebase-wiki/bin/windows-x64/LICENSE.txt",
        )
        self.assertEqual(tgrep["platforms"], ["windows-x86_64"])
        self.assertEqual(tgrep["operations"], ["ingest", "archaeology"])
        self.assertFalse(tgrep["query_enabled"])
        self.assertFalse(tgrep["auto_index"])
        self.assertFalse(tgrep["auto_serve"])
        self.assertEqual(tgrep["exit_codes"], {"match": 0, "no_match": 1, "error": 2})
        self.assertEqual(
            tgrep["sha256"],
            "9b90e4446e2cbf05e1da086547501e35d7b32f0f6d5f687548cf270b07fbd9d7",
        )

    def test_current_public_docs_declare_installer_contract_v9(self) -> None:
        expected_claims = {
            "README.md": "[capabilities.json](.agents/skills/codebase-wiki/capabilities.json)",
            "docs/operations/releases/README.md": "`contract_version: 9` 則是獨立的",
            "wiki/guides/release-and-update.md": (
                "`contract_version: 9` 是 installer/capability contract"
            ),
            "wiki/modules/installer-and-upgrade.md": "JSON contract version 為 9",
        }

        for relative, expected in expected_claims.items():
            with self.subTest(path=relative):
                content = (REPO_ROOT / relative).read_text(encoding="utf-8")
                self.assertIn(expected, content)

    def test_public_docs_declare_tgrep_surface_and_boundaries(self) -> None:
        expected_claims = {
            "README.md": (
                "tests/tgrep/",
                "Windows x64 tgrep 只供 Ingest／Archaeology 來源探索",
            ),
            "docs/README.md": ("sample、tgrep 與 Wiki tests",),
            "tests/README.md": (
                "`tgrep/`",
                "pinned Windows x64 tgrep wrapper",
            ),
            "docs/product/workflows/README.md": (
                "Query 不使用 tgrep",
            ),
            "docs/operations/validation/README.md": (
                "tests/tgrep/test_tgrep_search.py",
                "五項 active agent runtime 情境",
            ),
        }

        for relative, claims in expected_claims.items():
            content = (REPO_ROOT / relative).read_text(encoding="utf-8")
            for claim in claims:
                with self.subTest(path=relative, claim=claim):
                    self.assertIn(claim, content)

    def test_high_frequency_instruction_budgets(self) -> None:
        budgets = {
            "AGENTS.md": 100,
            ".agents/skills/codebase-wiki/SKILL.md": 140,
            ".github/copilot-instructions.md": 80,
            ".github/instructions/wiki-pages.instructions.md": 60,
        }
        for relative, maximum in budgets.items():
            with self.subTest(relative=relative):
                lines = (REPO_ROOT / relative).read_text(encoding="utf-8").splitlines()
                self.assertLessEqual(len(lines), maximum)

    def test_live_database_query_capability_is_removed(self) -> None:
        removed_reference = (
            REPO_ROOT
            / ".agents"
            / "skills"
            / "codebase-wiki"
            / "references"
            / "mssql-evidence-rules.md"
        )
        self.assertFalse(removed_reference.exists())

        active_surfaces = (
            ".agents/skills/codebase-wiki/SKILL.md",
            ".agents/skills/codebase-wiki/references/intent-routing.md",
            ".agents/skills/codebase-wiki/references/query-workflow.md",
            ".agents/skills/codebase-wiki/references/synthesis-workflow.md",
            ".github/prompts/query-wiki.prompt.md",
            "AGENTS.md",
            "Codex.md",
            "README.md",
            "docs/product/architecture/README.md",
            "docs/operations/validation/README.md",
            "docs/product/workflows/README.md",
            "wiki/guides/framework-introduction.md",
            "wiki/synthesis/project-function-catalog.md",
        )
        enablement_tokens = (
            "mssql",
            "sql server live evidence",
            "sql query",
            "sql queries",
            "bounded read-only `select`",
            "db live evidence",
            "db evidence",
            "database evidence block",
            "database evidence is needed",
            "exposes sql server",
            "schema discovery",
            "metadata discovery",
        )
        for relative in active_surfaces:
            with self.subTest(surface=relative):
                text = (REPO_ROOT / relative).read_text(encoding="utf-8").lower()
                for token in enablement_tokens:
                    self.assertNotIn(token, text)

        boundaries = {
            ".agents/skills/codebase-wiki/references/query-workflow.md": (
                "must not connect to",
                "current database state",
            ),
        }
        for relative, required_tokens in boundaries.items():
            text = (REPO_ROOT / relative).read_text(encoding="utf-8").lower()
            for token in required_tokens:
                with self.subTest(surface=relative, token=token):
                    self.assertIn(token.lower(), text)

    def test_workflows_and_templates_have_single_authoritative_resources(self) -> None:
        reference_root = (
            REPO_ROOT / ".agents" / "skills" / "codebase-wiki" / "references"
        )
        for filename in (
            "ingest-workflow.md",
            "query-workflow.md",
            "follow-up-actions.md",
            "lint-checklist.md",
            "adr-workflow.md",
            "synthesis-workflow.md",
            "code-archaeology-workflow.md",
        ):
            with self.subTest(workflow=filename):
                text = (reference_root / filename).read_text(encoding="utf-8")
                self.assertRegex(text, r"Completion Criterion|完成條件")

        catalog = (reference_root / "page-types.md").read_text(encoding="utf-8")
        assets = re.findall(r"`assets/([a-z-]+-template\.md)`", catalog)
        self.assertEqual(len(assets), len(set(assets)))
        for filename in assets:
            with self.subTest(asset=filename):
                self.assertTrue(
                    (
                        REPO_ROOT
                        / ".agents"
                        / "skills"
                        / "codebase-wiki"
                        / "assets"
                        / filename
                    ).is_file()
                )
        self.assertFalse((reference_root / "guide-workflow.md").exists())
        self.assertFalse(
            (
                REPO_ROOT
                / ".agents"
                / "skills"
                / "codebase-wiki"
                / "assets"
                / "guide-template.md"
            ).exists()
        )
        self.assertRegex(catalog, r"(?im)^\|\s*`guide`.*(?:legacy|read-only|唯讀)")
        self.assertNotIn("`assets/guide-template.md`", catalog)

    def test_follow_up_action_contract_is_shared_by_both_surfaces(self) -> None:
        skill_root = REPO_ROOT / ".agents" / "skills" / "codebase-wiki"
        contract = (skill_root / "references" / "follow-up-actions.md").read_text(
            encoding="utf-8"
        )
        for token in (
            "save-synthesis",
            "reingest",
            "lint",
            "暫不處理",
            "Completion Criterion",
        ):
            self.assertIn(token, contract)
        self.assertNotIn("save-guide", contract)

        for name in ("query-workflow.md", "lint-checklist.md"):
            with self.subTest(workflow=name):
                text = (skill_root / "references" / name).read_text(encoding="utf-8")
                self.assertIn("](follow-up-actions.md)", text)

    def test_release_checklists_describe_snapshot_based_preparation(self) -> None:
        for name in ("docs/operations/releases/README.md", "wiki/guides/release-and-update.md"):
            with self.subTest(document=name):
                text = (REPO_ROOT / name).read_text(encoding="utf-8")
                command = "tools/prepare_release.py --baseline"
                self.assertIn(command, text)
                procedure = text.split(command, 1)[1].split("\n## ", 1)[0]
                self.assertIn("wiki_ready", procedure)
                self.assertIn("snapshot_id", procedure)
                self.assertNotRegex(procedure.lower(), r"coverage (ledger|hash)|discovery[ _-]id|刷新既有 coverage")

    def test_validation_and_release_documentation_names_supported_commands(self) -> None:
        validation = (REPO_ROOT / "docs" / "operations" / "validation" / "README.md").read_text(
            encoding="utf-8"
        )
        for token in (
            "python -m unittest discover -s tests -v",
            "parity-check.py",
            "validate-frontmatter.py wiki",
            "check-stale.py wiki .",
            "validate-log.py wiki/log.md --repo-root .",
            "rebuild-index.py wiki --check",
            "lint-wiki.py wiki --repo-root .",
            ".github/workflows/release.yml",
        ):
            with self.subTest(document="validation", token=token):
                self.assertIn(token, validation)

        release = (REPO_ROOT / "docs" / "operations" / "releases" / "README.md").read_text(
            encoding="utf-8"
        )
        for token in (
            "python tools/release.py validate --tag",
            "python tools/release.py build --output dist",
            "gh release create",
            ".github/workflows/release.yml",
            "dist/codebase-llm-wiki-codex.zip",
            "dist/codebase-llm-wiki-copilot.zip",
            "dist/update-manifest.json",
            "dist/SHA256SUMS",
            "bundled_tools",
            ".tgrep/",
        ):
            with self.subTest(document="release", token=token):
                self.assertIn(token, release)

    def test_parity_rejects_crosswired_copilot_and_codex_workflows(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            target = Path(directory) / "repo"
            shutil.copytree(REPO_ROOT, target, ignore=shutil.ignore_patterns(".git", ".tmp", "__pycache__"))
            prompt = target / ".github/prompts/query-wiki.prompt.md"
            recipe = target / "Codex.md"
            for path in (prompt, recipe):
                with self.subTest(adapter=path.name):
                    text = path.read_text(encoding="utf-8")
                    path.write_text(text.replace("query-workflow.md", "lint-checklist.md"), encoding="utf-8")
                    try:
                        result = subprocess.run(
                            [sys.executable, "-X", "utf8", "-B",
                             str(target / ".agents/skills/codebase-wiki/scripts/parity-check.py")],
                            cwd=target, capture_output=True, text=True, encoding="utf-8", check=False,
                        )
                        self.assertEqual(result.returncode, 1, result.stderr or result.stdout)
                        issues = json.loads(result.stdout)["issues"]
                        self.assertTrue(any("must link to query-workflow.md" in issue for issue in issues), issues)
                    finally:
                        path.write_text(text, encoding="utf-8")

    def test_copilot_prompt_metadata_uses_builtin_agent(self) -> None:
        self.assertEqual(list((REPO_ROOT / ".github" / "agents").glob("*.agent.md")), [])
        for path in (REPO_ROOT / ".github" / "prompts").glob("*.prompt.md"):
            with self.subTest(prompt=path.name):
                text = path.read_text(encoding="utf-8")
                expected_name = path.name.removesuffix(".prompt.md")
                self.assertRegex(text, rf"(?m)^name:\s*[\"']?{re.escape(expected_name)}[\"']?\s*$")
                self.assertRegex(text, r"(?m)^description:\s*\S+")
                agent = re.search(r"(?m)^agent:\s*[\"']?([^\"'\s]+)", text)
                self.assertIsNotNone(agent)
                self.assertEqual(agent.group(1), "agent")
                self.assertRegex(
                    text,
                    r"(?m)^argument-hint:\s*(?:\"[^\"]+\"|'[^']+'|\S.*)$",
                )

    def test_entrypoint_coverage_matrix_includes_codex_recipes(self) -> None:
        manifest = json.loads(
            (REPO_ROOT / ".agents/skills/codebase-wiki/capabilities.json").read_text(
                encoding="utf-8"
            )
        )
        prompt_root = REPO_ROOT / ".github/prompts"
        mapped_prompts: set[str] = set()
        for operation, entry in manifest["entrypoints"]["copilot"].items():
            with self.subTest(operation=operation):
                for filename in entry:
                    mapped_prompts.add(filename)
                    self.assertTrue((prompt_root / filename).is_file())

        published_names = {
            "code-archaeology", "code-audit",
            "functional-exploration", "ingest-batch", "ingest-module", "lint-wiki", "new-adr",
            "query-wiki", "save-synthesis",
            "visualize-wiki",
        }
        self.assertEqual(mapped_prompts, {f"{name}.prompt.md" for name in published_names})
        self.assertEqual(
            {
                path.name
                for path in prompt_root.glob("*.prompt.md")
            } - mapped_prompts,
            {"update-index.prompt.md"},
        )
        codex_recipe = (REPO_ROOT / "Codex.md").read_text(encoding="utf-8")
        for filename in mapped_prompts:
            with self.subTest(recipe=filename):
                self.assertIn(f"/{filename.removesuffix('.prompt.md')}", codex_recipe)
        self.assertIn("/update-index", codex_recipe)

        update_index = (prompt_root / "update-index.prompt.md").read_text(
            encoding="utf-8"
        )
        self.assertIn("rebuild-index.py", update_index)
        self.assertIn("wiki/log.md", update_index)

    def test_path_based_cli_scripts_expose_help(self) -> None:
        scripts = (
            "check-stale.py",
            "validate-frontmatter.py",
            "wiki-stats.py",
            "validate-code-audit.py",
            "scan-project.py",
            "tgrep-search.py",
            "wiki-visualize.py",
        )
        script_root = REPO_ROOT / ".agents/skills/codebase-wiki/scripts"
        for filename in scripts:
            with self.subTest(script=filename):
                result = subprocess.run(
                    [sys.executable, str(script_root / filename), "--help"],
                    check=False,
                    capture_output=True,
                    text=True,
                    encoding="utf-8",
                )
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertIn("usage:", result.stdout.lower())

    def test_codex_config_has_no_framework_agent_fanout(self) -> None:
        config = tomllib.loads(
            (REPO_ROOT / ".codex/config.toml").read_text(encoding="utf-8")
        )
        self.assertNotIn("agents", config)

    def test_repo_custom_agent_profiles_are_absent(self) -> None:
        for directory, pattern in (
            (REPO_ROOT / ".codex" / "agents", "*.toml"),
            (REPO_ROOT / ".github" / "agents", "*.agent.md"),
        ):
            with self.subTest(directory=directory.relative_to(REPO_ROOT).as_posix()):
                self.assertEqual(list(directory.glob(pattern)), [])

    def test_parity_allows_unrelated_platform_native_agents(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            target = Path(directory) / "repo"
            shutil.copytree(
                REPO_ROOT,
                target,
                ignore=shutil.ignore_patterns(".git", ".tmp", "__pycache__", "*.pyc"),
            )
            copilot_agent = target / ".github" / "agents" / "project-review.agent.md"
            codex_agent = target / ".codex" / "agents" / "project-review.toml"
            copilot_agent.parent.mkdir(parents=True, exist_ok=True)
            codex_agent.parent.mkdir(parents=True, exist_ok=True)
            copilot_agent.write_text(
                "---\nname: project-review\ndescription: Project-native reviewer\n"
                "tools: [read, search]\n---\nReview this project.\n",
                encoding="utf-8",
            )
            codex_agent.write_text(
                'sandbox_mode = "read-only"\n'
                'developer_instructions = "Review this project."\n',
                encoding="utf-8",
            )
            config_path = target / ".codex" / "config.toml"
            config = config_path.read_text(encoding="utf-8")
            if "[agents]" not in config:
                config += "\n[agents]\nmax_concurrent_threads_per_session = 2\n"
                config_path.write_text(config, encoding="utf-8")

            result = subprocess.run(
                [
                    sys.executable,
                    str(
                        target
                        / ".agents"
                        / "skills"
                        / "codebase-wiki"
                        / "scripts"
                        / "parity-check.py"
                    ),
                ],
                cwd=target,
                capture_output=True,
                text=True,
                encoding="utf-8",
                check=False,
            )

            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_removed_guide_creator_resources_are_absent(self) -> None:
        for relative in (
            ".agents/skills/codebase-wiki/references/guide-workflow.md",
            ".agents/skills/codebase-wiki/assets/guide-template.md",
            ".github/prompts/onboarding-guide.prompt.md",
            ".github/prompts/save-guide.prompt.md",
        ):
            with self.subTest(relative=relative):
                self.assertFalse((REPO_ROOT / relative).exists())


if __name__ == "__main__":
    unittest.main()
