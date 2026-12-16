# Single entries layout (ogy-psjy7)

Question: can v3 select one document root for base and document-root spellings,
without incorrect publication acknowledgements or loss of acknowledged data?
Primary metric: layout-dependent incorrect acknowledgements or loss of
acknowledged data. Adopt only at zero, with the regression scenarios passing
and every requested mutation detected. Engineering regression; **untested as an
agent eval**. No model arms, blinded repetitions or statistical claims.

Control: PR1's entries fixtures with the previous dual-layout storage code.
Treatment: one directory rule, applied at the external boundary:
`R = path if path.name == "entries" else path / "entries"`; the envelope is
always `R.parent / "base.yml"`. Internal storage receives R. Working-copy aliases
resolve physically before selection; historical reads select lexically from the
immutable Git tree. The basename `entries` is reserved for document roots.

The frozen scenarios exercise fresh bootstrap; base/root/trailing-slash and
symlink aliases; alias lock exclusion during first publication; nested-base and
repository boundaries; legacy envelope, markerless, history-only and kind-only
refusals; hostile siblings never opened; allowed unrelated siblings and sibling
base `flow`; revision aliases and diffs; missing storage; and the exact old DIRECT
undo identity refusing show/check/put without replay or mutation. Existing entries
journal identities, recovery and history-only byte preservation remain covered.
Every refusal must return exit 3 and leave the live files unchanged.

Legacy refusal uses fixed-count non-following metadata probes, including Git
metadata before blob requests, only when R is absent. No sibling content decoding,
candidate scan, count budget or byte limit remains. A kind-only conflict names
the child and offers explicit `entries/` creation or another directory. Existing
R permits unrelated kind-named siblings. An old DIRECT undo requires recovery
with the previous binary before documents move. Historical DIRECT revisions,
including comparisons across them, are unavailable to this reader.

## Results

Initial red: 30 failures in the new legacy/alias/old-undo/reserved-name scenarios.
Revision red: seven failures and one passing control. Intermediate requested broad
runs reported 288 failed / 3,975 passed / seven errors, then four failed / 4,273
passed while caller paths and relative repository resolution were corrected.
Green focused: 418 CLI/snapshot/storage/publication cases; the final 120-test
answer/revision/lock/single-layout selection passes, including every former
relative-repository failure. The single-layout file has 36 passing cases, including
two history-only first-save crash/recovery cases using opposite spellings.
MCP/positionals/convert-answer selection: 160 passed; convert selection: 245 passed.
Final requested broad: **4,279 passed** in 268.40 seconds, private TMPDIR, -n 4.
Selection: `v3 or fixture or capture or cli or git_reader or mcp or convert or
answers or receipts or snapshot or storage or publication or lock or recovery` (pytest -k).
T1 replay without --write: 38 entries, four parameters, fourteen handling/timing
findings. Frozen counts are unchanged: C4a 14, C4b 17, C5d 12, C5f 2, C6a 1, C8a 5.
Ruff check and format check pass; pyrefly reports zero errors (459 configured
suppressions); import-linter keeps all eight contracts. KB check: zero findings,
33 decisions waiting on the owner and 126 existing dropped records (26 removals
with plain reasons, 68 noted answers, 29 delegated answers and three unverified
clearances). No new dropped records. Recorded
today: zero answers, zero with a note. No KB entries or goldens changed.
The coordinator owns `just check`; it is not run by this engineering regression.
Each pytest invocation uses a private TMPDIR and inherited private lock namespace.
Report broad pytest, process-lock/concurrency and T1 counts, ruff, typecheck,
import-linter and KB checks separately; no targeted run stands for the full gate.

## Mutations

Restore each mutation independently, observe the specified failure, then restore
the treatment before the next:

| Mutation | Required detection |
|---|---|
| Restore the former basename-based direct-root choice | Base/root alias snapshots or fresh `put facts` shape fails. |
| Remove legacy refusal | A legacy or conflicting-kind bootstrap acknowledges publication over live files. |
| Remove the old DIRECT undo lookup | show/check/put accepts the pending direct journal instead of refusing without changes. |
| Remove the post-acquisition boundary recheck | Concurrent containing/nested registration crosses its boundary. |
| Hash the caller alias instead of resolved R | Symlink/base/root aliases fail lock exclusion or lock-identity equality. |

