# Wiki-First Query Workflow

Query is read-only until the user selects a concrete follow-up preview.

Query uses only Wiki pages and repository source files. It must not connect to
live databases or invoke database tools, MCP servers, apps, or CLI fallbacks.
Questions that require current database state remain explicit unverified gaps.
The tgrep source-discovery wrapper is intentionally out of scope for Query;
Query does not use tgrep to discover or rank source files.

## Steps

1. Read `wiki/index.md`.
2. Read the 1–5 pages most likely to answer the question. Use History and `retired` pages only for historical questions.
3. Inspect their listed sources only when the Wiki is missing, stale,
   contradictory, or too vague.
4. Answer with `[[wiki-page]]` references, backticked source paths, and labeled
   inference or gaps.
5. When the result meets the eligibility rules, append the bounded
   recommendation block from [Follow-up actions](follow-up-actions.md).

The recommendation block suggests a separate operation; it does not write or
enter another workflow automatically. Persistence remains an explicit operation.
Once a previewed action is selected, follow that reference through its
mapped workflow and checks. That selection is the write confirmation; do not
ask the same Ingest or Synthesis question again within its scope.

## Completion Criterion

The query is complete when every material conclusion is supported by a Wiki
page or source path; contradictions and gaps are
visible; eligible durable or corrective follow-ups are clearly offered; and no
file state was changed during the Query phase. A selected follow-up is complete
only after its separate authorized workflow and verification finish.
