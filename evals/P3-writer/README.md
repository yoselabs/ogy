# Atomic candidate writer

## Slice 19 round 4: preserve live content and order validation

**Untested as an agent eval.** Primary metric: data-loss and validation-order
regression failures; adopt at zero plus bare `just check` exit 0. The 44 new cases
expose 28 intended failures before the fixes, including two baseline-alias guards
strengthened separately. All 184 history-review cases pass.

The lock owner compares inspected durable prescriptions with the locked live
snapshot before any projection can repair away a concurrent conflict. Imported
effects that would change actual content require the matching recorded before-image;
a no-change retained snapshot cannot authorize deleting an unrecorded live unit.
The guard uses the shared surviving-prescription and option projection owners.

Import schemas are decoded first. The existing batch preview resolves literal
batch references without consuming carried assertions or checking overrides.
The history writer then validates the complete resolved account and derives its
reservations. Only then are explicit checking inputs compared and the original
inspected batch checked against the combined projection. Both malformed-choice
input forms return R1; matching checking assertions need no redundant content,
and an imported permanent-id reservation colliding with carried absence gives R2.
The one lock, publication path and fingerprint owner remain.

`History` defensively freezes its three mappings and records. Exposed read-only
views cannot change in place; constructor aliases cannot mutate their backing
state. Deep copies may share this immutable value, preserving detached inspection
semantics. Whole-history replacement still invalidates projection normally.

