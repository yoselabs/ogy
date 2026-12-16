# Three barriers and readiness, slice 14

## Projected state identity

2026-12-14; ogy-sr4b round-2 correction. **Untested as an agent eval.**
Question: can one projection walk preserve intermediate identity reservations,
terminate for nonfinite literals, and give checks and inspections identical states?
Primary metric: deterministic replay failures. Adoption requires zero, previous
linearity and 32/33-depth bounds, the six-line disclosure, and bare `just check`
and `just ogy check` exit 0.

Nine cases in `tests/test_v3_patches.py` and `tests/test_v3_inspections.py` cover
the full replay. Six fail before repair and three are passing controls:

| Scenario | Before | After |
|---|---|---|
| Short creates, undo removes, labelled short restores | Exit 0 | Reserved identity R1, exit 3, plain and ready |
| Inline NaN, eight remaining levels | Branches until depth refusal | Exactly one projection; C6a still blocks readiness |
| Inline positive/negative infinity | One projection | Unchanged |
| Positive/negative zero prescriptions, both answer orders | Binding chooses the first prescription | Unresolved and R2 in both orders |
| Candidate drops effects with `{}` or omits `sets` | Retains reviewed value; stale inspection saves | Base state remains an alternative; R2 refuses |
| Candidate explicitly writes the base value | R2 refuses | Unchanged |
| Self-selecting creation, depths 1/32, three answer modes | Intermediate implementation replays the newly selected creation | All six cases pass |

The restoration and nonfinite cases use the YAML loader. The NaN regression limits
the pre-fix walk to eight remaining levels before asserting one projection, so a
failed guard cannot launch the full exponential CLI traversal. With the guard green,
it also checks the public readiness CLI. Six companion cases cover self-selecting
creation at depths 1/32 in unanswered, inline and explicit history modes. Two
unanswered cases failed on an intermediate implementation by replaying creation
against its own output; all six now pass. All 1,366 v3 cases pass after repair.

An option's own parent origin still determines whether it changed. For the immediately
preceding choice, its input and actual output establish whether a source is already
represented by that step. Otherwise the source applies to the current state. One
structural comparison deduplicates the resulting states against the current state
and results for that same choice, including errors, reserved entry ids and reserved
parts. A no-op points to the current state and is not walked again. No ancestor can
suppress a genuinely restored candidate. NaN and
infinities have reflexive literal identity; signed zero and literal types stay distinct.

| Removed redundancy | Where its job goes |
|---|---|
| Candidate-only check traversal | The single source list and walk run every plain check, identity included |
| Raw candidate projection generator and identity-only source name | `projection_sources` owns candidate and surviving prescription origins |
| Ancestor effect suppression | Deduplication compares actual projected states, including reservations |
| Inspection-only empty-option filter and reprojection | Inspection consumes the walk's exact snapshots, including no-op candidates |
| Empty superseded prescriptions as binding alternatives | The source list filters fully superseded effects; real no-op choices remain |

No second check or inspection path remains. No fixture or readiness disclosure
implementation changes. No agent arms, prompts, model comparison, blinding or
capture measurement. Full gate results are reported at handoff.

## Equivalent projections across answer origins

2026-12-14; ogy-sr4b review correction. **Untested as an agent eval.**
Question: can origin-sensitive change detection preserve the original A1 check
without following a candidate and its equivalent prescription twice? Primary
metric: deterministic acceptance failures. Adoption requires zero, linear steps
for inline and explicit history answers, the existing 32-level boundary and fixed
six-line readiness list, plus bare `just check` and `just ogy check` exit 0.

The new cases extend `tests/test_v3_patches.py` and `tests/test_v3_inspections.py`:

