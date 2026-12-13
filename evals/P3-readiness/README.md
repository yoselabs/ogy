# Three barriers and readiness, slice 14

2026-12-13; ogy-f1eo and ogy-ldge. **Untested as an agent eval.**
This is deterministic acceptance coverage, not an agent comparison or a measurement
of capture quality. No owner decision, receipt or authority is inferred.

Question: can the existing check compose save, handoff and scoped claims without
losing diagnostics or implying owner verification? Primary metric: deterministic
acceptance failures. Adoption requires zero, `just check` exit 0 and the frozen
T1 counts of 14 C5d/C5f and 32 C4/C6 unchanged. There are no agent arms, scorers,
question budgets or statistical claims.

Frozen scenarios: `evals/T1-capture/sol/entries`, `tests/fixtures/v3/pet-shop` and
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
