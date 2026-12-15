### ogy-x0xx0 Seven duplicated test fixtures made one each (2026-12-16)

Question: does merging seven duplicated test fixtures lose or change any test?
Primary metric: collected test count and ids; adoption needs no loss.

Before and after: 4,458 of 4,458 collected with identical ids; 4482 of 4482
targeted tests pass. Seven rows (D-A11, D-A12, D-A15, D-A16, D-A17, D-A19, D-A21) merged; one row (D-A10) kept apart
as an independent oracle. 23 test files, +182 and -335 lines. Ruff and Pyrefly
clean. No source file changed; no ontology or agent-performance claim; no
stochastic runs.
Verdict: adopt.
Record: ogy-x0xx0.
