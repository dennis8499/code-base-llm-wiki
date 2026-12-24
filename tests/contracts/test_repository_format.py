from __future__ import annotations

import importlib.util
from pathlib import Path
import re
import tempfile
import unittest
from urllib.parse import unquote


REPO_ROOT = Path(__file__).parents[2]
INSTALLER_PATH = (
    REPO_ROOT
    / ".agents"
    / "skills"
    / "codebase-wiki"
    / "scripts"
    / "install-framework.py"
)
LINK_PATTERN = re.compile(r"(?<!!)\[[^\]]+\]\(([^)]+)\)")


def markdown_link_targets(text: str) -> list[str]:
    # A fenced Changelog example can contain a future version's literal path.
    # Only matched fences are removed, so a typo cannot hide later broken links.
    prose = re.sub(r"^ {0,3}(`{3,}|~{3,})[^\n]*\n.*?^ {0,3}\1[ \t]*$", "",
                   text, flags=re.MULTILINE | re.DOTALL)
    return LINK_PATTERN.findall(prose)


def load_installer():
    spec = importlib.util.spec_from_file_location("repository_format_installer", INSTALLER_PATH)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class RepositoryFormatTests(unittest.TestCase):
    def test_generated_caches_are_explicitly_ignored(self) -> None:
        gitignore = (REPO_ROOT / ".gitignore").read_text(encoding="utf-8")
        for pattern in (".mypy_cache/", ".ruff_cache/", ".tgrep/"):
            with self.subTest(pattern=pattern):
                self.assertIn(pattern, gitignore)

    def test_product_documentation_and_history_are_separated(self) -> None:
        required = (
            "docs/README.md",
            "docs/product/architecture/README.md",
            "docs/operations/setup/README.md",
            "docs/product/workflows/README.md",
            "docs/operations/validation/README.md",
            "docs/operations/releases/README.md",
            "docs/history/llm-wiki.md",
            "docs/history/README.md",
            "docs/history/original-prompt.txt",
            "samples/README.md",
            "samples/task-tracker/README.md",
        )
        for relative in required:
            with self.subTest(relative=relative):
                self.assertTrue((REPO_ROOT / relative).is_file())

        self.assertFalse((REPO_ROOT / "llm-wiki.md").exists())
        self.assertFalse((REPO_ROOT / "prompt.txt").exists())
        history = (REPO_ROOT / "docs/history/llm-wiki.md").read_text(encoding="utf-8")
        self.assertIn("gist.github.com/karpathy/442a6bf555914893e9891c11519de94f", history)
        self.assertIn("does not declare a redistribution license", history)
        self.assertLess(len(history), 5_000)

    def test_docs_hub_is_the_canonical_navigation_entrypoint(self) -> None:
        hub = (REPO_ROOT / "docs/README.md").read_text(encoding="utf-8")
        for target in (
            "product/architecture/README.md",
            "operations/setup/README.md",
            "product/workflows/README.md",
            "operations/validation/README.md",
            "operations/releases/README.md",
            "history/README.md",
        ):
            with self.subTest(target=target):
                self.assertIn(f"({target})", hub)

    def test_example_paths_are_literal_but_links_around_them_are_checked(self) -> None:
        for fence in ("```", "~~~"):
            with self.subTest(fence=fence):
                example = (f"[guide](guide.md)\n   {fence}text\n"
                           f"   [template](future.json)\n   {fence}\n[missing](broken.md)")
                self.assertEqual(markdown_link_targets(example), ["guide.md", "broken.md"])
                self.assertIn("broken.md", markdown_link_targets(f"{fence}text\n[later](broken.md)"))

    def test_local_markdown_links_resolve(self) -> None:
        documents = [
            REPO_ROOT / "README.md",
            REPO_ROOT / "Codex.md",
            *(REPO_ROOT / "docs").rglob("*.md"),
            *(REPO_ROOT / "samples").rglob("*.md"),
        ]
        failures: list[str] = []
        for document in documents:
            text = document.read_text(encoding="utf-8")
            for raw_target in markdown_link_targets(text):
                target = raw_target.strip().strip("<>")
                if not target or target.startswith("#") or "://" in target or target.startswith("mailto:"):
                    continue
                path_text = unquote(target.split("#", 1)[0])
                if not path_text:
                    continue
                resolved = (document.parent / path_text).resolve()
                if not resolved.exists():
                    failures.append(
                        f"{document.relative_to(REPO_ROOT).as_posix()} -> {target}"
                    )
        self.assertEqual(failures, [])

    def test_framework_only_docs_and_samples_are_not_installed(self) -> None:
        installer = load_installer()
        with tempfile.TemporaryDirectory() as temp_dir:
            target = Path(temp_dir)
            for surface in ("copilot", "codex"):
                with self.subTest(surface=surface):
                    plan = installer.plan_install(REPO_ROOT, target, surface)
                    self.assertFalse(
                        any(
                            path.startswith(("docs/", "samples/", "tests/"))
                            for path in plan["files"]
                        )
                    )
                    self.assertIn("wiki/index.md", plan["files"])
                    self.assertIn("wiki/log.md", plan["files"])
                    self.assertIn("wiki/overview.md", plan["files"])
                    self.assertIn(".agents/skills/codebase-wiki/VERSION", plan["files"])
                    self.assertFalse(
                        any(path.startswith(".github/workflows/") for path in plan["files"])
                    )


if __name__ == "__main__":
    unittest.main()
