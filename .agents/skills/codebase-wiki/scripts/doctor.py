#!/usr/bin/env python3
"""Read-only diagnostics for a framework checkout or one installed adapter."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import platform
import re
import shutil
import subprocess
import sys

sys.dont_write_bytecode = True

from frontmatter import checked_directory as project_root, configure_utf8_stdio
from adapter_checks import HOOK_FILES, load_tool, registrations, regular, validate_hooks
from bounded_process import ProcessLimitError
from install_state import validate_fingerprints
from offline_git import run_git
from transaction_io import sha256_file


SKILL = ".agents/skills/codebase-wiki"
ADAPTERS = {
    "codex": (".codex/config.toml", "Codex.md"),
    "copilot": (".github/hooks/config.toml", ".github/copilot-instructions.md",
                ".github/prompts/query-wiki.prompt.md"),
}
REQUIRED = {"AGENTS.md", SKILL + "/SKILL.md", SKILL + "/scripts/wiki-write.py",
            SKILL + "/scripts/wiki_transaction.py"}


def git_baseline(root: Path, record) -> bool:
    git = shutil.which("git")
    if not git:
        record("git", "warning", "missing", "Install Git for history checks.")
        return False
    if (root / ".git").exists():
        try:
            top = run_git(root, "rev-parse", "--show-toplevel").stdout.rstrip("\r\n")
            if top and root.samefile(top):
                record("git", "pass", git)
                return True
        except (OSError, ValueError, ProcessLimitError, subprocess.CalledProcessError) as exc:
            record("git", "warning", f"history unavailable: {exc}", "Check this repository's Git metadata.")
            return False
    record("git", "info", "filesystem only: selected root is not the Git top-level")
    return False


def diagnose(root: Path) -> dict:
    root = root.absolute()
    checks = []
    result = {"schema": "codebase-wiki-doctor/v1", "root": str(root),
              "installation": "unknown", "checks": checks}

    def record(name, status, detail, action=""):
        checks.append({"check": name, "status": status, "detail": detail, "action": action})

    def finish():
        statuses = {item["status"] for item in checks}
        result["exit_code"] = 2 if "error" in statuses else 1 if "warning" in statuses else 0
        result["ok"] = result["exit_code"] == 0
        return result

    if sys.version_info < (3, 11):
        record("python", "error", platform.python_version(), "Use Python 3.11 or later.")
        return finish()
    record("python", "pass", platform.python_version())
    try:
        root = project_root(root)
        result["root"] = str(root)
    except (OSError, RuntimeError, ValueError) as exc:
        record("root", "error", str(exc), "Select an existing project directory without links.")
        return finish()

    use_git = git_baseline(root, record)
    try:
        state_path = regular(root, SKILL + "/install-state.json")
        if state_path.is_file():
            result["installation"] = "target"
            state = json.loads(state_path.read_text(encoding="utf-8"))
            if not isinstance(state, dict) or state.get("surface") not in ADAPTERS:
                raise ValueError("invalid install-state.json surface")
            surface = state["surface"]
            surfaces = [surface]
            required = REQUIRED | HOOK_FILES | set(ADAPTERS[surface]) | {SKILL + "/VERSION"}
            required.update(filename for filename, _, _ in registrations(surface))
            validate_fingerprints(state, required)
            expected = state.get("guard_mode")
            if expected not in ("wiki-only", "coexist"):
                raise ValueError("invalid guard_mode in install-state.json")
            version = regular(root, SKILL + "/VERSION").read_text(encoding="utf-8").strip()
            if version != state.get("framework_version"):
                raise ValueError("installed VERSION differs from install-state.json")
        elif regular(root, "tools/release.py").is_file() and regular(root, "VERSION").is_file():
            result["installation"] = "framework"
            surfaces = list(ADAPTERS)
            expected = "framework"
            version = regular(root, "VERSION").read_text(encoding="utf-8").strip()
        else:
            raise ValueError("missing framework checkout or installed state")
        if not re.fullmatch(r"\d+\.\d+\.\d+", version):
            raise ValueError("invalid version")
        result.update(version=version, surfaces=surfaces, guard_mode=expected)
        for name in sorted(REQUIRED):
            if not regular(root, name).is_file():
                raise ValueError(f"missing {name}")
        record("installation", "pass", version)
    except (OSError, ValueError, TypeError) as exc:
        record("installation", "error", str(exc), "Preview install or upgrade from the framework package.")
        return finish()

    for surface in surfaces:
        try:
            config, *required = ADAPTERS[surface]
            for name in required:
                if not regular(root, name).is_file():
                    raise ValueError(f"missing {name}")
            parse_guard_config = validate_hooks(root, surface)
            try:
                values, effective = parse_guard_config(regular(root, config).read_text(encoding="utf-8"))
            except (OSError, ValueError) as exc:
                raise ValueError(f"{config}: {exc}. Effective mode: wiki-only") from exc
            if effective != expected:
                raise ValueError(f"{config}: expected {expected!r}, effective mode {effective!r}")
            if surface == "codex" and values.get("features", {}).get("hooks") is not True:
                raise ValueError("Codex hooks are disabled")
            record(surface, "pass", expected)
        except (OSError, ValueError, AttributeError) as exc:
            record(surface, "error", str(exc), "Review adapter files and preview the matching upgrade.")

    record("host", "info", "runtime-unverified", "Check workspace trust and hook activation in the host.")
    record("node", "info", shutil.which("node") or "not found", "Optional for diagrams. Check Node.js 18+ before use.")
    try:
        if platform.system() == "Windows" and platform.machine().lower() in {"amd64", "x86_64"}:
            meta = json.loads(regular(root, SKILL + "/bin/tgrep-manifest.json").read_text(encoding="utf-8"))
            binary = regular(root, SKILL + "/bin/windows-x64/tgrep.exe")
            if not isinstance(meta, dict) or sha256_file(binary) != meta.get("sha256"):
                raise ValueError("bundled tgrep digest mismatch")
            record("tgrep", "pass", "Windows x64 binary matches local manifest")
        else:
            record("tgrep", "info", "optional Windows x64 binary not applicable")
    except (OSError, ValueError) as exc:
        record("tgrep", "warning", str(exc), "Use regular source discovery or repair the optional bundle.")

    try:
        wiki = regular(root, "wiki")
        if not regular(root, "wiki/index.md").is_file():
            raise ValueError("missing wiki/index.md")
        components = {}
        report = load_tool("lint-wiki.py").lint_wiki(
            wiki, root, use_git=use_git, components=components)
        result["semantic_status"] = report["semantic_status"]
        for check, errors, warnings in (
            ("frontmatter", components["frontmatter"]["errors"], []),
            ("stale", components["stale"]["critical"], components["stale"]["warning"]),
            ("log", components["log"]["errors"], []),
        ):
            status = "error" if errors else "warning" if warnings else "pass"
            detail = {"errors": len(errors), "warnings": len(warnings)}
            if check == "frontmatter" and errors:
                detail["issues"] = errors
            record(check, status, detail,
                   "Inspect lint-wiki.py wiki --repo-root . --format json" if errors or warnings else "")
        summary = report["summary"]
        record("lint", "error" if summary["critical"] else "warning" if summary["warning"] else "pass",
               summary, "Review the reported pages and semantic checks in Lint.")
        differences = load_tool("rebuild-index.py").check_index(wiki)
        record("index", "warning" if any(differences.values()) else "pass",
               {key: sorted(items) for key, items in differences.items()},
               "Preview rebuild-index.py wiki --stdout" if any(differences.values()) else "")
    except (OSError, RuntimeError, TypeError, ValueError, ImportError) as exc:
        record("wiki", "error", str(exc), "Verify Wiki files and run lint-wiki.py wiki --repo-root .")
    return finish()


def main() -> int:
    configure_utf8_stdio()
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path("."))
    parser.add_argument("--format", choices=("text", "json"), default="text")
    args = parser.parse_args()
    result = diagnose(args.root)
    if args.format == "json":
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        print(f"Codebase Wiki doctor [{result['installation']}] {result['root']}")
        for item in result["checks"]:
            print(f"{item['status'].upper()} {item['check']}  {item['detail']}  {item['action']}".rstrip())
    return result["exit_code"]


if __name__ == "__main__":
    raise SystemExit(main())
