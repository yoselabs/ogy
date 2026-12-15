# Slice 19 coverage audit and merge repair

The previous handoff's description of the removed coverage was too broad. Removing
inline answer encodings justified removing their encoding permutations, but did
not justify losing nested approval, numeric, readiness or identity regressions.
Those behaviors have been restored with history-backed scenarios.

This inventory compares the retained pre-slice-19 source files in `wt-112p/tests`
with this checkout, using Python ASTs and ordinary file reads, without Git commands.
It identifies **57 removed or renamed test functions** in six files. It is an
inventory of scenarios, not an assertion that each old parameter combination needs
a replacement: inline, explicit and mirrored storage are no longer three supported
encodings. Main's later inherited-fill additions are preserved separately below.

The replacements are in [history protection](../../tests/test_v3_history_protection.py)
(81 cases), [effective history](../../tests/test_v3_effective_history.py), and the
existing assignment, approval, history, mutation and protection suites. No golden
data changes in this round. The list below gives the disposition of every missing
function, followed by parameter/setup changes in files with no missing functions.

## The 5x56 merge test: exactly what changed

`test_v3_inspections.py::test_detached_unrelated_edit_preserves_projected_fills`:

- Removed only `answer: {chose: approved}` from the reviewed decision's setup.
- After writing that decision, `write_answer(root, "decision/policy", "approved")`
  writes the corresponding event and reviewed content through any-yaml.
- Added an assertion that effective history is present exactly in the `reviewed=True`
  variants, and that the unrelated edit preserves those effective answers.
- All original assertions remain: no integrity findings, unsaveable detached preview,
  hypothetical marker, exact inherited field/marker equality, unchanged source.
- All 16 parameters remain: reviewed/unreviewed × value/verify × API/CLI × two layouts.
  No other 5x56 test was edited, weakened or deleted.

The production merge keeps main's `if not snapshot.hypothetical` guard. Reapplying
reviewed policy to a detached hypothesis would erase inherited holes. History still
supplies all effective answers. A mutation replacing that guard with unconditional
projection causes exactly eight overlap failures in the migrated test; restoring
the guard passes all 16. New direct fills and protected saves remain covered by
`test_detached_projection_refuses_new_direct_fills` and the other unchanged 5x56
inspection cases. The original five-day fingerprint recovery remains covered in
`test_hypothetical_resolves_original_live_only_reviewed_fingerprint`.

The restored dangling-choice case also reproduced a real crash in `check`: the
reader had recorded the integrity finding but already attached invalid history.
`load_locked` now attaches history and reservations only after all their validation
passes. The original diagnostic remains, and API checking and CLI `check` refuse
with R1/exit 3 without projecting invalid history.

## `test_v3_approvals.py`: one renamed scenario

| Previous function | Disposition and coverage |
|---|---|
| `test_claim_on_superseded_decision_pick_fails` | Renamed `test_claim_on_superseded_decision_field_fails`; the removed `answer.chose` field becomes the ordinary `says` field. It still asserts that superseding an approved field makes the old value fail C10a. |

## `test_v3_assignments.py`: eight removed or renamed scenarios

| Previous function | Disposition and coverage |
|---|---|
| `test_identical_entries_keep_distinct_mirror_withdrawal_histories` | Inline mirror withdrawal is no longer an operation. Nested inline writes are R1 in `test_inline_selection_cannot_be_introduced_at_any_candidate_depth`; event evidence survives edits in `test_independent_reviewed_answers_survive_candidate_edits`. |
| `test_withdrawn_mirror_reselected_in_nested_projection_is_a_fresh_selection` | Same removed inline mechanism, now refused at every tested candidate depth. Pending and effective event evidence is tested independently by the history/readiness matrices. |
| `test_projected_selection_colliding_with_history_keeps_membership_validation` | Raw selections cannot activate anything. The nested R1 matrix replaces these permutations; `test_later_candidate_option_cannot_legitimize_a_dangling_historical_choice` checks actual historical membership. |
| `test_option_rewrite_cannot_hide_a_new_conflicting_selection` | Raw selection is refused. Still-required conflicts are restored in `test_each_reviewed_answer_rewrite_is_compared_against_other_policies`. |
| `test_option_rewrite_cannot_hide_withdrawal_of_its_mirror` | Clearing an inline answer is refused by `test_inline_answer_writes_are_not_a_v3_operation`. Rewrites cannot borrow approval in `test_nested_candidate_rewrite_preserves_exact_approval_and_inspection`. |
| `test_replacement_cannot_inherit_approval_from_deselected_rewrite` | Same removed selection path; nested rewrites and pending/empty history now explicitly fail approval in the restored protection/readiness tests. |
| `test_inline_projection_cache_follows_edited_choices_and_explicit_empty_history` | Renamed `test_history_projection_cache_ignores_edited_choices_and_respects_explicit_empty_history`. Candidate edits no longer change the effective source. Warm/cold readiness is also tested in the restored readiness matrix. |
| `test_option_that_introduces_answer_uses_parent_diff` | Renamed `test_option_cannot_introduce_an_inline_answer`: introducing an answer field is now R1, rather than a new effective assignment. |

