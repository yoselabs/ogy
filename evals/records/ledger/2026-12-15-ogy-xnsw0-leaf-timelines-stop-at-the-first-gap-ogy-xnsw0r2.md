### ogy-xnsw0, ogy-xnsw0r2 Leaf timelines stop at the first gap (2026-12-15)

Deterministic regression only; **untested as an agent eval**. Question: do
independently emptied facts and deleted proposals survive older answer events?
Primary engineering metric: discrepancies between the leaf timeline definition,
review card, sealed after-image and reload. Adoption requires zero discrepancies
across both layouts, batch/CLI answers, the seeded oracle and the existing v3
suite, with ruff, pyrefly and eval-record checks passing. This supersedes the
round-1 mechanism claim, preserving every earlier observation unchanged.

Failing first, before production edits: **24 failures / 24 blocker cases**
(39.60 seconds), plus the property test failing at generated chain 5 (0.16
seconds). Eight cases cover independently emptied answer-created facts on
existing and answer-created terms; sixteen cover deletion after a temporarily
restored proposal descendant, empty/populated baselines and an extra answer.
All use inspected puts, both layouts and both answer surfaces, checking card
text, reload, sealed after-image equality and unreserved identities. Retained
facts also accept a later inspected description.

Because `fix-the-class` requires replacing the leaking presence heuristic,
`independent_edits`, its `independent` set and `PRESENCE` are deleted.
`restored_value` collects recorded images latest first, flattens them, stops each
leaf at its first gap and rebuilds once. The three helpers are `flattened`,
`restored_leaves` and `rebuilt`; literal {} represents EMPTY without module
state. Children win over EMPTY, and no surviving path means absence.
`restored_entries` and its identity/area handling are unchanged. Mixed
scalar/mapping histories remain validation's responsibility; no special case
or Snapshot field was added. Production changes only transitions.py: **237
lines, 12 functions including the method, longest function 42 lines**, within
the complexity-12 lint cap.

Fixed focused suite: **187 passed** (52.95 seconds), including all **162
unedited existing switch cases**, the 24 new cases and the property test.
The final property test passes **300 seeded chains** in **0.18 seconds**:
100 without outside edits and 200 allowing edits between events and after the
last. An independently written iterative flattening/oracle checks raw leaf
rollback and the canonical rebuilt result. Invariants check exact first-image
restoration without outside edits, preservation at every latest-image gap and
no invented leaf paths. Leaf invariants precede rebuild because surviving
children can replace an EMPTY marker, as required by the definition.

Ruff check, repository format check and pyrefly pass. Full v3: **3,989 passed**
(314.66 seconds, four workers). Eval-record validation uses
`tests/test_eval_merges.py`. KB check passes; 25 questions remain open, 777 work
items remain, and `ogy dropped` lists 126 historical items; no KB edits or
answers were made. The coordinator's bare gate and replay remain external to
this requested validation; `just check` was not run.

WHAT ELSE: Astra finding 3 (constructed mixed scalar/mapping history) remains
outside this fix; finding 4 remains ogy-3qnkq, incoming ancestor-deletion
attribution. Neither bead was changed. No repository Git operations or bead
status changes. Verdict: requested deterministic scenarios pass; no
agent-performance claim.
Record: ogy-xnsw0, ogy-xnsw0r2.
