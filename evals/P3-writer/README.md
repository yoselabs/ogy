# Atomic candidate writer

Untested as an agent eval. This is deterministic implementation validation for
phase 3 slice 16, ogy-108i, including ogy-fmjr and shelf-akdx.

Question: does saving an inspected candidate preserve one complete base on
contention, stale inspection, validation refusal and publication exceptions,
while preserving the reader's literal values and revised T1's handling holes?

Primary metric: acceptance regression failures. Adopt only at zero failures and
bare `just check` exit 0. No model arms, blinding, scorers, agreement measurement
or capture-quality claims. The original T1 capture and all golden data stay fixed.

`tests/test_v3_writer.py` exercises the real writer and CLI. The initial run was
red because the writer did not exist. The tests cover bootstrap, R1/R2/R3
refusal, concurrent contenders, and exceptions before and after each file
replacement. Runtime errors and keyboard interruptions restore original bytes,
including comments and line endings, remove new files and directories, then
allow a fresh retry. Bootstrap exceptions restore the absent base.

Round 2 replaces the mutable preview marker with `StorageBaseline`, issued by
`storage.read_baseline` only. Its constructor and dataclass reconstruction are
refused. Copies of reader-issued baselines retain their identity; copies and
reconstructions of ordinary snapshots cannot be writer inputs (ogy-fmjr).
Saving re-reads under the writer lock, retaining the inspected answers, approval
claims and identity reservations. The existing batch validator owns R1–R3.
Saves carry concrete identities from preview; unrelated edits still pass.
Bare lists stay unsaveable previews, including an empty list with explicit save
validation. An explicit empty inspection envelope remains supported.

Literal round trips cover NaN, positive and negative infinity, both signed zeros
and quoted strings resembling numbers. Serialization and publication use
any-yaml. U+0085 is refused before publication because of shelf-akdx. Rollback
uses atomic-io to restore the original bytes without parsing or reserializing.
The direct-fill/read-entry mismatch ogy-ul5v remains in the reader; the writer now
refuses its unreadable serialization before touching the base.

Every candidate is serialized to an isolated directory with any-yaml, retaining
reader-visible ledgers. The existing storage reader then reloads it. Entry
meanings, approved prescriptions, answer history, allocated identity reservations and
structured findings must match the validated candidate. Non-rebuildable explicit
answers (including pending answers) and retired-id reservations refuse rather
than disappear. Durable reservation records remain later-slice work. Approval claims
remain checking inputs, carried through validation and read-back.
Publication's final reload uses the same comparison inside the rollback boundary.
No alternate entry schema, graph validator or option projection is added.

Rollback restores mode bits as well as exact bytes, including removed files.
Tests capture all files and directories with their modes, without a YAML-only
filter. Reader and writer lock metadata lives in the fixed POSIX namespace
`/tmp/ogy-v3-locks/<content-digest-of-canonical-root>.lock`, independent of
`TMPDIR`, `TEMP`, `TMP` or Python's cached temporary directory. It remains until OS cleanup;
the kernel lock is released at operation end. Unlinking a released lock could
split contenders between different inodes. The base's directory tree receives no
lock files or speculative parent directories. `snapshot.base_path` owns placement
of `base.yml` for both layouts; `snapshot.entry_path` owns entry-file placement.

The revised T1 batch from `evals/T1-capture/revised/` is saved and reloaded with
all 38 entries unchanged in meaning. All 14 handling/timing finding identities,
obligations and results survive. The slice-15 parameter fold is preserved.

These tests inject catchable exceptions; they do not prove recovery after
SIGKILL, power loss or a failure of the rollback filesystem operations. No
durable journal, history event, receipt or authority model is introduced here.
Gate results are reported at handoff.

Historical round-1 result: all 43 writer cases pass in the full 2,922-test run, with 38 shell
scenarios also passing. Removing the preview-baseline guard produces four
expected regression failures; the guard is restored. Bare `just check` exits
zero; the final unchanged-tree run is reported at handoff.

