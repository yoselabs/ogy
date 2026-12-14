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

Preview provenance is a marker on `Snapshot`, preserved by dataclass replacement
and nested option projections. Both preview-only and save-validated preview
snapshots are refused as writer baselines (ogy-fmjr). Saving re-reads the working
copy under the lock and calls the existing batch validator; there is no second
graph validator or projection.

Literal round trips cover NaN, positive and negative infinity, both signed zeros
and quoted strings resembling numbers. Serialization and publication use
any-yaml. U+0085 is refused before publication because of shelf-akdx. Rollback
uses atomic-io to restore the original bytes without parsing or reserializing.
The known direct-fill/read-entry mismatch ogy-ul5v is not changed.

The revised T1 batch from `evals/T1-capture/revised/` is saved and reloaded with
all 38 entries unchanged in meaning. All 14 handling/timing finding identities,
obligations and results survive. The slice-15 parameter fold is preserved.

These tests inject catchable exceptions; they do not prove recovery after
SIGKILL, power loss or a failure of the rollback filesystem operations. No
durable journal, history event, receipt or authority model is introduced here.
Gate results are reported at handoff.

Result: all 43 writer cases pass in the full 2,922-test run, with 38 shell
scenarios also passing. Removing the preview-baseline guard produces four
expected regression failures; the guard is restored. Bare `just check` exits
zero; the final unchanged-tree run is reported at handoff.
