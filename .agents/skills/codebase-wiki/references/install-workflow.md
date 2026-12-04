# Install and upgrade

1. Choose `install` for a new target or `upgrade` for an existing target, and `--surface codex` or `--surface copilot`.
2. Run `scripts/install-framework.py` without `--apply`. Use `--format json` to review `managed`, `changes`, `preserved`, `conflicts`, and `obsolete_paths`.
3. Keep the default `wiki-only` guard for a dedicated Wiki session. Choose `--guard-mode coexist` when the target also uses ordinary coding sessions.
4. Resolve two-sided conflicts, then re-run with `--apply`. `install` seeds the starter Wiki; `upgrade` preserves the existing target Wiki.
   The managed `AGENTS.md` block preserves local instructions outside the block. The legacy `.codebase-wiki/` directory is reported as obsolete for review.
5. Verify the chosen adapter and Wiki from the target root.

## Verify an installed target

Check `AGENTS.md`, `.agents/skills/codebase-wiki/SKILL.md` and `wiki/`. Codex also has `Codex.md` and `.codex/hooks.json`.
Copilot has `.github/copilot-instructions.md`, `.github/prompts/` and `.github/hooks/`.
To activate hooks, use the host setup in [Hook specification](hooks-specification.md).

```text
python .agents/skills/codebase-wiki/scripts/validate-frontmatter.py wiki
python .agents/skills/codebase-wiki/scripts/check-stale.py wiki .
python .agents/skills/codebase-wiki/scripts/validate-log.py wiki/log.md --repo-root .
python .agents/skills/codebase-wiki/scripts/lint-wiki.py wiki --repo-root .
python .agents/skills/codebase-wiki/scripts/rebuild-index.py wiki --check
```

On Windows x64, also run `python .agents/skills/codebase-wiki/scripts/tgrep-search.py --check`.
The framework checkout uses `scripts/parity-check.py` to compare both adapters and the release configuration.
For a NotebookLM pack, use the [export workflow](notebooklm-export-workflow.md).

## Completion criterion

Report the installed surface and guard mode, preserved content, conflicts and obsolete paths.
Finish when the selected adapter and shared Skill are present and the target checks pass.