| Scenario | Before this correction | After |
|---|---|---|
| Inline selected chain, depths 2/4/8/10 | 3/15/255/1,023 projections | 2/4/8/10 projections |
| Same chain with explicit history | 2/4/8/10 projections | Unchanged |
| Self-selecting leaf at depth 1 | Two projections | One projection |
| Self-selecting leaf at depth 31 | Extra projection | Exactly 31 projections |
| Self-selecting leaf at depth 32, plain and ready | False R1, exit 3 | Exit 0, exactly 32 projections |
| Ordinary leaf at depths 32/33 | Exit 0/3 | Unchanged |
| Independent edits at 1/2/4 choices | Inline exceeds its bound | History at most 4 projections per choice; inline at most 3 |
| Label-only edit after creation supersession | False R1, either answer order | Exit 0, either order |
| Binding under a reviewed id with a genuinely changed candidate | Displays only reviewed value | Unresolved; stale inspection reports R2 |

The 25 selected review cases show 14 failures and 11 passing controls before
repair. All pass afterwards, along with the retained original A1, survivor-match
and sibling cases (106 focused cases total). Observers count each projection
twice plus one root observation; the chain's leaf must be observed exactly twice.
The sibling assertions also forbid other choices' creations in each branch.

Origins still determine which parent may establish that an option is unchanged.
Once eligible, the same decision and option id with identical `sets` is one
projection per branch regardless of origin or label. Both recursive repetition
and same-level duplicate selection use this comparison. Complete reviewed effects
establish whether a root edit is real, preventing label-only replay of superseded
prescriptions. The original changed-candidate/surviving-prescription equality case
continues to project: its own parent has different effects.

Inspection bindings use the same `projection_steps` selection as identity checks,
retaining no-effect options for display. Conflicting effects under one displayed
choice id remain unresolved; labels alone do not invalidate a binding. The old
merged projection reader is removed. No fixture or readiness-list implementation
changes. No agent arms, prompts, model comparison, blinding or capture measurement.
Full gate results are reported at handoff.

## Candidate and prescription origins

2026-12-14; ogy-sr4b. **Untested as an agent eval.**
Question: does an edited nested candidate remain checked when it exactly matches
a partially surviving reviewed prescription? Primary metric: deterministic
acceptance failures. Adoption requires zero, unchanged frozen fixture exits and
the exact six-line readiness list, plus green `just check` and `just ogy check`.
Because fix-the-class, traversal identifies candidates by decision and option id,
and prescriptions by their answer id as well. Only equality with that same origin
in the parent can suppress a nested projection; reviewed root candidates compare
with their own complete reviewed options, never reconstructed survivors.

`tests/test_v3_patches.py` reproduces A1 with `long` partially superseded on
`flow/launch`, leaving its creation of `term/extra`. Waiting `short` creates
`actor/extra` and introduces a changed `long` that creates only `term/extra`.
Plain check and readiness must report R1 and exit 3, in both answer orders, with
an added label or a fresh id as controls. A companion asserts exact candidate to
survivor equality and observes the genuinely changed nested snapshot. Independent
edits at 1, 2 and 4 choices must project every changed child, keep other siblings
out of each branch and use at most four projections per choice (9, 17 and 33
checker observations, counting the root and two observations per projection).

Before repair, four CLI cases and both companion cases failed; both fresh-id
controls passed already. With the final sibling fixture, an in-memory restoration
of the old merged traversal also fails all three sibling/step-bound cases: nine
failures and two passing controls. After repair all eleven pass. Six frozen
fixture roots (three test fixtures and Astra's agreed/proposed and Sol's pet-shop
captures) preserve all sixteen plain/readiness exit codes. Archived captures
still exit 3. The six-line disclosure implementation and fixtures are unchanged.
No agent arms, prompts, model comparison, blinding or capture-quality measurement.
Validation: bare `just check` exits 0 with 2,692 Python tests and 38 shell
scenarios green; `just install` and `just ogy check` exit 0. Caps pass and the
exact ordered six-line readiness-list regressions stay green.

