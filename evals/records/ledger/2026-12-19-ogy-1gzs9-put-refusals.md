### ogy-1gzs9 `put` refuses a stale pick, an unnamed removal and a reasonless creation (2026-12-19)

**Untested as an agent eval**; deterministic refusals. The owner answered `decision/stale-pick-guard` (refuse-stale-chose), `decision/label-matches-effect` (null-names-address) and `decision/reason-at-write` (refuse-create).

Design. (1) New R1 rules `stale-pick`, `unnamed-removal`, `create-needs-reason`, raised by `refuse_slips` in the new `src/ogy/put_refusals.py` and run in the candidate check of `preview_batch`. (2) They look only at decisions the batch creates or patches; an empty-member batch (`ogy answer`) never trips them, and the legacy entries are not re-examined. (3) Stale pick: a touched decision whose `proposal.chose` is not an option answered in force (answers imported with the batch count), unless the options change or the stale chose is left as it was. (4) Unnamed removal: a new or changed option whose `sets` null an address must carry that address, its id or its last `/` or `#` segment in its label or `says`, case-insensitively. (5) Create: a new decision must be in the C4 `grounded` set, or be a constitution decision with no `because` (a principle); creating a pain is not examined. (6) No new kind, field or verb. Against docs/kb today: 0 stale picks, 93 unnamed removals, 176 ungrounded decisions; none refused, since only the batch's own writes count.

Tests: tests/test_v3_put_refusals.py (refuse and allow for each).
Record: ogy-1gzs9.
