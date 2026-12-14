# Slice 15 · T1 under the revised parameter boundary

## Round 7: explicit effect identities

The owner selected refusal for anonymous parts inside effects and for identical
anonymous siblings. Primary deterministic metric: R1 refusals for anonymous
steps, outcomes, options and flow entries inside effects, with direct and filled
lists and positive explicit-target controls. Adopt at zero failures, preserved
retirement/reservation/fill/ordinary-allocation guards and bare `just check` exit 0.
Because `one-owner-per-fact`, the existing shared patch validator owns the
refusals; seed provenance and cross-preview sharing are removed. **Untested as an
agent eval**: deterministic tests only, without model arms or capture scoring.

All eight refusal cases failed before the code change; the explicit-target and
reorder controls passed. The allocation and transaction suites now pass 185 cases.
The round-6 anonymous-sharing expectations below are superseded by the owner's
answered refusal rule. Their detached seed field, registry sharing state and
propagation are removed; both explicit reservation passes and live-only retirement
remain. Ordinary allocation, fills, markers and sparse patches remain covered.
Golden fixtures and expected outputs are unchanged. Final bare gate status is
reported at handoff.

## Round 6: complete reservation pools

Question: do explicit effect entry addresses reserve base-wide ids, while matching
anonymous live and hypothetical seeds retain one identity across batch boundaries?
Primary metric: failures across combined, reversed and split submissions, including
null effects, cross-kind entry ids and opposite-priority outcomes. Adopt only at
zero failures, unchanged round-4/5 regressions, and bare `just check` exit 0.
Because `fix-the-class`, allocation retains the shared projection and validation
path. No spec or decision changes. **Untested as an agent eval**: deterministic
regressions only; no model comparison, blinding or capture-quality measurement.

Fourteen intended assertions failed before the fix: twelve explicit-address
cases (including null and cross-kind effects) and the two decision-first split
cases. Four initial combined/reversed anonymous-seed controls passed. Additional
live-first and identical-content explicit-id controls guard the boundary.
The expanded allocation, transaction, patch, protection, snapshot and assignment
suites pass 474 cases; final gate status is reported at handoff.

The existing schema walk now reserves effect target entry addresses before root
allocation. Detached snapshots retain generated local seed provenance, so an
anonymous hypothetical id is not mistaken for an explicit reservation after a
preview boundary. Actual live and removed identities retain their reservations;
generated counterpart seeds share identity. Removing an effect frees its
never-live entry reservation. Origin metadata is carried with the existing
detached identity history, not written into entry fields. Durable history remains
slice 18. The approved spec and proposed decision are unchanged.

## Round 5: live identities and hypothetical references

Question: do pending effects reserve allocation names without keeping removed live
parts alive? Primary deterministic metric: failures in the six retirement cases
and four submission shapes reported by Astra. Adopt at zero failures and bare
`just check` exit 0. Tests run before the fix. This remains **untested as an agent
eval**: no model arms, blinding or capture-quality measurement. The approved spec
and proposed decision stay unchanged.

Eight cases failed at their intended assertions before the fix: six retired
identities were resurrected, and the together/reversed submissions allocated the
unreserved seed. Split and explicit-option submissions passed as controls.
All ten now pass. A companion control verifies that removing an option does not
retire a hypothetical identity that was never live. Allocation and transaction
tests pass together: 153 cases. Retirement reads live target parts; the same
schema walk separately collects effect references for allocation reservations,
including effects below anonymous options. Detached history records only actual
parts. Durable removal history remains slice 18. No spec or decision was changed.

Bare `just check` passed: 2,756 Python tests and 38 shell scenarios. `ogy check`
is clean. This validates the deterministic adoption rule, not agent capture quality.

**Untested as an agent eval.** This is a deterministic recapture of frozen Sol T1,
applying the approved [T1 fold](../../../docs/thoughts/rethink/t1-fold.md), not a fresh
blind discovery run. The original delegate source copy is unavailable in this checkout.
Sol and Astra remain frozen. No owner answer or agent authority is manufactured.

Question: can an ordinary v3 `put` bootstrap the revised T1 candidate while keeping
the business parameters and exposing the detached caller's missing responsibilities?
Because `one-owner-per-fact`, allocation feeds the existing transaction, projection,
inspection and R3 protection path. There is no additional validator or writer.

Primary deterministic metric: acceptance failures in `tests/test_v3_allocation.py`.
Adopt only at zero, with 38 revised entries, exactly four retained parameters,
the original fourteen C5d/C5f findings, no R1/R2/R3 or unresolved-link findings,
and bare `just check` exit 0. Retained ids must survive list and batch reordering;
same-batch creations must resolve, and sparse patches must retain omitted fields.
These criteria were written before running the recapture.

Scenario: the frozen [T1 input](../input/SOURCE.md) and [Sol capture](../sol/entries).
The fold is the classification key. Roles and quota fallback restrict accepted inputs
and retry eligibility; startup wait bounds an observable operation; the unknown
follow-up deadline remains an owner question. Model/effort defaults, provider order,
execution timeout, activity cap, port, idle lifetime and polling interval remain in
configuration. Source locations and unknown revisions remain observations, not assent.
The four result-responsibility/timing/late-result/access questions remain with the owner.
Delivery of an id or desktop notification still does not handle the eventual report.

There are no model arms, question-budget comparison, blinding, scorers or agreement
measurement. Capture quality, discovery and over-asking remain untested under the
[eval protocol](../../README.md). This single recapture supports only deterministic
compatibility with the revised boundary.

