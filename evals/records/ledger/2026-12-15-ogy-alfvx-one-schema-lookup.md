### ogy-alfvx One schema lookup, one answer state, one call display (2026-12-15)

Question: can three duplicated lookups in src/ogy/v3 become one each with no
behaviour change? Primary metric: v3 and contract tests green, unchanged.
Adoption rule: the same 4358 tests pass before and after; no test edited beyond
its imports.

Scenario: [1] D-A8: nine copies of the rule "common fields plus the kind's
fields, strict or tolerant" become `schema.fields_of(shape, strict=)`; the test
helper `tests/v3_schema.py` goes. [2] D-A33: search, read-back and the review
card each recomputed the effective/pending sets and chose a state word; now
`assignments.answer_states` is the one place, each caller keeps its own wording.
[3] D-A9: the card built its call display twice from the same snapshot and
targets; `baseline_lines` now takes the built lines.

Arms: original versus shared helpers. No CLI file touched (lane C), no
transitions or history file (lane F).

Results: 4358 v3, contract, eval-merge and deletion-wave tests pass; Ruff and
Pyrefly clean; D-A5 (selection and card both compute reopened reasons) is not done:
the two calls sit in cli_review.py, lane C.

Verdict: adopt. Deterministic refactor, not a model-quality measurement.
Record: ogy-alfvx.
