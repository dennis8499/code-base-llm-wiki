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
| Verify requirements | 驗證指定 Markdown 的規則、流程或可行性 | [Requirements verification](ba-verification-workflow.md) |
| BA | Produce a business analysis document | [Business analysis](business-analysis-workflow.md) |
| SA | Produce solution-neutral system requirements | [System analysis](system-analysis-workflow.md) |
| SD | Describe architecture views and design decisions | [System design](system-design-workflow.md) |
| NotebookLM | Export a source pack for NotebookLM | [NotebookLM export](notebooklm-export-workflow.md) |
| Archaeology | Trace a change or its Git history | [Code archaeology](code-archaeology-workflow.md) |

## Resolve overlaps

- A supplied requirements document and a request to check it select verification, including untitled Markdown without IDs.
  A BA generation request selects Business Analysis. Clarify bare `BA` when the deliverable is unclear.
- NotebookLM export takes precedence over BA/SA wording. Choose the named export profile when specified.
- Query and Lint use [follow-up actions](follow-up-actions.md) for a concrete preview and one confirmation.
- Legacy Guide pages remain readable. Save new cross-cutting analysis through Synthesis.
- Use the requested review workflow for a branch or release diff. For a current-code static audit, follow the audit workflow.
- For framework changes, also read [framework maintenance](framework-maintenance.md).

## Examples

- 「說明建立任務的流程」 reads the Wiki index first. Source review fills gaps, and any save remains a preview until selected.
- 「盤點所有現行功能，只回報」 inventories current files and entrypoints even without a Wiki, then reports coverage and gaps in chat.
- 「程式健檢，只回報」 traces current entrypoints and targeted Git history, then reports `BUG-*`, `RISK-*` and `BIZ-*` with coverage in chat.
- 「驗證這份需求文件」 starts from that document and verifies rules against code. A request to save authorizes a Wiki report.
- 「把 BA 匯出給 NotebookLM」 previews the full safe project, obtains one confirmation, then completes knowledge updates, readiness and the local pack.