The remaining sparse-overlap, typed literal, cycle, partial supersession, explicit
checking-input and graph-closure cases in this file were retained. The empty-history
case follows unanswered candidate references without granting prescriptions.

## `test_v3_patches.py`: six removed scenarios

| Previous function | Disposition and coverage |
|---|---|
| `test_projected_answer_error_is_distinct_from_existing_proposal_error` | Restored as `test_invalid_projected_answer_does_not_hide_existing_proposal_error`; malformed inline effects are R1 and the unrelated proposal C1 remains visible. |
| `test_local_option_pick_never_connects_unrelated_readiness` | Its legal proposal half is restored as `test_local_proposal_pick_never_connects_unrelated_readiness`, including an address-looking local pick. Its answer half is now a nested R1 refusal. |
| `test_self_selecting_choice_keeps_the_projection_depth_boundary` | Self-selection is gone. The actual 1/31/32/33 boundary and traversal counts return in `test_history_backed_trials_keep_recursion_boundary_and_do_not_replay_creations`. |
| `test_restored_ancestor_choice_checks_intervening_identity_reservations` | Restored as `test_restoring_ancestor_effect_cannot_reuse_retired_identity`, with labelled/unlabelled restores. A changed nested candidate installs the undo trial instead of setting an inline answer. Creation → removal → recreation still fails R1. |
| `test_nonfinite_inline_choice_is_projected_once` | Restored as `test_nonfinite_reviewed_choice_projects_once`: NaN and both infinities project once, using an answer event. |
| `test_self_selecting_creation_is_not_replayed_as_its_own_prescription` | Its raw self-selection is refused. Its still-required creation/traversal behavior is restored at the recursion boundary, while the retained `test_selected_nested_choices_use_one_projection_per_effect` covers event-backed and explicit checking inputs. |

The independent sibling-scaling test drops the inline encoding arm; its history
arm and count matrix remain. Nested-choice setup now uses events instead of inline
answers, and its explicit checking-input arm remains. These are encoding changes,
not deletion of the sibling-isolation or traversal-count assertions.

## `test_v3_protection.py`: 32 removed or renamed scenarios

