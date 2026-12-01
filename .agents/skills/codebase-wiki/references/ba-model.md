# BA model v1

The verifier accepts up to 1 MiB of UTF-8 JSON. Use the top-level schema
`codebase-wiki-ba-model/v1`, `document_sha256` (lowercase SHA-256 of the BA
bytes), and `tables` and/or `flows`. Optional `assumptions` contain short
strings with BA or source references. A model includes at least one table or
flow. Named items use portable ASCII `id` and nonempty `refs` with original
IDs, headings or line ranges.

## Domains and expressions

Declare each variable as `{"type":"boolean"}`,
`{"type":"integer","min":0,"max":2}` with inclusive bounds, or
`{"type":"enum","values":["open","done"]}`. Include domain values that can
represent failures. Express each business limit as a separate invariant.

Expressions use scalar JSON values, `["var","count"]` or an array beginning
with an operator. Operators are `eq`, `ne`, `lt`, `le`, `gt`, `ge`, `add`,
`sub`, `and`, `or`, `not` and `if` (condition, true value, false value).
Use equal types for comparison and integers for ordering and arithmetic.

## Decisions and flows

- A table has `id`, `refs`, `inputs`, `complete`, and `rules`. Each rule
  has `id`, `refs`, `when`, and a typed `outcome`. All matched rules apply.
  Different outcomes give a counterexample. Use `complete: true` when the BA
  requires a decision for every declared input.
- A flow has `id`, `refs`, `state` domains, `initial` states, and `actions`.
  Each action has `id`, `refs`, `when`, and a `set` map of variables to
  expressions. One action evaluates all updates on the old state.
  Model reads and writes as separate actions when they can interleave.
- Optional `invariants` and `goals` contain `id`, `refs`, and boolean
  `expect`. Invariants hold in every visited state. Goals ask whether a state
  is reachable. Provide `terminal` to mark intentional stops. An omitted
  terminal predicate leaves deadlock coverage open.

The result includes model and BA hashes, assumptions, coverage, and witnesses.
A flow witness names its initial state index and ordered actions.
An update outside the domain or exhaustion of 30 seconds, 10,000 states, or
100,000 evaluations leaves coverage partial. A positive witness remains useful
on a partial run. Unreachability requires completed exploration.