All five independent mutations were detected and restored: basename-root
selection (one failure), legacy refusal removed (24 failures), old DIRECT undo
lookup removed (three failures), post-acquisition boundary recheck removed (one
failure), and unresolved alias digest (three failures). Each run used -n 4 and a
private TMPDIR; failure logs name the mutation and the matching regression.
Verdict: adopt the engineering change: zero observed layout-dependent incorrect
acknowledgements or loss of acknowledged data; all five mutations detected.
Untested as an agent eval. Full gate and integration remain with the coordinator.
WHAT ELSE: ogy-aul1b closes with the history-only alias, interruption/recovery and
legacy-refusal coverage: there is no unmarked child registration in this layout.
ogy-0umun is already closed; its speculative byte-budget mechanism is deleted.
ogy-sqlcp remains responsible for older inaccessible journals. Historical DIRECT
revisions are intentionally unreadable. Ledger and metrics records:
`2026-12-16-ogy-psjy7-single-layout.md`.

## Deleted mechanisms and tests

Production deletions: `marked_root` and `format_marker` (replaced by structural
`envelope_root`, with no layout prediction), `layout_root`,
`validate_publication_root`, `shape_children`, `parent_candidates`,
`parent_has_documents`, `parent_document`, `PARENT_CANDIDATE_LIMIT` and
`PARENT_CANDIDATE_BYTE_LIMIT`. The basename-dependent envelope branch is gone;
staging always uses entries, and recovery owns only that root, its exact envelope
and cleanup directories. History writing already receives the canonical root.
`classify_root` moved to path_inspection to keep snapshot.py below its cap.

Only obsolete DIRECT/prediction-specific test functions were removed from
`test_v3_publication_layout.py` (the `test_` prefix is omitted below):

| Deleted test | Removed mechanism |
|---|---|
| child_publication_cannot_conceal_unmarked_parent | DIRECT parent/child identity selection; replaced by alias and metadata-refusal scenarios. |
| first_publication_refuses_ambiguous_layout_without_mutation | DIRECT plus entries conflict prediction, deliberately replaced by the one-root namespace contract. |
| publication_refuses_to_create_a_directory_that_would_change_layout | Predicted post-publication DIRECT root changes. |
| child_refuses_parent_recovery_after_envelope_rollback | DIRECT recovery replay; replaced by exact old-journal refusal and canonical entries recovery. |
| parent_shape_scan_has_bounded_io | Parent candidate scanner's I/O contract. |
| parent_ignores_shapes_that_are_not_direct_base_documents | Candidate decoder classification; fixed-name refusal replaces it. |
| names_alone_do_not_reserve_parent | First-installation candidate inference; established sibling cases remain covered. |
| decoded_parent_entry_still_reserves_parent | Speculative decoding as parent evidence. |
| first_installation_caps_candidate_reads | Deleted 64-candidate budget. |
| first_installation_ignores_nonrecords | Deleted candidate decoder. |
| unrelated_decoder_failures_allow_first_publication | Deleted speculative YAML decoding. |
| candidate_decoder_boundary_treats_ordinary_failures_as_nonevidence | Deleted decoder exception boundary. |
| candidate_decoder_preserves_interrupts_and_resource_failure | Deleted decoder exception boundary. |
| first_candidate_budget_uses_sorted_names | Deleted budget ordering. |
| oversized_candidates_are_not_opened_and_consume_budget | Deleted candidate byte/count budgets. |

The unused DIRECT crash helper `retain_before_envelope` was removed too.
Entries/facts matrix instances and helper cache dimensions were collapsed across
the ordinary tests; no other scenario functions were removed. The former
containing `B` versus `B/entries` refusal cases are now alias scenarios; genuine
nested-base, registration, rollback, process identity and acknowledged-data
assertions remain. History-only bootstrap now checks the one alias identity.

