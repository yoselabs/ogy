### ogy-lmh64 The switch oracle computes independent edits from the operations and has a two-decisions family (2026-12-15)

Question: does the oracle disagree with production on each reported loss? Primary engineering metric: strict
xfails that fail as expected, both layouts. **Deterministic regression only; untested as an agent eval.**

Result: 5 reproductions x 2 layouts = 10 xfail(strict) (put-and-revert, three two-decision orders, equal instants)
and 36 oracle cases pass unchanged. No agent-effectiveness claim.
Record: ogy-lmh64.
