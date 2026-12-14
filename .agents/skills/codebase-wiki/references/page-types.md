# Page Type Catalog

Choose one active page type, then load its exact asset. Page shape lives in the
asset; field validity lives in `frontmatter-spec.md`. The legacy Guide row is a
read-only compatibility exception and has no creator asset.

| Type | Use when | Asset | Extra required fields |
| --- | --- | --- | --- |
| `overview` | High-level codebase purpose and major areas | `assets/overview-template.md` | — |
| `business-process` | An end-to-end actor/trigger/outcome business flow | `assets/business-process-template.md` | `process_id`, `actors`, `coverage_status`. New process traces also set `analysis_status` and `gap_classification` |
| `business-requirement` | A testable business requirement | `assets/business-requirement-template.md` | `requirement_id`, `capability_id`, `applies_to`, `evidence_state`, stable `AC-*` IDs. New traces set `analysis_status` and `gap_classification` |
| `business-rule` | A condition/decision/exception rule applied to business processes | `assets/business-rule-template.md` | `rule_id`, `applies_to`, `evidence_state`. New traces set `analysis_status` and `gap_classification` |
| `architecture` | Components, data flow, or deployment | `assets/architecture-template.md` | — |
| `module` | A logical directory, package, or bounded area | `assets/module-template.md` | — |
| `entity` | A key class, service, endpoint, or table | `assets/entity-template.md` | — |
| `pattern` | A repeated, evidence-backed implementation pattern | `assets/pattern-template.md` | — |
| `decision` | An architecture decision and rationale | `assets/adr-template.md` | `decision_date`, `decision_status` |
| `dependency` | A significant external package | `assets/dependency-template.md` | `package_name`, `version` |
| `guide` (legacy, read-only) | Existing Guide pages remain parseable; do not create new Guide pages | — | — |
| `synthesis` | Durable cross-cutting analysis | `assets/synthesis-template.md` | — |
| `synthesis` (Codebase audit) | Static functional-capability and entrypoint audit across current source, configuration, transactions, logic/state contracts, and targeted Git history | `assets/code-audit-template.md` | Local report, stable `FUNC-*` capability rows, `BUG-*`/`RISK-*`/`BIZ-*` IDs, source-backed coverage, rerun states, historical evidence, gaps, and preserved user notes |
| `synthesis` (function catalog) | Optional technical capability coverage for traceability or legacy Wiki maintenance | `assets/project-function-catalog-template.md` | tags include `function-catalog` |
| `index` | Wiki navigation root | `assets/index-template.md` | `sources: []`, `tags: [index]` |
| `log` | Append-only activity history | `assets/log-template.md` | `sources: []`, `tags: [log]` |

## Selection Rules

- Create an Entity page for externally exposed handlers/services, persisted
  models, or symbols reused across several modules.
- Create one Business Process page per end-to-end actor/trigger/outcome flow and
  one Business Rule page per independently queryable condition or decision.
  Use Business Requirement for observable behavior with acceptance criteria.
  All three can be maintained via Ingest without a separate catalogue.
- Keep `status: retired` pages at their original paths for historical links.
  They are not candidates for routine updates or evidence of current behavior.
- Create Pattern and Dependency pages only when source evidence supports
  project-specific behavior or risk.
- Do not create new Guide pages. Preserve existing `type: guide` pages as
  legacy read-only Wiki data; use Synthesis for durable analysis.
- New or major evidence-backed pages populate `summary`; pages with raw
  `sources` also populate `source_digest`. Wiki-only derivation uses
  `derived_from`, not `sources`.
- Reuse an existing page when its identity matches; preserve authored notes.

## Completion Criterion

Selection for a new page is complete when exactly one active asset was loaded,
its type/path matches `frontmatter-spec.md`, and every retained section is
supported or marked as a gap. Reading an existing legacy Guide requires no
asset.
