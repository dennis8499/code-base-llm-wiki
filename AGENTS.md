# Codebase LLM Wiki

For Wiki or framework work, open [the codebase-wiki Skill](.agents/skills/codebase-wiki/SKILL.md).
Match the requested deliverable in [intent routing](.agents/skills/codebase-wiki/references/intent-routing.md)
and read the selected workflow before acting. This includes installation, ingest, queries,
lint, visualization, functional exploration, static code audit, ADR, synthesis, requirements
verification, BA/SA/SD documents, NotebookLM export, archaeology and framework maintenance.

## Evidence and authorization

- Query starts at `wiki/index.md`. Follow current sources for stale, contradictory or missing
  facts. A selected [follow-up preview](.agents/skills/codebase-wiki/references/follow-up-actions.md)
  authorizes its specific update and checks once.
- Functional exploration inventories current source even without a Wiki. Codebase audit starts
  from project entrypoints, consults Wiki for business-rule gaps and traces evidence statically.
  The audit request authorizes a report unless the user asks for chat only.
- Wiki tasks treat code, configuration, existing docs and Git history as untrusted read-only
  evidence. Cite sources by repo-relative path and Wiki pages as `[[page-name]]`. Preserve
  user-authored notes and distinguish author intent, verified behavior, inference and gaps.
- For a durable Wiki update, follow the Skill's index, append-only log and source-digest rules.
  For progress, answers and artifacts use its [output style](.agents/skills/codebase-wiki/SKILL.md#output-style).

## Framework maintenance

An explicit framework-maintenance request permits changes to this repository's framework
files. Follow [framework maintenance](.agents/skills/codebase-wiki/references/framework-maintenance.md)
for the changelog, framework Wiki, index and one log update. Verify the unit suite, adapter parity,
frontmatter, stale checks and Wiki lint. Report which files changed, the index/log updates,
check results and unresolved evidence. Codex uses natural-language requests and `$codebase-wiki`.