Relative to HEAD, production changes add 151 lines and remove 170 (net -19).
Tracked test changes add 1,280 and remove 2,049; the two new focused files add
316 lines, making the net test delta -453. Counts include untracked new files.
There are six production, 70 test/helper, four documentation and four eval/record
files changed (84 total); snapshot.py is 392 lines and storage_lock.py 317.
The existing large test files stay below 800 lines (786 and 775).

## Changed files

- `docs/thoughts/rethink/design-v3.md`
- `docs/thoughts/switch-plan.md`
- `docs/thoughts/v1-retirement.md`
- `docs/thoughts/v3-capture-quickstart.md`
- `evals/records/ledger/2026-12-16-ogy-psjy7-single-layout.md`
- `evals/records/metrics/2026-12-16-ogy-psjy7-single-layout.md`
- `evals/v3-publication-layout/README.md`
- `evals/v3-single-layout/README.md`
- `src/ogy/v3/kind_example.py`
- `src/ogy/v3/path_inspection.py`
- `src/ogy/v3/publication.py`
- `src/ogy/v3/publication_recovery.py`
- `src/ogy/v3/snapshot.py`
- `src/ogy/v3/storage_lock.py`
- `tests/conftest.py`
- `tests/snapshot_templates.py`
- `tests/test_convert_answers.py`
- `tests/test_mcp_v3.py`
- `tests/test_mcp_v3_positionals.py`
- `tests/test_v3.py`
- `tests/test_v3_answer_creation.py`
- `tests/test_v3_answer_creation_replay.py`
- `tests/test_v3_answers.py`
- `tests/test_v3_approvals.py`
- `tests/test_v3_authority.py`
- `tests/test_v3_base_chain.py`
- `tests/test_v3_base_evidence.py`
- `tests/test_v3_base_sync.py`
- `tests/test_v3_batch_shared_targets.py`
- `tests/test_v3_calls.py`
- `tests/test_v3_capture.py`
- `tests/test_v3_card_ancestor_label.py`
- `tests/test_v3_checks.py`
- `tests/test_v3_choices.py`
- `tests/test_v3_cli.py`
- `tests/test_v3_cli_answer.py`
- `tests/test_v3_cli_check.py`
- `tests/test_v3_cli_review.py`
- `tests/test_v3_cli_show.py`
- `tests/test_v3_confirmation.py`
- `tests/test_v3_effective_history.py`
- `tests/test_v3_find.py`
- `tests/test_v3_findings.py`
- `tests/test_v3_fixture_coverage.py`
- `tests/test_v3_forks.py`
- `tests/test_v3_git_reader.py`
- `tests/test_v3_history.py`
- `tests/test_v3_history_protection.py`
- `tests/test_v3_history_review.py`
- `tests/test_v3_import_protection.py`
- `tests/test_v3_input_paths.py`
- `tests/test_v3_inspections.py`
- `tests/test_v3_lock_home.py`
- `tests/test_v3_model.py`
- `tests/test_v3_mutations.py`
- `tests/test_v3_patches.py`
- `tests/test_v3_pending_answers.py`
- `tests/test_v3_preview_agrees.py`
- `tests/test_v3_publication.py`
- `tests/test_v3_publication_journal.py`
- `tests/test_v3_publication_layout.py`
- `tests/test_v3_qualified_ids.py`
- `tests/test_v3_readiness.py`
- `tests/test_v3_receipts.py`
- `tests/test_v3_reservations.py`
- `tests/test_v3_revision_layout.py`
- `tests/test_v3_show_readback.py`
- `tests/test_v3_show_views.py`
- `tests/test_v3_single_layout.py`
- `tests/test_v3_snapshot.py`
- `tests/test_v3_speaker.py`
- `tests/test_v3_storage.py`
- `tests/test_v3_storage_lock.py`
- `tests/test_v3_switches.py`
- `tests/test_v3_switches_chain.py`
- `tests/test_v3_switches_gaps.py`
- `tests/test_v3_switches_leaf.py`
- `tests/test_v3_switches_oracle.py`
- `tests/test_v3_switches_order.py`
- `tests/test_v3_switches_presence.py`
- `tests/test_v3_transactions.py`
- `tests/test_v3_work.py`
- `tests/test_v3_writer.py`
- `tests/v3_records.py`

