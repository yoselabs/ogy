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
any-yaml 0.2.1, including U+0085 after shelf-akdx was fixed. Rollback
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
filter. Reader and writer lock metadata lives under the OS account home, in
`.cache/ogy/v3-locks/<content-digest-of-canonical-root>.lock`, independent of
process HOME, XDG and temporary-directory settings. Metadata remains until explicit account-cache cleanup;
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
the operating-system user, never a symlink or writable by other users. Round 4
moves the former shared namespace into the account cache and removes S108. A scoped BLE001 exception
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


## Round 4: dependency preservation and inspected history

Untested as an agent eval. Primary metric remains acceptance regression failures;
full adoption still waits on finding 12's owner contract decision. The initial
bare gate reproduced ten requested failures and one invalid nested-list fixture:
two private-lock cases, two valid U+0085 cases,
four inline baseline changes across API/CLI and both layouts, and two internal
reviewed-state cases. Explicit-history and unrelated-entry controls passed. The invalid fixture was
corrected to the existing scalar-list parameter contract, and nested-list coverage
uses a legal option/prescription structure; the reader schema is unchanged.

The account database, not environment HOME or XDG, supplies the stable home.
Reader and writer use the same cache path. Ownership, directory type and unsafe
write permissions are checked from the home through each cache component;
the final metadata directory requires private 0700 access. Existing symlinked
components are refused. There is no S108 exception. Lock release and inode
retention are unchanged, and unsuccessful bootstrap leaves the base tree clean.
Independent account locations are simulated in the regression; no privileged
cross-user execution or adversarial clearance is claimed.

The shelf-akdx workaround is deleted entirely: no recursive U+0085 prohibition
remains. Scalar, nested-list and unrelated-edit tests round-trip through the
actual serializer and reader. The existing candidate/reload comparison remains.

The writer freezes inspected history through candidates.reviewed_history.
Its locked reread uses protection.check_history before projection, then retains
that same history for the shared projection and real-reader comparison. Ordinary
edits to unrelated live entries remain accepted. Caller-supplied reviewed_answers
is refused explicitly: it is internal projection state, never storage evidence.
BatchPreview.can_save describes the concrete members returned by preview; it
does not promise that the original anonymous input can be sent unchanged to save.

### Finding 12: owner decision required, no new contract implemented

Measured replay in both layouts: CLI preview returns 0; removal ledger deleted;
a separate CLI save returns 0 and loses the inspected reservation. An assertion
requiring exit 3 failed in each layout. The API retained-baseline guard remains
covered. No expected-failure test is substituted for the missing contract.

The existing contract in design-v3 section 6 fingerprints whole entry Records
or displayed effective bindings. Removed-ledger state is neither a live subject
nor a displayed binding. Extending a fingerprint to include it silently would
change approved meaning and invalidate existing batch evidence. A read of ogy
find for reservation and inspected baseline found no additional matching entry.
No KB, CLI schema, golden output or inspection format is changed for this finding.

Proposals only; the owner must select the external contract. Both preserve the
existing allowance for unrelated live-entry edits and newly added reservations.

| Option | Cost and modules | Guarantee and tradeoff |
|---|---|---|
| **Smallest: reservation subjects for existing bindings/seen** | Small; inspections binding resolution, CLI preview/show display, tests and contract docs; reuse part_ids' registry | Preview exposes one fingerprinted subject per normalized retired identity. The carried bindings fail when an inspected identity disappears; additions and unrelated live edits pass. Adds a virtual-subject contract, despite adding no field. Input grows with the inspected reservations. |
| Explicit inspected reservation evidence | Medium; inspection_records, inspections parsing/checks, CLI display, tests and contract docs; reuse part_ids' registry | A dedicated inspection field carries the inspected normalized global and qualified identities, with seen evidence. Save requires every inspected identity still exist. Same loss protection and allowance for additions, with a clearer dedicated schema but more parser and public-contract work. |

A single whole-ledger fingerprint would be shorter, but comparing only that
digest also rejects reservation additions caused by unrelated removals. It does
not preserve the current subset guarantee and is not recommended as a replacement.

Prior art opened: [RFC 9110 section 13.1.1](https://www.rfc-editor.org/rfc/rfc9110.html#section-13.1.1)
uses a carried strong validator to reject a changed representation;
[git-update-ref](https://git-scm.com/docs/git-update-ref) verifies a carried old
value before updating. These support the comparison pattern, not a choice of
ogy input fields or reserved subjects. Keeping the present contract adds no
mechanism but leaves finding 12 unresolved; no silent narrowing is adopted.

Final bare-gate results are reported in the handoff. Golden data, KB and tracker
state remain unchanged. No Git operations are performed in round 4.
