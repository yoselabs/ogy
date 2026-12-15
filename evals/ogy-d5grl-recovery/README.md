# Mutable publication recovery (ogy-d5grl)

Question: after an interrupted publication, do independent readable values survive
without making later reads or puts permanently refuse?

Primary metric: independent-value preservation and reporting across both layouts,
live rollback, CLI read recovery and MCP read recovery. Adoption requires all
specified scenarios and all seven seeded mutations to pass their expected outcomes.
This is a deterministic engineering regression, not a model comparison: there are
no model arms, blind scorers or repeated agent-performance measurements.

The frozen Stage 1 regression is recorded in
`../records/ledger/2026-12-15-ogy-d5grl-recovery-failing-first.md`: independent
merge preservation 0/2; third-value preservation 0/2; before/after cases 4/4.
Stage 2 changes the former permanent-conflict refusal expectation: readable third
values are kept, reported and retired immediately. Persistent comparison-read
failure now preserves the unreadable path and journal, then self-heals on the next
read after the failure clears. This supersedes the immediate exact-restoration
guarantee recorded in `../ledger.md` for the persistent-read-failure cases.

Scenarios are in `tests/test_v3_publication.py` and
`tests/test_v3_publication_journal.py`; process interruption support lives in
`tests/publication_process.py`. They cover merge after durable undo, before/after/
third values, independent creation, recreation, deletion and empty content,
unchanged-file inode/time/mode preservation, changed envelopes, strict decoding,
old-reader rejection, partial recovery retirement, repeated recovery, mode at the
swap, and history-only publication with a merged event referencing retained content.
Existing publication and second-recovery interruption sweeps remain in place.

The journal stores exact before-bytes and mode and a full 64-character after-image
digest. This is a byte rule, not proof of authorship: an independent writer that
installs identical after-bytes is indistinguishable from the interrupted writer
and may be rolled back; identical independent creations/removals have the same
limit. `ogy-31086` tracks mutable ownership witnesses. Non-cooperating external
writers must finish before recovery; comparison does not exclude concurrent
filesystem replacement. These tests cover process death, not sudden power loss
between temporary-file mode application and directory synchronization.

Upgrade boundary: old journals are refused before mutation with the journal path
and “written by an older ogy”; the new sequence envelope makes the frozen old
mapping guard refuse too. No older binary may share a base with pending undo.
v3 has no production long-lived users yet. `ogy-sqlcp` tracks inspected owner
reconciliation of unresolved or old-format journals; no maintenance command or
ownership witnesses are built here.

Validation results and mutation outcomes are recorded in the companion Stage 2
ledger and metrics files under `../records/`. `just check` is deliberately not run
under the coordinator's Stage 2 restriction; its full gate remains the coordinator's.

Implementation files:

| Concern | Files |
|---|---|
| Publication and recovery | `src/ogy/v3/publication.py`, `publication_journal.py`, `publication_recovery.py` |
| Notice transport | `src/ogy/v3/snapshot.py`, `cli.py` |
| Scenarios and injection helpers | `tests/test_v3_publication.py`, `test_v3_publication_journal.py`, `test_v3_writer.py`, `test_v3_storage_lock.py`, `publication_process.py` |
| Design and inventory | `docs/thoughts/rethink/design-v3.md`, `docs/thoughts/roadmap.md`, `docs/thoughts/v1-retirement.md` |
| Evaluation | This README and `evals/records/{ledger,metrics}/2026-12-15-ogy-d5grl-conditional-recovery.md` |

The new journal module sits below publication/recovery in the existing acyclic v3
module graph; all eight import contracts pass. `snapshot.py` remains 397 lines:
the notice field replaces a redundant path-selection comment, with no code moved.
Every touched source/test/helper stays within 400/80/800 caps.

Results:

| Check | Result |
|---|---|
| Requested broad pytest selection | 4593 passed, 325.72 seconds |
| Final readable-invalid-live guard and affected base-chain/mutation/journal cases | 169 passed, 7.88 seconds |
| Two simultaneous publication suites with separate private TMPDIR roots | 100 passed each, 42.61 / 42.68 seconds |
| Required seeded mutations | 7/7 detected and restored, repeated on final source |
| Final post-mutation regression and eval-record checks | 102 passed, 150 deselected |
| just lint / typecheck / arch / ogy check | Pass; 8 architecture contracts kept |

The broad run's collection preceded the final readable-invalid-live guard. The
169-test follow-up covers that final change: readable invalid independent content
cannot satisfy a history reference, so needed content survives, the journal retires,
and ordinary validation reports the invalid entry. No source changes followed it
except formatting. The initial broad run's six failures and their live-reference
cleanup correction are retained in the Stage 2 ledger, rather than hidden.

No binding decision was changed. The old-reader boundary uses the explicitly
permitted strict-shape test. Mutable witnesses and a reconciliation command remain
unbuilt in the two requested follow-up beads. The main bead remains in progress for
the coordinator's full gate and integration.

KB handoff: no answers recorded in this session; ogy check is clean, 32 decisions
wait on the owner, and ogy dropped lists 126 existing disclosures: 26 plain-word
removals, 68 noted answers, 29 delegated answers and 3 statements clearing proofs.

## Directory/read fault fix round

Astra found a data-loss counterexample to Stage 2: Python 3.15 `Path.glob`
suppresses directory-enumeration errors. Recovery interpreted an unreadable event
directory as empty, deleted owned content referenced by an independently merged
event, then retired its journal. Stage 2's green tests did not establish this case.

