### ogy-alfvx One schema lookup, one answer state, one call display (2026-12-15)

Question: does removing three duplicated lookups change any v3 behaviour?
Primary metric: failing tests; adoption needs zero and no test weakened.

Before and after: 4358 of 4358 v3, contract, eval-merge and deletion-wave tests
pass; the only test edits are two import lines moved to `ogy.v3.schema` and the
deleted helper module. Copies of the field-merge expression: 10 to 1. Answer
state computations: 3 to 1. Call display builds per card: 2 to 1. Ruff and
Pyrefly clean. No ontology or agent-performance claim; no stochastic runs.
Verdict: adopt.
Record: ogy-alfvx.