## Round 2 — FIX-FIRST review

Reviewed on actual HEAD `56a8232e`, a merge from main; the requested `54e9f3b8`
was not HEAD. No Git or tracker mutations were performed. The round-1 result
above is historical and does not establish the corrected contract.

Before corrections, 36 of 58 writer cases failed: 14 new review regressions and
22 strengthened filesystem cases. A further pending-answer regression failed
before its correction. A further retired-id loss regression failed before the
full reservation comparison was added. The expanded shared invariant covers both storage layouts,
empty and ordinary bootstrap, anonymous identities, inline approval, nonfinite
approved literals, explicit approval claims, literal lists and revised T1.
The focused writer/protection/allocation run passed 219 cases before the final
invariant additions. The expanded writer suite passes 82 cases. Final full-suite
counts and the bare gate result are reported at handoff.
Adoption requires zero regression failures and bare `just check` exit 0.

## Round 3 — reader lock and remaining review findings

The coordinator supplied HEAD `26575f5b`, including ogy-cei8 and the answered
decision `software/ontology/decision/v3-reader-consistency`, option `reader-lock`.
The alternatives remain on that decision. No Git operations or tracker writes
were performed for this round.

Because that decision and one-owner-per-fact, `storage_lock` owns the single lock
location and acquisition. Working-copy `snapshot.load` takes it for the complete
read; writers hold it through staging, publication, final reload and rollback.
`snapshot.load_locked` is the internal path for a held lock or isolated staging;
it contains the existing reader implementation. Immutable-revision reads retain
their existing path. Contended reads raise `BusyError`; CLI reads report busy
without claiming storage is corrupt. The protected lock directory is owned by
the operating-system user, never a symlink or writable by other users. A scoped
S108 exception documents this fixed system namespace. A scoped BLE001 exception
allows rollback to aggregate failures and continue restoring independent paths.

`publication` owns serialization and transactional filesystem I/O. Every
destination ancestor is checked before the first publication write. Restoration
does not unlink a destination that never existed, attempts every independent
path, and reports an incomplete rollback as an exception group retaining the
publication failure and restoration failures. Staging uses a private temporary
directory in the protected namespace outside the entry traversal tree, so a
process-local temp directory inside the base cannot expose staged YAML. A direct
base remains writable when its parent is read-only.

The existing allocator returns concrete `BatchPreview.members`. A save requiring
new anonymous allocation returns R2: its input must carry the ids shown by
preview. API callers can use `[member.data() for member in preview.members]` with
their original inspection envelope. CLI users copy the displayed ids into the
batch. No new receipt or persistent preview store exists. The former
`allocation_changes` comparison is removed: explicit input owns id stability,
existing R1 identity checks and R2 target/absence checks own collisions and stale
targets, and a separate comparison of the existing registry's `retired` sets
refuses lost inspected historical reservations without rejecting unrelated live
entry additions, edits or removals. `part_ids.normalize_allocations` uses that
same registry after projection, baseline loading and reload; inline answers
introducing qualified identities now preserve exact preview/save identity state.

Primary metric: review regression failures. Adopt only at zero plus bare
`just check` exit 0. Fourteen requested failure cases were observed red before
the changes; three unchanged-ledger/explicit-id controls passed. This includes
two real spawned writers using different temp configurations in both layouts.
An additional read-only-parent regression failed before staging was moved into
the protected namespace. The focused writer/storage/lock/publication suites now
pass 104 cases, and the earlier expanded read/transaction/protection/CLI run
passed 742 cases before final controls. Final gate and counts are reported at
handoff. This remains untested as an agent eval; no capture-quality measurement,
SIGKILL recovery or power-loss durability is claimed or required by this slice.

Round 3 parallel validation also exposed contention between static fixture reads.
Those tests now read private fixture copies through the real reader, retaining
disposable repositories where repository selection is under test. Golden data
and production locking semantics stay unchanged.
