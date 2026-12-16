# Read-only v3 accepted-gap matching

Untested as an agent eval (ogy-w4pr). Deterministic matching only; no capture-quality metric, owner approval,
authority validation or behavioral comparison is claimed. The syntax addition in `docs/thoughts/rethink/design-v3.md`
remains **proposed, slice 2**; P5's behavior was already agreed.

`tests/test_v3.py` checks the CLI against `tests/fixtures/v3/delegate-missing/entries` with the bounded-exception decision
in `tests/fixtures/v3/gap-decisions/accepted.yml`. Scenarios leave it answered, unanswered, rejected, result-only or
timing-only. `gap-decisions/new-worker.yml` adds an unreviewed completion: four accepted gaps remain visible,
and only the new completion blocks. Changed call identity/action, changed completion meaning and a nonexistent
chosen option cannot inherit acceptance. Checks remain read-only.

Review regressions (same bead, untested as an agent eval):

- `test_ready_includes_granting_decision_integrity`: a broken granting decision blocks readiness.
- `test_unidentified_recipient_cannot_be_accepted`: missing, unknown, empty and unresolved recipients stay holes.
- `test_completion_handling_does_not_accept_missing_description`: the same completion needs distinct handling and description acceptances.
- `test_bounded_gap_acceptance` and `test_new_completion_is_outside_reviewed_gap`: compare exact accepted and outstanding lines, including independent timing.
- `test_gap_acceptance_does_not_cross_qualified_calls`: identical spawn steps in launch and resume share no exceptions.
- `test_invalid_obligation_kind_result_is_refused`: invalid kind/result combinations fail with R1.

Four reported defects were reproduced before their fixes. Qualified-call matching already existed; the new fixture
guards it. Proposed obligation syntax now uses `kind: handling|description|timing` instead of checker codes.

Round 2 remains untested as an agent eval. `test_granting_closure_findings_block_readiness` compares plain check
with readiness across all five gap variants and six mutations: decision uses, option-created outcome, unchosen
option reference, patch reference, cyclic decision chain and referenced flow structure. The first five mutations
exposed fifteen failures before the fix. Readiness now follows every decision reference and retains option-created
addresses when filtering findings, including addresses absent from the live snapshot.

The supplied `answer.chose` projects an effective selection; it is not an authenticated receipt. Full history,
authority, stale-answer refusal and protection of reviewed option meaning still belong to the future write path.
No v1 model or KB entries are changed.

The root-cause round replaces field-selected closure links with one recursive schema-driven extractor,
including nested records and option patches. C1 uses the same extractor and declared typed constraints.
Every reference contributes both graph directions, regardless of entry kind. Finding address tuples carry the
subject and named addresses; readiness never reads diagnostic prose. Area names alone are not addresses.

Parameter-patch and foreign-coverage counterexamples were seen red before the fix. Their fixtures isolate the
parameter and coverage connections, respectively. A new parameter field is checked and traversed without an
extractor change; replacing diagnostic wording preserves filtering, including a finding whose subject is outside
the closure. The forty generated comparisons and unrelated-flow converse remain. This round is untested as an
agent eval; no capture metric changed.

The final C1 round declares link types in the schema: malformed declared references are checked even when
they do not resemble addresses, and text fields never contribute references. The new-field test declares
its link type once. Patch targets carry a distinct role so a removal target can resolve against the original
snapshot while every reference to it resolves against the projected snapshot. Surviving snapshot references
to removed entries are checked too. Six regressions were seen red before the fix: malformed `applies_to`,
`defers` and contract `inputs`, two removal cases, and unrelated flow prose naming `flow/worker`.
The forty generated comparisons remain. This is untested as an agent eval.

T1's frozen `entries/` has no effective acceptance; its twelve C5d and two C5f findings must remain unchanged:

```sh
just ogy3 check evals/T1-capture/sol/entries
```

Follow-ups: `src/ogy/v3/model.py` needs the eventual history-backed answer projection; `src/ogy/v3/cli.py` still
implements slice 1's thin structural claim rather than the separate observation, approval and verification claims.

The option-patch round (2026-12-13) replaces partial patch validation with the base entry validator and
C1 on each option-produced snapshot. Null removes fields or entries, mappings merge, and creations
must supply required fields. Changed decisions recurse against their own produced snapshots; repeated
snapshot/option pairs stop recursion, with a depth bound for growing chains. Findings retain entry and
option addresses for readiness. Existing creation scenarios now supply required areas explicitly.
`tests/test_v3_patches.py` reproduces all three supplied bypasses, and covers own creations, nested
creations, required fields, duplicate local identities, address changes and self-patches.
This round remains untested as an agent eval; no capture metric changed.

The projection comparison round (2026-12-13) uses one full plain-check function for base and
option-produced snapshots, including global identities, R1, C1, flow and state checks. Each option
reports only findings absent from its parent projection, compared by check id and structured
addresses; diagnostic text does not define identity. Nested options use their own parent baseline.
The supplied unrelated-C1 false block, duplicate-identity miss and call-coverage miss were seen red
in `tests/test_v3_patches.py`; nested versions of both misses and parent-finding isolation also pass. Existing creation tests use
distinct entry identities, and the closure scenario now expects projected C5 findings alongside C1.
Both v3 test files pass (186 scenarios), and frozen T1 still prints twelve C5d and two C5f spawn
findings. This round is untested as an agent eval; no capture metric changed.

The finding-identity round (2026-12-13) removes the changed-entry filter from recursive
projection checks: an unchanged decision's option must still resolve after another option
removes its target. Finding identity includes check id, subject, field path and structured
addresses, excluding diagnostic text. Schema-driven links retain nested field paths and list
occurrences; `proposal.chose` and `answer.chose` are local option picks and add no addresses.
The schema's other local identities declare records rather than references; text fields such
as `Destination.complete` and `Entry.via` remain outside address extraction.
All three supplied regressions were reproduced red in `tests/test_v3_patches.py`, including
both pick fields, with additional field-path and repeated-reference cases. T1 still prints
twelve C5d and two C5f spawn findings. Untested as an agent eval; no capture metric changed.

The recursion round (2026-12-13) moves direct option validation into the full plain check.
Each projection reports only findings absent from its own parent, preserving field-path identity.
Traversal applies each decision/option pair once per path, recursing only into options introduced
or changed by the parent patch, with the depth guard retained. Null patches are idempotent removals;
typed references to removed entries still fail. Applied paths are attached once.
The unused-entry removal and unrelated answered-option false blocks were reproduced red, together
with a new nested option whose existing fault must not be reported again after its patch.
All 197 v3 scenarios pass, and T1 retains twelve C5d and two C5f spawn findings.
Untested as an agent eval; no capture metric or model comparison changed.
