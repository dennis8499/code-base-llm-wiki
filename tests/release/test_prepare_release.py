"""Metadata preparation checks the Wiki and source inventory and rejects unrelated edits."""
import importlib.util
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest
from unittest import mock

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location("wiki_prepare_under_test", ROOT / "tools/prepare_release.py")
release = importlib.util.module_from_spec(spec)
spec.loader.exec_module(release)


def git(root, *arguments):
    return subprocess.check_output(["git", "-c", f"safe.directory={root.resolve()}",
        "-c", "core.hooksPath=/dev/null", "-C", str(root), *arguments], stderr=subprocess.DEVNULL).decode().strip()


class ReadmeMetadataTests(unittest.TestCase):
    def test_active_install_and_use_sections_advance_but_version_history_is_preserved(self):
        original = ("# Product 1.2.3\n\n## Install\nDownload merge-reviewer-1.2.3.zip\n"
                    "## v1.2.3 - history\nDownload merge-reviewer-1.2.3.zip\n"
                    "python scripts/package_release.py --tag v1.2.3\n"
                    "## Use\nInstall dist/gitlab-workspace-1.2.3.vsix\n"
                    "python scripts/package_release.py --tag v1.2.3\n")
        result = release.bumped_readme(original.encode(), "1.2.3", "1.2.4").decode()
        self.assertTrue(result.startswith("# Product 1.2.4"))
        self.assertIn("## Install\nDownload merge-reviewer-1.2.4.zip", result)
        self.assertIn("## Use\nInstall dist/gitlab-workspace-1.2.4.vsix", result)
        self.assertIn("## v1.2.3 - history\nDownload merge-reviewer-1.2.3.zip\n"
                      "python scripts/package_release.py --tag v1.2.3", result)
        self.assertEqual(result.count("--tag v1.2.4"), 1)


def init_release_repo(root):
    git(root, "init", "-b", "main")
    git(root, "config", "core.autocrlf", "false")
    git(root, "config", "user.name", "Release test")
    git(root, "config", "user.email", "release-test@example.invalid")


class ReleaseWikiReadinessTests(unittest.TestCase):
    def setUp(self):
        storage = tempfile.TemporaryDirectory()
        self.addCleanup(storage.cleanup)
        self.root = Path(storage.name).resolve()
        self.wiki = self.root / "wiki"
        self.wiki.mkdir()

    def write_page(self, name, kind, fields="", body=""):
        path = self.wiki / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(
            f"---\ntitle: Example\ntype: {kind}\nsummary: Example\nsources: []\nlast_updated: 2026-07-22\n"
            f"tags: [{kind}]\nstatus: active\n{fields}---\n\n# Example\n\n{body}\n", encoding="utf-8", newline="\n"
        )
        return path

    def test_log_only_baseline_cannot_be_prepared_or_modified(self):
        log = self.write_page("log.md", "log", body="Activity log")
        before = log.read_bytes()
        (self.root / "VERSION").write_bytes(b"1.0.0\n")
        (self.root / "README.md").write_bytes(b"# Project 1.0.0\n")
        init_release_repo(self.root)
        git(self.root, "add", "--all")
        git(self.root, "commit", "-m", "Only a valid log")
        baseline = git(self.root, "rev-parse", "HEAD")
        (self.root / "VERSION").write_bytes(b"1.0.1\n")
        (self.root / "README.md").write_bytes(b"# Project 1.0.1\n")
        with self.assertRaisesRegex(release.PreparationError, "index.md.*overview.md"):
            release.prepare(self.root, baseline, "1.0.1")
        self.assertEqual([log], list(self.wiki.iterdir()))
        self.assertEqual(before, log.read_bytes())

    def test_preflight_requires_canonical_pages_and_matching_types(self):
        log = self.write_page("log.md", "log")
        index = self.write_page("index.md", "index")
        with self.assertRaisesRegex(release.PreparationError, "overview.md"):
            release.preflight(self.root)
        overview = self.write_page("overview.md", "overview")
        index.unlink()
        with self.assertRaisesRegex(release.PreparationError, "index.md"):
            release.preflight(self.root)
        self.write_page("index.md", "index", body="## Modules\n\n| [[overview]] | Example |")
        with self.assertRaisesRegex(release.PreparationError, "Wiki checks failed: index"):
            release.preflight(self.root)
        self.write_page("index.md", "index", body="## Overview\n\n| [[overview]] | Example |")
        self.assertTrue(release.preflight(self.root)["wiki_ready"])
        for path in (index, overview, log):
            with self.subTest(page=path.name):
                before = path.read_bytes()
                self.write_page(path.name, "module")
                with self.assertRaisesRegex(release.PreparationError, "frontmatter"):
                    release.preflight(self.root)
                path.write_bytes(before)
        log.unlink()
        with self.assertRaisesRegex(release.PreparationError, "log.md"):
            release.preflight(self.root)

    def test_preflight_requires_the_actual_process_to_be_live(self):
        self.write_page("log.md", "log")
        self.write_page("overview.md", "overview", body="[[window]] [[orders]] [[orders.v1]]")
        self.write_page("processes/orders.md", "business-process",
                        "process_id: bp-orders\nactors: [buyer]\ncoverage_status: partial\n")
        retired = self.write_page("processes/orders.v1.md", "business-process")
        retired.write_bytes(retired.read_bytes().replace(b"status: active", b"status: retired"))
        rule = self.write_page("rules/window.md", "business-rule",
                               'rule_id: br-window\napplies_to: ["[[orders]]"]\nevidence_state: business-confirmed\n')
        index = release.load_tool("rebuild-index.py")
        (self.wiki / "index.md").write_text(index.rebuild_index(self.wiki), encoding="utf-8")
        self.assertFalse(any(index.check_index(self.wiki).values()))
        self.assertTrue(release.preflight(self.root)["wiki_ready"])
        original = rule.read_bytes()
        for target in ("overview", "processes/orders.v1", "orders.v1.md", "modules/orders.md", "orders.missing"):
            with self.subTest(target=target):
                rule.write_bytes(original.replace(b"[[orders]]", f"[[{target}]]".encode()))
                with self.assertRaisesRegex(release.PreparationError, "Wiki checks failed: lint"):
                    release.preflight(self.root)

        self.write_page("processes/orders.v1.md", "business-process",
                        "process_id: bp-orders-v1\nactors: [buyer]\ncoverage_status: partial\n")
        rule.write_bytes(original.replace(b"[[orders]]", b"[[processes/orders.v1#Steps|Orders]]"))
        (self.wiki / "index.md").write_text(index.rebuild_index(self.wiki), encoding="utf-8")
        self.assertTrue(release.preflight(self.root)["wiki_ready"])


