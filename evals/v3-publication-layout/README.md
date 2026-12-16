# Publication preserves the locked base root (ogy-hn7vi)

Superseded by [Single entries layout](../v3-single-layout/README.md) (ogy-psjy7):
the reader and writer now select one entries document root, refuse legacy DIRECT
storage through bounded metadata probes, and retain the old DIRECT undo lookup.
Layout prediction, candidate decoding and its count/byte budgets are deleted.
The rounds below preserve the engineering history; their dual-layout behavior
and adoption conclusions do not describe the current reader.

## Astra round 4: candidate decoder boundary (2026-12-16)

Question: can any ordinary decoder exception from unrelated YAML crash or
refuse first publication? Primary metric: layout regression failures. Adopt
at zero failures, with the narrow-catch mutation detected, sorted selection,
zero oversized-file opens and genuine-entry refusal preserved. This is an
engineering regression, untested as an agent eval.

The existing reader-decoder boundary now catches Exception, with MemoryError
explicitly re-raised; KeyboardInterrupt and SystemExit propagate. Its BLE001
comment explains why speculative sibling decoding uses the existing scoped
publication exemption; no inline lint suppression was added. No parallel
recognizer or fallback decoder was introduced. Candidates over the named 1 MiB
limit are skipped by stat before reading and consume the 64-candidate budget.
Kinds, ids, history groups and names are sorted before selection.

Red: 11 failures and 10 passes among 21 added tests. The real CLI encounters
KeyError from `build: !!bool invalid` and RecursionError from 1200 nested
sequences under flow, history/events and history/content. Syntax errors already
pass. The sorted-order and oversized-open guards also fail before the fix.
Green: all 110 layout tests pass, including genuine-entry refusal and injected
ordinary exceptions plus three process/resource propagation controls. Mutation:
narrowing only the catch to the former list gives six crash failures and three
syntax-control passes. Restored: 110 pass. The sparse-file test creates 64 files
of limit + 1 bytes and proves no file is opened, including valid evidence beyond
the budget; it measures work directly rather than relying on a timing threshold.

Byte-cost bead ogy-0umun is addressed by this limit. WHAT ELSE: history-only
child bootstrap remains filed as ogy-aul1b; existing ogy-sqlcp covers older
inaccessible journals. Evidence beyond 64 can be missed; metadata sorting still
scales with directory width, and stat is not a concurrent-file-growth guarantee.
No recovery changes. Full gate and Git integration remain with the coordinator.

Explicit checks pass: `just lint`, `just typecheck`, all eight `just arch`
contracts and `just ogy check`. Two simultaneous publication/layout/journal/
process selections pass 318 tests each with `-n 4`, private TMPDIRs and private
lock namespaces, in 49.09 and 48.90 seconds. Caps: publication 195 lines / max
function 50, storage lock 378 / 42, layout tests 655 / 51. The 792-line
test_v3_publication.py was untouched. No workspace Git operations, `just check`,
credential reads or account ogy cache access.

The oversized-file assertion runs after the decoder returns, so the broad
exception boundary cannot swallow the test's failure. This assertion hardening
was made after the concurrent runs; the final 110-case layout rerun passes in
2.60 seconds, and lint/typecheck pass again.

The broad v3/MCP/publication/process/layout/contracts/eval-merge selection passes
4,897 tests with `-n 4` in 309.52 seconds, using its own private TMPDIR. The
strengthened oversized-file assertion was separately verified as described above.
Verdict: adopt the boundary and deterministic byte-limited probe. Bead ogy-0umun
is closed with reason `done in the ogy-hn7vi PR`; ogy-hn7vi remains in progress
for the coordinator's full gate and integration. Recorded zero answers and zero
notes; KB check green, 32 decisions waiting on the owner, 126 existing dropped
records. Round 4 ledger and metrics files: `2026-12-16-ogy-hn7vi-candidate-decoder-boundary.md`.

## Astra round 3: decoded first-installation evidence (2026-12-16)

The round 2 names-only rule **failed**: a sibling base named `flow` supplied
`flow/base.yml`, unrelated project config supplied kind/id filenames, and bare
`history/events` or `history/content` directories were mistaken for parent
records. Established envelopes unnecessarily repeated the same sibling scan.
Round 2's adoption conclusion is superseded by this regression evidence;
its original records are preserved, corrected by the round 3 record pair.