See the [coverage account](slice19-coverage.md#round-4-preserve-live-content-and-order-validation).
B1 pending clarification remains slice 24. C2 redundant retained live content is
left for the owner's follow-up bead. Golden data, 5x56 tests and identity owners
are unchanged. Final gate results are reported at handoff.

## Slice 19 round 3: one writing evidence source

**Untested as an agent eval.** Primary metric: conflicting writing-evidence
regression failures; adopt at zero plus bare `just check` exit 0. The initial
44 new cases reproduced 32 intended failures and two independent fixture errors;
the expanded lane adds 84 regression/control cases to the prior 56.

Only the locked reader's history and declared imports supply writing evidence.
The shared preview resolves batch-supplied content references; the combined
history then governs projection and revalidates explicitly carried bindings.
Protected changes are compared with the actual locked policy. Explicit checking
answers must match the complete reconstructed accounts (pending and empty
included); they are never fed into writing projection. Serialization and the
returned snapshot derive from history, and no implicit answer tuple is copied.
The existing lock, event preparation, fingerprint owner and publication path stay.

`Snapshot.reviewed_answers` is removed. `History.reviewed` retains the reader's
live-only baseline for option projections and protection. `Snapshot.answers`
remains only as a deliberate isolated checker input through `reviewed_history`;
it supports tests of conflicting, cyclic, partial and duplicate checking accounts
that are not valid durable histories. Removing that input would require dropping
those deliberate checks or adding another unchecked history encoding. Readers,
projections and saves no longer populate it. Supplied programmatic mappings with
non-text patch targets are integrity refusals before publication.

The [coverage account](slice19-coverage.md#round-3-one-writing-evidence-source)
lists every changed use and the slice-24 B1 clarification follow-up. Golden data,
the 5x56 tests, `qualified_ids.py` and `part_ids.py` are unchanged.
Final bare-gate results are reported at handoff.

## Slice 19 Astra review: locked imports and coherent answers

**Untested as an agent eval.** Question: do every history consumer and the locked
writer agree on reviewed meaning? Primary metric: review regression failures;
adopt at zero plus bare `just check` exit 0. The first 44 cases produced 23 failures
and 21 passing controls. The expanded 56-case lane is
`tests/test_v3_history_review.py`; it includes consistent transitions, both layout
variants for supplied fills, and replacement by different history as controls.

The writer repeats protected-meaning validation against the actual locked history
when imports are present. Neither identical answer replays nor unrelated events
can authorize a protected edit from a stale baseline. Refusals preserve bytes,
modes and directories. The history adapter checks supplied fills with the same
validator as candidate batches, refuses unresolved effective choices, and verifies
that every reviewed sparse effect agrees with its recorded result. Pending
accounts may retain unresolved templates without granting effects or limitations.
Receipt authenticity and speaker authority remain later-slice work.

Assignments now owns pending work as well as effective projection; its cache keys
include the history object. Independent accepted exceptions retain every matching
(event, decision) pair in sorted order. Display attribution uses all decisions;
the singular compatibility field is a deterministic representative, never an
ordering or precedence rule. Staging compares the complete evidence too. Legacy
inline-answer diagnostic routing is removed.

The [coverage addendum](slice19-coverage.md#astra-review-addendum) names every
changed setup and assertion. Historical fixtures now include result references
for their effects and explicit predecessor evidence where needed. Impossible
accounts that both remove an identity and leave it live no longer model a valid
save: retirement refusal, recovery through consistent removal history, and
rollback after an explicit reviewed withdrawal cover the required behaviors.
The history round-trip and agent-reference controls explicitly use pending
accounts and assert absence of effective answers and prescriptions. Golden data,
`qualified_ids.py`, `part_ids.py`, KB and tracker state are unchanged.
Final gate results are reported at handoff.

## Slice 19 round 2: inherited fills and coverage audit

**Untested as an agent eval.** Primary metric: merge regression failures; adopt
at zero plus bare `just check` exit 0. The supplied inherited-fill lane first had
eight failures and eight passing controls. The failing setup still wrote inline
assent, so the reader refused before exercising the merge guard. It now writes
a reviewed history event. All original assertions and all 16 parameters remain;
two additional checks verify presence and preservation of effective answers.
No other 5x56 test changes. Main's conditional application of `effective_snapshot`
is retained. Mutating it to unconditional projection again causes exactly eight
overlap failures; restoring it passes all 16.

The earlier coverage explanation was insufficient. The [complete inventory](slice19-coverage.md)
lists all 57 removed/renamed functions per file, their changed contracts and exact
replacement coverage, plus parameter/setup changes in the remaining files.
Still-needed behavior returns in 81 history-backed cases. These assert actual
approval findings and readiness, independent-answer conflicts, pending-history
retention, numeric/fingerprint refusals, local proposal scope, recursion limits,
creation/removal/restoration and historical membership—not just unchanged objects.
The restored dangling-choice scenario found an additional defect: after recording
an integrity error, the reader exposed invalid history to later projections, so
`check` could raise instead of returning 3. It now attaches history and reservations
only after history, reviewed answers and reservations all validate. The diagnostic
remains and no invalid evidence is projected.
Only inline activation/mirror behavior and redundant encoding permutations remain
retired. Golden data, KB, tracker and identity owners are unchanged in this round.
Final gate results are reported at handoff.

## Slice 19: effective history projection

**Untested as an agent eval.** Question: do reviewed events keep their meaning
when candidate choices change, including during hypothetical projection? Primary
metric: regression failures; adopt at zero plus bare `just check` exit 0.
The first six cases had four failures. All 16 dedicated cases now pass; the
migrated v3 suite also passes. There are no model arms or blinded capture scores.

The history adapter resolves each answer's choice from its immutable before-image,
binds its fills through the existing typed binder and supplies the existing
assignment projection. The original binder and its `FieldFill` value type now
live together in `field_fills.py`, so history and batches share one implementation
without introducing an import cycle. Effective prescriptions, choices, deferrals and accepted
gaps use that view. Pending answers neither prescribe nor supersede. Explicit
decision-field supersession bounds choice metadata, while target-field
supersession continues to bound prescriptions. A wholly superseded choice with
no surviving prescriptions leaves the effective answer view, including when its
only meaning was a deferral or exception. That regression was observed failing
before correction. Timestamps select nothing.

Frozen read baselines retain references to original live content for hypothetical
views; they are not content files and never enter publication. Both storage layouts
recover the original five-day fingerprint after a three-day projection without
writing events or content. Reader and writer still share the existing lock,
publication, discovery and fingerprint owners. `qualified_ids.py` and `part_ids.py`
are unchanged.

The inline answer schema, selector, cache and mirror bookkeeping are removed.
Candidate options can change without changing reviewed answers. Explicit
`Snapshot.answers` inputs remain available for isolated checker comparisons;
serialization must reconstruct them from history or refuse, including pending
records. They confer no receipt authenticity. Slice 19 completes only row 19 of
ogy-pl65: tool-bound receipt verification remains slice 21, answer activation
slice 23, and authority slice 26. Constitution selection already travels in
versioned `base.yml` and is tested through working-copy and revision reads.

Fixture migration moves the two gap selections and dynamically constructed
positive inline-answer scenarios to history records. Prototype mirror-selection
tests are replaced by history invariance, approval protection and inline refusal
tests. Golden changes are exactly the removal of `answer:` and `chose: accept`
from the decision `show` cases in `overlay/accepted.json` and `overlay/second.json`;
all remaining golden bytes and accepted obligations are unchanged. Existing v3
inline-answer bases now need Phase 4 conversion to reviewed events; no converter
or synthesized proof of display is added here. KB and tracker are unchanged.

## Slice 18 round 4: historical image identity collisions

**Untested as an agent eval.** Primary metric: review regression failures;
adopt at zero and bare `just check` exit 0. Initial result: 60 failures and 20
passing controls across 80 cases. All 80 pass after correction.

Historical images now apply the same base-wide identity rule as live entries.
Each before-image and after-image independently indexes material identities with
`identities.collision_key` and passes matching identities to the existing
`validate_identity`. Cross-kind, case-fold and canonical Unicode collisions
therefore refuse before publication and become reader integrity faults. Null
references occupy no identity, and repeated references across separate images
remain valid. No retirement, identity traversal, serialization or publication
mechanism is added. Lookup work is linear in each image's material target count.

The regression matrix compares the live rule with import and persisted-check
outcomes for removals, conversions and puts in both layouts. It covers working
copies and immutable reads; the latter use frozen bytes at the existing revision
file boundary, retaining the actual decoder and history validator. Exact bytes,
modes and directories are checked after refused imports. A distinct-ID control
remains accepted. Golden data, fixtures, KB and tracker are unchanged. Final
focused and bare gate results are reported at handoff.

## Slice 18 round 3: consumed identities and indexed retirements

**Untested as an agent eval.** Primary metric: review regression failures;
adopt at zero and bare `just check` exit 0. The initial 35-case lane had 29 failures
and six passing controls. All 35 pass after correction.

Effective before-images now participate in retirement validation along with
after-images. A retirement may consume its own identity; other effective presence
must provably precede that retirement. A later removal or conversion cannot conceal
resurrection, including different retained content and either import order. Pending
accounts remain excluded from effective presence, and genuine earlier content
remains recoverable. Batch validation also refuses material reuse already present
in its storage baseline, so another withdrawal cannot clear the integrity fault.

Actual retirements and before/after presence are indexed by permanent identity.
Independent histories with no losses require no pairwise retirement comparisons.
A deterministic executed-line budget exercises the public history validator at
40, 160 and 640 independent events. Counts improve from 18,626 / 247,226 / 3,753,626
to 4,306 / 17,146 / 68,506. This is an algorithm-scaling check, not a clock benchmark
or a test-selection mechanism.

Member parsing strips reason whitespace once. Optional empty or blank reasons
use the documented unknown reason; withdrawal and conversion still require a
nonempty reason. Both preview and event generation consume that parsed member.
Placement errors carry a move's actual address and input index, preferring the
affected moved target and selecting consistently across member orders.

One identity traversal, fingerprint owner, event history, writer lock and publication
path remain. Golden data, fixtures, KB and tracker are unchanged. The contradictory
filesystem-observation case and Phase 4 conversion remain the separate follow-ups
identified by Astra; this round adds neither a converter nor a recovery mechanism.
Final gate results are reported at handoff.

## Slice 18 round 2: preservation and prospective integrity

**Untested as an agent eval.** Primary metric: review regression failures;
adopt only at zero and bare `just check` exit 0. The event-files design stands.
Failure-first evidence covers 20 publication, move, preview and malformed-import
cases, four historical resurrection cases and eight nested repository selection
cases. The repository-selection guard was also restored to its old preference
to confirm the eight failures with four inner-repository controls, then fixed again.

Publication captures mutable before-images and missing directories through an
explicit inspection that distinguishes genuine absence from inspection failure.
EIO refuses before any publication or verification, retaining bytes, modes and
directories. The existing rollback uses that same inspection. No second lock,
writer or durable recovery mechanism is introduced.

Moves compare authored content with the effective projection and refuse if that
projection changes stored meaning. Prospective global and qualified reservations
are present before final preview validation, including option checks. Six earlier
allocation cases now require immediate refusal while the stale option remains;
after removing that option, removal succeeds and later reuse still fails.
Preview and unchanged save expose the same retired-identity diagnostic.
Two further failure-first cases cover a valid projected loss outside submitted
members. The same event writer and preview loss display now retain every actual
loss in the validated candidate, so that case also saves and recovers its content.

The HEAD anchor resolves the repository owning canonical storage, including
nested repositories regardless of the caller or a containing explicit selector.
Effective historical transitions cannot reintroduce retired identities and hide
the reuse behind a later removal. Precedence, never display time or file order,
establishes which retained states predate retirement. Pending accounts remain
readable. Malformed event/content imports reach the existing mapping validator
before any mapping method is used.

`qualified_ids.py` owns material identity traversal and the single before/after
loss calculation, including descendant retirement and exclusion of hypothetical
effects. Durable keys contain no list positions. Inheritance matching may inspect
more ancestry without changing these keys; no inheritance matcher is added here.

Phase 4 has **two incompatible input classes** to convert: v1 `removed.yml`
ledgers and slice 17 `put` history events that lost qualified identities. Both
are refused with exit 3. Their original content and reservations must survive
conversion to explicit loss evidence; nothing is silently discarded or rewritten
in committed immutable history. Paired authored import cases show the refused
put-loss shape and an accepted removal retaining the same old content and keys.
No converter is added. Complete destruction of uncommitted evidence between
separate calls remains outside the selected HEAD guarantee.

Golden data, fixtures, KB and tracker remain unchanged. The corrected focused
mutation/reservation/allocation/publication run passes 212 cases. Final counts and
the bare gate result are reported at handoff.

## Slice 18: moves, withdrawals, conversions and reservations

Question: can ordinary inspected batches retain losses and permanently reserve
removed identities without another ledger, lock, fingerprint or publication path?
Primary metric: acceptance regression failures. Adopt at zero and bare
`just check` exit 0. **Untested as an agent eval**; these are deterministic
public-surface scenarios, without model arms or a capture-quality claim.

`put` accepts placement-only `move`, reasoned draft `withdraw`, and reasoned
`convert` sparse patches alongside creates and patches. The same inspection
and approval protections apply. Preview shows displaced content and reasons.
Withdrawals and qualified losses create durable removal events; conversions
create conversion events when content changes. Supersession names only changed
fields, using the existing prescription field boundaries, so unrelated approved
fields survive. Whole-entry withdrawals name the whole target. Existing history references preserve displaced
content through the slice 17 writer. Attribution remains explicitly unknown
where no interaction adapter supplied it. Qualified patch losses without a
supplied reason retain an explicitly unknown reason; whole-entry withdrawal
and conversion require one. No new code reads inline answers.

`reservations` derives global ids and qualified keys from effective before/after
transitions. Qualified reservations keep their permanent parent through area
moves; removing a parent reserves descendants. Pending transitions reserve
nothing. Current HEAD's immutable event files must remain present and unchanged.
The Git adapter anchors the canonical base even when its caller is outside its
repository or uses a symlink alias; containment checks remain in force.
Only genuinely unborn branches and standalone bases have no committed anchor.
Missing evidence is a reader integrity fault before preview or save, implementing
`software/ontology/decision/v3-reservation-evidence` / `integrity-fault`.
Unrelated additions remain valid. No Git writes or tracking writes are made by
the application. The one-account boundary and the one publication lock remain.

The v3 reader no longer consumes v1 removal ledgers; recognized ledger files
require version-specific conversion. Its v1 import and architecture exception
are removed. Former ledger tests now require refusal, with event-based global,
qualified, Unicode collision and immutable-revision cases retaining reservation
coverage. The v1 reader remains Phase 4 work. Slice 19 projection is unchanged.
Golden data is unchanged; T1 is copied into temporary storage for withdrawal
and recovery, and its ordinary capture still has 38 entries.

Initial operation run: 14 failures and four refusal controls passing. The real
HEAD replay then exposed eight outside-repository and alias failures before correction.
Scenarios cover both layouts, both reservation scopes, both loss timings,
all six qualified identity collections, descendants, placement, approved meaning,
unrelated additions, conversion content, CLI preview and exact refusal bytes.
Two preservation regressions failed before supersession was narrowed to changed
fields. Observed: all 70 focused operation, reservation and real HEAD cases pass, including
eight exact byte/mode/directory rollback cases with existing and new history.
The final bare gate result is recorded at handoff.

## Slice 17 — durable event files

Untested as an agent eval (ogy-vs8s, 2026-12-14). Question: can operation-specific
records and their exact referenced content survive successive pre-commit saves
without adding a lock, publication path, fingerprint algorithm or inline answers?
Primary deterministic metric: acceptance regression failures. Adopt at zero
failures plus bare `just check` exit 0. No model arms or capture-quality claim.

Owner decision `software/ontology/decision/v3-history-layout` / `event-files`
selects create-only event files and fingerprint-named content under the entry
root's `history/`. The filename owns event identity, separate from content.
The existing fingerprint function moves unchanged into an independent module;
inspection keeps its existing import surface. any-yaml owns all serialization;
the pinned atomic-io prepares immutable files and syncs their directories.

`writer.save_batch` accepts optional `events` and `content` import mappings beside
its existing concrete batch. Imports are structurally checked storage records,
not an answer transaction. `history_events.new_event` issues tool event identity
and time; adapters supply attribution and the other operation members. Ordinary
unreviewed puts remain unarchived, as §5 permits. When a later put changes live
content referenced by a retained event, that save files the displaced snapshot.
Missing imported content is refused, never reconstructed from a newer candidate.

The reader handles history separately in both storage layouts. Before/after
references resolve by address and existing fingerprint, including literal types,
unknown markers, signed zeros and nonfinite values. Stored records return copies
of their content. Filenames, operation-specific members, required answer
paraphrases, delegated agent answers, choices, five receipt member shapes,
reference closure, orphan files and supersession are checked. Choice decoding
requires the retained decision and option. It does not verify a tool-issued
display, authority, fill activation or effective approval: slices 19, 21, 23
and 26 retain that work. No new code reads inline answers.

Before→after chains and named supersession establish precedence. Same-target
events without precedence fail, even if timestamps differ or their content is
equal. Reversals that make chains ambiguous require explicit supersession.
The writer retains inspected immutable history through its locked reread.
Staging and final reload compare all events and retained content, independently
of effective projection. New history files join the existing publication and
rollback. Existing files are reused; replacing or deleting history through
publication is refused. Injected failures after content creation, event creation
and final reload restore the original directory tree, bytes and permissions.

`tests/test_v3_history.py` exercises operation round trips, malformed imports,
pre-commit recovery, the retained five-day policy, pending accounts, conflicting
equal-content answers, content sharing, literal fidelity, immutable identities,
rollback and revised T1. Initial acceptance run: 13 failing, 6 passing cases;
the six malformed-file cases already failed loading before a history reader
existed, so later shape tables exercise the import API as well. Revised T1 stays
at 38 entries with ordinary drafts unarchived. All golden data stays unchanged.

The first full gate exposed a fingerprint import cycle, including two spawned
writer failures; extracting the existing owner removes that cycle. Final focused
history validation: 67 cases pass. Two further cases first exposed a multi-target
precedence defect: a chain on one target, or a field-specific supersession,
orders the whole event even when a shared target is unchanged. Both now pass,
including the real pet-shop fixture's retained five calendar days and pending
three. Bare-gate results are reported at handoff. Slice 18 alone will derive
removed-id reservations and compare retained events with HEAD. Crash/power-loss
recovery and authenticity against arbitrary filesystem rewriting remain outside
this slice.

## Slice 17 round 2 — discovery, forks and rollback ownership

Untested as an agent eval. Astra's review keeps the owner-selected layout.
Question: do discovery errors refuse before publication, do content coincidences
remain insufficient to order a fork, and does rollback remove only files this
publication created? Primary metric: review regression failures; adopt only at
zero plus bare `just check` exit 0. Golden files, KB and tracker stay unchanged.

S1: the one working-copy traversal supplies an error handler that raises an
integrity refusal. Inspection, locked rereads and staging unchanged files all
use it. Locked-read errors are reported before stale-history comparison. The
fixture keeps the five-day baseline live, with no historical copy, so skipping
the event directory can genuinely lose its last copy. Each of the entry root,
`history/`, `events/` and `content/` is tested in both layouts at all three
discovery phases. Each refusal occurs before publication and enumeration
restoration recovers the original base's exact bytes, modes and directories.
Removing the enumeration handler makes all 24 cases fail; it is restored.

A1/A2: decoding builds one target index and changed-fingerprint producer/consumer
index. Unchanged events establish no content-chain edges. A matching changed
output/input supplies an edge only when both occurrences are unique. Reusing a
baseline in a reversal therefore cannot order an independent branch. Named
supersession still establishes event-wide precedence, and a unique chain on a
changed target still orders unchanged shared targets. Incomparable events and
ambiguous cycles are reported as fork findings; timestamps never choose policy.
Tests cover mixed changed/unchanged accounts, the three-event reversal/fork,
explicit disambiguation, the two-event reversal control and the prior
multi-target/pet-shop cases.

B1: a put cannot carry a null whole-entry result. The import must name remove,
answer or convert, with their existing required members. Reviewed answer
removals, explained conversions and removal records remain accepted. This does
not activate answers or implement slice 18's removal operations/reservations.

B2: publication retains a private hard-link witness for each prepared immutable
inode. atomic-io creates the prepared file; publication links that inode into
the destination and syncs the directory, within the existing lock and rollback
boundary. Witnesses live in private temporary directories beside destinations,
on the same filesystem, and have no entry-YAML names. They survive a successful
link whose caller receives an exception. Rollback compares inode identity before
unlinking, then removes the witnesses. Planned future destinations are not owned.
Independent files, including identical-byte replacements and the directories
they require, survive. Existing byte/mode restoration remains unchanged for
mutable entry files. Tests inject at the actual filesystem link boundary.
Two further regressions exposed cleanup outside the exception boundary. Cleanup
now runs inside it; prepared device/inode identities survive deletion of the
witnesses, so a failure after cleanup still restores the exact original base.

C1 reuses the entry identity collision normalizer for event ids, covering raw
files and same-call/later imports. C2 decodes references once and indexes
participants by target instead of comparing every independent event pair. The
40-independent-event regression observed 3,240 reference reads before the fix;
it now requires at most eight per event. No latency threshold or benchmark-based
adoption claim is introduced.

Initial review regression run: 13 failing and 20 passing cases, including each
of S1, A1, A2, B1, B2, C1 and C2. Strengthened fixtures and ownership controls
cover the sibling paths above. All 213 focused history/writer/publication/lock
cases pass, including 113 history cases. The earlier full test step passes 3,584 cases;
test annotations/import order were then corrected for the remaining static
findings. Final bare-gate results are reported at handoff. No new lock,
publication entry point, fingerprint owner, dependency,
HEAD-history check or effective-answer projection is added.

## Slice 17 round 3 — classification and retryable cleanup

Untested as an agent eval. Astra confirmed all seven original reproductions
pass and retained the layout. Question: does a failed directory classification
refuse before publication, and can rollback finish cleanup after a transient
removal failure? Primary metric: review regression failures; adopt at zero plus
bare `just check` exit 0. No golden, fixture, KB or tracker changes.

S1: Python 3.15's walk suppresses `DirEntry.is_dir()` errors independently of
its enumeration error callback. The single `working_paths` traversal now uses
`os.scandir` directly, with explicit `is_dir(follow_symlinks=False)`. Enumeration
and classification failures propagate as integrity refusals, including when
staging unchanged files. Directory containment and history symlink checks remain
in the same traversal. The existing 24 enumeration cases are joined by 18
classification cases: history, events and content at inspection, locked read
and staging, in both layouts. All 18 classification cases failed before the
fix, including the live-only five-day baseline with no retained content copy.

B1: cleanup ownership is held as actual temporary-directory objects rather than
consumed ExitStack callbacks. Failed cleanup stays pending for rollback; missing
directories are idempotently cleared using `lstat`, and successful cleanup clears
its ownership. Cleanup attempts continue independently. Multiple failures retain
their original exception objects in an exception group, with notes naming the
private directories. The prior post-cleanup failure regression now verifies
every injected original exception survives, as well as exact base restoration.

Eight new cases inject real witness-file unlink failures, with existing/new
history directories and both layouts. A transient error restores all original
files, bytes, modes and directories and still surfaces the initial error. A
persistent error is retried during rollback, reports incomplete cleanup and keeps
the original failure visible. All eight failed before the fix.

The existing concurrency boundary remains cooperative readers/writers under one
lock. Inode comparison and unlink are separate filesystem operations: a producer
ignoring that lock can replace a path between them. This round documents that
limit and adds no stronger concurrency guarantee.

Observed validation: 239 focused cases pass; all 52 discovery/cleanup controls
pass after the test-style corrections. The full test step passes 3,612 cases.
The final bare-gate result is reported at handoff. One discovery
function, one publication/rollback path and the existing fingerprint owner remain.

## Staging cleanup and known withdrawal before-images (ogy-9vnv, ogy-br09)

Untested as an agent eval. Question: does staging share the witness cleanup budget,
and can contradictory absence discard the before-image of a known withdrawal?
Primary metric: regression failures; adopt at zero and bare `just check` exit 0.
Twelve cases failed first. Eight inject failures immediately before staging cleanup,
crossing both layouts, transient/persistent faults and cleanup/verification as the
original failure. Four inject false ENOENT or ENOTDIR from both `stat` and `lstat`
for a snapshot-known withdrawal target, then fail final verification; the old
rollback loses the entry.

`TemporaryDirectories` factors the existing slice-17 witness cleanup into one
publication-owned mechanism. Witnesses and staging retain pending directory
objects, an attempt count and the last failure. Successful cleanup clears pending
ownership; absent directories are handled idempotently; each directory gets at most
two cleanup attempts. A transient staging cleanup failure leaves the base exact
and removes the directory while preserving the original exception. Persistent
cleanup raises an exception group retaining the original failure and naming the
remaining directory in its message and cleanup notes. Staging verification failures
receive the same cleanup budget, without being replaced by a cleanup exception.

Publication's removal set comes from the locked snapshot's existing entries.
Before-image preparation therefore requires those targets to be inspectable;
contradictory absence refuses before writes, unlinks or final verification. The
existing publication and rollback path remains the only one; no new lock or
filesystem concurrency guarantee is added. All 379 focused cases pass, including
the witness cleanup controls and exact byte/mode/directory comparisons. Final
bare-gate results are reported at handoff. Golden data, KB and tracker are unchanged.

## Slice 17 round 4 — root inspection and the complete cleanup budget

Untested as an agent eval. Astra confirmed all earlier reproductions pass after
the main merge, including `Snapshot.hypothetical`. Question: can a failed root
inspection still look like an empty base, can hypothetical reader baselines
publish, and does witness cleanup get its bounded retry when verification fails
first? Primary metric: review regression failures; adopt at zero plus bare
`just check` exit 0. Golden files, fixtures, KB and tracker stay unchanged.

A1: `working_paths` now owns explicit root classification as well as traversal.
It uses one `stat` result, accepts genuine absence only for bootstrap, and
refuses other inspection errors, non-directories and dangling root links. The
reader and staging call this same discovery function; neither has an `is_dir`
fallback that can silently return empty paths. Six root-classification cases
join the prior 42 discovery cases. Two additional controls ensure a complete
read inspects its root once, even if a second inspection would fail; bootstrap
controls distinguish absence from a file or dangling link in both layouts.

B1: the existing storage-baseline boundary rejects `hypothetical=True` beside
its internal `reviewed_answers` guard. No new marker or preview semantics are
introduced. Events-only, combined patch/history and patch-only saves are tested
in both layouts, with ordinary reader baselines as controls. Hypothetical
historical-content resolution remains slice 19's projection work.

B2: each pending witness directory tracks its attempt count and last failure.
Normal publication gets one cleanup attempt; rollback allows a second attempt
in total, including when its first cleanup happens after verification failed.
A recovered transient cleanup error leaves the original publication exception
visible and restores the exact base. Persistent cleanup remains explicit, with
the original publication exception preserved. Each failing directory is tried
twice at most; directories that clean successfully need no retry. The existing
cleanup matrix is doubled to cover cleanup-first and verification-first failures,
both transient and persistent, in new/existing history directories and layouts.
Earlier post-cleanup failure and immutable ownership controls remain in force.

The initial selected run reproduced 22 failures across all three findings, with
14 controls passing. All 295 focused cases pass. The full test step passes
3,696 cases. Root classification and per-directory cleanup are factored within
their existing owners to keep each function within the complexity limits.
The final bare-gate result is reported at handoff.
One discovery function, reader/writer lock, publication path and fingerprint
owner remain. There is no new history layout or reservation projection.

## Slice 16 history

Untested as an agent eval. This is deterministic implementation validation for
phase 3 slice 16, ogy-108i, including ogy-fmjr and shelf-akdx.

Question: does saving an inspected candidate preserve one complete base on
contention, stale inspection, validation refusal and publication exceptions,
while preserving the reader's literal values and revised T1's handling holes?

Primary metric: acceptance regression failures. Adopt only at zero failures and
bare `just check` exit 0. No model arms, blinding, scorers, agreement measurement
or capture-quality claims. The original T1 capture and all golden data stay fixed.

The supported working copy belongs to one operating-system account. Readers and
writers share that account's lock; sharing a working copy across accounts is
unsupported (decision `software/ontology/decision/v3-working-copy-accounts`,
option `one-account`). Within this boundary, readers see old, new or busy during
publication and rollback. No lock guarantee extends across accounts.

Reservation and inspected reviewed-meaning freshness are guaranteed within one
save call. Reservation loss across calls belongs to the reader's base-integrity
checks from durable removal records in slice 18 (decision
`software/ontology/decision/v3-reservation-evidence`, option `integrity-fault`).
For reviewed meaning across calls, [design-v3's stale-inspection rule](../../docs/thoughts/rethink/design-v3.md#stale-inspection-agreed-slice-11-decision-softwareontologydecisionv3-proposed-sections)
compares named targets and explicitly carried bindings only, without an implicit
read set. The follow-up uses `inspection.bindings` of effective decision content;
without a relevant binding or named target, the later call uses current reviewed
meaning. No new fingerprint algorithm or reservation-evidence input is introduced.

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
Within one save call, saving re-reads under the account's writer lock, retaining
the inspected answers, approval claims and identity reservations. The existing batch validator owns R1–R3.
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
refuses reservations lost during a save call without rejecting unrelated live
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

Untested as an agent eval. Primary metric remains acceptance regression failures
within the one-account, single-save-call boundary above. The owner has assigned
finding 12 to slice 18 through `v3-reservation-evidence` / `integrity-fault`. The initial
bare gate reproduced ten requested failures and one invalid nested-list fixture:
two private-lock cases, two valid U+0085 cases,
four inline baseline changes across API/CLI and both layouts, and two internal
reviewed-state cases. Explicit-history and unrelated-entry controls passed. The invalid fixture was
corrected to the existing scalar-list parameter contract, and nested-list coverage
uses a legal option/prescription structure; the reader schema is unchanged.

The account database, not environment HOME or XDG, supplies the stable home.
Reader and writer in that account use the same cache path. Ownership, directory type and unsafe
write permissions are checked from the home through each cache component;
the final metadata directory requires private 0700 access. Existing symlinked
components are refused. There is no S108 exception. Lock release and inode
retention are unchanged, and unsuccessful bootstrap leaves the base tree clean.
The account-location regression checks namespace separation only; it does not
test or support different accounts sharing a working copy (decision
`software/ontology/decision/v3-working-copy-accounts`, option `one-account`).

The shelf-akdx workaround is deleted entirely: no recursive U+0085 prohibition
remains. Scalar, nested-list and unrelated-edit tests round-trip through the
actual serializer and reader. The existing candidate/reload comparison remains.

Within one save call, the writer freezes inspected history through
candidates.reviewed_history. Its locked reread uses protection.check_history
before projection, then retains that same history for the shared projection and
real-reader comparison. This is not an implicit cross-call freshness guarantee;
that follows design-v3's named-target and binding rules described above. Ordinary
edits to unrelated live entries remain accepted. Caller-supplied reviewed_answers
is refused explicitly: it is internal projection state, never storage evidence.
BatchPreview.can_save describes the concrete members returned by preview; it
does not promise that the original anonymous input can be sent unchanged to save.

### Finding 12: slice 18 acceptance

Measured replay in both layouts: CLI preview returns 0; the removal ledger is
deleted; a separate CLI save returns 0 and loses the inspected reservation.
The retained-baseline guard within a save call remains covered. The owner assigned
the cross-call case to slice 18: reservation loss is a base-integrity fault the
reader finds from durable removal records (decision
`software/ontology/decision/v3-reservation-evidence`, option `integrity-fault`).
It is not a pending slice-16 input-contract decision.

Carry finding 12's replay into slice 18 acceptance: missing global and qualified
reservations are detected even when loss happens before preview or between CLI
calls, and unrelated additions remain valid. No reservation subject, inspection
field or whole-ledger fingerprint is added in slice 16.

Cross-call reviewed freshness is a separate follow-up through existing
`inspection.bindings` with fingerprints of effective decision content, under
[design-v3's stale-inspection rule](../../docs/thoughts/rethink/design-v3.md#stale-inspection-agreed-slice-11-decision-softwareontologydecisionv3-proposed-sections).
A carried binding should refuse changed prescriptions with R2 while unrelated
changes pass. With no relevant carried binding or named target, current reviewed
meaning governs the later call. There is no implicit read set or expansion of
every entry's `seen` fingerprint.

Final bare-gate results are reported in the handoff. Golden data, KB and tracker
state remain unchanged. No Git operations are performed in round 4.
