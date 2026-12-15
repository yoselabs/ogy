### ogy-xnsw0, ogy-xnsw0r2 Leaf timelines stop at the first gap (2026-12-15)

Question: does leaf rollback stop older answers from reclaiming independently
emptied or deleted mappings? Primary engineering metric: disagreement with the
specified timeline in cards, sealed after-images or reloads. Adoption requires
zero disagreements across the two layouts, batch/CLI answers, seeded oracle
and full v3, plus ruff, pyrefly and eval-record checks. **Deterministic
regression only; untested as an agent eval.** The historical round-1 record is
unchanged; its presence-marker mechanism is replaced, not extended.

Original source: **24/24 new blocker cases failed** (39.60 seconds); the
independent flat oracle also failed at chain 5 (0.16 seconds). Fixed source:
**187/187 focused tests passed** (52.95 seconds), including **162 existing
switch cases kept unedited** and the 24 new regressions. Each blocker checks
card text, sealed after-image/reload equality and identity availability.
The seeded property test checks **300 chains**, 100 with no outside edit and
200 allowing independent edits, over depth-at-most-three trees, keys a/b/c,
missing values, empty mappings, lists and scalar leaves. Final standalone
result: **1 passed in 0.18 seconds**. Both raw leaf rollback and canonical
rebuild match the separately written iterative oracle. All three invariants
pass: no-edit restoration, latest-gap leaf preservation, and no invented
paths. Preservation is checked before children-win EMPTY normalization.

The old recursive merge function, independent-path set and presence marker
are deleted. One flatten/rollback/rebuild pipeline remains, with no new
Snapshot fields or module state; {} is the leaf-map EMPTY value. Source caps:
237 lines, longest function 42 lines, complexity within 12. Ruff check/format
and pyrefly pass. Full v3: **3,989 passed** (314.66 seconds, four workers).
Record convention and merge validation use `tests/test_eval_merges.py`.
KB check passes; no KB changes. Verdict: deterministic timeline adopted for
the requested cases; coordinator replay and bare gate remain unrun here.

WHAT ELSE: Astra finding 3 remains a mixed-shape validation boundary, and
finding 4 remains ogy-3qnkq's incoming ancestor-deletion attribution. Both are
left alone. No model-performance metric measured; no Git or bead status
operations performed, and no `just check` run.
Record: ogy-xnsw0, ogy-xnsw0r2.