Question: can the parent guard protect genuine records while allowing those
legitimate publications at bounded content-read cost? Primary metric: layout
scenario failures. Adopt at zero failures, all three requested mutations caught,
candidate reads capped at 64 for both small and large unrelated trees, and all
requested explicit checks passing. Engineering regression eval; **untested as
an agent eval**, with no model arms or blinded-run claim.

Control: round 2 names/shape recognition. Treatment: only on first installation
of an entries envelope (planned parent/base.yml, absent on disk), discover
regular candidates at direct kind/id or history/group/file depth. The existing
reader `read_entry` validates the entry and its path-derived identity;
`decode_history` uses the existing event/content decoders, including content
fingerprint validation. No parallel decoder is introduced. Unreadable, invalid,
unrelated and symlink candidates do not count. Pending parent undo and the
locked-root identity check remain independent of the first-installation probe.

Decision: allow after 64 candidate file reads with no genuine hit. Refusing at
that limit would let unrelated config block publication again; scanning all
would restore unbounded content I/O. This deliberately may miss genuine
evidence beyond the budget. Stop at the first genuine hit. Discovery is
streamed at bounded depth; names/metadata work can grow with directory width,
but no unrelated subtree is walked and content reads stay fixed. Established
publications do no sibling evidence scanning, including history-only saves.

Frozen scenarios include both command sequences for sibling flow bases,
events/content bases, empty history/events, and flow/build, actor/user, term/en
config files. Established edits, withdrawals and history-only saves cover these
surroundings. Genuine area/base and area/work still refuse; invalid identity,
unreadable candidates, invalid YAML, directories and history links are ignored.
All original 38 cases remain covered. Cost cases measure actual candidate opens
for 64 and 900 config files in each of flow, history/events and history/content;
all six allow with exactly 64 reads. Established publications scan no siblings.

Behavioral red before the fix: 26 failed, 39 passed, followed by a separate
established-envelope case failing (put returned 3 instead of 0). This includes
the strengthened established cost expectation. Green: 89 layout cases pass.
Mutations, restored individually: drop decoding → six names-only repro failures
(flow, both history bases and all three config paths); drop first-installation
condition → `test_established_parent_evidence_is_not_scanned` fails; drop undo
check → `test_child_refuses_parent_recovery_after_envelope_rollback[undo-only]`
fails (child put returns 0 instead of 3). Restored: 89 passed, -n 4.

Explicit `just lint`, `just typecheck`, `just arch` (8 contracts) and
`just ogy check` pass. Initial import ordering, loop-variable lint and YAML
value typing findings were fixed without suppressions. Two simultaneous
publication/layout/journal/process selections pass 297 cases each, `-n 4`,
independent private TMPDIRs, in 57.75s and 57.49s. The broad v3/MCP/publication/
process/layout/contracts/eval-merge selection passes 4,874 tests with `-n 4`
in 306.25s, private TMPDIR. Adopt the decoded first-installation guard on this
engineering evidence; the names-only rule failed and is replaced.
Caps: storage lock 378 lines/max function 42; publication 188/max 50;
layout tests 559/max 51; untouched publication tests 792/max 76.
`test_v3_publication.py` is untouched; no workspace Git operations or
`just check` are performed. The coordinator owns full-gate validation and
comparison against origin/main. WHAT ELSE: ogy-sqlcp still owns journals
stranded by earlier binaries; recovery implementation remains unchanged.
Final KB check: zero findings, zero waiting terms; dropped lists 126 existing
records (26 plain removals, 29 delegated answers, 68 notes, 3 cleared statements).
Recorded today: 0 answers, 0 with a note. Bead remains in progress for the
coordinator's full gate and integration.

## Astra round 2: bounded parent evidence (2026-12-16)

This round supersedes round 1's recursive reader callbacks. The guard in
`storage_lock.py` examines only pending parent undo, real `history/events` or
`history/content` directories, and regular `<kind>/<id>.yml` files at depth two.
Kinds and ids use the reader's `KINDS` and `text_matches`; history names are
shared constants in `path_inspection.py`, also consumed by the reader.
The undo probe uses the parent's established lock identity so it performs no
recursive root discovery. Unavailable unrelated listings are ignored; symlinks
are not followed. The publication change removes the callbacks and unused import.