| Previous function | Disposition and coverage |
|---|---|
| `test_projected_removal_of_reviewed_option_blocks_readiness` | The old C1 rule is intentionally gone: candidate option removal cannot erase reviewed evidence. Removal/rename/rewrite are tested by the restored independent-answer and readiness matrices. |
| `test_pending_selection_has_no_missing_option_obligation` | Pending history grants nothing; its candidate can change independently. The restored readiness matrix explicitly checks pending/empty history and blocked approval. |
| `test_coordinated_projected_option_rename_keeps_readiness` | Candidate rename no longer renames history. The restored independent-answer/readiness matrices preserve old evidence across rename. |
| `test_only_surviving_reviewed_options_must_remain` | Historical options live in before-images, not in candidate files. Effective-history supersession tests cover surviving fields; independent-answer tests cover candidate removals. |
| `test_mirrored_selection_keeps_independent_reviewed_options_required` | The mirror requirement is gone. Independent value/unit prescriptions survive candidate removal in the restored independent-answer matrix. |
| `test_nested_missing_selection_remains_visible_after_another_is_missing` | Inline membership errors become R1. The nested inline matrix and restored invalid-answer/proposal case keep independent errors visible; the restored outer/inner approval case preserves scope-sensitive diagnostics. |
| `test_ordinary_batch_refuses_removed_approval_inputs` | Renamed `test_ordinary_batch_cannot_establish_assent`; the answers/claims/receipt/authority refusal matrix remains. |
| `test_raw_assent_and_chosen_option_history_edits_fail` | Split by the new contract: inline fields are R1; candidate option edits are allowed but cannot replace history (`test_candidate_option_edits_do_not_replace_history`). |
| `test_new_option_and_unrelated_field_leave_history_intact` | Covered by candidate-option invariance and `test_unrelated_edit_preserves_full_history_including_pending_metadata`. |
| `test_raw_earlier_answer_cannot_be_erased` | Null inline writes are R1. Immutable event replacement remains refused by the retained history tests. |
| `test_each_rewritten_historical_option_has_a_distinct_identity` | Per-option R3 rewrite errors are no longer appropriate: candidate options may be edited. The restored independent-answer and cross-policy conflict matrices preserve distinct reviewed prescriptions and diagnostics. |
| `test_later_option_cannot_activate_dangling_raw_answer` | Restored against actual history in `test_later_candidate_option_cannot_legitimize_a_dangling_historical_choice`; adding a live option cannot repair the reviewed baseline's missing choice. |
| `test_fingerprint_changing_chosen_option_is_refused` | Candidate edits are now allowed without changing the approved binding. Both signed-zero directions and protected target refusal are restored in `test_signed_zero_candidate_edit_preserves_binding_but_target_edit_is_refused`. |
| `test_nonfinite_approval_allows_unrelated_edit_and_refuses_replacement` | The retained `test_typed_reviewed_literals_survive_candidate_rewrites` covers frozen literals and target refusal; the restored nonfinite traversal case checks reflexivity. |
| `test_unfingerprintable_prescription_refuses_unrelated_edit` | Such content cannot become valid fingerprinted history. `test_unfingerprintable_history_content_is_refused_before_publication` restores surrogate and oversized-integer refusals with exact base preservation. |
| `test_switching_reviewed_choice_traverses_reserved_identity` | Raw switching is refused. The restored creation/removal/restoration test exercises the real identity guard without inline activation. |
| `test_fresh_choice_compares_all_active_reviewed_answers` | Nested raw activation is R1. The restored cross-policy rewrite matrix checks each active reviewed answer against independent policy. |
| `test_clearing_one_mirror_preserves_independent_answer` | Raw clearing is R1; independent value/unit history survives edits, and each rewritten answer is compared separately in the restored matrices. |
| `test_deselected_rewrite_remains_an_assignment_comparison` | Deselection via an inline field is refused. Nested candidate C10a and independent-policy C9d comparisons are restored separately. |
| `test_hypothetical_origin_cannot_equal_reviewed_answer_identity` | Hypothetical selection no longer creates an answer identity. History event identity collision tests remain; cross-policy rewrite comparisons and nested activation refusals cover separation of actual events and trials. |
| `test_unrelated_projection_preserves_existing_candidate_difference` | Restored as `test_existing_candidate_difference_stays_outside_unrelated_projection`, with direct and preview surfaces and readiness assertions. |
| `test_reviewed_prescriptions_survive_hypothetical_rewrite_and_removal` | Removing a candidate decision/option no longer removes its recorded answer. The restored independent-answer, nested approval and readiness cases preserve history; approved entry withdrawal remains refused in mutation tests. |
| `test_absent_supersession_cannot_hide_projected_conflict` | Invalid stored supersessions are rejected by retained history tests. The retained assignment test `test_supersession_requires_the_named_answer_and_target` and restored cross-policy comparisons cover ineffective unrelated displacement. |
| `test_echo_does_not_hide_another_active_answer_rewrite` | Restored in `test_each_reviewed_answer_rewrite_is_compared_against_other_policies`, including a proposal echo and both value/unit fields. |
| `test_projected_inspection_retains_reviewed_evidence` | Restored in the nested approval/inspection matrix; effective bindings remain identical while trial content changes. |
| `test_standalone_projection_cannot_rewrite_its_approval` | The nested approval matrix and readiness evidence matrix check actual C10a failures, blocked approval and unchanged prescriptions. |
| `test_projected_option_cannot_approve_its_own_replacement` | Restored for direct/preview nesting; pending and empty history also explicitly fail approval in the readiness matrix. |
| `test_self_approval_has_the_same_exact_finding` | The restored nested approval test starts from a clean baseline and asserts exactly one scoped `C10a.meaning-preservation` value finding. |
| `test_direct_inline_approval_controls` | Inline clear/conflict arms are refused. Sparse mapping and typed approval controls remain in the approval/assignment suites; restored nested and independent-policy cases assert C10a/C9d separately. |
| `test_unrelated_edit_preserves_pending_and_inactive_history` | Restored as `test_unrelated_edit_preserves_full_history_including_pending_metadata`; full reviewed history and event content remain identical. |
| `test_unrelated_edit_returns_equal_histories_across_encodings` | Inline/mirrored encodings are removed. History invariance is tested through direct/preview paths, the API/CLI inherited-fill matrix, and retained writer round trips. |
| `test_outer_approval_failure_does_not_hide_scoped_inner_failure` | Restored under the same name in the new history test file. It retains the exact two finding subjects/fields, blocked approval, and inner-in-scope/outer-out-of-scope assertions on both surfaces. |