2026-12-13; ogy-f1eo and ogy-ldge. **Untested as an agent eval.**
This is deterministic acceptance coverage, not an agent comparison or a measurement
of capture quality. No owner decision, receipt or authority is inferred.

Question: can the existing check compose save, handoff and scoped claims without
losing diagnostics or implying owner verification? Primary metric: deterministic
acceptance failures. Adoption requires zero, `just check` exit 0 and the frozen
T1 counts of 14 C5d/C5f and 32 C4/C6 unchanged. There are no agent arms, scorers,
question budgets or statistical claims.

Frozen scenarios: `evals/T1-capture/sol/entries`, `tests/fixtures/v3/pet-shop/entries` and
the existing P5 and projection fixtures. None was edited. The keys are the
structured findings and existing field-bound approval/evidence selections.

Validation: `just check` exits 0 with 2,373 Python cases and 38 shell scenarios;
lint, types, architecture and size checks pass. `just install` and `just ogy check`
exit 0. Deterministic acceptance failures: zero. Earlier failures caught the old
barrier, display assumptions, integrity precedence and new-test setup errors.

`tests/test_v3_readiness.py` covers save eligibility, integrity-only handoff,
failed T1 readiness, independent results, exact current and recorded meanings,
unknown observations, explicit execution, outside work, global integrity and
unverified YAML choices. Fresh failing evidence passes V1a freshness but fails a
selected V1b success request. No readiness path implicitly runs a contract.
The existing full check retains projected C10a differences: requesting approval of
the hold with a proposed three-day option still exposes that option's mismatch with
recorded five days. Both exact meanings print; five days in the base is unchanged.

## Review regressions

The identity regression covers direct, nested and doubly nested prescriptions,
including replacements sharing an ancestor's option id. Each of id, kind and area
is tested as a rewrite, repeated value, removal and fill-in through all three
barriers. Changed contents are checked even when the option id was already applied;
identical option contents stop repeated projections and depth remains bounded.
Existing entries cannot receive identity fields
through sets; a projected create still supplies its initial area.

The evidence regression selects a fresh recorded result for parameter/hold and
checks the stale five-day projection's obligation displays that same evidence.
Findings preserve their original obligation subject through projections, so the
display uses V1a's subject without reconstructing it from the option path. Candidate
choices remain visible separately. Nine regression cases failed before repair;
the expanded targeted suite passes 243 cases. The full suite also caught a false
depth refusal for distinct effective prescriptions sharing an empty option id;
comparing ancestor contents fixes it, with 112 readiness/assignment cases passing.
Final `just check` exits 0: 2,434 Python cases and 38 shell scenarios pass. T1
plain check exits 0, readiness exits 1, and all seven finding counts below are
unchanged. `just ogy check` exits 0. This remains untested as an agent eval.

## Probe

| Check | Before | After |
|---|---:|---:|
| T1 plain check exit | 1 | 0 |
| T1 readiness exit | 1 | 1 |
| C5d / C5f | 12 / 2 | 12 / 2 |
| C4a / C4b / C6a | 14 / 17 / 1 | 14 / 17 / 1 |
| C1c unknown observations | 45 | 45 |
| C8a hints | 5 | 5 |

The only T1 contract change is its plain exit: holes remain visible and block the
applicable readiness claim, but permit handoff. Historical slice reports describe
their then-current exits; their finding expectations are unchanged. The original
T1 capture and frozen base are preserved for the fold.

Historical eval records that name the old plain exit remain unchanged:
`evals/T1-capture/sol/v3-slice1.md` (both commands exit 1 and the missing handoff
barrier), `v3-readiness.md` (plain exit 1 with the extra 32 findings),
`v3-observations.md` (plain exit 1 with 91 findings), and the slice 9 entry in
`evals/ledger.md` (plain exit 1 with 91 blockers plus five hints).
`v3-slice2.md` records the projection/closure tests whose plain-exit assertions
are listed below. Their recorded diagnostics and scoped-readiness results remain valid;
slice 14 supersedes only their plain-handoff exit policy and thin display limitations.

