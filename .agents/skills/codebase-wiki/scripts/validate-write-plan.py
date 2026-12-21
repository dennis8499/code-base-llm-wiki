#!/usr/bin/env python3
"""Validate a Wiki write plan against an isolated staged Wiki tree."""
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile

from wiki_transaction import _append_log, _path, snapshot
from frontmatter import configure_utf8_stdio, validate_regular_tree


SCHEMA = "codebase-wiki-write/v1"
SCRIPTS = Path(__file__).resolve().parent


def _initial_log(log_append: bytes) -> bytes:
    match = re.search(rb"## \[(\d{4}-\d{2}-\d{2})\]", log_append)
    if match is None:
        raise ValueError("log_append requires a dated operation")
    return (b"---\ntitle: Wiki Log\ntype: log\nsources: []\nlast_updated: " + match[1] +
            b"\ntags: [log]\nstatus: active\n---\n\n# Wiki Log\n\n"
            b"<!-- codebase-wiki:log-contract-v1 -->\n")


def _load_plan(path: Path) -> dict:
    if path.stat().st_size > 64 * 1024 * 1024:
        raise ValueError("Wiki write plan exceeds 64 MiB")
    value = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(value, dict) or value.get("schema") != SCHEMA:
        raise ValueError("unsupported Wiki write plan")
    if (not isinstance(value.get("snapshot"), dict) or not isinstance(value.get("writes"), dict)
        or not all(isinstance(path, str) and isinstance(text, str) for path, text in value["writes"].items())
        or not isinstance(value.get("deletes", []), list)
        or not all(isinstance(path, str) for path in value.get("deletes", []))
        or not isinstance(value.get("log_append"), str)):
        raise ValueError("Wiki write plan requires a snapshot, UTF-8 text writes, deletion paths and log_append")
    return value


def _run_check(name: str, command: list[str], root: Path) -> dict:
    try:
        result = subprocess.run(
            [sys.executable, "-X", "utf8", "-B", *command],
            cwd=root,
            env=dict(os.environ, PYTHONUTF8="1", PYTHONDONTWRITEBYTECODE="1"),
            capture_output=True,
            timeout=120,
        )
    except subprocess.TimeoutExpired:
        return {"check": name, "exit_code": 124, "output": "timed out after 120 seconds"}
    output = (result.stdout + result.stderr).decode("utf-8", "replace")
    row = {"check": name, "exit_code": result.returncode, "output": output[-2000:]}
    if name == "lint" and result.stdout:
        try:
            lint = json.loads(result.stdout.decode("utf-8"))
            summary = lint.get("summary", {})
            row["summary"] = summary
            if summary.get("critical", 0) or summary.get("warning", 0):
                row["exit_code"] = 1
        except (json.JSONDecodeError, UnicodeDecodeError):
            row["exit_code"] = 1
    return row


def validate_plan(root: Path, value: dict) -> dict:
    root = root.absolute()
    expected = value["snapshot"]
    if snapshot(root) != expected:
        raise ValueError("Wiki changed after the preview; refresh the snapshot before validating")
    writes = {relative: text.encode("utf-8") for relative, text in value["writes"].items()}
    for relative in value.get("deletes", []):
        if relative in writes:
            raise ValueError("one path cannot be both written and deleted")
        writes[relative] = None
    if not writes or "wiki/index.md" not in writes or "wiki/log.md" in writes:
        raise ValueError("the plan must write the canonical index and append its log through log_append")
    if writes["wiki/index.md"] is None or len({p.rstrip(" .").casefold() for p in writes}) != len(writes):
        raise ValueError("preserve the Wiki index and use unique portable paths")

    for relative in writes:
        _path(root, relative)
    log_path = root / "wiki" / "log.md"
    log_before = log_path.read_bytes() if log_path.exists() else None
    if log_before is None:
        log_before = _initial_log(value["log_append"].encode("utf-8"))
    log_after = _append_log(log_before, value["log_append"].encode("utf-8"))

    with tempfile.TemporaryDirectory(prefix="codebase-wiki-plan-") as temporary:
        staged_root = Path(temporary) / "target"
        validate_regular_tree(root / "wiki")
        staged_root.mkdir()
        shutil.copytree(root / "wiki", staged_root / "wiki")
        for relative, data in writes.items():
            path = _path(staged_root, relative)
            if data is None:
                path.unlink(missing_ok=True)
            else:
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(data)
        staged_log = staged_root / "wiki" / "log.md"
        staged_log.parent.mkdir(parents=True, exist_ok=True)
        staged_log.write_bytes(log_after)
        wiki = staged_root / "wiki"
        checks = [
            _run_check("frontmatter", [str(SCRIPTS / "validate-frontmatter.py"), str(wiki)], root),
            _run_check("stale-sources", [str(SCRIPTS / "check-stale.py"), str(wiki), str(root)], root),
            _run_check("log", [str(SCRIPTS / "validate-log.py"), str(staged_log), "--repo-root", str(root),
                                "--wiki-root", str(wiki), "--format", "json"], root),
            _run_check("index", [str(SCRIPTS / "rebuild-index.py"), str(wiki), "--check"], root),
            _run_check("lint", [str(SCRIPTS / "lint-wiki.py"), str(wiki), "--repo-root", str(root), "--format", "json"], root),
        ]
    return {"ok": all(check["exit_code"] == 0 for check in checks), "checks": checks,
            "planned_writes": len(writes), "staged_log_operation": value["log_append"].splitlines()[0]}


def main(argv: list[str] | None = None) -> int:
    configure_utf8_stdio()
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path("."))
    parser.add_argument("--plan", type=Path, required=True)
    args = parser.parse_args(argv)
    try:
        result = validate_plan(args.root, _load_plan(args.plan))
        print(json.dumps(result, ensure_ascii=False, sort_keys=True, indent=2))
        return 0 if result["ok"] else 1
    except (OSError, ValueError, KeyError, TypeError, json.JSONDecodeError) as exc:
        print(json.dumps({"ok": False, "error": str(exc)}, ensure_ascii=False), file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