The file's proposed-five/pending-three, protected typed target changes, removed-id
reservation and ordinary approval-input refusals remain, using event evidence.
Additional replacement tests that only asserted immutable prescriptions were not
treated as substitutes for C10a, C9d or readiness assertions: those return above.

## `test_v3_readiness.py`: nine removed scenarios

All still-supported display/evidence assertions now have direct coverage in
`test_readiness_displays_reviewed_evidence_apart_from_hypothetical_meaning`:
effective/pending/empty history × candidate rewrite/removal/rename × warm/cold
cache. It checks actual hypothetical target meaning, original reviewed five-day
approval, absence of invented three-day approval, blocked approval, and unchanged
prescriptions. Cross-decision partial supersession remains in assignment tests.

| Previous function | Disposition |
|---|---|
| `test_unrelated_projection_preserves_preexisting_selection_mismatch` | Restored candidate/evidence mismatch controls plus the readiness evidence matrix. The inline-mirror mismatch itself is no longer a valid encoding. |
| `test_nested_same_id_rewrite_keeps_original_readiness_evidence` | Restored nested approval matrix and readiness evidence matrix. |
| `test_multiple_effective_answers_keep_surviving_readiness_meaning` | Restored independent-answer invariance and cross-policy rewrite tests, plus surviving-field assignment tests. |
| `test_selection_revert_drops_hypothetical_readiness` | Raw selection/reversion is removed. Warm/cold evidence stays unchanged across legal hypothetical edits; no label can claim that a candidate established assent. |
| `test_duplicate_option_ids_cannot_choose_hypothetical_readiness` | Candidate choices cannot select answers. Duplicate local ids remain R1 in `test_duplicate_selected_options_report_integrity`; historical choices resolve exactly one reviewed option. |
| `test_readiness_preserves_cross_decision_supersession` | Retained partial-supersession/closure assignment tests, effective-history supersession tests, and the restored evidence matrix. |
| `test_readiness_keeps_explicit_empty_history_without_inline_approval` | Restored empty-history readiness cases explicitly check no prescription and blocked approval. |
| `test_projected_inline_history_remains_original_approval` | Restored event-backed readiness and nested inspection cases; inline storage is refused. |
| `test_projected_selection_displays_meaning_apart_from_reviewed_approval` | Restored readiness matrix distinguishes actual three-day hypothetical content from five-day reviewed evidence. |

## `test_v3_transactions.py`: one removed scenario