## Tests depending on the old exit

The following assertions change plain C-findings from exit 1 (or nonzero) to 0.
Readiness assertions and diagnostic identities remain; R1 remains 3.

| File | Tests |
|---|---|
| `tests/test_v3.py` | `test_delegate_capture_exposes_eventual_result_and_timing`, `test_detached_call_without_handling_is_incomplete`, `test_declared_obligations_are_checked`, `test_waiting_and_detached_calls_both_owe_result_handling`, `test_actor_recipient_has_unknown_success_even_with_failure_and_silence_handlers`, `test_state_move_cannot_cross_term_owners`, `test_missing_semantic_descriptions_remain_incomplete_drafts`, `test_detached_ack_must_be_immediate`, `test_silence_duration_requires_a_known_scalar`, `test_option_links_resolve_creations_in_the_same_option_only`, `test_proposal_must_pick_an_existing_option`, `test_granting_closure_findings_block_readiness`, `test_readiness_rejects_grant_and_incoming_start_bypasses`, `test_every_reference_joins_readiness_closure`, `test_new_address_field_is_checked_and_traversed`, `test_schema_references_and_option_removals` |
| `tests/test_v3_checks.py` | `test_new_checks_apply_to_option_snapshots_and_readiness` |
| `tests/test_v3_choices.py` | `test_unresolved_projected_destination_blocks_structure_and_readiness` |
| `tests/test_v3_findings.py` | `test_reviewed_outcome_keeps_option_path`, `test_answer_shape_is_agent_repair_and_missing_choice_requires_owner` |
| `tests/test_v3_observations.py` | `test_source_holes_block_observation_alone` |
| `tests/test_v3_patches.py` | `test_readiness_checks_owning_area_references_without_other_members`, `test_option_snapshot_recurses_into_replacement_with_same_id`, `test_option_snapshot_rejects_nested_removals_picks_and_addresses`, `test_unrelated_option_findings_do_not_leak_into_projection_readiness`, `test_option_does_not_inherit_unrelated_base_findings`, `test_unknown_sources_do_not_connect_unrelated_projection_findings`, `test_option_runs_identity_and_call_checks`, `test_nested_option_does_not_inherit_its_parent_findings`, `test_removal_checks_unchanged_decision_options`, `test_projected_answer_error_is_distinct_from_existing_proposal_error`, `test_local_option_pick_never_connects_unrelated_readiness` |
| `tests/test_v3_work.py` | `test_plain_check_distinguishes_status_lines_from_finding_codes` |

Display assertions also change in `tests/test_v3_checks.py` (clean and grounded
readiness, exact dependency explanation, call grouping and hints),
`tests/test_v3_findings.py` (metadata), `tests/test_v3_assignments.py` (outside
obsolete work stays visible), and `tests/test_v3_patches.py` (outside area members
and projected finding selectors). These retain exact diagnostic text and paths.
`tests/test_v3_execution.py::test_execution_flags_are_exact` and
`test_only_explicit_run_with_valid_claim_can_launch` now admit explicit execution
with readiness; invalid targets, abbreviated flags, implicit runs and help remain
guarded. The duplicate-answer regression exposed integrity precedence over target
validation; it remains unchanged and now passes through the global integrity barrier.

## Reading and follow-ups

The narrow choices are marked **proposed, slice 14** in
`docs/thoughts/rethink/design-v3.md`, “Barrier display”: keep explicit C10a/V1a/V1b
requests, add an explicit observation claim, label recorded choices unverified,
and permit readiness with explicit execution. The existing dependency closure,
full check and batch preview remain their single owners.

Agent comprehension of the report is unmeasured. Receipt-backed owner approval,
durable observations/results and history activation remain later slices 17–21;
the next planned work is the T1 fold in `docs/thoughts/phase3-slices.md`.
