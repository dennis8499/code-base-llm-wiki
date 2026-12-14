# Intent routing

Match the deliverable before generic words such as “explain”, “analyze” or “review”.

| Intent | Request signal | Workflow |
| --- | --- | --- |
| Install | Install or upgrade on Codex or Copilot | [Install and upgrade](install-workflow.md) |
| Ingest | Document a path or an entire project in the Wiki | [Ingest](ingest-workflow.md) |
| Query | Ask how a feature works or where it lives | [Wiki-first query](query-workflow.md) |
| Lint | Check Wiki health, links or freshness | [Lint checklist](lint-checklist.md) |
| Functional exploration | 盤點目前功能、入口與覆蓋 | [Source-first inventory](functional-exploration-workflow.md) |
| Codebase audit | 程式健檢、找邏輯缺陷 | [Static audit](code-audit-workflow.md) |
| ADR | Record an architecture decision | [ADR](adr-workflow.md) |
| Synthesis | Save cross-cutting analysis | [Synthesis](synthesis-workflow.md) |
| Visualize | Draw an interactive Wiki or codebase diagram | [Visualization](visualization-workflow.md) |
| Archaeology | Trace a change or its Git history | [Code archaeology](code-archaeology-workflow.md) |

## Resolve overlaps

- Create and maintain individual business process, rule and requirement pages through Ingest.
- Query and Lint use [follow-up actions](follow-up-actions.md) for a concrete preview and one confirmation.
- Legacy Guide pages remain readable. Save new cross-cutting analysis through Synthesis.
- Use the requested review workflow for a branch or release diff. For a current-code static audit, follow the audit workflow.
- For framework changes, also read [framework maintenance](framework-maintenance.md).

## Examples

- 「說明建立任務的流程」 reads the Wiki index first. Source review fills gaps, and any save remains a preview until selected.
- 「盤點所有現行功能，只回報」 inventories current files and entrypoints even without a Wiki, then reports coverage and gaps in chat.
- 「程式健檢，只回報」 traces current entrypoints and targeted Git history, then reports `BUG-*`, `RISK-*` and `BIZ-*` with coverage in chat.
- 「整理取消訂單的業務規則頁」 selects Ingest for the requested page and relevant source evidence.
