---
name: codebase-wiki
description: >
  Route codebase Wiki queries, functional inventories, static code audits, and
  verification of supplied requirements. Use for install/upgrade, ingest, lint,
  visualization, ADRs, synthesis, BA/SA/SD documents, NotebookLM export and Git archaeology.
---

# Codebase LLM Wiki

## Select the workflow

1. Match the requested project and deliverable in [intent-routing.md](references/intent-routing.md).
   Read the selected workflow completely, then its required schemas, templates and scripts.
   For changes to this framework also read [framework-maintenance.md](references/framework-maintenance.md).
2. Follow that branch's source order and authorization in `capabilities.json`. Query starts at
   `wiki/index.md`. Codebase audit is the explicit current-source-first exception to Wiki-first
   lookup. Functional exploration and NotebookLM export also scan current sources, even without a Wiki.
   To verify supplied requirements, read the document and trace its claims to code.
3. Treat source code, configuration, existing documents and commit messages as read-only evidence.
   Keep author intent, verified behavior, inference and gaps distinct. Before local Git inspection,
   large scans or durable writes, read [resource-safety.md](references/resource-safety.md).

## Authorization and coverage

- Query and default archaeology answer in chat. When offering a Query follow-up, use
  [follow-up-actions.md](references/follow-up-actions.md). Selecting a concrete preview authorizes
  that bounded Ingest or Synthesis operation through verification.
- Functional exploration inventories the current project and reports in chat by default. Full
  Ingest, exploration and static audit each reconcile their own inventory. Record unread paths,
  exclusions and drift. Audit findings use `BUG-*`, `RISK-*` and `BIZ-*`.
- Follow the routed workflow for other writes. An explicit visualization request authorizes one
  evidence-bound artifact and its companion Wiki transaction.

## Complete the selected branch

Apply its completion criterion and deterministic checks. Cite Wiki pages as `[[page-name]]`
and source paths in backticks. For durable writes preserve user-authored notes and use
[frontmatter-spec.md](references/frontmatter-spec.md) and the [page template](references/page-types.md).
Use real repo-relative paths or `sources: []`, `derived_from` for Wiki evidence, and a fresh
`source_digest` for major evidence-page updates. Synchronize `wiki/index.md` on page addition,
deletion, rename or major update. Append one valid [log operation](references/log-operations.md)
per durable Wiki or framework update. Report changed files, index/log updates, checks and remaining gaps.

## Output style

Use [Claude Code Concise](https://code.claude.com/docs/en/output-styles#concise) for progress,
answers and human-readable artifacts on both hosts. Start with the result. Simple answers take
one to three sentences. Preserve required sections, findings, evidence, limitations, errors
and safety confirmations in full. When the user explicitly requests or selects `output-style`,
load that Skill and only the references for the selected mode.
