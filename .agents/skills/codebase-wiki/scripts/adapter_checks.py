"""Read-only checks for the Wiki-owned registrations in each adapter."""
from __future__ import annotations

from collections.abc import Callable
import importlib.util
import json
from pathlib import Path
import re

from frontmatter import is_reparse_point

HOOK_ROOT = ".agents/skills/codebase-wiki/scripts/hooks"
EVENTS = {
    "SessionStart": "wiki-session-init",
    "PreToolUse": "wiki-write-guard",
    "PostToolUse": "wiki-log-reminder",
}
HOOK_FILES = {f"{HOOK_ROOT}/{name}.py" for name in (*EVENTS.values(), "common")}


def regular(root: Path, name: str) -> Path:
    path = root
    for part in name.split("/"):
        path /= part
        if is_reparse_point(path):
            raise ValueError(f"link boundary at {name}")
    if path.exists() and not (path.is_file() or path.is_dir()):
        raise ValueError(f"unsupported file type at {name}")
    return path


def load_tool(name: str):
    """Load a bundled helper relative to this tool, never relative to --root."""
    path = regular(Path(__file__).resolve().parent, name)
    spec = importlib.util.spec_from_file_location("doctor_" + path.stem, path)
    module = importlib.util.module_from_spec(spec)
    try:
        spec.loader.exec_module(module)
    except Exception as exc:
        # Even syntactically valid, truncated helpers can fail during initialization.
        raise ValueError(f"cannot load {name}: {exc}") from exc
    return module


def registrations(surface: str):
    for event, name in EVENTS.items():
        if surface == "codex":
            yield ".codex/hooks.json", event, name
        else:
            yield f".github/hooks/{name}.json", event[0].lower() + event[1:], name


def _covers(matcher: object, name: str, surface: str, edit_tools: set[str]) -> bool:
    # Interpret the canonical literal alternatives. Never evaluate project regexes.
    if not isinstance(matcher, str):
        return False
    if name == "wiki-session-init":
        required = {"startup", "resume"}
        if surface == "codex":
            required.update(("clear", "compact"))
    else:
        required = edit_tools
    choices = matcher.removeprefix("^").removesuffix("$")
    if choices.startswith("(") and choices.endswith(")"):
        choices = choices[1:-1].removeprefix("?:")
    names = choices.split("|")
    return required.issubset(names) and all(re.fullmatch(r"[A-Za-z0-9_-]+", item) for item in names)


def _command(handler: object, surface: str, script: str) -> bool:
    if not isinstance(handler, dict) or handler.get("type") != "command":
        return False
    if surface == "copilot":
        return (handler.get("cwd", ".") == "."
                and handler.get("bash") == f"python3 {script} --platform copilot"
                and handler.get("powershell") == f"python {script} --platform copilot")
    posix = f'python "$(git rev-parse --show-toplevel 2>/dev/null || pwd)/{script}" --platform codex'
    windows = (
        'powershell.exe -NoProfile -NonInteractive -Command "'
        '[Console]::OutputEncoding = [System.Text.UTF8Encoding]::new($false); '
        '$OutputEncoding = [Console]::OutputEncoding; '
        '$wikiRoot = git rev-parse --show-toplevel 2>$null; '
        'if (-not $wikiRoot) { $wikiRoot = (Get-Location).Path }; '
        f"python (Join-Path $wikiRoot '{script}') --platform codex" + '"'
    )
    return handler.get("command") == posix and handler.get("commandWindows") == windows


def _registered(groups: object, name: str, surface: str, edit_tools: set[str]) -> bool:
    if not isinstance(groups, list):
        return False
    for group in groups:
        if not isinstance(group, dict) or not _covers(group.get("matcher"), name, surface, edit_tools):
            continue
        handlers = group.get("hooks") if surface == "codex" else [group]
        if isinstance(handlers, list) and any(
            _command(item, surface, f"{HOOK_ROOT}/{name}.py") for item in handlers
        ):
            return True
    return False


def validate_hooks(root: Path, surface: str) -> Callable[[str], tuple[dict, str]]:
    """Check both command variants and return the bundled guard parser."""
    for script in sorted(HOOK_FILES):
        if not regular(root, script).is_file():
            raise ValueError(f"missing canonical hook: {script}")
    # A damaged installation must reach the file checks before importing helpers.
    common = load_tool("hooks/common.py")
    edit_tools = getattr(common, "EDIT_TOOL_NAMES", None)
    parse_guard = getattr(common, "parse_guard_config", None)
    if not isinstance(edit_tools, set) or not edit_tools or not callable(parse_guard):
        raise ValueError("invalid hook definitions in hooks/common.py")
    configs = {}
    for filename, event, name in registrations(surface):
        if filename not in configs:
            try:
                data = json.loads(regular(root, filename).read_text(encoding="utf-8"))
            except (OSError, ValueError) as exc:
                raise ValueError(f"{filename}: {exc}") from exc
            if not isinstance(data, dict) or not isinstance(data.get("hooks"), dict):
                raise ValueError(f"{filename}: expected a hooks object")
            if surface == "copilot" and (type(data.get("version")) is not int or data["version"] != 1):
                raise ValueError(f"{filename}: expected Copilot hook version 1")
            configs[filename] = data["hooks"]
        if not _registered(configs[filename].get(event), name, surface, edit_tools):
            raise ValueError(f"{filename}: invalid or missing {event} registration for {name}.py --platform {surface}")
    return parse_guard
