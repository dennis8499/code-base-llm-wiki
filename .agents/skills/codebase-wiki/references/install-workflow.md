# Install and upgrade

1. Choose `install` for a new target or `upgrade` for an existing target, and `--surface codex` or `--surface copilot`.
2. Run `scripts/install-framework.py` without `--apply`. Use `--format json` to review `managed`, `changes`, `preserved`, `conflicts`, and `obsolete_paths`.
3. Keep the default `wiki-only` guard for a dedicated Wiki session. Choose `--guard-mode coexist` when the target also uses ordinary coding sessions.
4. Resolve two-sided conflicts, then re-run with `--apply`. `install` seeds the starter Wiki; `upgrade` preserves the existing target Wiki.
   The managed `AGENTS.md` block preserves local instructions outside the block. The legacy `.codebase-wiki/` directory is reported as obsolete for review.
5. Verify the chosen adapter and Wiki from the target root.

When both managed fingerprints converge against a known baseline, advance only the state.
Divergent edits block the entire apply. Recovery checks the full before and after hashes,
including text outside managed markers, before undoing any active transaction. Preserve
files, journal, stage and backups for manual review on conflicts or active v1 journals.

Contract v9 retires only listed framework files whose bytes still match the
recorded installation fingerprints. Local edits and unknown ownership block
apply. Upgrade leaves target Wiki pages, project configuration and previously
generated data untouched. The legacy scanner configuration remains readable.

## Verify an installed target

Run `python -B .agents/skills/codebase-wiki/scripts/doctor.py --root . --format json` for read-only diagnostics. Exit 1 indicates warnings and 2 indicates errors. Verify host trust separately.

Doctor checks the installed upstream fingerprint map, three event registrations and the effective guard mode without running the target hooks. Local edits are allowed. Upgrades do not require starter Wiki fingerprints. For malformed enum values, read `frontmatter` details for the page and field. Standalone targets use filesystem checks, including inside a parent repository. Ordinary `..` navigation is supported without crossing links.

Doctor requires both `wiki-write.py` and `wiki_transaction.py`. For installed targets it checks their upstream fingerprint entries too. It checks the Hook files before loading its own `hooks/common.py`. A missing helper produces an adapter error with exit code 2, including when running the installed Doctor itself. Use the indicated file path to preview an upgrade from a complete package. Doctor does not run the target writer or repair files.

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

## Completion criterion

Report the installed surface and guard mode, preserved content, conflicts and obsolete paths.
Finish when the selected adapter and shared Skill are present and the target checks pass.
