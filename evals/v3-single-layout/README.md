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
| Restore the content-decoding descendant walk | `facts/config/base.yml` bootstrap fails or opens the guarded file. |
| Drop the ancestor `entries` rule | History-only parent accepts a nested put. |
| Pass the discovery directory as repository boundary | Subdirectory-discovered CLI or HTTP-pinned put fails while read succeeds. |

All five independent mutations were detected and restored: basename-root
selection (one failure), legacy refusal removed (24 failures), old DIRECT undo
lookup removed (three failures), post-acquisition boundary recheck removed (one
failure), and unresolved alias digest (three failures). Each run used -n 4 and a
private TMPDIR; failure logs name the mutation and the matching regression.
First-round verdict (superseded by Round 2): proposed adoption from zero errors
in those regressions and five detected mutations; Astra subsequently found four blockers.
Untested as an agent eval. Full gate and integration remain with the coordinator.
First-round WHAT ELSE correction: closing ogy-aul1b was premature. Its exact
direct-parent reproduction is closed by legacy refusal; history-only nested put
remained possible until Round 2's ancestor `entries` rule.
ogy-0umun is already closed; its speculative byte-budget mechanism is deleted.
ogy-sqlcp remains responsible for older inaccessible journals. Historical DIRECT
revisions are intentionally unreadable. Ledger and metrics records:
`2026-12-16-ogy-psjy7-single-layout.md`.

## Round 2

Astra's first review found four blockers: the nested-base walk was inference again,
decoding unrelated sibling files, refusing disjoint sibling bases and their recovery,
missing history-only ancestors, and using the discovery directory as a write boundary.
This invalidates the first-round zero-error/adoption and aul1b closure claims as general
claims about the implementation. The exact aul1b direct-parent reproduction is closed
by legacy refusal; the history-only nested-put reproduction is closed by the ancestor rule.

The reserved name is now the single structural overlap rule: refuse an `entries`
ancestor strictly above R or a real `entries` directory strictly below R. Walk only
directories within R, without following links or opening files. Delete `envelope_root`
and its decoder; `refuse_overlapping_descendants` now does only that directory walk.
Keep registration lock ordering and its post-acquisition recheck. Writer root validation
now uses `working_copy_root`, the same discovered-repository boundary resolver as reads,
answers and receipts; publication containment uses `working_repository` too. Discovery
arguments still locate relative paths, but never serve as containment boundaries.

Round 2 red: 12 failed, two passing controls before production edits. This includes
all seven hostile sibling variants with guarded opens, disjoint sibling order, pending
parent recovery, history-only nested put, subdirectory discovery and HTTP entries pinning.
The repository whose own top level is named `entries` continues to refuse both surfaces.
Focused replacement storage/publication/single-layout run: 126 passed. No source kind,
knowledge-base entry, golden, or recovery recursive-cleanup implementation changed.
The crafted-journal cleanup finding belongs to coordinator-filed ogy-572cd.

Deleted test helper `validated_nested_mutation` and the two tests
`test_overlapping_first_save_and_recovery_exclude_containing_registration` and
`test_containing_publication_excludes_nested_recovery_before_replacement` constructed
roots now forbidden before journal creation. Their safety jobs move to the retained
publication/recovery early-refusal test, two-sided directory-overlap test and structural
post-registration recheck. The marked/unmarked matrix remains; a marker no longer changes
overlap. The stale history-only test now exercises an actual `notes` nested put and checks
both root aliases while either history group is present.

Round 2 mutation results: restoring the content-decoding walk failed the guarded
configuration bootstrap (one failure); dropping the ancestor rule failed history-only
nested put (one failure); restoring the discovery-directory boundary failed CLI and
HTTP writes (two failures, one top-level-entries refusal control passed). Removing the
post-acquisition recheck also failed the rewritten registration test (one failure).
Every mutation was restored. An initial mutation script used the wrong Python parser
and made no edit; it is excluded from these results and was rerun under Python 3.15.
The first broad run was 4,291 passed / one failure: the existing storage guard rejected
`DirEntry.is_dir`, which can hide disappeared paths. Replace it with non-following
metadata inspection; the guard and 126 storage/publication/single-layout cases then
passed (127 total). Added controls for ordinary `area/base.yml`, history event
`base.yml` and the private lock namespace under `facts/.locks` passed (three cases).
The separate process/registration/recovery selection passed 23 cases; eval-record and
eval-script checks passed 183. Ruff check/format on all src/tests, pyrefly (zero errors,
459 configured suppressions) and all eight import contracts pass.
T1 replay without --write: 38 entries, four parameters and 14 call findings. Frozen
counts remain C4a 14, C4b 17, C5d 12, C5f 2, C6a 1 and C8a 5.

Round 2 deltas relative to 9550c808: production +28/-62 (net -34), tests +213/-192
(net +21); combined net -13. Changed production files are `path_inspection.py`,
`storage_lock.py` and `writer.py`; changed tests are `test_v3_storage_lock.py`,
`test_v3_publication_layout.py` and `test_v3_single_layout.py`. Source caps hold:
storage_lock 282 lines (longest function 42), writer 157 (63), path_inspection 117
(21); unchanged snapshot.py remains 392. Test files are 614, 224 and 396 lines,
respectively, below 800. README and design-v3 migration/symlink notes and this eval's
ledger/metrics corrections complete the 11 changed files. No new test file was added;
the existing single-layout v1-retirement inventory row still applies.

Final requested broad Round 2 selection: **4,294 passed** in 244.91 seconds,
private TMPDIR and -n 4. Exact CLI reproduction uses relative `work.json` and
`side.json` from the repository top. KB check: ok; 28 unanswered decisions and
126 unchanged dropped records (26 removals, 68 noted answers, 29 delegated answers,
three clearances). Recorded today: zero answers, zero with a note.
WHAT ELSE: no unmatched requested case. ogy-572cd remains the coordinator's cleanup
follow-up, deliberately unchanged. The legacy rule closes aul1b's direct-parent case;
the structural ancestor rule closes its history-only nested-put case. ogy-psjy7 stays
in progress for the coordinator's full gate and Astra re-review. `just check` was not
run and no gate-green claim is made. Untested as an agent eval.

## Deleted mechanisms and tests

First-round production deletions: `marked_root` and `format_marker` (replaced by
`envelope_root`, which still decoded sibling files and is deleted in Round 2), `layout_root`,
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

## Round 2 (Astra)

Astra round 2 found one more own-command brick: a base directory named like the parent's absent envelope (`put facts/base.yml`) after a history-only first save. Closed by refusing any ancestor named `base.yml` beside the `entries` rule; three tests fail without it.
