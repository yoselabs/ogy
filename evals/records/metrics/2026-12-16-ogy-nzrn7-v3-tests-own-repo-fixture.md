### ogy-nzrn7 v3 tests take a Git repository fixture of their own (2026-12-16)

Question: do v3 tests run without the v1 fixture plugin, with the same tests collected?
Primary metric: collected ids before and after (6,970 and 6,970, identical); v3, MCP, contract and
template tests green with `tests.v1_fixtures` unregistered (4,805 passed, 2 errors fixed).

No stochastic runs. Verdict: adopt.
Record: ogy-nzrn7.
