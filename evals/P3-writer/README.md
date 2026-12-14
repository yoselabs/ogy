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
Changed anonymous allocations refuse as stale; unrelated edits still pass.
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
filter. Writer lock metadata lives in the OS temporary directory's
`ogy-v3-locks/<content-digest-of-canonical-root>.lock`. It remains until OS cleanup;
the kernel lock is released at operation end. Unlinking a released lock could
split contenders between different inodes. The base's directory tree receives no
lock files or speculative parent directories. `snapshot.base_path` owns placement
of `base.yml` for both layouts.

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

## Reader consistency — alternatives for the owner, not implemented

The writer still replaces files separately. A concurrent working-copy reader can
observe part of a publication or rollback. This is finding 3A, deliberately left
for the owner's mechanism decision. Crash durability is not required by this slice.

| Alternative | Cost and modules | Guarantee for cooperating working-copy readers |
|---|---|---|
| **Smallest: readers take the writer's lock** | Low: `snapshot.py`, `writer.py`, new shared `storage_lock.py`. Already-locked internal reads need a distinct internal path; external reads can refuse on contention. Serializes readers with publication and rollback; no storage-format change. | A complete old or new snapshot, or explicit contention. Covers rollback as well as forward publication. |
| Immutable generations with one atomic pointer replacement | High: `snapshot.py` working/revision path resolution, `storage.py` pinned baselines, `writer.py` staging/publication, and generation retention/cleanup. Requires a storage-layout decision and additional disk space. | A reader pins one generation and reads a complete old or new snapshot without waiting for file-by-file publication. |
| Version marker checked before and after reads | Medium: `snapshot.py`, `storage.py`, `writer.py` and new version metadata. Writer brackets publication and rollback; reader discards overlapping reads. Versions must prevent reuse after rollback. | A complete stable snapshot or explicit contention; a mixed read is detected and discarded. Busy writers can repeatedly refuse readers. |