Question: can child publication protect direct parent evidence without imposing
reader restrictions or recursive cost on unrelated siblings? Metric: scenario
failures and unrelated directory scans/content opens. Adopt with zero failures,
all three evidence-deletion mutations detected, and fixed sibling I/O regardless
of unrelated tree depth/size. This is an engineering regression eval, untested
as an agent eval; model arms and blinded repetitions do not apply.

Frozen dispatcher scenarios extend the original 15 with the three-command
`entries`, sibling `config.yml` directory, `entries` repro; edit, withdrawal and
history-only save beside each unrelated history link, dangling YAML link and
unreadable kind directory; interrupted withdrawal rollback after envelope removal
and undo persistence, with history present or absent; successful history-only
bootstrap with each history group; bounded I/O beside 900 files under an unknown
directory and a valid kind directory; and seven non-base shape controls.
History-only imports use `save_batch`, the explicit requested writer surface.

Red before source changes: 15 new cases failed and all original 15 passed.
The test instrumentation initially mishandled fd-based scandir and an empty
history event was invalid; both harness errors were corrected before the
reported behavioral red. The three puts returned 0, 0, 3; sibling failures named
history symlinks, dangling paths or listing errors; child puts returned 0 instead
of 3; the cost probe visited the unrelated tree. Green: 38 layout cases pass.

Deletion mutations, each restored before the next: (a) pending undo removed →
`test_child_refuses_parent_recovery_after_envelope_rollback[undo-only]` fails;
(b) history shape removed → both
`test_history_only_bootstrap_blocks_child_publication` cases fail;
(c) direct documents removed →
`test_child_publication_cannot_conceal_unmarked_parent[live-parent]` fails.
Every failure is the child put returning 0 instead of the required 3.
Restored suite: 38 passed with `-n 4`, private TMPDIR.

The first broad run exposed the storage contract's prohibition on `is_dir` and
`is_file` predicates: 4,805 passed, one failed. The bounded probe now uses the
shared `inspect_path` and explicit file modes, with unavailable unrelated
metadata scoped to that probe. Storage plus layout passes 106 cases, and all
three deletion mutations were repeated on this implementation (1/2/1 failures,
restored). Broad and concurrent selections were restarted after this change.

`just lint`, `just typecheck`, `just arch` (8 contracts), and `just ogy check`
pass. Two simultaneous publication/layout/journal/process selections pass
246 cases each with `-n 4`, independent private TMPDIRs, in 89.03 and 89.96
seconds. The process selection separately passes 10 cases. The final broad
v3/MCP/publication/process/layout/contracts/eval-merge selection passes 4,816
tests with `-n 4` in 290.61 seconds, private TMPDIR. Source files stay below
400 lines (storage lock 368, publication 174, path inspection 48, history 296,
snapshot 397); layout tests are 428 lines, longest function 51.
`test_v3_publication.py` is untouched at 792 lines. The coordinator retains
the full gate and integration; no workspace Git operations or `just check`.
WHAT ELSE: inspection/reconciliation of journals stranded by earlier binaries
remains with ogy-sqlcp; recovery implementation is unchanged.

## Earlier rounds

Engineering regression; **untested as an agent eval**. No model comparison or
capture-quality result is claimed; repeated blinded agent runs do not apply.

Question: can publication install its own envelope without changing the physical
root whose lock it holds? Primary metric: root-identity regression failures.
Adopt only with zero failures, both ambiguous cases red without the guard, no
live-tree changes or undo journal on refusal, normal layouts still writable,
and the coordinator-requested validation passing. The full gate belongs to the
coordinator and is not run here.

Frozen scenarios in `tests/test_v3_publication_layout.py`:

- Direct facts contain `area/work`, no format file, and either empty `entries/`
  or only an interrupted atomic-write temporary file. Real CLI put refuses with
  exit 3, identifies the base and ambiguous layout, leaves bytes, directories and
  modes identical, never calls journal persistence, and leaves no `.undo`.
  CLI show/check still succeed and an unrelated base still publishes.
- Naming that empty child cannot read the direct base's area (show exits 4).
  Removing the empty directory, including temporary residue, then permits the
  original put and show of the new term. This is the owner's manual filesystem
  action; no relocation or repair command is invented.
- A direct base without `entries/` first-publishes; an absent entries-layout root
  is created by publication; a populated entries-layout argument first-publishes;
  and an existing marked entries-layout base continues publishing.
- A publication that would itself create the redirecting `entries/` directory
  refuses before mutation, whether the format file already exists or is planned.

