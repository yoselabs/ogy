### ogy-dup-checks orphaned entries, same-sets pairs, similar decisions shown on put (2026-12-19)

**Untested as an agent eval**; deterministic checker rules and a print on `put`. The owner answered `decision/drop-lists-dependents` with `check-orphans` and `decision/same-sets-pairs-flagged` with `both`; `decision/duplicate-decisions` (`shown-on-put`) was answered earlier and never built.

Design. (1) New hint `C4d.orphaned-entry` (owner, nonblocking): a live entry with `because` whose every reason is a decision answered `drop`, `dropped`, `retire` or `retired`, or an address no longer present (withdrawn). C4a is a blocking hole and the link check names one missing target, neither says "every reason is gone", so a new hint. An entry with one live reason, and a dropped decision itself, are not flagged. (2) New hint `C8b.same-sets-pair`: two decisions with an option each whose whole `sets` mapping is equal (same fingerprint); one finding per pair, on the first address, naming the second. Options of one decision never pair. (3) `ogy put` prints, for each created decision, `similar to <new>: <existing> (why)`: existing decisions that share the area and a `sets` address, or at least half of the question's main words (Jaccard over words of four letters or more, minus a short stop list). Cheap: one pass over the decisions, no index. (4) No kind, field or verb change.

Real KB (docs/kb, 665 entries, 539 decisions): 89 decisions answered drop or retire; 9 orphaned entries (inspection-preserves-declarations, permanent-ids, quick-look-one-band-deeper, v3-owner-inputs-delegation, parameter/inspection-context, parameter/inspection-detail, parameter/task-label, term/inspection-projection, term/inspection-request); 1 same-sets pair (removal-end-line, what-a-removal-records); the shown-on-put rule would have listed 8 pairs among all 539 decisions.

Tests: tests/test_v3_similar.py.
Record: ogy-dup-checks.