Question: does every deletion/restoration decision distinguish confirmed absence
from failed inspection? Primary metric: shared-content and journal preservation
through one transient fault, followed by successful recovery and an unrelated put.
Adopt only if all eight original cases pass, the broader fault scenarios pass,
and restoring glob makes the original cases fail. Deterministic code comparison;
no model arms, blind scoring or model-performance claim.

Frozen scenario: `[1]` Put hold=5 and a decision with long=5, short=3, middle=7.
`[2]` Review and answer long as owner, then copy base A to B. `[3]` In A answer
short; interrupt after live publication immediately before journal retirement,
or fail verification to enter live rollback. `[4]` B answers middle; copy its
changed entry and independent event into A, keeping identical existing content.
`[5]` Inject one EIO/EACCES in recovery's event enumeration. Failed recovery
must preserve hold=5 content and pending evidence. `[6]` Retry: B's hold=7 and
all history references survive, the journal retires and an unrelated put succeeds.
Both layouts use the real dispatcher. The live failure retains the existing
exception-group contract; read recovery raises a path-naming ReloadRefusedError.
Neither notice transport nor the separately filed diagnostic work is changed.

The initial eight scenarios all failed at
`assert (root / "history/content" / f"{ref}.yml").exists()` with `False`.
With the fix, the original eight passed. Putting glob back caused eight failures
again: four missing-content assertions in interrupted recovery and four missing
rollback-error-group assertions in live rollback. The mutation was restored.
Expanded coverage includes partial iteration, event bytes, live-reference bytes,
journal bytes/stat, ownership lstat, boundary preflight and private cleanup faults.

Audit (all names below are in `src/ogy/v3/`):

| Site | Before | After |
|---|---|---|
| `publication_recovery.retained_content` enumeration | `Path.glob("*.yml")` silently swallowed OSError | One `listing` helper materializes `os.scandir` under its context; only FileNotFoundError opening the directory returns None. Iteration failures propagate, including FileNotFoundError after opening. |
| Surviving event read | `read_text` propagated raw OSError | Shared `read_bytes` helper raises ReloadRefusedError naming the event; no content deletion follows the failed inspection. |
| `before_image`, including `restore_path` and `live_reference` | Wrapped `read_bytes` locally | Same read helper; missing stat and unreadable bytes remain distinct. |
| Pending journal read | Raw `journal.read_bytes` | Same read helper; unreadable evidence cannot be retired. |
| `path_inspection.inspect_path` stat/lstat | FileNotFoundError and NotADirectoryError could return None | Only FileNotFoundError can confirm absence; NotADirectoryError, EIO and EACCES propagate as named InspectionError. Broken links still refuse. |
| `ImmutableFiles.create`, `remove_owned`, `preserves` | Mixed publication and storage inspection wrappers | All use publication `inspect_path`, preserving the lstat/no-follow ownership rule and converting inspection failures to ReloadRefusedError. |
| `TemporaryDirectories.cleanup_directory` | Storage lstat wrapper | Publication wrapper; failed inspection consumes the bounded retry budget and cannot establish completed cleanup. |
| `validate_destinations` | Storage lstat wrapper for every parent | Publication wrapper; failed metadata inspection stops restoration/deletion. Lexical and resolved containment checks remain. |
| `rollback` mutable restoration and missing-directory removal | Strict before-image read, stat, rmdir; errors collected before forget | Strict shared reads/inspection; failures keep the pending journal. Resolved mutable paths are still durably retired before the next path. |
| `recover_publication` preflight and private-directory removal | Boundary enumeration and `rmtree` propagated raw I/O/inspection failures | Recovery also wraps those failures in path-naming ReloadRefusedError. `rmtree` remains strict; only confirmed missing private directories are skipped. |
| `publication.publish` presence, before-images and witness checks | Existing inspection and before-image helpers | Inherits strict shared behavior; no second publication or rollback implementation added. |
| `publication.stage_candidate` | Discovery and staging `read_bytes`; owned temporary cleanup | Unchanged: discovery/read failures propagate before live publication or journal creation; cleanup deletes only owned staging. |
| `publication_journal` | Strict decode; atomic journal write; unlink/fsync retirement | Unchanged: no directory enumeration or absence helper; read owned by recovery, write/unlink/fsync failures propagate. |

Validation and final counts are in the companion
`../records/ledger/2026-12-15-ogy-d5grl-fault-safe-recovery.md` and metrics record.
Final broad selection: 4541 passed in 379.35 seconds with `-n 4`. Final
simultaneous publication runs: 208 passed each in 61.61/61.15 seconds, separate
private TMPDIRs. Both seeded mutation classes were detected: glob suppression
(eight failures; repeated on the final fixture) and NotADirectoryError-as-absence
(one failure). All mutations are restored or confined to completed processes.
just lint, typecheck, arch (eight contracts) and ogy check pass. The 47 added
fault scenarios meet the adoption rule. All touched files/functions meet caps.
The source remains one implementation and one journal format. Git and `just check`
remain the coordinator's; no credentials or `~/.cache/ogy` were accessed.

WHAT ELSE: mutable ownership and journal reconciliation remain `ogy-31086` and
`ogy-sqlcp`. Notice transport and truncated-journal diagnostics remain excluded.
The local shelf catalog has atomic writes but no strict directory-inspection
contract; this round keeps the publication error policy here. A reusable strict
filesystem inspection contract is a shelf promotion candidate; promotion would
require the Git/release work explicitly excluded from this round.
