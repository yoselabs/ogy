### ogy-ihzq Pending answers preserve effective policy (2026-12-15)

Deterministic regression only; **untested as an agent eval**. Question: can a
conditional answer wait without changing policy, then close through the one
reviewed answer transaction? Primary engineering metric: discrepancies in
effective values, pending work, immutable accounts, displayed clarification
edges and non-history bytes. Adoption requires zero discrepancies in both
layouts, green v3 and eval-merge tests, ruff and pyrefly.

The first new-suite run was red: 44 failed, 12 passed. The expanded scenario
suite covers first assent, five/pending-three/three/five, rejection, hedges,
unresolved fills, absent creates, nulls, independent edits, authority, mixed
batches, stale reviews, exact clarification edges.
The final pending suite passes 62 cases (16 test functions), and both fresh
capture cases pass. Ruff check, ruff format and pyrefly pass. The full v3 run passes 4,110 cases;
eval-merge validation passes. Literal
publication tests first exposed lost comments and an added absent envelope;
history-only publication now uses the existing staging/verify/rollback path.
No source functions were added or deleted. Only the answer-help golden changes;
review goldens are unchanged.

Verdict: adopt after the bare gate and Astra replay. The CLI input-path tripwire now classifies
--pending and --note (one existing test, two lines). A strict pending-image codec rule was tried and dropped:
six existing import cases accept pending accounts that reference retired content with unequal images, so the rule
needs an owner decision and test alignment (ogy-gjxd5). Pending correction semantics are ogy-cnbfl; ogy-x0xzn keeps
only the remaining named refusals. No Git operation ran in the build; Astra replay is pending.
Record: ogy-ihzq.
