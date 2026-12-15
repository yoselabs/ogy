### ogy-xnsw0, ogy-xnsw0r1 Mapping presence follows the leaf rule (2026-12-15)

Question: does mapping presence obey the leaf preservation rule across older
answer events? Primary engineering metric: incorrect reviewed or saved mapping
presence. Adoption requires zero across both layouts, batch/CLI answers, full
v3, coordinator replay and its bare gate. **Deterministic regression only;
untested as an agent eval.** This corrects the presence claim of the prior
ogy-xnsw0 observation without changing its historical results.
Original source: **24 failures / 32 cases**, eight passing genuine-reversion
controls (8.91 seconds). Fixed source: **32 / 32 passed** (14.03 seconds).
Coverage includes both exact Astra failures, existing and answer-created terms,
longer predecessor chains, card/seal/reload agreement and identity reuse after
retaining an independently added empty fact. Ruff check/format and pyrefly pass.
Full v3: **3,964 passed** (274.61 seconds, four workers); eval-record tests:
**28 passed**. KB check passes. Verdict: deterministic scenarios adopted;
coordinator gate/replay remain.
WHAT ELSE: Astra finding 3 stays deferred for a public-write reproduction;
ogy-3qnkq still owes incoming ancestor-deletion attribution (finding 4).
No model-performance metric measured.
Record: ogy-xnsw0, ogy-xnsw0r1.