`test_inspected_restored_ancestor_refuses_the_reload_identity_error` used an inline
answer to activate an undo. Its still-required preview identity refusal returns in
`test_restoring_ancestor_effect_cannot_reuse_retired_identity`, alongside plain
check and labelled/unlabelled restores. The nested candidate now installs an undo
trial directly, with no answer write. Inspection/hypothetical save refusal and
reader/writer agreement remain covered by the transaction and 5x56 suites.

## Other edits and parameter changes, without missing test functions

- `test_v3.py`: removed the `missing-option` raw-answer-change variant. Actual
  historical membership refusal returns in the dangling-historical-choice test;
  candidate option deletion intentionally leaves reviewed exceptions effective.
  Gap setups now write history; reviewed call/result and new-completion bounds remain.
- `test_v3_model.py`: removed `answer` from generic typed-reader mutation parameters
  and removed the `Record.answer()` accessor assertions. Proposal pick and scalar
  parsing checks remain. Inline schema refusal is tested at load and nested batch
  surfaces. Read-only options/effects and mutation detection remain.
- `test_v3_transactions.py`: removed the direct `answer` fill arm; the value and
  label fill-integrity cases remain. Answer fields are now refused independently
  as unknown fields, rather than treated as valid fields needing binding.
- `test_v3_checks.py`, `test_v3_findings.py`, `test_v3_inspections.py`,
  `test_v3_mutations.py`, `test_v3_reservations.py`, `test_v3_snapshot.py`,
  `test_v3_storage.py`, `test_v3_work.py`, `test_v3_writer.py`, and `test_v3_cli.py`:
  positive inline setup became history events; core integrity, identity, scope,
  publication and API/CLI assertions remain. The locked-reread storage scenario
  now permits a candidate-only rewrite while asserting that the reviewed five-day
  value stays effective. That is the intended slice-19 contract change.
- `test_v3_history.py`: structurally focused round trips use an effect-free choice
  when the effect is not the subject of the test. Discovery failure tests make an
  unrelated edit so approved policy cannot refuse before the injected I/O error.
  Their original refusal-before-publication, exact recovery and history assertions
  remain. Effective five-day policy has dedicated history projection coverage.
- `tests/v3_protection.py`: old inline/mirrored fixture helpers were removed; shared
  positive setup now records events. The new restoration file constructs reviewed
  events and asserts history invariance on both direct and preview surfaces.
- Two gap YAML fixtures and two golden `show` displays lost only their inline
  answer fields in round 1. Their selections now come from fixture history. No
  golden display or fixture semantics are changed by this merge repair.

## Astra review addendum

The review confirmed the 57-name inventory above, but found that some claimed
behavioral equivalences were too broad. The new deterministic lane,
`test_v3_history_review.py` (56 cases), closes those gaps without retiring any
5x56 case or changing golden data. Its initial 44 cases had 23 failures and 21
passing controls before the fixes.

| Test file | Exact change and retained behavior |
|---|---|
| `test_v3_history_review.py` | New stale/fresh baseline × replay/unrelated/no-import matrix in both layouts asserts protected edits refuse with exact bytes, modes and directories. Contradictory integer, boolean, deletion and list effects refuse, while pending accounts remain inactive and consistent transitions round-trip. Missing effect targets refuse. Missing, null, mapping and valid supplied fills exercise import, reader projection and ordinary-save refusal in both layouts. Pending load/preview/save/reopen work agrees with and without an effective predecessor. Warm-cache history replacement observes empty and different sources while candidate edits retain the cached view. Three independent exceptions retain all evidence through every enumeration order and repeated staged saves. |
| `v3_records.py` | Shared history fixture accounts now name every effective target before and after, retain its content, and link overlapping predecessors explicitly. Pending fixtures do not fabricate applied effects. Independent prescriptions still retain their fields; predecessor links only displace the fixture's `says` field. This corrects impossible transition encodings rather than replacing assertions. |
| `test_v3_history.py` | The effect-free round-trip answer arm and agent authority-reference storage test explicitly set `condition: pending`. Both now assert `not effective_answers(loaded)` and `not prescriptions(loaded)` instead of `loaded.answers is None`. They test storage without activation; consistent effective imports and projection are positively covered by the new lane. No parameters removed. |
| `test_v3_mutations.py` | The outstanding-move matrix keeps its parameters and exact-storage assertion. Its retired-part arm now expects the stronger R1 retirement refusal; the live value arm still requires the move/projection refusal. `test_valid_projected_loss_outside_batch_members_has_recoverable_history_at_save` becomes `test_reviewed_loss_outside_batch_members_stays_recoverable_on_unrelated_save`: its live target matches the recorded post-removal state before preview. Preview/save, permanent reservation and exact recovery of the old content remain asserted. Materializing an already recorded identity removal from a resurrected live entry is no longer a valid control. |
| `test_v3_reservations.py` | The conversion test still approves four, converts only units, and asserts four stays live. Its consistent answer now references the value target, so the next conversion has two relevant predecessors. It asserts both event ids and each exact `unit` field scope, rather than incorrectly requiring one predecessor. Both layouts remain. |
| `test_v3_writer.py` | `test_failure_after_publishing_an_existing_effective_removal_restores_the_base` becomes `test_failure_after_publishing_a_reviewed_withdrawal_restores_the_base`. The review is pending; the inspected batch explicitly withdraws with a reason alongside the unrelated area edit. Injected failure after unlink still restores exact storage and modes, retry succeeds, the identity is reserved and history recovers the original content. An effective removal whose retired target remains live is an integrity fault, not a valid pre-publication baseline. |

