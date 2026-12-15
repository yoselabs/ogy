### ogy-yaehv Confirmation compares content with same_literal, not == (2026-12-16)

Question: does the v3 confirmation treat a live value of another type (3 vs 3.0, 1 vs True)
as changed content, and is there any other `==` on literal content in v3? Primary metric:
tests per type pair at the changed site; adoption rule: each fails on main, passes now.

Scenario: `transitions.confirmation` compared `content(projected, t) == content(snapshot, t)`,
so True == 1 and 3 == 3.0 let a live copy of another type pass as "the option in force".
Audit of every `==`/`!=` in `src/ogy/v3` on literal content: `Record.__eq__` already uses
`same_literal`; the other comparisons are on fingerprints and references (strings or None),
ids and paths (strings), key sets, or `remaining != value` in `review_baselines.baseline_lines`
(`remaining` is `value` minus covered fields, so never differs by type alone; display only,
left as is, no observable difference to test). `transitions.py:153` was the only site.

Arms: main versus `same_literal` at the confirmation.

Results: five type pairs (3/3.0, 1/True, 0/False, 1.0/True, 3/"3") in both layouts:
8 of 10 fail on main (the string pair already differs under ==), all pass now. 4641 v3,
mcp and contract tests pass.

Verdict: adopt. Deterministic fix, not a model-quality measurement.
Record: ogy-yaehv.
