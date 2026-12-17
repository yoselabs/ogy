### ogy-0h5fu A merged principle keeps the constitution's area (2026-12-17)

**Untested as an agent eval**; deterministic, from Astra's replay of #217. v3 knows a principle only by its area, so a principle merged into a decision now places the entry in the principle's area (`principles`), not the decision's: docs/kb keeps its 12 principles (they were 7).
A reason a merged entry names the host itself is dropped (rigid-where-checked inherited its rule's reason as a self-reference). v3 accepts the decision with its options and answers there: 0 invalid, the answer replay and `ogy check` run.
Result: 12 principles before and after; 179 of 586 answers carried (error-first, made-for-minds 2, rigid-where-checked 3 carried; deterministic-first and words-from-known-tools listed for their own reasons).
Tests: tests/test_convert_merge.py (the constitution keeps its decisions; no self-reference).
Record: ogy-0h5fu.