class ReleaseSourceReferenceTests(unittest.TestCase):
    def test_version_only_refreshes_legacy_sources_without_rewriting_notes_or_unrelated_pages(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder).resolve()
            wiki = root / "wiki"
            shutil.copytree(ROOT / ".agents/skills/codebase-wiki/assets/wiki-starter", wiki)
            (root / "VERSION").write_bytes(b"1.0.0\n")
            (root / "README.md").write_bytes(b"# Project\n")
            init_release_repo(root)
            refs = {"direct": "VERSION", "relative": "./VERSION", "root": ".", "directory": "./",
                    "unrelated": "./README.md"}
            overview = wiki / "overview.md"
            links = " ".join(f"[[{name}]]" for name in refs)
            overview.write_bytes(overview.read_bytes() + f"\n{links}\n".encode())
            body = b"# Example\r\n\r\nSee [[overview]].\r\n\r\n## User Notes\r\nsource_digest: keep this note\r\n"
            today = release.dt.date.today().isoformat()
            for name, source in refs.items():
                date = today if name == "unrelated" else "2026-07-22"
                (wiki / f"modules/{name}.md").write_bytes((
                    f'---\r\ntitle: {name}\r\ntype: module\r\nsources: ["{source}"]\r\n'
                    f'last_updated: {date}\r\ntags: [module]\r\nsummary: Example\r\nstatus: active\r\n---\r\n\r\n'
                ).encode() + body)
            index = release.load_tool("rebuild-index.py")
            (wiki / "index.md").write_bytes(index.rebuild_index(wiki).encode())
            git(root, "add", "--all")
            git(root, "commit", "-m", "Legacy pages without digests")
            baseline = git(root, "rev-parse", "HEAD")
            (root / "VERSION").write_bytes(b"1.0.1\n")

            def snapshot():
                return {p.relative_to(root).as_posix(): p.read_bytes() for p in wiki.rglob("*.md")}

            before = snapshot()
            preflight = release.preflight

            def reject_after_writes(path):
                if path == root:
                    self.assertNotEqual(before, snapshot())
                    raise release.PreparationError("final check failed")
                return preflight(path)

            with mock.patch.object(release, "preflight", side_effect=reject_after_writes):
                with self.assertRaisesRegex(release.PreparationError, "final check failed"):
                    release.prepare(root, baseline, "1.0.1")
            self.assertEqual(before, snapshot())
            result = release.prepare(root, baseline, "1.0.1")
            self.assertTrue(result["wiki_ready"])
            after = snapshot()
            expected = {f"wiki/modules/{name}.md" for name in refs if name != "unrelated"}
            self.assertEqual(set(result["updated_paths"]), expected | {"wiki/log.md"})
            stale = release.load_tool("check-stale.py")
            for path in expected:
                fields = stale.parse_frontmatter(root / path)
                self.assertEqual(fields["source_digest"], stale.compute_source_digest(root, fields["sources"]))
                self.assertEqual(fields["last_updated"], result["metadata_date"])
                self.assertTrue(after[path].endswith(b"\r\n---\r\n\r\n" + body))
                self.assertNotIn(b"\n", after[path].replace(b"\r\n", b""))
            for path in before.keys() - expected - {"wiki/log.md"}:
                self.assertEqual(before[path], after[path])
            self.assertTrue(release.prepare(root, baseline, "1.0.1")["idempotent"])
            self.assertEqual(after, snapshot())

    def test_release_refreshes_only_pages_whose_resolved_sources_include_metadata(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder).resolve()
            wiki = root / "wiki"
            shutil.copytree(ROOT / ".agents/skills/codebase-wiki/assets/wiki-starter", wiki)
            (root / "docs").mkdir()
            (root / "docs/README.md").write_bytes(b"Unchanged documentation\n")
            (root / "VERSION").write_bytes(b"1.0.0\n")
            (root / "README.md").write_bytes(b"# Project 1.0.0\n")
            init_release_repo(root)

            stale = release.load_tool("check-stale.py")
            index = release.load_tool("rebuild-index.py")
            references = {"readme": "./README.md", "version": "./VERSION",
                          "root": "./", "guide": "docs/README.md"}
            overview = wiki / "overview.md"
            links = " ".join(f"[[{name}]]" for name in references)
            overview.write_bytes(overview.read_bytes() + f"\n{links}\n".encode())
            for name, source in references.items():
                digest = stale.compute_source_digest(root, [source])
                (wiki / f"modules/{name}.md").write_bytes((
                    f'---\ntitle: {name}\ntype: module\nsources: ["{source}"]\n'
                    f'source_digest: "{digest}"\nlast_updated: 2026-07-22\ntags: [module]\n'
                    f'summary: {name} release source\nstatus: active\n---\n\n# {name}\n\nSee [[overview]].\n'
                ).encode())
            (wiki / "index.md").write_bytes(index.rebuild_index(wiki).encode())
            self.assertFalse(any(index.check_index(wiki).values()))
            git(root, "add", "--all")
            git(root, "commit", "-m", "Valid repository-relative references")
            baseline = git(root, "rev-parse", "HEAD")
            (root / "VERSION").write_bytes(b"1.0.1\n")
            (root / "README.md").write_bytes(b"# Project 1.0.1\n")
            guide = wiki / "modules/guide.md"
            before = guide.read_bytes()
            result = release.prepare(root, baseline, "1.0.1")
            self.assertEqual(set(result["updated_paths"]), {
                "wiki/modules/readme.md", "wiki/modules/version.md", "wiki/modules/root.md", "wiki/log.md",
            })
            self.assertTrue(result["wiki_ready"])
            self.assertEqual(before, guide.read_bytes())
            self.assertTrue(release.prepare(root, baseline, "1.0.1")["idempotent"])


class MetadataPreparationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.storage = tempfile.TemporaryDirectory(prefix="wiki-prepare-test-")
        cls.addClassCleanup(cls.storage.cleanup)
        cls.seed = Path(cls.storage.name) / "seed"
        cls.seed.mkdir()
        names = release.git(ROOT, "ls-files", "--cached", "--others", "--exclude-standard", "-z").split(b"\0")
        for name in names:
            if name and (ROOT / name.decode()).is_file():
                relative = name.decode()
                destination = cls.seed / relative
                destination.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(ROOT / relative, destination)
        git(cls.seed, "init", "-b", "main")
        git(cls.seed, "config", "user.name", "Release test")
        git(cls.seed, "config", "user.email", "release-test@example.invalid")
        git(cls.seed, "add", "--all")
        git(cls.seed, "commit", "-m", "analyzed release candidate fixture")
        cls.baseline = git(cls.seed, "rev-parse", "HEAD")
        cls.previous = (cls.seed / "VERSION").read_text(encoding="utf-8").strip()
        major, minor, patch = map(int, cls.previous.split("."))
        cls.version = f"{major}.{minor}.{patch + 1}"

    def setUp(self):
        temporary = tempfile.TemporaryDirectory(prefix="wiki-prepare-case-")
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name) / "wiki"
        subprocess.run(["git", "-c", f"safe.directory={self.seed.resolve()}", "clone", "--local",
                        str(self.seed), str(self.root)], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        self.bump()

    def bump(self):
        (self.root / "VERSION").write_bytes((self.version + "\n").encode())
        readme = self.root / "README.md"
        readme.write_bytes(release.bumped_readme(readme.read_bytes(), self.previous, self.version))

    def wiki_bytes(self):
        return {path.relative_to(self.root).as_posix(): path.read_bytes() for path in (self.root / "wiki").rglob("*.md")}

    def test_next_version_is_ready_without_reanalysis_and_retry_is_byte_identical(self):
        before = self.wiki_bytes()
        result = release.prepare(self.root, self.baseline, self.version)
        self.assertTrue(result["wiki_ready"])
        self.assertTrue(result["updated_paths"])
        after = self.wiki_bytes()
        self.assertEqual(result["snapshot_id"], release.preflight(self.root)["snapshot_id"])
        self.assertTrue(after["wiki/log.md"].split(b"\n---\n", 1)[1].startswith(
            before["wiki/log.md"].split(b"\n---\n", 1)[1]
        ))
        self.assertEqual(set(before), set(after))
        for path in before.keys() - set(result["updated_paths"]):
            self.assertEqual(before[path], after[path], path)
        repeat = release.prepare(self.root, self.baseline, self.version)
        self.assertTrue(repeat["idempotent"])
        self.assertEqual(after, self.wiki_bytes())

    def test_unanalyzed_source_or_arbitrary_readme_edit_is_rejected_before_writes(self):
        before = self.wiki_bytes()
        source = self.root / "tools/release.py"
        original = source.read_bytes()
        source.write_bytes(original + b"\n# unreviewed behavior\n")
        with self.assertRaisesRegex(release.PreparationError, "Unanalyzed source"):
            release.prepare(self.root, self.baseline, self.version)
        self.assertEqual(before, self.wiki_bytes())
        source.write_bytes(original)
        readme = self.root / "README.md"
        readme.write_bytes(readme.read_bytes() + b"\nUnreviewed product claim\n")
        with self.assertRaisesRegex(release.PreparationError, "Unexpected release metadata"):
            release.prepare(self.root, self.baseline, self.version)
        self.assertEqual(before, self.wiki_bytes())

    def test_existing_wiki_notes_and_new_source_files_are_preserved_and_block_preparation(self):
        overview = self.root / "wiki/overview.md"
        original = overview.read_bytes()
        overview.write_bytes(original + b"\nUser-authored note\n")
        before = self.wiki_bytes()
        with self.assertRaisesRegex(release.PreparationError, "Unexpected Wiki change"):
            release.prepare(self.root, self.baseline, self.version)
        self.assertEqual(before, self.wiki_bytes())
        overview.write_bytes(original)
        (self.root / "unreviewed.py").write_bytes(b"pass\n")
        with self.assertRaisesRegex(release.PreparationError, "cannot add or remove"):
            release.prepare(self.root, self.baseline, self.version)

    def test_broken_wiki_baseline_cannot_be_refreshed_into_readiness(self):
        git(self.root, "config", "user.name", "Release test")
        git(self.root, "config", "user.email", "release-test@example.invalid")
        git(self.root, "reset", "--hard", self.baseline)
        overview = self.root / "wiki/overview.md"
        overview.write_bytes(overview.read_bytes() + b"\n[[missing-release-source]]\n")
        git(self.root, "add", "wiki/overview.md")
        git(self.root, "commit", "-m", "invalid Wiki baseline")
        baseline = git(self.root, "rev-parse", "HEAD")
        self.bump()
        before = self.wiki_bytes()
        with self.assertRaisesRegex(release.PreparationError, "Wiki checks failed"):
            release.prepare(self.root, baseline, self.version)
        self.assertEqual(before, self.wiki_bytes())

    def test_inventory_blocks_an_unreadable_text_source(self):
        (self.root / "invalid.py").write_bytes(bytes([255]))
        with self.assertRaisesRegex(release.PreparationError, "Incomplete source inventory"):
            release.inventory(self.root)


if __name__ == "__main__":
    unittest.main()
