### ogy-xnsw0, ogy-xnsw0r1 Mapping presence follows the leaf rule (2026-12-15)

Deterministic regression only; **untested as an agent eval**. Question: do
independent additions and deletions of mappings, including empty mappings,
survive reviewed switches? Primary engineering metric: incorrect mapping
presence in the card or saved content. Adoption requires zero across both
layouts and answer surfaces, full v3, coordinator replay and its bare gate.
This corrects the mapping-presence claim in the earlier ogy-xnsw0 record;
that record and its 44 leaf cases remain unchanged.

Before the source fix: **24 failures, 8 passing controls** (8.91 seconds).
After: **32 passed** (14.03 seconds). Exact Astra sequences cover an empty
fact independently added to an existing or answer-created term, and a proposal
independently deleted after clear/ask. Longer chains add another event; controls
restore genuinely changed presence in both directions. Every case checks card
text, reload and sealed after-image equality. Retained term/fact identities
remain unreserved, and an inspected put can subsequently describe the fact.
The initial test run also exposed a test setup error reading options as a field;
it was corrected before the failing-first measurement above and source edit.

Because `fix-the-class` requires the same rule for every leaf,
`independent_edits` now applies its three-way rule to mapping presence, tracked
by a unique sentinel path across predecessors. Surviving leaves always keep a
mapping present. One reconstruction remains; no second function or Snapshot
field. Only transitions.py changes in production, plus the marker-set type
annotation needed for the sentinel. Existing tests and goldens are unedited.

Ruff check/format and pyrefly pass. Full v3: **3,964 passed** (274.61 seconds,
four workers). Eval-record tests: **28 passed**. KB check: ok; 25 questions
waiting and 126 historical dropped items. Recorded today: zero answers,
zero with a note; no new delegated answers. transitions.py has 235 lines
(largest function 42); the new test file has 94 (largest function 31).
Verdict: deterministic scenarios adopted; coordinator gate/replay remain.
WHAT ELSE: coordinator owns the bare gate and independent replay. Astra finding
3 (constructed scalar/mapping shape changes reclaiming protected descendants)
is deferred as directed; no accepted public-write reproduction was reported.
Finding 4 remains ogy-3qnkq: incoming ancestor deletion must classify removal
of independent descendants as replaced. Neither follow-up is changed here.
No Git operations or bead status updates.
Record: ogy-xnsw0, ogy-xnsw0r1.