No test functions or parameters were removed in this review repair. Two scenario
names changed as listed. All other existing tests keep their assertions; the
shared helper makes their historical results explicit. The remaining legacy
`answer` diagnostic routing was removed from `links.py`; current rule policy and
history-based accepted evidence now determine responsibility and next actions.
The 5x56 guard and all inherited-fill tests are unchanged.

## Round 3: one writing evidence source

Astra's round-2 report confirms the six previous findings fixed. Its S1, A1 and A2
repros exposed disagreement between checking inputs, locked history, imported
events and returned save snapshots. The initial 44 new cases had 32 intended
failures, ten passing controls, and two fixture errors (an unrelated-event helper
assumed the wrong area in the accepted-gap fixture). Those fixture errors were
corrected separately. The final new lane has 84 cases in `test_v3_history_review.py`:

- 48 fresh/stale × effective/pending/empty/matching × none/replay/unrelated × layout
  cases assert R1 for unmatched inputs and exact bytes, modes and directories on
  refusal. Matching complete durable evidence is a control; returned saves have
  no checking override. The effective mismatch deletes an unprescribed unit while
  replaying a genuine five-day answer.
- Six withdrawal cases start without any approval and reproduce the unrelated
  put and identical put-replay bypass, with exact-storage refusal controls.
- Twelve binding cases cover pre-existing and acquisition-time approval, all
  three import shapes, both layouts and R2 with exact storage on refusal.
- Four returned-save cases warm accepted-gap projection, then replace history;
  both ordinary and import saves lose effective answers and all accepted gaps.
- Four malformed programmatic whole-sets fills (integer/tuple keys, both layouts)
  return R1 without a Python exception or publication.
- Four reconstructible empty/pending controls keep their accounts through history.
- Two complete imported-answer assertion controls agree with the imported three-day
  result, retain its five-day before-image, and avoid retaining a redundant live copy.
- Four combined-import binding controls refuse a stale carried binding but allow
  the same unrelated edit when no binding is carried. There is no implicit read set.

### Changed fields and uses

`Snapshot.reviewed_answers` is gone. Its writer freeze, option-projection copy,
projection-cache branch and storage-check reset are removed. The reader's
immutable `History.reviewed` baseline replaces its hypothetical preservation job,
including the five-day fingerprint under a three-day projection. Protection
retains that history rather than populating `candidate.answers`.

`Snapshot.answers` remains the deliberately supplied isolated checking input,
read through the existing named `reviewed_history` boundary. It supports invalid
or partial checking accounts, including duplicates that cannot be represented in
an event-id mapping. It is not storage evidence: the writer compares it with the
complete accounts reconstructed from locked history plus imports, then uses only
that history for effects and bindings. Neither the locked reread nor the returned
snapshot receives an answer override. The previous serialization-only comparison
and `reloaded.answers = candidate.answers` copy are removed. Cache invalidation
still tracks the history source.

