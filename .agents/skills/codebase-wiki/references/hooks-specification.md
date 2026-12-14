# Hook Specification

This file documents the three canonical Codebase LLM Wiki hooks shared by the
Copilot and Codex entrypoints. Platform differences belong in configuration and
the required `--platform codex|copilot` argument.

## Hooks

| Hook | Event | Script | Purpose | Side effect |
| --- | --- | --- | --- | --- |
| `wiki-session-init` | Session start | `wiki-session-init.py` | Summarize bounded Wiki statistics and recent operations for audit/context. | Writes a session state Markdown file. |
| `wiki-write-guard` | Before edit tools | `wiki-write-guard.py` | Deny writes outside the configured wiki/framework boundary. | No persistent state. |
| `wiki-log-reminder` | After edit tools | `wiki-log-reminder.py` | Detect wiki page edits that may require a `wiki/log.md` entry. | Appends a JSONL audit entry. |

## Platform Configuration

| Platform | Configuration | Event names | Platform argument |
| --- | --- | --- | --- |
| GitHub Copilot | `.github/hooks/*.json` | `sessionStart`, `preToolUse`, `postToolUse` | `--platform copilot` |
| OpenAI Codex | `.codex/hooks.json` | `SessionStart`, `PreToolUse`, `PostToolUse` | `--platform codex` |

All configurations invoke
`.agents/skills/codebase-wiki/scripts/hooks/{hook-name}.py`.

For Codex, `SessionStart.matcher` filters the `source` value. The canonical
configuration covers `startup`, `resume`, `clear`, and `compact`; after root
session compaction, a matching `compact` hook runs before the continuation.

Codex starts hook commands from the session cwd. Each POSIX command first uses
`git rev-parse --show-toplevel` to locate the canonical script and falls back
to `pwd` only for a non-Git installation started at its root. On Windows,
`commandWindows` uses `powershell.exe -NoProfile -NonInteractive`, resolves the
same Git root, falls back to `Get-Location`, and joins the script path with
`Join-Path`. This keeps Git subdirectory invocation, spaces, non-ASCII paths,
and 8.3/full-path aliases within the same root boundary.

## Matched Edit Tools

Both platforms should route these edit tools to write guard and log reminder
when the platform supports matcher filters:

```text
apply_patch|Edit|Write|create|create_file|edit|editFiles|str_replace|str_replace_editor|multi_replace_string_in_file|replace_string_in_file|write
```

Codex can also match `Bash`, but shell-command parsing is not a complete write
policy. Read-only agents must use an explicit read-only sandbox; hooks are a
defense-in-depth guardrail rather than a replacement for platform sandboxing.

## Input Contract

Scripts accept JSON from stdin. They support these payload shapes:

- Codex-style `tool_name` / `tool_input`.
- Copilot-style `toolName` / `toolInput`.
- Serialized `toolArgs` as an object or JSON string.

Path extraction checks `filePath`, `file_path`, `path`, `targetPath`,
`target_path`, `files`, and file paths embedded in `apply_patch` text.

## Output Contract

- Allow decisions may output `{}` or `{"permissionDecision": "allow"}`.
- Deny decisions include top-level `permissionDecision` fields for Copilot and
  `hookSpecificOutput` for Codex.
- Codex context and deny decisions use `hookSpecificOutput`; Copilot-compatible
  top-level fields remain emitted where its adapter requires them. Audit files
  are still written because not every platform injects hook output into agent
  context.

## Audit Paths

| Platform | Primary path | Fallback path |
| --- | --- | --- |
| GitHub Copilot | `.github/hooks/logs/` | `.github-hook-logs/` |
| OpenAI Codex | `.codex/hooks/logs/` | `.codex-hook-logs/` |

## Session Context Budget

SessionStart emits at most 30 lines and 4 KiB of UTF-8. It includes page type
and status counts, up to five stale/placeholder paths, up to three recent
operation headings, and an index navigation pointer. It does not inject page
bodies, frontmatter blocks, index contents, or raw log entries.

## Write Guard Modes

`wiki-write-guard.py` reads `wiki_guard.mode` from the entrypoint config:

- Codex: `.codex/config.toml`
- Copilot: `.github/hooks/config.toml`

Allowed values:

- `wiki-only`: allow Wiki writes only. This is the fail-closed default for
  installed target codebases. Legacy `target` is accepted as this mode.
- `coexist`: allow any explicit in-repository edit and emit audit context for
  non-Wiki paths. This does not broaden task authorization; raw sources remain
  read-only during Wiki tasks.
- `framework`: allow `wiki/`, `.codex/`, `.agents/`, `.github/`, `docs/`,
  `samples/`, `tests/`, `tools/`, `scripts/`, `codebase-wiki.toml`, and approved root governance/release files.
  Use this only when maintaining the Codebase LLM Wiki framework repository.

The guard and Doctor validate the complete TOML file. Use a literal `mode` key under
`[wiki_guard]`. A dotted `wiki_guard.mode` key alone does not activate broader
permissions. Missing or invalid configurations, including duplicate keys, fail
closed to `wiki-only` and produce a Doctor error. Doctor compares the effective
mode with the installed setting and checks both command variants for all three
events. Additional registrations may coexist. Host activation still needs a
separate check.

Windows absolute edit paths are accepted when their resolved target stays within
the repository; drive-relative and outside-repository paths remain rejected.
For an `apply_patch` move, the guard checks both the original path and the
destination against the configured mode.
Durable Wiki edits use the writer/CAS workflow in
[resource-safety.md](resource-safety.md); the path hook does not replace that lock.
