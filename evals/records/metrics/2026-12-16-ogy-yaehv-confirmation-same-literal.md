### ogy-yaehv Confirmation compares content with same_literal, not == (2026-12-16)

Question: does the confirmation reject a live value of another type? Primary metric:
type-pair tests failing on main and passing now.

Before: 8 of 10 new parametrized cases fail on main (3/3.0, 1/True, 0/False, 1.0/True in two
layouts). After: 10 of 10 pass; 4641 targeted v3, mcp and contract tests pass. One site
changed (`transitions.py:153`); the audit of other `==` on literal content found none that
can differ by type. Deterministic; no stochastic runs.
Verdict: adopt.
Record: ogy-yaehv.