Reproduce with `uv run python evals/T1-capture/revised/capture.py --write`, then
`just ogy3 put evals/T1-capture/revised/empty --preview --file evals/T1-capture/revised/batch.yml`.
The script uses the ordinary `preview_batch`; it never saves a knowledge base.
`batch.yml` is the replayable input, and `findings.md` records computed findings.

| Deterministic observation | Frozen Sol | Revised candidate |
|---|---:|---:|
| Entries | 54 | 38 |
| Parameters | 20 | 4 |
| C5d/C5f call handling and timing findings | 14 | 14 |
| C4/C6 reason and data findings | 32 | 23 |

Initial delivery: the eight allocation/preview cases failed before code; the ninth T1 case
failed before its replay artifact existed. All nine acceptance cases now pass;
the CLI and allocation run passes 89 cases. The earlier focused transaction,
inspection and protection run passed 155 cases. The full gate's Python suite
passes 2,690 cases. Final gate validation is reported at handoff.
This supports the folded capture representation;
it does not measure whether a fresh agent discovers the gap.

For allocation, `address: pain` with `create: {area: work, says: ...}` requests an
entry id; `address: pain/lost-work` supplies one explicitly. Omit local ids on new
options, steps, outcomes or flow entries to request them. Preview returns every
entry and allocated id under `# candidate`, together with the base metadata.
Carry those ids on subsequent edits; the tool preserves them regardless of order
or changed wording. Sparse patch semantics remain those in the
[design spec](../../../docs/thoughts/rethink/design-v3.md). Explicit
addresses can refer to other creates anywhere in the same complete batch.
Initial id seeds canonicalize child collections as unordered multisets without changing
their stored order. Indistinguishable anonymous siblings require explicit ids.
Entry ids remain base-wide; local ids and keys use their owning entry and collection.
Detached snapshots retain known identities, including retired ones; explicit local
resurrection is R1. Durable removal recovery after reload remains slice 18.
Binding is once: a supplied marker stays a marker, even if another binding has its name.
Supplied complete fields use full-schema validation after required ids are allocated.
Authored sparse patches retain their separate deletion semantics.

The v1 `put` remains unchanged. Its duplicate command is reserved for phase 5 removal.
Atomic persistence belongs to slice 16; durable records, real receipts, answers and
authority remain in their planned slices. The reload mismatch ogy-ul5v is intentionally
unchanged in round 4. Nonfinite allocation seeds remain supported; protected-prescription
fingerprinting remains ogy-uy2y. The any-yaml U+0085 loss is separate shelf work.

## Review correction

Earlier review measurements are retained in the ledger and metrics history. Their
outside-effect refusals, recursive binding and qualified reorder guarantee were
incorrect contract changes. Those results do not establish preservation of main.
Round 4 below supersedes those conclusions while retaining their audit links.

## Approved fill boundary restored

Round 3 correctly preserved option markers but still changed main by refusing direct
fills. Round 4 restores main's acceptance tests; the reload defect awaits the owner
under ogy-ul5v. This heading remains for earlier ledger references.

## Round 4: preserve main

Primary deterministic metric: contract/identity regression failures. Adopt only at
zero, with unchanged R1–R3 behavior and bare `just check` exit 0. Nineteen valid
regressions in the initial review run, one same-owner alternative-order companion
and one raw-marker-parser control were seen red before their fixes. Full-schema
controls retain the schema-valid empty proposal; a record fill with `why: null`
is invalid. The expanded focused run passes 308 cases.
Final gate results are reported at handoff. This remains untested as an agent eval.

| Main contract | Regression |
|---|---|
| Direct fills remain saveable; reload is separate work | Four explicit/anonymous, preview/save cases retain the known read-entry failure |
| Bind once | Supplied `a: {fill: b}` stays a marker while an authored `b` binds independently |
| Supplied fields use their complete schema | Facts/states containing null records and a record containing null prose refuse; authored deletion still saves |
| Reserve removed local ids and keys forever | Six id/key classes cannot be explicitly resurrected after an inspected removal |
| Local identity is qualified by its owner | Unrelated flows, combined/split batches and reordered alternatives retain ids and references |
| Reordering never changes identity | Anonymous outcome reordering needs no supplied parent id; indistinguishable siblings refuse |
| R1 names the failing member | Subject and structured occurrence identify either position correctly |

The global local-id pool is replaced by one owner-qualified registry. Full field
validation reuses `validate_field`; it is deferred only until supplied collections
have their required ids. The blanket literal-output check and recursive binder are
removed. Existing projection, inspection, protection and full-check paths remain.
The spec restores the unconditional reorder sentence and `binds ... once`; its two
remaining allocation notes are explicitly derived from main lines 15 and 225.

### Separate bug notes

ogy-ul5v remains reproducible with this original anonymous-step batch:

```yaml
- address: flow/f
  create:
    area: work
    steps:
      - does: {fill: job}
```

Preview returns a candidate with an allocated step id. Rendering that entry and
passing it through `read_entry` fails with `entry.steps[0].does: expected text`.
An explicit `id: work` on that step exhibits main's same mismatch. The owner must
decide the contract in ogy-ul5v; slice 15 adds no refusal or reload workaround.

Round-4 B3 is any-yaml losing U+0085 (`"x\u0085y"` becomes `"x y"` on YAML
round-trip). It is separate shelf work; no writer workaround or dependency change
is made here. Original T1 captures and replay artifacts remain unchanged.
