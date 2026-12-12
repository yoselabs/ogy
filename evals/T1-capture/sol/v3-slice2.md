# Read-only v3 accepted-gap matching

Untested as an agent eval (ogy-w4pr). Deterministic matching only; no capture-quality metric, owner approval,
authority validation or behavioral comparison is claimed. The syntax addition in `docs/thoughts/rethink/design-v3.md`
remains **proposed, slice 2**; P5's behavior was already agreed.

`tests/test_v3.py` checks the CLI against `tests/fixtures/v3/delegate-missing` with the bounded-exception decision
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

T1's frozen `entries/` has no effective acceptance; its twelve C5d and two C5f findings must remain unchanged:

```sh
just ogy3 check evals/T1-capture/sol/entries
```

Follow-ups: `src/ogy/v3/model.py` needs the eventual history-backed answer projection; `src/ogy/v3/cli.py` still
implements slice 1's thin structural claim rather than the separate observation, approval and verification claims.
