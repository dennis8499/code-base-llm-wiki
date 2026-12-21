# Bounded evidence and Wiki writes

Use these helpers for local Git evidence, large-source discovery and every
authorized durable Wiki update. Parallel analysis may share evidence; one writer
commits pages, index and the operation log together.

## Local Git evidence

Run history commands through `scripts/offline-git.py --root <repo> -- <command>`.
For example, use `-- log --follow --name-status -- src/service.py` or
`-- show --format=fuller --stat --patch <sha>`. The helper allows local evidence
commands, disables lazy fetching, prompts, fsmonitor and external diff/textconv,
and stops the process tree after 30 seconds or 8 MiB of combined output.
It ignores inherited Git repository, worktree, index, object-store, shallow-file
and graft-file overrides, so the requested root and its history remain the source
of the evidence.
`--timeout` and `--max-output-bytes` can explicitly bound a larger authorized
query. A missing object or exceeded budget remains a history/coverage gap;
narrow the path/range instead of fetching automatically.

## Scanner and snapshot

The shared scanner still enumerates ignored, untracked and nested sources.
It hashes and UTF-8 decodes one bounded stream per safe file. Configure
`scan_max_file_bytes` (default 64 MiB) and `scan_max_total_bytes` (default 256 MiB)
in `[scanner]` in `codebase-wiki.toml`. Both must be positive integers. A source beyond either
budget is recorded as unreadable/blocked, so full Ingest remains
partial. Increase the explicit budget or resolve the source; an exclusion is
not an equivalent completion result. The total allowance charges actual bytes
read, including binary, invalid UTF-8 and oversized-file failures. Once it is
exhausted, discovery continues without opening subsequent sources. Reads start
at 8 KiB and grow to at most 1 MiB after full chunks, avoiding large allocations
for small files while keeping one stream for hashing and decoding. Exact total
boundaries require a current regular-file EOF observation; otherwise the file
remains blocked. Excluded-directory summaries consume at
most 4096 entries plus one lookahead, without reading excluded contents.

Standalone scans, full Ingest and functional exploration use the explicit
`--profile` when supplied. Otherwise they read `scan_profile` from the selected
repository, defaulting to `target`. Record the effective profile in inventory
snapshots and resolve it again when validating. Full Ingest always includes tests.

Keep `scan_profile`, `exclude_paths`, `analysis_include_tests`, `business_source_paths`,
`scan_max_file_bytes`, `scan_max_total_bytes` and the legacy `output_directory`
setting directly under `[scanner]` in `codebase-wiki.toml`. A recognized key at
the root or in another table is an error, even with an explicit profile.
Read legacy flat or `[notebooklm]` settings from `notebooklm.toml` only when
the new file is absent. Migrate custom output locations to `exclude_paths`.
Never follow linked configuration files or silently ignore invalid settings.

## Wiki transaction

The Wiki snapshot, index, and installer source inventory stop when a directory or item cannot be inspected. The actual file
enumeration propagates errors as well as the earlier validation, because a
directory may become unreadable between those operations. The session summary
marks an incomplete inventory instead of reporting a partial count. On Windows a path
beyond the current Python runtime's supported limit can cause this error; use a
shorter checkout path or enable long-path support before retrying. Do not treat
an incomplete tree as a successful snapshot or installation inventory.

1. Capture `python .agents/skills/codebase-wiki/scripts/wiki-write.py snapshot
   --root .` before preparing the authorized page preview.
2. Preserve user content and prepare one JSON plan in the OS temporary directory:

   ```json
   {
     "schema": "codebase-wiki-write/v1",
     "snapshot": {"wiki/index.md": "<sha256>", "wiki/log.md": "<sha256>"},
     "writes": {"wiki/index.md": "<complete index>", "wiki/modules/example.md": "<complete page>"},
     "deletes": [],
     "log_append": "## [YYYY-MM-DD] ingest | Subject\n\n- Affected pages: [[example]], [[index]]"
   }
   ```

   Keep the complete captured snapshot, including unchanged files. `writes`
   contains UTF-8 text and includes the synchronized index. Use
   `rebuild-index.py wiki --stdout` for a read-only index rendering when needed.
   The transaction appends one operation, preserving the entire existing log
   body; only its frontmatter date advances. An initial missing log receives
   the standard log header.
3. Validate the complete proposed Wiki without touching the real Wiki:

   ```powershell
   python .agents/skills/codebase-wiki/scripts/validate-write-plan.py --root . --plan <temporary-plan.json>
   ```

   This stages the plan in an isolated temporary directory and checks frontmatter,
   source freshness, the appended log, index consistency and deterministic lint.
   Every check must pass before writing. If any check fails, correct the complete
   plan and validate it again; do not apply a partial plan or append a second log
   to repair the same operation.
4. Apply the validated plan with `wiki-write.py apply --root . --plan
   <temporary-plan.json>`, then run the routed semantic review and verify the
   committed result. If the snapshot changed, refresh the preview and rebuild the
   complete plan.
   Raw sources stay outside the write surface. The helper does not authorize
   additional content or replace review of the staged page text.

An OS lock rejects a second writer. Full-Wiki compare-and-swap rejects additions,
deletions and edits after the preview, including during staging. Refresh the
preview and retain newer content on conflict. Use the canonical `wiki/index.md`
path and supply the log entry through `log_append`. Staging and the journal
restore interrupted writes and stop on a newer edit. A resolved journal is
retired before best-effort staging cleanup. Shell/editor writes that bypass the
helper do not participate in its lock, so use the transaction for Agent Wiki
persistence. Readers verify their
snapshot; the file transaction does not promise isolation for unlocked readers.

An index write requires the canonical `wiki` directory without links.
From a sibling directory, `../wiki` works just like `wiki/../wiki` from the
project root. Doctor and the index writer inspect each directory before
processing the next `..`. A path such as `link/../wiki` is rejected when
`link` is a symlink or Windows junction. For custom directories use read-only
`--check` or `--stdout`.
Standalone `rebuild-index.py wiki` also uses the writer and appends an `update`
operation. Batch Wiki work uses `--stdout` and includes its index in the one
combined transaction rather than creating an additional index-only operation.

Keep `.codebase-wiki-write.*` as generated, ignored local state when configuring
the target repository. Wiki operations do not edit the target's ignore policy.