The control arm has no pre-check; the treatment shares `layout_root` with
`marked_root` and applies it to existing plus planned directories. `publish` is
the choke point because it has the concrete publication paths under the writer
lock and precedes immutable-directory preparation, undo and live writes. The
publication-file change is one import and one call; recovery is unchanged.

Observed red: both repro cases raised `ValueError: nested base roots overlap`,
then `ExceptionGroup: publication failed and rollback could not restore every
path`; the four normal-layout controls passed. Green: all eight scenarios pass.
Mutation: removing only the publication pre-check makes both repro cases fail
again (2/2); the call was restored.

Initial validation: `just lint`, `just typecheck`, `just arch` (8 contracts), and
`just ogy check` pass. The v3, MCP v3, publication-process, contracts and eval-merge
selection passes 4,610 tests with `-n 4` in 320.62 seconds. Two simultaneous
publication/publication-process runs pass 110 tests each with `-n 4` and separate
private TMPDIRs (48.02 and 47.98 seconds). Every pytest invocation used its own
private TMPDIR and private lock namespace. The deletion mutation was restored.
Caps: storage lock 320 lines, publication 164, publication tests 758; the longest
function in those files is 66 lines. No workspace Git operations, credential
reads, `just check`, or access to the account's ogy cache. Bead remains in
progress for coordinator full-gate validation and integration.

WHAT ELSE: the guard prevents new ambiguous publications; inspection and
reconciliation of journals already made unreachable by older binaries is noted
on the existing ogy-sqlcp bead. Recovery code from ogy-d5grl is untouched here.

## Astra round 1 follow-up (2026-12-15)

The original validation above predates this fix round. Its eight layout cases
now live in the separate layout module, together with seven new cases:
child publication beside an unmarked direct parent, the same attempt with the
parent's disk image and retained undo captured immediately before envelope
installation, and fresh/project/sibling/KB/fixture controls. The parent guard
uses the reader's `working_paths` and `read_entry` functions through injected
callbacks; no second document recognizer is introduced. The regular format-data predicate
is shared with marker discovery. Guidance permits removal only for an empty
directory or temporary atomic-write residue; otherwise it says to move it aside.

Adoption requires both child repros to fail with the parent check removed,
all layout cases to pass with it restored, and the requested explicit checks
and concurrent publication runs to pass with independent private TMPDIRs.
The initial attempt was blocked at import by merge-conflict markers; the
coordinator resolved them. That failure is preserved in the parent-publication
records and is not behavioral red. The first executable run exposed three
legitimate-case refusals: discovery alone counted sibling batch YAML as base
documents. Reusing `read_entry` as well fixes that classification; the project
control now includes unrelated `.yml`, `.yaml`, JSON and Markdown files.

Red and deletion mutation: removing only the parent check makes both dispatcher
repros fail at the refusal assertion, `assert 0 == 3`; both puts incorrectly
report `candidate saved atomically`. Restoring the check gives 15/15 layout
cases passing. The retained-undo case preserves the parent's disk image and
journal byte-for-byte during child refusal, then shows the original area and
checks the parent successfully, recovering and removing its journal.

Legitimate probes pass: a fresh `<dir>/entries`, populated marked entries base,
unrelated parent project files, a nested base with a sibling base two levels
up, a docs/kb-shaped hierarchy, and a populated real v3 pet-shop fixture.
`just lint`, `just typecheck`, all eight `just arch` contracts, `just ogy check`
and its landing variant pass. Two simultaneous publication selections (including
layout, journal and process tests) pass 223 cases each with `-n 4`, separate
private TMPDIRs and lock namespaces, in 47.53 and 47.72 seconds.
The broad v3, MCP v3, publication/process/layout, contracts and eval-merge
selection passes 4,739 tests with `-n 4` in 421.50 seconds. After adding the
supplemental record pair, the eval-merge selection passes 131 cases.

Shelf's read-only regular-blob comparison confirms `test_v3_publication.py`
is byte-identical to origin/main (792 lines). The separate layout module is
218 lines and is listed in `docs/thoughts/v1-retirement.md`. Source caps:
storage lock 349 lines, publication 174; longest functions 42 and 50 lines.
Longest layout-test function: 51 lines. No recovery code changes or workspace
Git mutations; `just check` remains the coordinator's gate. WHAT ELSE remains
ogy-sqlcp's inspection/reconciliation of already inaccessible journals.