### Existing test changes

- `test_v3_inspections.py`: the two general reviewed-provenance assertions now
  compare `reviewed_history(result.snapshot)` with the original evidence, instead
  of requiring an implicitly populated `answers` tuple. Parameters, entry meaning,
  snapshot immutability, hypothetical provenance and save-refusal assertions stay.
  The 5x56 inherited-fill tests in this file are unchanged.
- `test_v3_storage.py`: the two internal `reviewed_answers` marker cases become
  hypothetical reviewed-projection cases using the existing `hypothetical` marker.
  Pending/empty variants and exact-storage refusal remain. The removed field no
  longer supplies a second way to carry internal evidence.
- `test_v3_writer.py`: the preview/save R3 comparison now records a genuine
  five-day history event and supplies its matching checking assertion. Its protected
  edit, identical preview/save findings and exact-storage assertion remain. The
  separate unrecorded effective/pending cases keep their original refusals.
- All other existing tests keep their assertions. No golden data changes, no
  removed tests, and no changes to the qualified identity owners.

### Slice-24 follow-up (B1)

An effective clarification explicitly superseding an entire pending decision and
its target still leaves pending work visible. A different proposal can hide an
independently outstanding pending answer through the current `elif` ordering.
Both pending clarification and proposal coexistence belong to slice 24; this
round makes no claim to implement those semantics. Existing pending
load/preview/save/reopen coverage remains. No tracker writes were made.

## Round 4: preserve live content and order validation

Astra's round-3 report confirms the previous fixes, accepts the isolated
`Snapshot.answers` input and agrees with removing `reviewed_answers`. This round
adds 44 cases to the existing history-review lane (184 total). It first produced
26 failures; strengthening the two baseline-constructor-alias assertions exposed
two further failures before the implementation changed. There are 28
failure-first cases and 16 controls among the 44 additions.

| Finding | Regression and controls, in both layouts |
|---|---|
| S1 | Six cases change the protected duration from five to seven at lock acquisition, with no imports, an identical answer replay or an unrelated put. They require R3 and exact bytes, modes, directories, entries and history after the concurrent change. Twelve candidate-rewrite and unrelated-addition controls keep the same import matrix and must save with five effective. Both reviewed fingerprints remain recoverable before the race is injected. |
| S2 | Four cases import a retained no-change snapshot without the live `unit: days`, with and without a carried unit binding. The sparse unit removal must refuse R1, with original entry and history exact. Existing consistent five-to-three transition cases remain. The application guard uses surviving reviewed effects and the existing projection, not another patch implementation. |
| B2 | Two new cases extend the existing complete-account test with no supplied after-content: the inspected three-day batch resolves the reference, and its matching explicit answer saves. The two supplied-content controls retain their assertions, including no redundant retained copy of the newly live result in this explicit-edit case. |
| C1 | Four malformed choice cases omit the decision from both mappings. The existing ordinary-input controls and the newly failing explicit-empty cases all return structured R1 without a `KeyError`, and preserve exact storage. Structural and resolved-history validation precede answer decoding. |
| A1 | Four removal-import cases carry or omit absence for `actor/old` while importing the durable retirement of `term/old`. Carried absence gives R2 and exact storage; omitting that assertion permits the unrelated edit and reopening reserves `old`. Reservations are derived before carried assertions. |
| A2 | Twelve tests cover public assignment and mutation through constructor aliases for events, retained content and the live-only baseline. Warm accepted-gap projection cannot change in place; whole-history replacement removes its grants on the next check. Mappings and their records are defensively frozen. |

All existing test functions and parameters remain. The only existing parameter
extension is `supplied=False/True` on the complete imported-account assertion
control. No golden files, 5x56 tests, `qualified_ids.py` or `part_ids.py` changed.
The history writer still owns reference resolution, retention and validation;
its existing preparation now shares that resolution phase with locked validation.
There is no parallel ledger, lock, fingerprint implementation or publication path.

B1 pending clarification/proposal coexistence stays assigned to slice 24. C2
redundant retained live content stays for the follow-up bead the owner will file;
this round does not change retention against the final automatically projected
entries. No tracker writes were made.
