# OGY eval ledger

### ogy-ihzq Pending answers preserve effective policy (2026-12-15)

Deterministic regression only; **untested as an agent eval**. Question: can a
conditional answer wait without changing policy, then close through the one
reviewed answer transaction? Primary engineering metric: discrepancies in
effective values, pending work, immutable accounts, displayed clarification
edges and non-history bytes. Adoption requires zero discrepancies in both
layouts, green v3 and eval-merge tests, ruff and pyrefly.

The first new-suite run was red: 44 failed, 12 passed. The expanded scenario
suite covers first assent, five/pending-three/three/five, rejection, hedges,
unresolved fills, absent creates, nulls, independent edits, authority, mixed
batches, stale reviews, exact clarification edges and pending image tampering.
The final pending suite passes 64 cases (17 test functions), and both fresh
capture cases pass. The targeted regression run passed 194 cases; ruff check,
ruff format and pyrefly passed. The full v3 run finished with 4,102 passes and
seven failures described below; eval-merge validation passes all 28 cases. Literal
publication tests first exposed lost comments and an added absent envelope;
history-only publication now uses the existing staging/verify/rollback path.
No source functions were added or deleted. Only the answer-help golden changes;
review goldens are unchanged.

Verdict: hold full-suite adoption. Existing authority and reservation tests
accept unequal pending images, and the CLI input-path tripwire lacks the new
flags. Their three test files are outside the brief's permitted edit scope;
an exception was requested and the repair is tracked as ogy-gjxd5. No legacy
codec or hidden parser path was added to make them pass. Pending correction
semantics are tracked as ogy-cnbfl; ogy-x0xzn has a comment narrowing its scope
to the remaining named refusals. No bead was closed or updated; no Git operation
or just check ran. Astra replay remains untested.
Record: ogy-ihzq.

### ogy-xnsw0, ogy-xnsw0r2 Leaf timelines stop at the first gap (2026-12-15)

Deterministic regression only; **untested as an agent eval**. Question: do
independently emptied facts and deleted proposals survive older answer events?
Primary engineering metric: discrepancies between the leaf timeline definition,
review card, sealed after-image and reload. Adoption requires zero discrepancies
across both layouts, batch/CLI answers, the seeded oracle and the existing v3
suite, with ruff, pyrefly and eval-record checks passing. This supersedes the
round-1 mechanism claim, preserving every earlier observation unchanged.

Failing first, before production edits: **24 failures / 24 blocker cases**
(39.60 seconds), plus the property test failing at generated chain 5 (0.16
seconds). Eight cases cover independently emptied answer-created facts on
existing and answer-created terms; sixteen cover deletion after a temporarily
restored proposal descendant, empty/populated baselines and an extra answer.
All use inspected puts, both layouts and both answer surfaces, checking card
text, reload, sealed after-image equality and unreserved identities. Retained
facts also accept a later inspected description.

Because `fix-the-class` requires replacing the leaking presence heuristic,
`independent_edits`, its `independent` set and `PRESENCE` are deleted.
`restored_value` collects recorded images latest first, flattens them, stops each
leaf at its first gap and rebuilds once. The three helpers are `flattened`,
`restored_leaves` and `rebuilt`; literal {} represents EMPTY without module
state. Children win over EMPTY, and no surviving path means absence.
`restored_entries` and its identity/area handling are unchanged. Mixed
scalar/mapping histories remain validation's responsibility; no special case
or Snapshot field was added. Production changes only transitions.py: **237
lines, 12 functions including the method, longest function 42 lines**, within
the complexity-12 lint cap.

Fixed focused suite: **187 passed** (52.95 seconds), including all **162
unedited existing switch cases**, the 24 new cases and the property test.
The final property test passes **300 seeded chains** in **0.18 seconds**:
100 without outside edits and 200 allowing edits between events and after the
last. An independently written iterative flattening/oracle checks raw leaf
rollback and the canonical rebuilt result. Invariants check exact first-image
restoration without outside edits, preservation at every latest-image gap and
no invented leaf paths. Leaf invariants precede rebuild because surviving
children can replace an EMPTY marker, as required by the definition.

Ruff check, repository format check and pyrefly pass. Full v3: **3,989 passed**
(314.66 seconds, four workers). Eval-record validation uses
`tests/test_eval_merges.py`. KB check passes; 25 questions remain open, 777 work
items remain, and `ogy dropped` lists 126 historical items; no KB edits or
answers were made. The coordinator's bare gate and replay remain external to
this requested validation; `just check` was not run.

WHAT ELSE: Astra finding 3 (constructed mixed scalar/mapping history) remains
outside this fix; finding 4 remains ogy-3qnkq, incoming ancestor-deletion
attribution. Neither bead was changed. No repository Git operations or bead
status changes. Verdict: requested deterministic scenarios pass; no
agent-performance claim.
Record: ogy-xnsw0, ogy-xnsw0r2.

### ogy-xnsw0, ogy-xnsw0r1 Mapping presence follows the leaf rule (2026-12-15)

Deterministic regression only; **untested as an agent eval**. Question: do
independent additions and deletions of mappings, including empty mappings,
survive reviewed switches? Primary engineering metric: incorrect mapping
presence in the card or saved content. Adoption requires zero across both
layouts and answer surfaces, full v3, coordinator replay and its bare gate.
This corrects the mapping-presence claim in the earlier ogy-xnsw0 record;
that record and its 44 leaf cases remain unchanged.

Before the source fix: **24 failures, 8 passing controls** (8.91 seconds).
After: **32 passed** (14.03 seconds). Exact Astra sequences cover an empty
fact independently added to an existing or answer-created term, and a proposal
independently deleted after clear/ask. Longer chains add another event; controls
restore genuinely changed presence in both directions. Every case checks card
text, reload and sealed after-image equality. Retained term/fact identities
remain unreserved, and an inspected put can subsequently describe the fact.
The initial test run also exposed a test setup error reading options as a field;
it was corrected before the failing-first measurement above and source edit.

Because `fix-the-class` requires the same rule for every leaf,
`independent_edits` now applies its three-way rule to mapping presence, tracked
by a unique sentinel path across predecessors. Surviving leaves always keep a
mapping present. One reconstruction remains; no second function or Snapshot
field. Only transitions.py changes in production, plus the marker-set type
annotation needed for the sentinel. Existing tests and goldens are unedited.

Ruff check/format and pyrefly pass. Full v3: **3,964 passed** (274.61 seconds,
four workers). Eval-record tests: **28 passed**. KB check: ok; 25 questions
waiting and 126 historical dropped items. Recorded today: zero answers,
zero with a note; no new delegated answers. transitions.py has 235 lines
(largest function 42); the new test file has 94 (largest function 31).
Verdict: deterministic scenarios adopted; coordinator gate/replay remain.
WHAT ELSE: coordinator owns the bare gate and independent replay. Astra finding
3 (constructed scalar/mapping shape changes reclaiming protected descendants)
is deferred as directed; no accepted public-write reproduction was reported.
Finding 4 remains ogy-3qnkq: incoming ancestor deletion must classify removal
of independent descendants as replaced. Neither follow-up is changed here.
No Git operations or bead status updates.
Record: ogy-xnsw0, ogy-xnsw0r1.

### ogy-xnsw0 Leaf reconstruction preserves independent absence (2026-12-15)

Deterministic regression only; **untested as an agent eval**. Question: do
independent leaf edits and deletions survive answer switches through older
absent after-images and ancestor deletions? Primary engineering metric:
incorrect reviewed or published leaf values. Adoption requires zero across both
layouts and answer surfaces, the full v3 suite, coordinator replay and a green
coordinator-owned bare gate. No model comparison or capture-quality claim.

The final 44-case regression suite against the original implementation produced
**40 failures, 4 passing controls** (27.07 seconds); the fixed implementation
passed **130 switch cases** (44 new, 86 existing; 70.23 seconds). Cases cover
scalar absence, nested chose/why deletion, partial mappings after ancestor
deletion, independently retained answer-created entries, owning and separate
target decisions, batch answers and CLI answers in entries/facts layouts.
Each new case compares the card, reload and sealed after-image; the receipt
also binds the shown card. Created entries retain placement and identity.

Because `fix-the-class` requires one reconstruction, `independent_edits` now
walks the before/after/live key union and protects independent leaves throughout
the existing predecessor chain. Mapping presence follows the same rule when no
leaf survives, preserving the existing empty-mapping scenarios. Deleted the
equal-subtree shortcut and recorded/live-only traversal; no functions deleted,
no new Snapshot fields, module state or reconstruction. Production changes are
confined to transitions.py (217 -> 223 lines; largest function 42 lines).
The new test file has 158 lines; largest function 32 lines. Existing tests and
goldens are unchanged. This v3-only file needs no v1-retirement row.

Ruff check/format and pyrefly pass. Full v3: **3,932 passed** (304.90 seconds,
four workers); eval-record tests: **28 passed**. KB check: ok; 25 questions
waiting and 126 historical dropped items. Recorded today: zero answers,
zero with a note; no new delegated answers.
WHAT ELSE: coordinator runs the bare gate and independent replay; acceptance is
zero lost or resurrected leaves with card/seal/reload agreement in both layouts
and surfaces. Card attribution remains ogy-3qnkq: an incoming ancestor deletion
must label its independently added descendant removals as replaced, not reverted.
It needs a separate incoming-prescription attribution change, so it is not folded
into this reconstruction repair. No worktree Git operations or bead status updates.
Record: ogy-xnsw0.
### ogy-sbby, ogy-9yye, ogy-adsu, ogy-vzzx, ogy-s5xt, ogy-w3j1 v3 cli cleanup 1 (2026-12-15)

**Untested as an agent eval**; deterministic regression only, no eval ran. Root and per-verb help are frozen
as golden files in tests/golden/v3-help. One path writes the `--ready` disclosure, tested on the repository and
load failures (removing the write fails both tests). A repeated `--view`, `--against` or `--where` is a usage
error of `show`. The git-access guard flags `.run` only on Git receivers; an alias or nested receiver is a bead.
The put-only test and `selected_repo` moved next to their verb and into conftest.
Record: ogy-sbby, ogy-9yye, ogy-adsu, ogy-vzzx, ogy-s5xt, ogy-w3j1.
### ogy-3pvwr grill-input refuses an unreadable recorded path (2026-12-15)

**Untested as an agent eval**; deterministic regression only (3 cases in `tests/test_panel_grill_input.py`; the two refusal cases failed on the old code with a traceback). Question: does `route_items.py grill-input` refuse cleanly, naming the path and writing nothing, when the recorded routing or registry file is gone, while an absent routing key still falls back to `--roles` and a readable recorded registry still wins?
Verdict: hold. No agent run was made; the refusal is a script path no lens reaches.
Record: ogy-3pvwr.

### ogy-szf0z check-report: non-strong stays and new rows by lens (2026-12-15)

**Untested as an agent eval**; deterministic regression only (`tests/test_panel_check_report.py`, 4 cases; two failed on the old checker). Question: does a non-strong stay whose lenses chose different moves (F7 under a P4 waiver) have one place in the report with both moves kept, and do two lenses sharing one `new:` id pass in either report order with swapped verdicts failing?
Change: `check_report.py` requires the Agreed without strong line to name the item and each lens's own move for such a stay; a new row's report line is matched by item, lens and move before its verdict is compared. The skill's line wording says so.
Verdict: hold. A PN-04 (P4 waiver) rerun on Sonnet is owed to see an agent write the line; no agent run was made here.
Record: ogy-szf0z.

### ogy-31e11-cli-renewal Exercise renewal through the merged CLI (2026-12-15)

Question: does a reviewed owner CLI switch renew an area grant for a later member?
Primary engineering metric: wrong renewal or authority verdicts; adopt at zero in
entries and facts. Untested as an agent eval; deterministic regression only.

The old test failed in both layouts after the slice 25 merge because it expected
the obsolete switching diagnostic. The replacement gives the fixture two options
granting the same area, answers the first, creates `later` with CLI put, and uses
CLI review and answer to switch to the second. The printed review lists `later`
and the displaced grant; the retained membership includes `later`, the new grant
covers both members, and the old event covers neither. A delegated CLI answer for
`later` succeeds. No fabricated renewal event, manual seal or history replacement
remains in this scenario. Same-option answers are refused by the existing transition.

Both renewal cases pass; the requested focused suite passes 211 cases in 29.11
seconds. Lint, typecheck, architecture and ogy check pass. The final requested
v3/MCP/retirement suite passes all 3,918 cases in 372.72 seconds (four workers).
Design and roadmap now describe the exposed CLI switch. This corrects the earlier
ogy-31e11 and ogy-31e11-reviewed-members claims that CLI renewal was unavailable.
No production code, authority rule, goldens or new test files changed.

WHAT ELSE: coordinator full gate/replay and existing legacy membership follow-up
ogy-q9yzy. No Git operations or just check; bead stays in progress for coordinator.

Record: ogy-31e11-cli-renewal.


### ogy-31e11-reviewed-members Area grant review boundaries (2026-12-15)

**Untested as an agent eval**; deterministic regression only. Question: can an
area grant authorize a decision the owner did not see in the reviewed membership?
Primary engineering metric: stale-review acceptances; adopt at zero, with fresh
review authorization, sorted membership and explicit empty membership preserved
in both entries and facts layouts. This corrects the earlier ogy-31e11 boundary:
membership must be captured by review, not computed separately by the writer.

Seven initial regressions failed before the fix: creation and move accepted stale
fingerprints in both layouts, alternative/empty membership was invisible, and
resealed membership from another area loaded in both layouts. The review now
computes every option's area membership once, displays it, and retains the same
mapping on its receipt card. The lock-held re-render binds those lines to the
submitted fingerprint; the answer writer reads its selected mapping without
recomputation. History compares retained membership directly with the decoded
reviewed mapping; receipt decoding also checks that the mapping matches its lines.
The first tampering tests expected refusal at history loading; decoding already
refuses them, so those tests now assert that earlier boundary.

Eight process-local mutations yield 28 expected failures: omit displayed membership
(4), omit the newcomer (4), omit empty areas (4), recompute in the writer (2), skip
retained comparison (2), skip display/mapping comparison (4), omit unchosen options
(4), and select another option's membership (4). Initial alias-binding mistakes in
two mutation probes were corrected before counting these results. Harness:
`/tmp/review_area_mutations.py`; no worktree source was mutated. Fresh owner and
delegated newcomer answers, empty-area choices and both alternatives pass.

Final validation: `just lint`, `just typecheck`, `just arch`, `just ogy check` and
all 3,832 requested v3/MCP/retirement cases pass (275.68 seconds). The first broad
run had only the four already-corrected tampering assertions red; the final run
uses the corrected assertions. Changed files satisfy the source/function/test caps.
No goldens changed: existing frozen review cards have no area grants. No new test
file, v1-retirement row, authority rule, publication or snapshot-opening change;
no Git operation or `just check`.

WHAT ELSE: coordinator full gate/replay. CLI renewal now uses slice 25's reviewed switch
(see ogy-31e11-cli-renewal). Legacy
receipts without reviewed membership, including pre-fix sealed membership without
the new displayed mapping, remain on ogy-q9yzy; no upgrade path added. The optional
Astra retained-membership comparison is included, so no new bead is needed for it.

Record: ogy-31e11-reviewed-members.
### ogy-76nev v3 test seed bases are built once per worker (2026-12-15)

**Untested as an agent eval**; test setup only. Question: can the v3 test files stop
rebuilding the same seed base for every test without weakening what each test
proves? Primary engineering metric: CPU seconds of the eight touched files at four
workers (min of 3) with the same 956 tests and assertions; adopt when every context
a test built in (inside a Git repository, an existing empty folder, an absent path
with and without an existing parent) still builds for real or from an image made in
that same state, and tests share only frozen bytes and modes.
Result: 154 s to 106 s CPU for those files (loaded machine; wall 44 s to 32 s at
four workers). `tests/snapshot_templates.py` holds the cache; `tests/test_snapshot_templates.py`
proves the three contexts (removing the repository or the missing-parent branch fails it).
Astra rounds 1 and 2 each found a context the cache had lost (repository, missing
parent; the first also the existing empty folder); all three are restored and tested.
No model comparison or performance claim beyond tests.
Record: ogy-76nev.

### ogy-u5f62 publication kill sweeps fork each child from one helper (2026-12-15)

**Untested as an agent eval**; test machinery only. Question: can the publication
kill-at-every-boundary and recovery sweeps stop paying a fresh Python start (an
import of ogy) per boundary without losing a boundary or a hard stop? Primary
engineering metric: wall and CPU seconds of `tests/test_v3_publication.py` at
four workers (min of 3), with the same child iterations and boundary-kind lists;
adopt when the iterations are 432 before and after, the sweep bodies and boundary
code are byte-identical, a broken recovery still fails all four sweeps, and the
helper leaves no process behind.
Design: one spawned helper per test (`tests/publication_process.py`) imports ogy
once and forks a grandchild per request; the grandchild ends in `os._exit` and arms
its own 60 s alarm; one reaper owns each pid. Public multiprocessing and os APIs
only: a preloaded forkserver ran faster but needed Python 3.15 private lifecycle
APIs and an owned socket directory, and was rejected. Astra round 1 found four
lifecycle bugs, all in signal handling (a process-group kill, a stale-pid kill,
a leaked helper, a racing one-second alarm); the signal machinery was removed.
Result: see the PR for the measured seconds. No model comparison or performance claim beyond tests.
Record: ogy-u5f62.
### ogy-qma3, ogy-03yw Reviewed answer switches, slice 25 (2026-12-15)

Reviewed answer switches (ogy-qma3, v3 slice 25, including ogy-03yw,
2026-12-15): **untested as an agent eval**; deterministic regression only.
Question: can an owner replace an effective choice through the existing answer
transaction while preserving disclosed independent content and refusing hidden
displacement? Primary engineering metric: wrong activation or protection verdicts;
adopt at zero across both layouts, the full v3 suite and the single bare gate green,
followed by coordinator Astra replay. No model comparison or capture-quality claim.

Astra round-2 blocker repair (same question and adoption rule, 2026-12-15):
**12 failures / 12 new cases** before source changes; **86 passes / 86 switch
cases** afterwards (12 new, 74 existing; 44.62 seconds). Each of the three
reported sequences runs through both answer_batch and CLI answer dispatch in
both layouts, with inspected put batches for independent changes. The scalar
case retains three days and forbids the erroneous card reversion; the independently
repopulated creation survives without reserving its identity; the nested case
retains `proposal.why: Chosen.` across clear/omit and the older set/omit chain.
Because `fix-the-class` requires preservation throughout the predecessor chain,
`restored_value` now owns one local set of independent paths passed through
`independent_edits`. Once identified, those paths cannot be reclaimed by older
equal after-images; equal mappings with independent descendants still recurse.
The existing reconstruction remains the only version: no Snapshot field,
module state or second projection. Only transitions.py changes in production.
Source lines: 206 → 217; largest source function 42 lines. The chain scenario
file grows 250 → 345 lines; largest test/helper function 41 lines. Existing
scenarios and goldens are unchanged. Ruff check/format and pyrefly pass; the
initial type run found a fixture list annotation error, corrected before the
successful type run. `uv run pytest tests -q -n 4 -k v3`: **3,888 passed**
in 284.12 seconds, four workers. KB check: ok; status reports 25 open questions
and 126 historical dropped items. Zero answers recorded today.
WHAT ELSE: coordinator owns the bare gate and Astra replay, with acceptance
requiring the three sequences above to retain their independent content and
disclose the same result they publish in both layouts. Round-2 findings 2–4
remain deferred beads: third sparse sibling placement, inspection's differing
projection, and explicit ancestor-deletion classification. They are outside
this blocker repair. No Git operations, bead status updates or owner answers.
Untested as an agent eval; no agent-performance metric measured.

Astra repair (same question and adoption rule, 2026-12-15): the corrected
failure-first baseline is **18 failures / 18 new cases**, nine exact ordinary
command sequences in both layouts in `tests/test_v3_switches_chain.py`. An initial
run exposed fixture defects (a missing area, a grant naming only policy, and a
protected edit); these were corrected before measuring that baseline. Coverage:
finding 1's distinct-after-image competitor, delegated competitor/unit-only switch,
and both withdrawals with an intervening inspected unit edit; finding 2's nested
null/sparse/omit, independent baseline and inverse with independent descendants;
finding 3's twice-switched creation; finding 4's moved creation and empty mapping.
The withdrawal variant now stops at the first contradiction, with unchanged bytes,
before restoration can be lost with zero surviving hold prescriptions.

For finding 1 we chose **(a)**: `protect_batch` checks every incoming switch target
against its sealed after-image *after* the existing full effective projection.
The named refusal is `switch effective result differs from reviewed after-image`.
Because `error-first` requires refusal before publication and `one-owner-per-fact`
requires one verdict, preview and save share this check; no second projection or
writer check was added. `switch_projection` still validates the recorded result
against the reviewed transition, so the new invariant does not trust a forged
after-image or depend on surviving competing prescriptions.

For findings 2 and 3, `transitions.restored_value` unwinds the predecessor chain
using `independent_edits`: each path returns to its pre-displacement value while
changes between after-images and subsequent before-images survive. Mapping
presence no longer claims every descendant; nested deletion and original target
absence use that same computation. Deleted `restore` and `original_value`, including
the immediate-predecessor creation special case. `restored_entries` consumes the
reconstruction. No second restoration path, Snapshot member or module state.
For finding 4, `review_cards.option_lines` computes `switch_lines` once per option
and passes its projected result to `option_effects`, also used for call rendering;
the raw sparse-patch projection inside `option_effects` was deleted. No existing
tests or goldens were edited. For finding 5, the cheap fix fell out:
`candidates.creations` filters supersession from answer events only, matching
effective answer selection. Its constructed non-answer-history input remains
untested in this ordinary-command regression; no broader history change was made.

Measured source counts before → after: transitions 210 → 206; protection 204 → 212;
review_cards 297 → 294; candidates 206 → 206 (917 → 918 total). Largest touched
source function: 49 lines (`option_lines`), largest source file: 294. The new
scenario file has 250 lines; existing switch coverage remains 551 lines / 56 cases.
Focused verification: 74 passes (18 new + 56 existing) in 10.50 seconds. Ruff
check/format and pyrefly pass. `uv run pytest tests -q -n 4 -k v3`: **3,825
passed**, 186.89 seconds, four workers. The **single bare `just check` exits 0**:
5,766 Python tests pass in 213.29 seconds and all 38 shell checks pass. Nine steps
ran green; ten reused unchanged receipts. The invocation queued 606.7 seconds;
source stayed unchanged throughout the gate. No rerun. Only the ledger and metrics
result paragraphs changed after the gate. KB check: ok; 30 owner decisions wait,
dropped lists 125 historical items; zero answers recorded. No Git operations or
bead status updates.

WHAT ELSE for this repair: coordinator Astra replay (acceptance: all nine sequences
in both layouts either publish exactly the reviewed after-image or refuse by name
with unchanged bytes; independent descendants and original absence survive).
Finding 5 constructed-history replay remains untested (acceptance: a valid put
supersession cannot hide a still-effective answer creator or reassert moved area).
The existing unsupported-operation follow-ups below retain their acceptance.

The first eight switch scenarios all failed before implementation. Subsequent
failure-first cases exposed hidden live replacement, moved-creator display and
placement loss, and four entry/part creation reversals whose reservations were
premature. Two owning-decision reversal cases and two empty-mapping disclosure
cases also failed first, then passed through the same transition. Two further
mapping-presence controls exposed restoration of independently removed members;
presence restoration now preserves the current mapping, including emptiness.
Fixture retention
and lock-use errors were corrected separately.
The first broad v3 run returned 3,714 passes and five failures: two display goldens,
effective checking-input rendering, the existing empty-field-list choice retirement,
and the knownness architecture guard. These were repaired without changing those
tests, apart from the authorized golden text.

`transitions.answer_transition` owns predecessor selection, continuous-path
baseline reconstruction, sparse application, displaced paths and classified
effects. Its detached application also supplies deferred reservation and generated
operation baselines, so a reversal reserves each identity in its answer event once.
Events retain literal current before-images, reconstructed after-images and named
supersession through the existing collector. No event member, Snapshot field,
module state, CLI flag, second writer or writer-only validation was added.
`protect_batch` remains the shared preview/save verdict. Its retained replay
comparison exempts only verified incoming displacement of matching prescriptions;
independent content and unnamed competing prescriptions receive no exemption.
Empty supersession field lists retain their existing whole-event-on-target meaning.
`creations` drops fully displaced creators and preserves partial-creation conflicts.
Unchanged displaced creation/removal candidates remain historical; rewriting them
still triggers normal checking. Cards and dependency expansion share the transition;
owning decisions reach option projection, preserving moved creation placement.
Review reopening reads reversal-only targets from event after-images.

New coverage: `tests/test_v3_switches.py`, 56 cases over entries/facts through
answer_batch and CLI, including immutable long/short/long receipts, omission and
nested sparse restoration, independent edits, stale displays, competing answers,
forged/unnamed displacement, field/target nulls, metadata losses, mixed atomic
batches, moved creators, entry/part retirement, owning-decision effects, empty
mapping presence and displaced re-creation history.
By-name refusals: same option, pending answer, restoring a retired identity,
sibling placement, missing effective predecessor, ambiguous effective predecessor.
Agent replacement of an owner answer remains authority.py's existing CLI refusal.
The only amended behavior test is the slice-23 refusal in
`test_v3_answers.test_single_answer_publishes_once_and_imports`: its fresh second
owner choice now succeeds. Golden changes: inline shop display in
`test_v3_review_cards.py`; `tests/golden/v3/overlay/accepted.json`, repeated by
show decision/no-follow-up, flow/launch and flow/worker. Unanswered T1, delegate,
pet-shop and single-option second overlay goldens stay unchanged.

Validation: ruff check/format and pyrefly pass. Broad v3 runs passed 3,737 cases
in 348.70 seconds, 3,739 in 280.41 seconds, then 3,741 in 308.08 seconds with
four workers. The final two mapping-preservation controls are covered by the
latest focused run and the full gate. The expanded focused run passed every
assertion but exited on a shared pytest temporary-directory cleanup race
(Directory not empty); its rerun used a task-owned --basetemp without changing
repository configuration and passed all 439 cases, including all 56 switch cases,
in 31.69 seconds. The single bare `just check` exits 0: 5,684 Python tests pass
with eight workers in 240.29 seconds and all 38 shell checks pass. Nine gate
steps ran green and ten unchanged steps reused receipts. The gate waited about
15 minutes for other coordinator lanes; source fixes were completed while it
queued, before checks began. Consequently gate-runner did not record an overall
green receipt against its original `start` tree, although every selected check
passed. No gate rerun. Only these eval result records changed after the gate.
No files or functions
deleted; the blanket answered refusal, live-only answer projection, hardcoded empty
supersession and separate ordinary projection baselines were replaced. Source files
remain below 400 lines and functions below 80: largest touched source 354 lines,
largest function 77; the new scenario file has 551 lines.
No Git operations or bead status updates. KB check passes; owner waiting count is
30 decisions and dropped lists 125 historical items (plain-word removals, notes,
delegated answers and statement-only clearances); no answers recorded this session.
WHAT ELSE: coordinator Astra replay and an overall gate receipt (acceptance:
merge verdict on the reviewed switch/placement scenarios and a green gate whose
start tree stays unchanged); owner follow-up beads for each named
unsupported case (acceptance: owner-defined behavior, the same answer/protection
path, both-layout scenarios, and the present named refusal until implemented).
Record: ogy-qma3, ogy-03yw.

### ogy-v18c4 Parallel eval record merges (2026-12-15)

**Untested as an agent eval**; deterministic regression only. Question: can union
preserve independent multi-line records in both eval files? Primary engineering
metric: missing or duplicated record lines and attribute-free control failures;
adopt at zero with distinct heading and last line per record.
The original single-line test missed union's shared-boundary refinement. Replacing
its fixture with multi-line records first produced two expected union failures
and two passing conflict controls. The new prefix guard then rejected both old
branch records before they were rewritten; historical records were untouched.
`tests/test_eval_merges.py` exercises repository merges and direct
`git merge-file --union` through git_porcelain, in both files and insertion
positions. Without the convention the direct driver shares the final sentence
and collapses paragraphs. With it both complete bodies survive exactly once,
including identical final sentences, headings and unique closing markers.
The pure prefix guard checks only records before the first legacy entry and has
synthetic missing-heading, missing-marker, mismatched-marker and multiple-record cases.
Validation: all 28 merge/shape cases pass; `just lint`, `just typecheck`
and `just ogy check` pass (lint needed one formatting correction). No model comparison or performance claim.
WHAT ELSE: coordinator full `just check` and delivery remain; concurrent edits to
historical records remain unsafe under union and must be new correction records.
Record: ogy-v18c4.

Slice 26 Astra round 2 (`ogy-clfxq`, `ogy-xbjqv`, 2026-12-15): **untested as an agent eval**.
Question: do live grants require a surviving covering target and compare filled
granting options with their retained binding? Primary engineering metric: authority
refusal/control failures; adopt at zero with each disabled validator detected and
earlier receipts still readable. No model comparison or owner answers recorded.
The CLI repro accepted an agent answer after owner-approved area removal and after
inspected withdrawal in both layouts; unchanged filled grants disappeared from review.
Regressions were observed red before implementation. The earlier T1 area and
receipt-display controls had no area entry: each now creates its target instead of
relying on dangling authority.
The single rule in `authority.py` now uses small helpers for live targets and bound
option comparison; no publication, snapshot-opening, assignments or v1 changes.
Thirty added cases cover stale/fresh fingerprints with pinned R2/R3 diagnostics,
byte-identical refusals, stale renderers under the lock, absent decision targets,
wrong-kind area targets, independent explicit decision targets, historical receipts,
and changed sets, fill names, delegation targets and conditions. Retained effective
removal excludes both a source and a target left present in an interrupted snapshot;
pending removals preserve eligibility. Seven process-local mutations caused 58
expected failures: unchecked target (16), authored option instead
of bound comparison (2), unchecked option (8), requiring both covering targets (2),
omitted live activation validation (24), ignored retirement (4), and pending removal
treated as retirement (2). Every new scenario detects its mutation;
production files were never mutated. Temporary plugin: `/tmp/ogy_authority_mutations.py`.
All 66 authority cases pass. Lint, typecheck (zero errors), architecture (8/8) and KB
check pass. The final requested v3/MCP suite passes 3,584 cases with four workers in
162.33 seconds. The first broad run exposed the receipt fixture's absent target;
its three cases pass after adding the area. Coordinator full gate and replay remain owed.
WHAT ELSE already tracked: `ogy-31e11` freezes same-area membership at grant time;
`ogy-nafq9` requires retained grant-event references on load and fresh import.
`ogy-doxzc` still needs publication/snapshot crash-recovery replay; its pure authority
guard now rejects retired sources and targets even if their entry remains present.

Combined imported-history protection (ogy-curj8, ogy-dhch2, ogy-pbsm9,
ogy-bt3nx, 2026-12-15): **untested as an agent eval**; deterministic regression only.
Primary engineering metric: wrong protection verdicts or preview/save disagreements;
adopt at zero failures across both layouts and both conflict import orders, with
the existing creation, history, transaction and readiness tests unedited and
the single bare `just check` green. Corrected failure-first baseline: 10 failures,
14 passes (four conflict-order cases, two superseding patches, two withdrawal
diagnostics, two retained-answer diagnostics). Fixture construction errors and an
incorrect expectation for the earlier second-answer input were corrected before
that measurement. The second-answer input retains its R1 area-through-sets refusal.
One call to `protection.protect_batch` in `transactions.preview_batch` owns
the verdict: inspected-to-locked drift, retained prescriptions against authored
changes, combined prescriptions against the final projection, and retained replay
protection. This placement serves preview and locked save because publication
already delegates to preview; no writer-only protection verdict survives.
Deleted both `writer.prepare_locked` calls to `check_history` and its import.
Deleted the save-only classification of every retained event as incoming; only
new event ids undergo import application validation. Retained no-transition
answers retain their existing live-content diagnostic through replay protection,
without revalidation as imports. Imported retirements now constrain live identity
before the candidate can conceal it with a matching withdrawal, preserving the
identity-reserved refusal and preventing duplicate generated removals.
The new parametrized agreement test compares verdict, finding variants and texts,
and refusal nonpublication for all four inputs and the seven earlier creation
inputs (24 cases). A first combined run found eight unchanged replay diagnostic
regressions; corrected in shared replay protection, with all 250 new/history-review
cases passing afterwards. No new Snapshot field or module state. Ruff and pyrefly
pass. Full v3: 3,680 passed with four workers in 174.96 seconds. KB check passes.
Source lines / largest function: protection 140/40, transactions 220/77,
writer 153/57; the new test file has 138 lines. The single bare `just check`
exits 0: 5,621 Python tests and all 38 shell checks pass. No gate rerun;
only these eval result records changed afterwards. No Git operations or bead
status changes. All four items meet their deterministic acceptance criteria.
WHAT ELSE: coordinator replay and delivery;
acceptance is the four reported scenarios and earlier creation controls agreeing
in both layouts, with R3 for conflicts and retained approved edits, the original
identity-reserved withdrawal text, and a green gate. No additional defect identified.

Answer-created placement (ogy-6eq0, C19, 2026-12-15): **untested as an agent eval**; deterministic regression only.
Merge integration with slice 23 and faster checking: kept creation-event replay and
`patched_entries`, record validation/traversal caches, and one shared import
authority. Deferred policy-loss reservations now live in `transactions.import_authority`;
publication generates operations against effective authority. History-sensitive
option resolution bypasses the record cache. Alternating the same snapshot with
and without incoming history gives R1 absent, present, absent, present in both
layouts. First v3 run: 3,601 passed, six failed; corrected default-call argument
binding and gave the direct-link creation fixture a real reference (empty-link
resolution deliberately skips projection). The affected suites pass 375 cases;
existing tests outside the three creation files remain unedited. Lint/format and
typecheck pass. Final v3: 3,607 passed. The single bare `just check` exits 0: 5,539 Python tests and 38 shell checks pass. Source lines / largest function: links 398/65, candidates 203/48, writer 160/57, transactions 220/79. No new Snapshot field or module state; no Git mutation. KB check passes. No additional defect found; coordinator staging and commit remain.

Earlier follow-up removal-import regression: all three unchanged history cases failed first with the serialized-candidate diagnostic. The shared preview pipeline now copies resolved authority history and entry/part reservations into its candidate before projection and validation; no duplicate authority builder or test edits. All three now return the expected identity-reserved refusal; the requested focused command passes 459 cases. The whole v3 suite passes 3,207 cases. The single bare just check exits 0: 5,139 Python tests and 38 shell checks pass; lint and typecheck are green. KB check passes; no additional code defect found. Only the coordinator-run main baseline remains unverified. Transactions remains 213 source lines, largest function 79. The requested origin/main writer was read for comparison; no separate main checkout was run under the no-Git constraint. Untested as an agent eval. Round 4 (ogy-le5i): the corrected failure-first
preview/save agreement run had 16 failures and six passes (two earlier fixture
setup failures excluded). All three reported refusals reproduce in both layouts;
updated bindings also exposed the inverse disagreement. The 22 new cases cover
retired identity, pending/effective fork, stale and refreshed bindings, second
answer placement, value 7 over authored 9, and valid creation. One shared
`transactions.import_authority` prepares combined history, resolves and validates
all history refusals, checks initial placement and import transitions, and checks
save-bound imported inspections against that history. Ordinary inspections keep
their early ordering and aggregate all stale cards. Writer preparation delegates to
the same preview pipeline; its separate literal preview, resolution, authority,
reservations and transition-validation block is deleted. Candidate authority
is retained for publication; final generated-event validation remains a separate
publication obligation. No checks.py duplication remained to remove. Preview-only
exploration retains its existing inspection and import behaviour. The requested
creation/agreement/transaction/readiness command passes all 322 cases. Existing
tests outside the creation files are unedited. Source files/functions remain
within 400/80 lines (transactions: 212 lines, largest function 76; writer: 159,
largest 57); no Snapshot field or module state added. The single bare gate
exited 1: 4,666 tests passed and 11 failed, with one lazy-import lint finding
and three test-fixture type errors. Logs were read and all reported issues
corrected. Eight test failures required validating unchanged replay imports,
not just new event ids; three required preserving early absence diagnostics.
A first follow-up run exposed four more inspection cases: imported reservations
must precede absence checks, and ordinary checks must report every stale card.
After correcting the split, all 685 requested/history-review/inspection cases
pass, as do all 302 history/protection/writer cases. Existing tests were not
changed to fix these failures. Lint, typecheck and the gate were not rerun;
final green gate remains unverified. `ogy check` passes. No agent-quality metric
was measured. Built to coordinator decision C19, superseding the
dropped wide and narrow attempts. Primary engineering metric: creation/replay
regression failures; adopt at zero with the existing transaction and readiness
tests unchanged and bare `just check` exit 0. Astra measured 14 of the original
17 cases failing on main (not 16); that baseline was not rerun in this session.
Creation is derived once from effective
answer history's recorded null-to-content transitions; replay drops only the
creating answer's area prescription, and candidate projection ignores area only
for the creating decision. An absent target's initial placement is reconstructed
from the creating event's retained result; live placement is preserved. Import
preview receives incoming history explicitly,
without module state or a new Snapshot field. Stored sets retain area; duplicate
creation is refused with the target's name. The supplied creation fixture needed
a unit and consumer, pending absent-target references, and a receipt built with
its supplied fill; every assertion remains. All 17 creation cases and the
unedited transaction/readiness suites pass (254 cases). A full run found four
absent-target reconstruction failures in the existing readiness scenarios, with
4,392 cases passing. Recovering recorded initial placement fixes all four;
all 417 combined existing readiness and required regression cases pass unedited
apart from the supplied creation fixture. All 2,819 v3 cases now pass on the
final implementation. The single bare `just check` passed all 4,396 tests but
exited 1 on lint/type findings. Reported import ordering, helper signature,
loop-variable and fixture annotation errors were corrected after those steps;
the gate was not repeated under that session's one-run limit. The review-found
cases are now added in both layouts: retained creation overwriting a live edit,
a second effective answer reusing placement, placement through an ordinary patch,
an explicit answer borrowing another decision's creation event id, save-capable
preview losing incoming history, and import/direct-link intermediate projections
losing placement history. Each failed before its fix (14 cases), while the original
17 creation cases remain intact. Two further failure-first cases ensure a new
answer can add an unprescribed field without the creation guard refusing it.
All 33 creation cases and the unedited transaction
and readiness suites pass (270 cases). Replay now binds the exemption to both event
and decision; ordinary placement patches and silent restoration of creation
prescriptions are refused. Incoming history reaches storage and direct-link checks
and import validation. Review-card finding 6 is intentionally unfixed and tracked
in ogy-03yw. The full collected suite passed 4,486 cases; the two additional
unprescribed-field cases pass in the final 270-case targeted run. The repair's
single bare gate passed all 4,488 tests and exited 1 only on two fixture type
errors. The local events mapping received an explicit `dict[str, Value]`
annotation after the red typecheck step, while the test step was queued.
No runtime code changed after that step. Typecheck and the gate were not repeated
under the one-run limit; a green gate on the final tree remains unverified.

Round 2 repair: `tests/test_v3_answer_creation_replay.py` adds 18 cases in both
layouts. The first run measured 12 failures and four passes; retaining the reviewed
duration content made the four duration cases reproduce silent replay too, seen
red with the former creation-only guard restored temporarily. The ordinary-answer
case exposes the same data-loss class; replay now refuses it as well. Normal
ordinary value patches retain their refusal. Explicit checking inputs and ordinary
initial application from the recorded before-image keep their existing behaviour;
an extra two failure-first cases prevent treating a live revert on a created entry
as initial application. New reviewed transitions remain allowed.
The guard checks all retained surviving prescriptions, separately from
incoming answers. Preview derives prescriptions from combined history and checks
authored initial placement against recorded creation content. Duplicate creation
has a structured R1 finding naming the target; CLI stops before deriving work
from corrupt history. All 51 creation cases and the unedited transaction suite
pass: 168 cases. Existing tests, Snapshot fields and module state are unchanged.
The unedited history, readiness and allocation suites also pass: 665 cases.
The single bare `just check` failed lint (exception name lacked an Error suffix)
and typecheck (a test batch needed a Value annotation). Both were corrected
after reading their logs, while the test step waited for its slot. Lint,
typecheck and the gate were not rerun; final green gate remains unverified.
The gate test step finished with 4,584 passes and three failures: ambiguous
diagnostic variant reuse, explicit answer checking inputs and ordinary initial
application. A dedicated registered duplicate-creation variant and the initial
application boundary fix all three without changing existing tests. The final
targeted run including findings, inspections and storage passes all 604 cases.
No agent-quality claim.

Round 3 repair: the first reproduction run measured eight failures and 20 passes:
ordinary exact live reverts, implicit-history re-creation placement, imported
creation over existing live content in preview, and duplicate-creation readiness.
The conversion variant initially refused for a dangling result, not the intended
guard; retaining that result exposed it too. With the old initial-application
guard temporarily restored, all six ordinary-revert/conversion and unrelated
creation controls failed in both layouts. Twelve new cases cover this round.
First application of an incoming answer uses its recorded transition, validated
before projection. Retained answers may only fill an absent field of an existing,
never-answer-created target whose complete live content equals the recorded
before-image, and only if no other effective event consumes the answer's result.
Matching a before-image never authorizes replacement of an existing value.
The creation exclusion is per target, so an unrelated creation no longer blocks
the existing first-step application. Implicit and explicit history both compare
initial placement. Preview and writer share import-transition validation in
protection; readiness prints integrity findings before attempting scope derivation.
Existing transaction, readiness, storage and other tests remain unedited; the
creation test's private projection observer follows the shared validator's new
home. The expanded required/storage run passed 368 cases; an additional
history/protection/writer/findings run passed 784. The exact requested
creation/transaction/readiness run passes all 300 cases. The single bare
`just check` passed all 4,655 tests and exited 1 on one unused import and one
missing `dict[str, Value]` annotation. Both were corrected after reading the
failed-step logs; lint, typecheck and the gate were not rerun. Final green gate
remains unverified. `just ogy check` passes. No agent metric measured.

Slice 26 Astra round 1 (`ogy-vdhc`, 2026-12-15): **untested as an agent eval**.
Question: can an effective answer confer live authority after its granting decision
or chosen option disappears or changes? Adoption rule: zero accepted stale grants,
readable earlier delegated receipts, and detection of each disabled live guard.
Deterministic scenarios use real inspected conversion/withdrawal and owner set-to-null
answers in entries and facts layouts. Ten behavioral cases failed first (after fixing
test setup reasons); all 164 focused authority/CLI/receipt cases now pass, including
earlier delegated answers across all four source changes. Stale fingerprints pin R2,
fresh fingerprints pin missing displayed authority, and a stale renderer under the lock
pins missing effective owner grant. Owner-answered targets display no agent grants.
Five process-local mutations detected: source existence (8 failures), option presence
(8), exact option replacement (4), owner-display exclusion (2), lock-held live grant
validation (18). Source files were never mutated. Reproduction script and diagnostic
logs: `/tmp/authority_round1_mutate.py`, `/tmp/authority-round1-*.log` (session-local).
Removed the redundant pre-event `answer_data` authority call: locked review owns live
eligibility; retained history validation still rejects agents selecting grants.
Lint, types (zero errors), architecture (8/8) and KB check (zero findings) pass.
Full requested v3/MCP suite: 3,548 passed with four workers in 73.79 seconds.
Retained history with a missing grant event is deferred as `ogy-nafq9`, with acceptance
criteria. Historical receipt validation, publication and snapshot opening are unchanged.
No model comparison, Git operations or full gate; coordinator gate/replay still owed.

Bounded v3 authority, slice 26 (`ogy-vdhc`, 2026-12-15): **untested as an agent eval**.
Question: can an agent manufacture authority, displace owner assent, or activate using
a grant that ceased to be effective? Primary engineering metric: authority refusal/control
failures; adopt at zero, with every removed validator detected and coordinator gate/replay
still required. The owner limited this slice through `v3-switch-slices/start-after-answer`.
No model runs or owner answers were recorded.

Changed implementation: new `src/ogy/v3/authority.py`; callers in `review_cards.py`,
`receipt_records.py`, `receipts.py`, `answers.py`, and retained supersession validation
in `history.py`. Scenarios: `tests/test_v3_authority.py` and `tests/test_v3_cli_answer.py`.
The projection is supplied to the pure authority rule by its callers, keeping imports
acyclic. Display and activation use the same effective owner grant predicate. Historical
receipts retain past eligibility; activation rechecks the current projection under lock.
No publication, snapshot-opening, assignments or v1 changes.

Initial red: ten cases in both layouts, eighteen controls green. Unsafe grant display
(four), stale live grant (two), CLI self-grant (two) and specific owner replacement (two)
all became green. T1 adds an outside-target decision after an area grant and keeps an
inside-target control; exclusion already worked. Explicit supersession guards decision
choice and prescribed fields; a same-batch grant attempt leaves files unchanged. Owner
grant then delegated agent choice runs through the real CLI; owner authority over an
agent answer is accepted (the general switch transaction is provided by slice 25).

Mutation probes change only process memory: bypass the named `require` or compile one
removed eligibility predicate, then run its exact pytest scenario. All nine detected:
self-grant 2/2; owner replacement 2/2; explicit supersession 4/4; effective grant 2/2;
displayed grant 2/2; owner source 2/2; delegated source 2/2; target coverage 2/2;
own-choice exclusion 2/2. The other four source-filter controls remain green.
An intermediate extraction hid valid event IDs `sets` and `options`; the existing four
regressions caught it and pass after restoring complete record access.

Final validation: `just lint`, `just typecheck` (zero errors), `just arch` (8/8 contracts)
and `just ogy check` pass. Restored full v3/MCP pytest run with four workers: 3,215 passed
in 104.14 seconds. `just check` and Astra replay remain the coordinator's; the bead stays
in progress for those gates. KB unchanged: zero findings, 25 open questions, 125 dropped
items (existing removals, notes, delegated answers and unchecked clearances).
WHAT ELSE filed with acceptance criteria: replay `ogy-l1uxh`,
subdelegation `ogy-86o8g`, later area members `ogy-31e11`; none implemented here.

| Change | Eval | Result |
|---|---|---|
| ogy-fb2wl Astra round 1: refuse overlapping base roots and implicit cleanup (2026-12-15) | CLI interruption/concurrent rollback and enclosing-root regressions in `tests/test_v3_storage_lock.py`; redirected cleanup plus garbage collection in `tests/test_v3_publication.py`; distinct physical/lexical review and answer bases in `tests/test_v3_answers.py` | **Untested as an agent eval.** Adoption rule: overlapping marked bases refuse before a lock, undo or publication; acknowledged entries and redirected directories survive; the bare gate passes. Failing-first: 13 failures and one teardown warning, including lost acknowledged entries in both layouts and deletion during garbage collection; eight identity controls passed. The corrected alias regression rejects lexical normalization in all four alias cases while four ordinary controls pass. One shared physical-identity function owns overlap refusal using the existing format file. Final gate result at handoff. |
| ogy-fb2wl, ogy-fqcen, ogy-2udme: canonical publication boundary and shared answer identity (2026-12-15) | `tests/test_v3_publication.py` directory-link, escape, redirected rollback and exhaustive kill scenarios; `tests/test_v3_answers.py` relative repository and parent-link scenarios, both layouts | **Untested as an agent eval.** Engineering adoption rule: refuse unsafe destinations before undo capture or mutation, preserve the other base's acknowledged edit during rollback and recovery, and pass the bare gate. Failure-first run: 16 publication cases failed, including missing entries-layout envelope temporary boundaries; four direct locked-review cases failed, four answer controls passed. The kill batch now withdraws an existing live entry. Final validation reported at handoff. |
| ogy-qalc Astra round 1: one base identity and restartable recovery (2026-12-15) | Concurrent symlink-parent regression in `tests/test_v3_storage_lock.py`; exhaustive publication and recovery sweeps in `tests/test_v3_publication.py`, both layouts | **Untested as an agent eval.** Failing-first: alias reader restores 417 from the wrong base during a concurrent save; a real kill after new-kind temporary creation makes reopen fail with ENOTEMPTY. Shared physical identity replaces lexical normalization. Rollback removes only empty new directories and preserves unowned children. Tests stop after file creation, partial writes, replacements, links, cleanup, chmod and sync; clean exit requires the complete new state and no undo record. Final bare-gate result at handoff. |

| Change | Eval | Result |
|---|---|---|
| ogy-qalc: durable shared publication rollback (2026-12-15) | `tests/test_v3_publication.py::test_kill_at_every_publication_boundary_preserves_complete_answer_batch`, both layouts | Engineering regression; **untested as an agent eval**. Real process exit after every publication replacement/link/unlink, including undo-record updates and commit; reopening compares the entire original or completed candidate, paraphrases and retained 417 baseline. Recovery is itself interrupted before final reopen. Original code failed with live edits and no history. Final gate result at handoff. |

V3 answer speaker (ogy-vnxu / ogy-3h4h, 2026-12-15): **untested as an agent eval**.
Question: can an omitted speaker silently credit the owner through a v3 answer adapter?
Primary engineering metric: silent owner defaults accepted; adopt only at zero, with
both test-only answer/reply verbs, generated MCP choices and omission hints passing.
The owner supplied the explicit-owner decision; no answer was recorded on their behalf.
`speaker.py` owns resolution, choices, omission hint and owner/delegation exclusion;
`cli_answers.py`, the dispatcher and MCP share that contract. `locked_review` requires
`by`; every existing caller was checked. No production answer/reply verb or v1 patch.

Red then green: six CLI cases (answer/reply × absent/agent/owner), six generated MCP
cases with the same matrix, one required-speaker signature case.
The first MCP attempt lacked an async runner; excluded
from behavioral evidence, then corrected and all six failed for missing `by` before
implementation. MCP's optional enum is inside `anyOf`; its assertion now reads the
generated shape. Show needs no change: main's history block prints each answer's `by`. The existing
owner/delegation history refusal, plus a null-member control, both fail when the
single shared check is disabled process-locally: 2/2 detected, no source mutation.

Restored `uv run pytest tests/test_v3*.py tests/test_mcp_v3.py -n 4 -q`: 2,981 passed.
After the final hint-policy extraction, 40 speaker/malformed-history cases passed.
Lint, typecheck, architecture and KB check pass; `just check` remains the coordinator's.
The [audit](../docs/thoughts/answer-speaker-audit.md) records 25 paths: 10 FIXED-HERE
(including verified exclusions), 13 FILED, 2 RETIRES-WITH-v1. Fifteen v1 retirement
beads and independent ritual-row eval ogy-zaqw have acceptance criteria. No model runs,
golden changes, or speaker-authentication claims.

Slice 22 sealed-answer integration (ogy-m8j4, 2026-12-15): **untested as an agent eval**.
Primary engineering metric: sealed-fixture integration failures; adopt at zero and
bare `just check` exit 0. The failing-first run has 13 failures and eight controls
passing. Fill and batch fixtures now reseal completed edits through `seal_answer`.
Missing-target tampering removes the target from both receipt membership locations
before the existing shared resealing fixture, preserving the intended selected-set
target assertion. The inline shop golden gains only its recorded `binding` line.
The first gate passes 4,854 tests and finds two remaining overlay goldens; five
show records in `overlay/accepted.json` and `overlay/second.json` gain binding
lines only, verified by removing those new lines and comparing the original bytes.
Checks, readiness, exits and stderr are unchanged. Review logic is unchanged.
Final validation is reported at handoff.

Slice 22 round 3 (ogy-m8j4, 2026-12-15): **untested as an agent eval**.
Primary engineering metric: review/show regression failures; adopt at zero plus
bare `just check` exit 0. Corrected failing-first scenarios reproduce omitted
current timers in four cases and lost alternative completions in both layouts.
A recursive authored-string sweep reproduces LF and U+2028 reference injection
in both layouts. Fixture locking and invalid enum/result mutations are excluded
from that evidence. Two five-to-six fill controls pass: changed values should reopen.
The sole receipt builder now retains each card's exact target membership, bound
into receipt meaning; reopening uses that membership and expands retained roots
through the existing current closure. No display decoder or parallel builder.
`exact` escapes all completed lines at the immutable card boundary shared by show
and review. All 282 focused cases pass, including 12 new cases. Goldens change
only receipt hashes: the inline shop in `tests/test_v3_review_cards.py` and five
show records in `tests/golden/v3/overlay/accepted.json` (three) and `second.json`
(two). Both review text goldens and all check/readiness/exits/stderr remain
unchanged. Final bare-gate results are reported at handoff.

Slice 22 merge integration with slices 28a and 29a (ogy-m8j4, 2026-12-15):
**untested as an agent eval**. Primary engineering metric: CLI integration
regression failures; adopt at zero and bare `just check` exit 0. Preserve focused
entry review alongside context/schema/impact/diff views and find through one
parser and dispatcher. Existing review, view, find, MCP and frozen CLI scenarios
exercise the combined surface; keep both display fingerprint normalization and
snapshot immutability assertions. Final gate and any golden changes are reported
at handoff. Both branches' existing eval records are retained.

Slice 22 round 2 (ogy-m8j4, 2026-12-15): **untested as an agent eval**.
Astra's six blockers are replayed through the real review/show commands on both
`entries` and `facts`. Primary engineering metric: review/show regression failures;
adopt only at zero plus bare `just check` exit 0. Tests extract the complete ordered
card list and fingerprint from command output, then submit them to `locked_review`.
Four corrected critical cases reproduced acceptance of a stale fingerprint after
another result change. The completion-membership, Unicode separator and unrelated
batch-question cases failed before their fixes. Corrected typed fixture boundaries
then reproduced all eight fill-in and P1 cases; earlier fixture errors are excluded.

All 270 focused cases pass, including 86 new cases: retained dependencies and
further changes, newly introduced completions, all 11 Python line separators in
questions/labels/proposals, per-question batch scope, marker and bound fill-in
representations, and the call-or-transfer question. One dependency calculation
serves rendering, reopening and focused lookup. The existing field binder compares
both candidate and reviewed options; the slice 21 receipt builder and codec are
unchanged. No historical display decoder or new receipt format is introduced.

Changed goldens: `tests/golden/v3/review-delegate.txt`, `review-t1.txt`, `t1.json`,
`overlay/accepted.json` and `overlay/second.json`. Fourteen JSON show records change;
all check/readiness records, exit codes and stderr remain identical. The second
overlay also exposes its previously omitted worker-result dependency. The inline
shop, pet-shop and parameter-reason goldens stay unchanged. Final bare-gate results
are reported at handoff; no model arms or owner-comprehension claims.

Slice 22 review and focused show (ogy-m8j4, 2026-12-15): **untested as an agent eval**.
Question: do both commands expose the same exact review binding, reopened meanings
and recorded choices without creating assent or a stored round? Primary engineering
metric: review/show regression failures; adopt at zero plus bare `just check` exit 0.
The deterministic scenarios in `tests/test_v3_cli_review.py` cover both storage
layouts, read-only help and unknown flags, exact T1 selection, history-backed
accepted obligations, changed selected options and settled questions available
through explicit selection and their targets. `tests/test_v3_review_cards.py`
continues to own the consequence goldens. The corrected failure-first run produced
27 failures and 10 passing parser controls, with no setup errors. An earlier broad
run encountered `/tmp` inode exhaustion and a conflicting fixture identity; those
errors are excluded from the evidence. The T1 entries-layout base path was also
corrected after the first integrated run. A later focused run passes 159 cases and
reproduces four new losses in collapsed baselines: missing, unknown and empty
outcomes, and a literal recipient named absent. The formatter now retains those
distinctions. Final bare `just check` passes: 4,178 pytest cases and 38 shell cases,
with types, lint, architecture and size green. `just install` and `ogy check` pass.

Display goldens: `tests/golden/v3/review-delegate.txt`, `review-t1.txt`, and the
inline shop golden in `tests/test_v3_review_cards.py`; CLI show records in
`tests/golden/v3/pet-shop.json`, `t1.json`, `overlay/accepted.json`,
`overlay/parameter-reason.json` and `overlay/second.json`. Exactly 23 show records
change; generation checks every check/readiness record, exit and stderr unchanged.
The current display hash uses a marker because it includes the fixture commit;
real fingerprint equality and lock-held acceptance remain independently tested.
The four-verb MCP contract includes review through the existing parser adapter.
All 41 public-display and collapsed-baseline cases pass in the final suite.
No model arms or comprehension claims.

S10 refusal audit (ogy-k3lg, 2026-12-15): **untested as an agent eval**.
Question: do negative history tests detect omission of their intended validator,
independently of answer binding? Engineering adoption: each omission fails its
assertion, restored v3 tests pass, and lint, typecheck and KB check pass.
No production code changes. The effective-result and removal fixtures already
seal with their import identities (`imported` and `loss`); these prerequisites
are retained. Refusals now require their own diagnostic, including R3 plus
`direct replacement of approved meaning`, contradictory recorded results,
unreconstructible explicit inputs, and reserved live identities.

Process-local validator omissions produce 12/12 approved-meaning failures,
8/8 effective-result failures, 42/42 explicit-input failures and 3/3 live-removal
reservation failures (answer, convert, remove). The reservation proof disables
`links.reuse_message`, the actual entry-finding guard; disabling the unrelated
history identity helper correctly left those tests green and was not counted.
The wider grep covered every `tests/test_v3*.py` refusal site, including the
previously edited receipts, history protection, find and inspections files.
Sibling repairs pin unrecorded withdrawal, carried/imported bindings and absence,
concurrent protection, reasonless loss, reversal order and event collisions:
33/33 additional validator-omission failures. A supplemental audit pins inline
answer unknown-field errors, signed-zero protection, live authority, receipt
eligibility and review freshness: 28/28 omission failures. Broad immutable-map,
lock and CLI-exit assertions do not decode changed answer events and remain.
Total: 126/126 mutation cases fail; source mutations never persist. Reports and
harnesses: `/tmp/v3_round4_mutations.{py,json}` and
`/tmp/v3_round4_audit_mutations.{py,json}`. Ready bead ogy-yq5i now includes their
retention; ogy-fa9s retains the separate operation-replacement investigation.
Restored `uv run pytest tests/test_v3*.py -n 4 -q --no-cov`: 2,943 passed;
`just lint`, `just typecheck` (zero errors) and `just ogy check` pass.
Tests remain below 800 lines (receipts 795, history 783, history review 768).
No assignments, goldens, fixtures, Git operations or full gate changes.

S10 answer-event binding (ogy-pky4 / ogy-8kxu, 2026-12-15): **untested as an
agent eval**. Question: can activation or displacement change without changing
retained review evidence or being refused? Primary engineering metric: accepted
edited-event regressions; adopt at zero in both layouts, with receipt/history/
assignment scenarios, lint and typecheck green. The coordinator runs the full gate.

Failing first: all four activation/displacement × entries/facts cases accepted a
fresh import with unchanged receipt members. After the change, each refuses the
fresh import as R1 and reports a history error on load. The completed answer now
requires one `binding`: the fingerprint of the filename identity and every durable
event member except itself, including its receipt, using the decoder's shared
defaults. `new_event` seals after generating identity and instant; decoding and
import never issue or repair seals. The writer uses the existing `literal_data`
conversion before sealing, and the binding calculation uses it on read, so typed
fills and their serialised forms share one representation and calculation.
Reviewed content, bound option, authority and effect checks remain intact.

Field enumeration followed `history_answers.reviewed_answers`,
`History.reviewed_option`, history indexing/precedence and receipt authority checks;
`assignments` consumes their EffectiveAnswer projection. Binding the whole event
covers choice/fills, condition, supersedes and its nested fields, by/delegated,
before/after and all metadata without a second field list. A schema-enumerating
test checks every declared member; a simulated future nested member is refused
after editing. A process-local mutant excluding that future member makes its
guard fail (DID NOT RAISE); no source mutation persists. The 614 permitted cases
pass with four workers, and the 21 binding cases pass after sharing defaults.
`just lint`, `just typecheck` and `just ogy check` pass.

Review repair: the filename-swap scenario uses two content-ordered answers and
a later answer revoking the first grant's delegates and the second answer's says.
Swapping the first two filenames/import keys was accepted in both layouts before
identity was bound (two red cases). Both now refuse load and fresh import with
`answer binding mismatch`; a process-local constant-identity mutant fails both
guards. Typed pending fills (`Unresolved.UNKNOWN`, `FillValue("b")`) now write,
serialise and reload in both layouts. Removing literal normalisation in a
process-local old-behaviour mutant fails all four cases at serialized reload;
restoring it passes. The single existing literal converter avoids a second marker
codec or a separate typed-input refusal path.

The find/inspection consumer run first failed five cases on stale bindings;
deliberate supersedes edits now reseal with the shared production helper, and the
two-file rerun passes all 181 cases with four workers. Specific
refusal assertions first exposed six masked immutable-replacement, delegated-basis
and missing-baseline cases (the missing-delegation control already reached its
validator), plus two receipt-meaning cases found in the wider audit. Deliberate
negative fixtures now reseal and assert their own refusal, including all 24
malformed-event cases and an omitted effect target. Non-text fill keys cannot be
sealed and explicitly assert the canonical-content refusal instead. Process-local
omission of immutable-event, retained-baseline, displayed-authority and fill-shape
validators makes the respective assertions fail (1/4/1/1 cases); no source mutant
persists. The final focused run passes 885 cases and the final whole-v3 run
passes 2,928 cases, both with four workers. No assignments, frozen fixtures or
goldens changed; no Git operations or
full gate ran. WHAT ELSE: ogy-fa9s evaluates whether existing projection can demand
answer participation for reviewed field supersession, with revocation-to-put and
supersedes-removal counterexamples and legitimate put-ordering controls; it does
not introduce another integrity mechanism or claim complete replacement protection.

Round 3 (ogy-hvy7): **untested as an agent eval**; the engineering adoption
rule above applies. Direct imports of typed pending fills failed publication in
all four value/layout cases, while four writer controls passed. `read_event` now
returns the durable representation through the existing `literal_data` converter;
all eight pass, without another normalization or binding rule. Diagnostic assertions
first exposed two wrong-validator fixtures: dangling content changed the target
set, and an unreviewed choice lacked its decision baseline. Preserving those
prerequisites makes all 15 malformed-import/receipt cases pass at their intended
checks. Fill, supersession, receipt import and grant-edit refusals now pin their
diagnostics. The schema-enumeration test drops its structurally invalid decoder
assertion and keeps the fingerprint comparison and future-member guard.

Process-local proofs: 74/74 targeted mutations fail the repaired tests: six
malformed-import validator omissions, nine receipt validator omissions, eight
receipt reseal omissions, four receipt-import validator/reseal omissions, ten
invalid-fill reseal omissions, twenty live-transition validator omissions, eight
supersession reseal omissions, four grant-binding omissions, four additional
receipt validator/reseal omissions and one future-member binding omission.
Excluding each of thirteen declared members or the future member from the single
binding rule fails another 14/14 cases. Structural extra-member rejection needs
no seal; unchanged fresh/replay events need no second reseal, so those no-op
mutations are excluded. Reports: `/tmp/v3_round3_mutations.json` and
`/tmp/v3_round3_schema_mutations.json`; reproducible retention is ready bead
ogy-yq5i. All 2,943 v3 tests pass with four workers; lint, typecheck and KB check
pass. Tests remain within 800 lines, functions within 80. No assignments, frozen
fixtures or goldens changed; no Git operations or full gate ran.

Rejected: per-field patches or an effect-field allowlist; putting write-time
condition into pre-answer review meaning; interpreting retained display text;
and accepting unsealed legacy events. This is C15/C16 integrity, not speaker
authentication: wholesale event rewriting with a recomputed binding remains
outside trust. Complete operation replacement is outside C16 too: changing a
revocation to `put` and deleting its answer-specific members can restore a grant
without recalculating fingerprints. Committed-history protection already covers
changes anchored at HEAD. The stored history codec gains a required answer member; no kind
file changes, renames or drops occur, so kind migration and tool-library updates
do not apply. Authored fixture writers seal completed answers; frozen fixtures
and goldens are unchanged. Existing unsealed v3 events are explicitly refused,
not silently upgraded. Slice 23's existing ogy-f51g now carries the writer
integration acceptance note. No agent-quality measurement or model arms ran.

Gate hygiene (ogy-asg6, ogy-p0lx, 2026-12-15): **untested as an agent eval**.
Primary engineering metric: help and temp-leftover regression failures; adopt at
zero, with altered help rejected by all three assertions and a literal HELP
assertion rejected by pyrefly. All nine new checker cases failed against a stub
before implementation; all 17 cases across the four changed/new test files then
passed with four workers. A process-local parser-help mutation failed all three
HELP assertions; no source mutation was written. A scratch literal assert
made `just typecheck` exit 1 with one `redundant-condition` error; restored exactly.
The new error policy prevents that class of warning from passing the type step.
Review follow-up: blueprint first failed with `preset-drift`; declaring
`pyrefly-errors-extra = ["redundant-condition"]` with its reason makes
`uv run blueprint gate blueprint --repo .` exit 0. At COLUMNS=40, the old check
and put help assertions failed on wrapping. The assertions now require nonempty
HELP and compare each verb plus HELP against whitespace-normalised output;
empty-HELP process-local mutations fail all three tests. A stripped-length check
preserves the nonempty guard without triggering pyrefly's literal-condition error.
Five malformed-lock cases failed first (empty suffix, non-hex, uppercase,
15 digits and 17 digits); valid-shaped symlink and directory controls already
passed. All 24 cases across the four files pass at COLUMNS=40 and COLUMNS=200
with four workers (16 checker cases, eight CLI cases).
`tools/temp_leftovers.py` attributes empty regular files named
`uv-` + 16 lowercase hex digits + `.lock` to every `uv run` step,
`gate-runner-python` to `root:test` (a real directory holding only regular
`<worktree>-last-test.log` file, empty after a clean compact run, since the runner then discards its log),
and `node-compile-cache` to `ui:ui::build-check`
(a real directory tree holding only regular files and directories).
Same-named files, symlinks, unexpected log-directory entries and special files
stay unknown. Four empty/populated directory positives failed first; all
30 checker cases then passed with four workers, including nested symlink and
FIFO rejection. This extends the same zero-regression adoption rule.
`just check-private-tmp` runs a bare gate with private TMPDIR, checks leftovers
even after failure, and removes the directory through an EXIT trap.
The owner's first real recipe run failed on the two unattributed directories;
the brief supplies their measured steps and reconfirms uv locks. Leftovers depend
on which steps ran because receipts skip steps for an unchanged tree.
The isolated build-check run establishes only its Node cache attribution.
Earlier per-step runs measured no leftovers for UI lint, spell, types, deps and
arch; UI dep-audit and UI test left only the uv lock. A full fresh run's leftover
set is whatever its non-skipped steps leave; these measurements do not establish
that set. This session does not repeat the measurement or run the gate;
the coordinator owns the final bare `just check`. No model comparison ran.
Validation: `just lint` passes; `just typecheck` passes with zero errors
(108 suppressed). It prints two inherited-PYTHONPATH environment warnings;
`env -u PYTHONPATH just typecheck` passes without warnings. Four isolated recipe
probes used a stub gate, never the real gate: success, failed gate, unknown
leftover, and both failures. Each inspected leftovers and removed its private
directory; exits were 0, 7, 1 and 7 respectively. The first probe attempt assumed
`/bin/bash`, absent on this host; resolving Bash from PATH fixed the harness.

Exact-name and output-safety review (ogy-p0lx): **untested as an agent eval**.
Primary engineering metric: temp-leftover regression failures; adoption requires
zero failures and both symlink-following mutations caught. The first run had
31 failures and five passes: six new cases exposed wrong-log acceptance,
missing `--worktree`, root-symlink acceptance, newline output and non-UTF8 printing;
the other failures required escaped names in existing assertions. After fixes,
36 cases passed. Two additional controls cover wrong logs without a correct log;
all 38 cases pass with four workers. The checker uses the cwd name by default,
or `--worktree NAME`, and compares the entire log filename. External valid targets
make symlink tests discriminating: replacing top-level `lstat` with `stat` fails
three cases (both directory links and the uv lock); replacing nested `lstat`
with `stat` fails both nested-link cases. Each scratch mutation was restored
byte-for-byte before the next run. Strict ASCII output tests prove newline and
surrogateescaped names remain single escaped attribution lines with exit 1;
a symlink inspection root exits 2. Measurement claims above are limited to the
isolated build-check run and earlier per-step runs. No full gate or recipe run
was performed in this review; the existing recipe correctly uses the cwd default.
Final requested validation: `just lint` passes; `just typecheck` reports zero
errors (108 suppressed) and two inherited-PYTHONPATH warnings; focused pytest
passes 38/38 with `-n 4`. Initial lint found seven style issues, fixed before
the passing run. Source/test files are 68/171 lines and functions stay under 80.

Entry fingerprint covers every field and link (ogy-2aeb), 2026-12-15: **untested as an
agent eval**. Engineering rule, carried from v1 bug ogy-xdtq (a link-only put left the
fingerprint unchanged): for every v3 kind, a sample entry fills every field of the kind and of
each nested shape, and each single change of any field, link or nested leaf (value changed, field
dropped, set to `unknown`) must change the fingerprint. The property already held (the fingerprint
digests the whole typed record), so no code changed; the guard is `tests/test_v3_fingerprint_fields.py`:
seven kinds pass, run once per destination tag (only decision and flow carry destinations), a coverage test fails if a new shape field is never
filled, and a control with a fingerprint that ignores `applies_to`, `because` and `uses` is caught.
No agent-quality claim; gate at handoff.

V1 retirement inventory, fifth review (ogy-51ln, 2026-12-15): **untested as an agent eval**.
Primary engineering metric: Markdown parsing and retirement regression failures;
adopt at zero, with clean lint/types and successful real-checkout scans.
The first run produced 20 failures and 122 passing cases: indented duplicate
steps and boundaries, unsupported list markers, absent/invalid declared modules,
simulated retirement of current importers, escaped pipes, prefixed fixture rows
and heading whitespace. After fixes and seven additional passing controls,
**149 focused cases pass** (27 more than the fourth review). Headings and ordered
items are parsed line by line; table cells split only at unescaped pipes.
Every selected step target uses the direct module/package validator. Real-checkout
coverage checks exit codes and sorted unique paths, with known-importer assertions
on fabricated trees; fence coverage owns its entire document. Valid indented steps,
package targets and even-backslash pipe delimiters remain covered. Ruff lint/format
pass; pyrefly reports zero errors and three v3 CLI test warnings. Isolated-python
`ogy.cli` and step 1 scans exit 0; step 1 prints `src/ogy/__main__.py`.
No agent-performance claim; the full `just check` gate remains coordinator-owned
under the explicit no-Git instruction.

Slice 21 round 4 (ogy-c0oh, S9/A4, 2026-12-15): **untested as an agent eval**.
Question: does a newly effective consequence of an explicitly displayed decision
invalidate review, and can an empty answer selection reach receipt publication?
Primary metric: receipt freshness/member regression failures; adopt at zero plus
bare `just check` exit 0. Tests cover both layouts without processes or recomputing
the submitted fingerprint. The deferral reproduction imports `decision/schedule`'s
answer, confirms `decision/policy` changes from waiting to waiting/parked, and
requires R2 for the original three-day review. `accepts` and `delegates` cases
exercise the same omission; grants target another area so authority changes cannot
mask the baseline check. Six cases verify deterministic consequence order, and
two refuse empty selections before yielding. Fresh review fingerprints remain usable.

Ten cases failed at the intended old behavior before the fixes. After correcting
the acceptance fixture, removing the new consequence projection reproduced its four
failures too; the fix was restored. Early work-subject and acceptance-shape setup
errors are excluded. All 14 new cases and the 257-case receipt/review/inspection
run pass. Surviving consequences join prescriptions in the existing sorted
effective baseline; `locked_review` refuses empty selections before locking.
The first bare gate found only two CLI golden mismatches (4,115 tests passed).
S9 requires eight decision-meaning lines to include effective acceptances:
`tests/golden/v3/overlay/accepted.json` changes two and `overlay/second.json`
changes six. Regeneration checks that every other line and exit code is unchanged;
the frozen review goldens do not change.
S10 pending activation and grant displacement remain outside this change. No model
arms or agent-quality measurement ran. Final bare-gate results are at handoff.

Slice 21 round 3 (ogy-c0oh, C16, 2026-12-15): **untested as an agent eval**.
Question: can unchanged reviewed meaning survive either discovery order, while
the receipt binds the whole selected option without parsing retained text?
Primary metric: receipt freshness/member regression failures; adopt at zero plus
bare `just check` exit 0. S5 first failed all four explicit discovery-order cases
across both layouts. Effective prescriptions now sort at their source; the
fingerprint-only sorting workaround is removed. Tests compare exact card lines
and fingerprints and exercise acceptance through `locked_review`.

C16 removes the retained-display decoder and the eight decoder-only resealed
cases. Its former jobs reduce to the agreed member checks: retained-content
fingerprints, card order, selected targets and absence, whole bound-option effects
and delegated basis. Two changed-delegation cases reproduced acceptance after
removing the decoder and before binding the whole option; both now refuse through
the effect comparison. Positive checksum assertions also failed before that change.
The existing resealed effect, create-absence, missing-target and card-order guards
remain. The 241-case receipt/inspection/review run passes; nested fill-hint mapping
order adds two passing controls. Rendered authored lists retain their order;
computed sets/maps, answer/grant output and pending answers have deterministic
ordering. Reviewed-option lines and golden files are unchanged. S6/S7/S8 and A3
are outside this change, per C16; no model arms or agent-quality claims. The
design now states the acceptance boundary and final gate results are at handoff.

Slice 21 round 2 (ogy-c0oh, 2026-12-15): **untested as an agent eval**.
Its resealed-history boundary and retained-text decoder are superseded by C16 above.
Question: do resealed receipts remain consistent with their retained displays,
including effective baselines, alternatives and delegation? Primary metric:
receipt integrity regression failures; adopt at zero and bare `just check` exit 0.
The first run reproduced 24 failures with 38 passing controls across both layouts.
S1/S2/A2 exercise false and extra baselines, missing alternative effects, fabricated
eligibility and an undisplayed delegation inserted into the retained decision.
Mismatch cases reseal meaning so the generic fingerprint check cannot mask them.
S3 covers grant event ids `sets` and `options`, including the live authority check.
S4 records pending creates with absence on both sides and verifies no activation.
A1 now explicitly supersedes the old target prescription and previous choice;
eight shop cases retain the effective five-day baseline over literal five or three,
then reload with only the three-day choice effective, in either discovery order,
without C9d. Later revocation remains valid in both layouts. All 485 affected
receipt/review/history cases pass. Golden displays retain full bound option lines;
historical validation decodes retained content without invoking the renderer.
No model arms, comprehension or agent-quality measurements ran. Final gate results
are reported at handoff.

Slice 21 tool-bound receipts (ogy-c0oh, 2026-12-15): **untested as an agent eval**.
Question: do retained receipts bind the displayed review to its answer without
trusting checking-only evidence or current renderers? Primary engineering metric:
receipt integrity regression failures; adopt at zero plus bare `just check` and
`just ogy check` exit 0. No model arms or agent-quality measurements ran.

The C15 scenarios in `tests/test_v3_receipts.py` cover forged meaning, edited lines
with card diagnostics, reordered identities/displays, missing targets, create
absence, forged effects, stale proposal/target/authority/revision, missing or
unimplemented delegation bases, historical revocation, load/import refusal and
position-free card fingerprints. Shop retains the five-day baseline and the
three-day effect. Historical validation uses retained content without rendering;
the live path and migrated answer fixtures use `review_display.build_receipt`.

The invalid-snapshot regression first failed (33 controls passed); receipt
eligibility now also requires no integrity errors. Checking-only inputs are
refused for empty and forged answers, hypothetical views and approval claims.
Gate results and focused regression totals are reported at handoff. These checks
measure deterministic integrity, not owner comprehension or agent performance.

Slice 21 fixture follow-up (ogy-c0oh, 2026-12-15): **untested as an agent eval**.
The hypothetical inspection lane first reproduced six fixture failures with six
passing controls. The nested fixture now records its remote answer through durable
history before introducing checking-only approval claims and hypothetical choices.
The receipt guard and `record_answer` remain unchanged. All 12 provenance cases
pass with the original refusal, detached-preview and immutability assertions.
Primary metric remains receipt integrity regression failures; adoption requires
zero failures and bare `just check` exit 0. Final gate result is reported at handoff.

Final projected retention (ogy-rh55): **untested as an agent eval**.
Primary metric: import/explicit-edit retention equivalence failures; adopt at
zero plus bare `just check` exit 0. Six cases across both layouts first produced
two failures (new automatic projections retained a redundant three-day file)
and four passing preservation controls. All six now pass, alongside 363 focused
history cases. Newly retained content is selected against the final projected
entries, with only the locked base's already-retained files pinned. Validated
provisional references stay available through projection; the same resolver
handles retention before publication. Imports and equivalent explicit edits
produce identical history files, bytes and modes. Existing files, including
ones arriving at lock acquisition, are never rewritten or discarded. No model
arms or capture-quality claims; golden data unchanged. Final bare-gate results
are reported at handoff.

Slice 19 narrow S3 fix (ogy-xipo): **untested as an agent eval**. Primary
metric: inconsistent import data-loss failures; adopt at zero plus bare
`just check` exit 0. The extended S2 matrix first produced 16 failures and
24 passing controls. It now covers fresh imports, identical replays and explicit
supersession, including history arriving at lock acquisition, both layouts and
bindings. All 40 matrix cases and all 220 history-review cases pass. The writer
uses the existing hypothetical-preview path for locked entries plus authored
changes, so existing prescriptions cannot erase the before-image before import
validation. Full policy application remains after that validation. Aligned
replays and legitimate five-to-three transitions remain green. No changes to
publication, fingerprint ownership, golden data or 5x56 tests; B1 and C2 remain
assigned follow-ups. Final bare-gate results are reported at handoff.

Slice 19 round 4 (ogy-xipo): **untested as an agent eval**. Primary metric:
data-loss and validation-order regression failures; adopt at zero plus bare
`just check` exit 0. The 44 new cases demonstrated 28 failure-first cases and
16 controls (the two baseline-alias guards were strengthened and rerun separately).
All 184 history-review cases pass. Inspected durable policy is compared with
locked live content before projection; imports cannot discard actual content
outside their recorded transition. Structure and batch-supplied references are
validated before imported reservations, checking inputs and carried assertions.
History mappings defensively freeze their records and expose read-only views.
See the [round-4 coverage](P3-writer/slice19-coverage.md#round-4-preserve-live-content-and-order-validation).
Golden data and 5x56 tests unchanged. B1 remains slice 24; C2 redundant retained
content remains an owner-filed follow-up. Final gate results are reported at handoff.

Slice 19 round 3 (ogy-xipo, base 09cf9196): **untested as an agent eval**.
Primary metric: conflicting writing-evidence regression failures; adopt at zero
plus bare `just check` exit 0. The initial 44 new cases exposed 32 intended
regressions and two fixture setup errors; the fixture errors were corrected
separately. The expanded lane adds 84 cases to the prior 56, exercising explicit
effective/pending/empty inputs, fresh and stale baselines, identical replays,
unrelated imports, carried bindings (including acquisition-time races), returned
save snapshots and non-text supplied-fill keys, in both layouts. Writing now
reconstructs one projection from locked history plus imports. `reviewed_answers`
is removed; retained checking-only `answers` is compared with durable accounts
and never projected by the writer or populated in returned saves. Hypothetical
history keeps live-only baseline references. See the [round-3 coverage account](P3-writer/slice19-coverage.md#round-3-one-writing-evidence-source).
B1 pending clarification/supersession belongs to slice 24. Golden data and 5x56
tests unchanged. Final bare-gate results are reported at handoff.

Slice 19 Astra review (ogy-xipo, base 2af9195d): **untested as an agent eval**.
Primary metric: review regression failures; adopt at zero plus bare `just check`
exit 0. The first 44 cases reproduced 23 failures with 21 passing controls. The
expanded 56-case lane covers locked stale imports, coherent effect results,
missing/invalid supplied fills, pending work, independent exception evidence and
history replacement in a warm cache. Fixture accounts include their actual
effects and predecessor evidence; legitimate pending templates remain inactive.
The [coverage addendum](P3-writer/slice19-coverage.md#astra-review-addendum) records
all changed setups and the removed diagnostic routing. Golden data unchanged;
no model arms or receipt-authenticity claims. See the
[review eval](P3-writer/README.md#slice-19-astra-review-locked-imports-and-coherent-answers).
Final bare-gate results are reported at handoff.

Slice 19 round 2 (ogy-xipo): **untested as an agent eval**. Primary metric:
merge regression failures; adopt at zero plus bare `just check` exit 0. The
inherited-fill matrix first reproduced eight failures and eight passing controls.
Only its positive inline setup moved to history; no original assertions or parameters
were removed. All 16 pass. A mutation unconditionally applying policy reproduces
eight overlap failures, confirming the retained hypothetical guard is necessary.
The [coverage audit](P3-writer/slice19-coverage.md) enumerates all 57 removed/renamed
test functions and the remaining setup/parameter changes. The earlier explanation
was too broad: 81 cases restore still-needed nested approval, independent answers,
readiness evidence, numeric, identity and recursion behavior using history.
The restored dangling-choice check reproduced a projection crash after a recorded
integrity error. History is now attached to a snapshot only after validation;
API checking and CLI `check` return an integrity refusal instead of raising.
No golden changes this round. See [round 2](P3-writer/README.md#slice-19-round-2-inherited-fills-and-coverage-audit).
Final bare-gate results are reported at handoff.

Slice 19 (ogy-xipo, row 19 of ogy-pl65): **untested as an agent eval**.
Primary metric: effective-history regression failures; adopt at zero and bare
`just check` exit 0. The first six cases exposed four failures: event answers
were ignored and both layouts lost live-only references during hypothetical
projection. The dedicated lane now has 16 passing cases, including supersession,
pending answers, bound fills and the T1 call/result boundary. A further regression
first reproduced a wholly superseded metadata-only choice remaining effective;
the shared projection now omits it. Existing checking,
writer and immutable-revision scenarios now use event-backed fixture answers.
Prototype inline-selection and mirror-withdrawal scenarios have been replaced
by history invariance and inline-field refusal scenarios because that API has
been removed. Two golden decision displays lose only their inline answer lines;
all other golden output and meaning stay fixed. Receipt authenticity and answer
activation remain slices 21 and 23. See [slice 19](P3-writer/README.md#slice-19-effective-history-projection).
Final gate results are reported at handoff.

Explicit storage classification, round 3 (2026-12-15, ogy-o8rp):
**untested as an agent eval**. Question: can path text or a malformed repository
reference impersonate genuine repository absence? Primary deterministic metric:
regression failures; adopt at zero and bare `just check` exit 0, reported at
handoff. Three real-Git cases failed first: a missing directory whose name is
the absence phrase, a gitfile naming missing metadata, and an invalid gitfile
whose path contains the phrase. An ordinary missing path still finds its enclosing
checkout, and a genuinely unversioned directory still returns no repository.
Because one-owner-per-fact, the existing Git adapter now matches the genuine
absence diagnostic at the start of shelf's error output, including the mount
boundary form, instead of searching display text and diagnostics for a substring.
Shelf's exception exposes output but no exit-code field. The prior absence mock
now supplies the real diagnostic output. Eight added envelope cases already
passed: persistent EIO/EACCES during locked reading or final verification in both
layouts retain comments, exact bytes, mode and a nondefault constitution. No new
classifier or rollback path; golden data, KB and tracker unchanged.
All 866 focused storage, reader, publication, writer, mutation, lock and history
tests pass; final bare-gate result is reported at handoff.

Explicit storage classification, round 2 (2026-12-15, ogy-o8rp):
**untested as an agent eval**. Question: can failed comparison reads or optional
repository discovery still discard storage evidence? Primary deterministic metric:
regression failures; adopt at zero and bare `just check` exit 0, reported at
handoff. Nineteen of 29 new cases failed first: four persistent final-verification
read failures left changed bytes, eight repository errors were silently accepted,
and seven predicate spellings escaped the guard. Ten controls already passed:
four persistent locked-read failures, two genuine repository absences, and four
previously detected predicate spellings. Both layouts and EIO/EACCES preserve
exact bytes, comments and permissions after refusal; rollback no longer requires
a successful comparison read to restore its saved bytes. Repository discovery
reuses the Git adapter's existing absence handling, refusing I/O, permission,
validation and other Git errors. The guard covers `os.path.isfile`, `isdir` and
direct imports, including aliases. Because one-owner-per-fact, no new classifier,
repository absence matcher or publication path is added. All 853 focused storage
tests pass. Golden data, KB and tracker unchanged; no agent metric measured.

Explicit storage classification (2026-12-14, ogy-o8rp): **untested as an agent eval**.
Question: can a failed metadata inspection still be mistaken for absence and
publish a default constitution? Primary deterministic metric: regression failures;
adopt at zero and bare `just check` exit 0, reported at handoff. All four new
locked-envelope scenarios failed first (EIO/EACCES, both layouts), as did the
source guard against error-swallowing path predicates. Refusal preserves exact
bytes, comments, modes and the nondefault constitution. Sixteen classifier cases
cover real absence, regular files, directories, links, and failures during the
initial, confirmation and non-following probes. Existing bootstrap, creation,
rollback and discovery scenarios remain the controls. Discovery fault injection
now targets metadata inspection rather than the retired DirEntry predicate.
Because one-owner-per-fact, discovery's stat/lstat distinction and publication's
confirmation become one leaf storage owner, `path_inspection.py`; contextual
publication diagnostics remain an adapter. Repository fallback cannot suppress
its inspection errors. All v3 metadata inspection, including cleanup and lock
ownership, uses that owner. Golden data, KB, tracker and slice 19 logic unchanged.
All 824 focused storage, reader, writer, publication, mutation, lock and history
tests pass; final bare-gate result is reported at handoff.

Observed mutable envelope before-images (2026-12-14, ogy-obrp):
**untested as an agent eval**. Question: can false envelope absence discard the
locked reader's observation and silently change the constitution after rollback?
Primary deterministic metric: regression failures; adopt at zero and bare
`just check` exit 0. Eight cases failed first across both layouts, ENOENT/ENOTDIR
and present envelopes with default/nondefault constitutions. Refusal retains
exact envelope bytes, comments, mode and constitution before any publication
write, unlink or final verification. Four genuine-absence controls cover bootstrap
and existing entry roots in both layouts; prior entry and creation controls pass.
Because one-owner-per-fact, the reader retains observed file paths before extracting
the envelope; the locked writer feeds these observations into the existing
`required` before-image set. This read provenance is not serialized meaning.
Output audit: publication documents comprise mutable entries and the envelope,
plus immutable history. No other mutable base document is written. Private staging,
witnesses and lock metadata retain their existing cleanup/ownership rules.
All 565 focused reader, publication, writer, mutation, storage, lock and history
cases pass. Final bare-gate result is reported at handoff. No new inspection,
lock or rollback path; golden data, slice 19 files, KB and tracker are unchanged.

Snapshot-known mutable before-images (2026-12-14, ogy-9fk1):
**untested as an agent eval**. Question: can false absence discard the before-image
of any snapshot-known mutable entry, including one merely serialized alongside an
edit? Primary deterministic metric: regression failures; adopt at zero and bare
`just check` exit 0. Eight edited/unchanged cases failed first across ENOENT/ENOTDIR
and both layouts. The fault affects preparation only, so failing final verification
demonstrates the old rollback unlinking the known entry. Four withdrawal controls
and two genuine-creation controls remain green.
Because one-owner-per-fact, the locked writer supplies existing entry paths to
publication's existing `required` before-image rule. Contradictory absence refuses
before writes, unlinks or final verification, preserving exact bytes and modes.
No new inspection, lock or rollback mechanism. All 389 focused publication, writer,
mutation, storage, lock and history cases pass. Final bare-gate result is reported
at handoff. Golden data, slice 19 files, KB and tracker remain unchanged.

Publication cleanup and withdrawal before-images (2026-12-14, ogy-9vnv, ogy-br09):
**untested as an agent eval**. Question: can staging recover transient cleanup
failure without hiding the original exception, and can a known withdrawal target
ever receive an absent before-image? Primary deterministic metric: regression
failures; adopt at zero and bare `just check` exit 0. Twelve cases failed first:
eight staging cases across both layouts, cleanup-first/verification-first and
transient/persistent faults; four contradictory ENOENT/ENOTDIR cases that lost
the withdrawn entry after final verification failed.
Because one-owner-per-fact, publication factors slice 17's existing cleanup budget
into a shared owner for witnesses and staging. At most two attempts remove a
transient failure; persistent failure names the directory and retains the original
exception. Removed paths are known from the locked snapshot and require a real
before-image, refusing contradictory absence before any publication modification.
All 379 focused publication, writer, mutation, storage, lock and history cases pass.
Writer README updated; final bare-gate result is reported at handoff. No new lock,
second cleanup path, projection changes, golden changes, KB or tracker writes.

Inherited hypothetical fills rebuilt on slice 18 (2026-12-14, ogy-5x56):
**untested as an agent eval**. Question: can inherited fills follow their full
matching ancestry without changing stable identities? Primary deterministic
metric: regression failures; adopt at zero and bare `just check` exit 0. All
102 regressions and controls from the three reference rounds are ported; forty
API/CLI cases failed on this baseline before correction. Thirteen new controls
cover real API/CLI save-and-reload of acceptance and obligation reorders in both
layouts, missing embedded reviewed ids without allocation, and pinned anonymous
step/outcome ids. The reorder controls retain the exact durable key set, have no
new reservations or history removals, and exclude matching positions and embedded
reviewed ids from the registry.
Because one-owner-per-fact, `qualified_ids.py` supplies both views through one
schema traversal: `part_keys` keeps its stable defaults; inheritance alone requests
positional and embedded ancestry. Duplicate matching keys refuse. The checker
admits unchanged fills only from a hypothetical base. `protection.py` preserves
already projected content when reviewed history overlaps; assignments and candidate
projection code are untouched. Allocation and history code are unchanged.
All 1,380 focused cases pass. The final bare-gate result is reported at handoff.
Golden data, KB, tracker and the reference worktree are unchanged.

Slice 18 round 4 (ogy-112p): **untested as an agent eval**. Primary metric:
review regression failures; adopt at zero and bare `just check` exit 0. The
80-case lane first had 60 collision failures and 20 distinct-ID controls passing;
all 80 pass after correction. Each event's before-image and after-image now
independently use the existing base-wide identity validator and collision key.
An indexed lookup limits that validator to the matching prior identity, keeping
image validation linear in material targets. Cross-kind, case-fold and canonical
Unicode collisions are refused on import and diagnosed by check in both layouts
and both working-copy and immutable read paths. Golden data unchanged. See
[round 4](P3-writer/README.md#slice-18-round-4-historical-image-identity-collisions).
Final gate results are reported at handoff.

Slice 18 round 3 (ogy-112p): **untested as an agent eval**. Primary metric:
review regression failures; adopt at zero and bare `just check` exit 0. The
failure-first lane recorded 29 failures and six passing controls across 35 cases:
effective before-images, both import orders, CLI reintroduction, reason normalization,
mixed-batch attribution and independent-history scaling. All 35 now pass.
Retirement validation indexes consumed and resulting material identities by key;
only keys with actual retirements are compared through precedence. A corrupt live
retired identity is refused before applying a batch. Optional reasons normalize
once in member parsing, and projection errors carry the responsible move's address
and index. Golden data unchanged. See
[round 3](P3-writer/README.md#slice-18-round-3-consumed-identities-and-indexed-retirements).
Final validation is reported at handoff.

Slice 18 round 2 (ogy-112p): **untested as an agent eval**. Primary metric:
review regression failures; adopt at zero plus bare `just check` exit 0. Red
evidence: 20 publication/move/preview/import cases, four historical resurrection
cases and eight repository-selection guard cases, with four inner-repository
controls. Publication refuses failed inspections before mutation; moves refuse
semantic projection; prospective reservations make preview agree with save;
history precedence prevents resurrection hidden by later removal. One qualified
loss calculation serves generation, validation and reservation derivation.
Both legacy ledgers and slice 17 put-loss events are documented Phase 4 conversion
inputs; no converter is added. Golden data unchanged. See
[round 2](P3-writer/README.md#slice-18-round-2-preservation-and-prospective-integrity).
Final validation is reported at handoff.

Round 2 continuation: two additional cases failed before the event writer retained
projected losses outside submitted members. The same single loss calculation and
writer now make these valid previews save with recoverable content. The corrected
focused mutation/reservation/allocation/publication run passes 212 cases.

Slice 18 (ogy-112p): **untested as an agent eval**. Primary metric: acceptance
regression failures; adopt at zero plus bare `just check` exit 0. Initial operation
run: 14 failures, four refusal controls passing. A further real Git replay exposed
eight failures across outside-repository calls and symlink aliases; those are fixed.
One inspected batch writer now handles moves, draft withdrawals and conversion
patches, retaining losses in the existing event history. Reservations are derived;
the legacy ledger reader and its architecture exception are removed. HEAD anchors
detect evidence loss before preview and between CLI calls. Golden data unchanged;
legacy compatibility tests now require explicit conversion, with event-based
reservation coverage replacing their v3 assumption. See
[slice 18](P3-writer/README.md#slice-18-moves-withdrawals-conversions-and-reservations).
Two further regressions failed before conversion supersession was narrowed to
changed prescription fields. Observed: 70 focused operation, reservation and real HEAD cases pass. Final
validation is recorded at handoff.

Slice 17 round 4, FIX FIRST (ogy-vs8s): **untested as an agent eval**. Primary
metric: review regression failures; adopt at zero plus bare `just check` exit 0.
The initial selected run has 22 failures and 14 passing controls: root inspection
is not silently empty, hypothetical reader baselines cannot publish, and cleanup
first reached during rollback gets the same two-attempt budget. Discovery now
owns one explicit root classification, including bootstrap absence handling;
staging has no silent fallback. The existing baseline guard owns the hypothetical
refusal. Cleanup attempt state belongs to the existing immutable-file owner.
Golden data, fixtures, KB and tracker unchanged. See
[round 4](P3-writer/README.md#slice-17-round-4-root-inspection-and-the-complete-cleanup-budget).
Observed: all 295 focused cases pass, and the full test step passes 3,696 cases.
Root classification and per-directory cleanup are factored within their existing
owners for complexity limits. The final bare-gate result is reported at handoff.

Slice 17 round 3, FIX FIRST (ogy-vs8s): **untested as an agent eval**. Primary
metric: review regression failures; adopt at zero plus bare `just check` exit 0.
All 18 classification and eight cleanup cases failed first. The one discovery
function now explicitly classifies scandir entries and refuses failures; its
42 directory/phase/layout cases include the earlier 24 enumeration controls.
Witness cleanup retains pending objects for rollback to retry; transient faults
restore the exact base, persistent faults report incomplete cleanup with the
original exceptions. Earlier post-cleanup controls now require every original
exception to survive aggregation. The out-of-lock inode-check/unlink race is
documented without changing supported concurrency. Golden data, fixtures, KB
and tracker unchanged. See [round 3](P3-writer/README.md#slice-17-round-3-classification-and-retryable-cleanup).
Observed: 239 focused cases pass, including all 52 discovery/cleanup controls;
the full test step passes 3,612 cases. Test-style corrections are applied. Final
bare-gate results are reported at handoff.

Slice 17 round 2, FIX FIRST (ogy-vs8s): **untested as an agent eval**. Primary
metric: review regression failures; adopt at zero plus bare `just check` exit 0.
The initial run reproduced 13 failures with 20 controls passing across S1,
A1/A2, B1/B2 and C1/C2. Discovery errors now refuse through the existing reader
and staging path; deleting the enumeration handler makes all 24 strengthened
phase/layout/directory cases fail. Changed, unique content occurrences and
explicit supersession own ordering. Puts refuse whole-entry removals; immutable
rollback uses inode witnesses. Event ids use the existing collision normalizer;
independent histories are indexed once. Golden files, KB and tracker unchanged.
See [round 2](P3-writer/README.md#slice-17-round-2-discovery-forks-and-rollback-ownership).
Final focused and bare-gate results are reported at handoff.

Round 2 observed validation: 213 focused cases pass (113 history cases), and
the first full test step passes 3,584 cases. Remaining test annotations/import
ordering were corrected; adoption awaits the final bare gate reported at handoff.
Two additional failures after witness cleanup were reproduced and corrected:
cleanup shares the exception boundary and prepared inode identities survive it.

Slice 17, durable event records (2026-12-14, ogy-vs8s): **untested as an agent
eval**. Primary deterministic metric: acceptance regression failures; adopt at
zero plus bare `just check` exit 0. Initial acceptance: 13 failing, 6 passing
cases. The owner-selected create-only event/content layout retains operation
members and referenced baselines, rejects malformed imports and unresolved
history conflicts, and joins slice 16's staging/publication/rollback. The first
full gate exposed an import cycle, corrected by moving the existing fingerprint
owner unchanged. Golden data, KB and tracker remain unchanged. Slice 18
reservation projection and HEAD evidence checks remain unbuilt. See
[writer validation](P3-writer/README.md#slice-17-durable-event-files); final
validation results at handoff.

Slice 17 focused result: all 67 history cases pass. The multi-target ordering
and real pet-shop cases failed before event-wide precedence replaced per-target
ordering. The unchanged shared target cannot erase ordering established by a
chain or explicit supersession elsewhere in the same operation. Final bare gate
is reported at handoff; the intermediate passing gate did not record a receipt
because the tree changed during its run.

Hypothetical protected bases (2026-12-14, ogy-lmpg): **untested as an agent eval**.
Question: can a projected base authorize an inspected edit or lose its provenance
through detached exploration? Primary deterministic metric: regression failures;
adopt at zero and bare `just check` exit 0. Twelve cases failed first: data-only
and selection-round-trip protected edits, A15's differently scoped nested case,
a nested selection round trip, and detached provenance through both batch forms.
All now pass alongside inline, explicit and mirrored reviewed-base controls;
599 focused inspection, protection, transaction and finding cases pass.
Because one-owner-per-fact, the checker boundary uses the existing hypothetical
distinction to refuse storage-bound bases. Detached edits preserve it, while
ordinary candidate and storage diagnostics still run once per view. No new marker
or projection. Final bare-gate result is reported at handoff. Golden data, KB,
tracker and the slice 17 files remain unchanged.

Protected preview reload integrity, round 4 (2026-12-14, ogy-ul5v): **untested as an agent eval**.
Question: do prose lists retain literal meaning while semantic unknowns remain
valid and allocate consistently? Primary deterministic metric: review regression
failures; adopt at zero and bare `just check` exit 0. Six cases were red before
correction: one schema case, four direct/effect cases across both layouts, and
one anonymous-identity case. Literal prose saves and round-trips in both layouts,
including the approval-claim/proposed-effect control. Typed prose lists now fail
before staging; the writer test traps any attempt to stage them. Reason, reference
and parameter-value lists retain unknowns. Explicit step ids remain a passing
control for mixed spellings of indistinguishable siblings.
Because one-owner-per-fact, `scalar_matches` uses the existing `admits_unknown`
rule from the original form before reference aliases are resolved. No new rule
or projection is added. The cheap allocation follow-up uses the existing literal
encoder only for the seed; authored typed values remain intact for validation.
Equivalent semantic unknowns now seed the same id and ambiguous siblings refuse.
All 1,066 focused cases pass, including the earlier rounds. Final bare-gate result
is reported at handoff. Golden data, writer/publication source, KB and tracker
remain unchanged.

Protected preview reload integrity, round 3 (2026-12-14, ogy-ul5v): **untested as an agent eval**.
Question: does storage validation add R1 without replacing the candidate's
authoritative diagnostics or erasing typed input? Primary deterministic metric:
review regression failures; adopt at zero and bare `just check` exit 0. Fourteen
cases were red before correction: missing and legitimate approval through API
and CLI, candidate-only R1 in both layouts, two invalid contexts in both layouts,
and typed prose in create/patch members at entry and nested fields. Literal
prose controls remain valid. Five additional controls cover marker binding,
anonymous identity, admitted semantic unknowns and malformed marker names.
The first preservation change
exposed a typed-marker identity difference; normalizing only markers through the
existing literal codec fixed it without rendering typed unknowns as prose.
Two malformed typed-name cases then exposed a binding-parser bypass; typed
and raw markers now both use the existing raw-marker grammar.
Because one-owner-per-fact, protection now retains the candidate with its history
findings, and transactions own the union: candidate diagnostics plus storage R1.
Each view calls the same checker once and reuses the same projection; only the
storage view reconstructs history, and the returned candidate keeps supplied
history. The reader's context rule is extracted as `validate_context`, reused by
checking. Batch binding preserves typed values until the existing schema checks.
All 1,053 focused cases pass, including the model ownership guards and both
earlier rounds. The round 2 gate did
not establish diagnostic preservation: Astra's A1/B1 invalidated that claim.
Final bare-gate result is reported at handoff. Golden data, writer/publication
source, KB and tracker remain unchanged.
The first round 3 gate passed 3,507 tests and caught marker classification outside
its owner plus a test annotation error. Classification now belongs to `values.py`;
the existing raw-marker parser keeps its contract, and binding reads both forms.

Protected preview reload integrity, round 2 (2026-12-14, ogy-ul5v): **untested as an agent eval**.
Question: do storage checks use reconstructible history without changing detached
previews or suppressing independent diagnostics? Primary deterministic metric:
review regression failures; adopt at zero and bare `just check` exit 0. Twelve
cases failed before correction: A1 in both storage layouts, B1 through API and
CLI, B2 on three approved fields, B3 on scalar and nested option fills, and C1
through direct check, detached preview and inspected preview. A1's supplied
history starts R1-clean; its detached preview remains a passing control.
Because one-owner-per-fact, `check` owns candidate, storage and hypothetical
projection boundaries. Storage reconstructs answers from entries; protection
retains supplied history. Option projections carry their hypothetical origin.
Typed validation precedes literal validation, stored-shape errors retain reference
traversal, and history refusals retain the checker's findings. Transactions now
use one full checker call on successful batches; protection's duplicate reload
check is removed. All 699 focused transaction, protection, allocation, writer,
publication, readiness and projection cases pass, including round 1's regressions.
The round 1 gate did not establish a universal reload guarantee: Astra's A1
invalidated that broader claim. Final bare-gate result is reported at handoff.
The first round 2 gate passed 3,490 cases and caught one duplicate diagnostic
emission site; typed and stored validation now share one emission block.
Golden data, writer/publication source, KB and tracker are unchanged.

Protected preview reload integrity (2026-12-14, ogy-ul5v): **untested as an agent eval**.
Question: does a saveable preview preserve the reader's R1 boundary? Primary
deterministic metric: reload integrity regression failures; adopt at zero and
bare `just check` exit 0. Two restored-ancestor cases (labelled and unlabelled,
carrying an earlier undo-selection origin) returned `can_save=True` while their
stored entries failed R1; both were observed red with the guard absent. Two
fresh-source controls already refused. Four direct-fill cases, across preview
and direct check, were observed red without stored-form validation. Protection
now checks a reader-shaped candidate through the existing `check` and its shared
projection; supplied answer history and supersession stay authoritative. Root
entry validation uses the existing literal encoder and schema, while projected
option effects retain unresolved fills. Allocation and writer tests follow the
owner's `v3-direct-fill-markers/option-only` answer. The actual serialization
round trip still belongs to publication; neither writer nor publication changes.
Golden data, KB and tracker remain unchanged. Final gate result at handoff.
The first gate exposed one diagnostic-retention regression (3,478 passed):
refusal must preserve the full check result, including T1's fourteen C5d/C5f
holes. The guard now retains that result; its existing acceptance passes.
Eight property cases then exposed their old R1-only diagnostic assumption;
the property now requires R1 without forbidding the retained findings.
Final validation: 317 focused cases pass; bare `just check` exits 0 with 3,479
Python tests and 38 shell scenarios passing. Adopt the deterministic fix.

Slice 16 round 4 (2026-12-14, ogy-108i): **untested as an agent eval**.
Primary deterministic metric: acceptance regression failures. Ten requested cases red before correction (plus one invalid nested-list
fixture, corrected without changing the schema), with explicit-history and unrelated-entry controls green.
Findings 14, 15 and 16 have regressions for U+0085 preservation, per-account
private lock metadata and inspected reviewed history. The existing shared
reader, projection, history and protection owners are retained; S108 and the
obsolete shelf-akdx refusal are removed. Finding 12 remains held for an owner
contract decision: both separate-CLI replays return 0 after the ledger disappears
and lose the inspected reservation. No new input field, subject or receipt is
implemented. Full adoption remains held even if the implementation gate is green.
See [round 4 and owner options](P3-writer/README.md#round-4-dependency-preservation-and-inspected-history);
final bare-gate result at handoff. Golden data, KB and tracker remain unchanged.


Slice 16 round 3 (2026-12-14, ogy-108i): **untested as an agent eval**.
Primary metric: review regression failures; adopt only at zero and bare
`just check` exit 0. Fourteen requested cases failed before correction, including
real process contention across differing temp configurations in both layouts;
three controls passed. A read-only-parent control also failed before its fix.
Working-copy readers and writers now share one fixed, protected lock namespace
under the owner's `v3-reader-consistency/reader-lock` decision. Already-locked
reads reuse the same reader. Destination preflight, exhaustive rollback,
explicit save-input identities, lost-reservation refusal and shared allocation
normalization cover findings 10, 11, 6, 12 and 13. Publication has one module;
both base and entry placement have one owner. Focused writer/storage/lock/
publication suites: 104 passing cases. Earlier expanded suites: 742 passing.
No golden, KB or tracker edits and no Git operations. See
[round 3](P3-writer/README.md); final bare gate at handoff.

Slice 16 round 2, FIX-FIRST review (2026-12-14, ogy-108i): **untested as an
agent eval**. Primary metric: review regression failures; adopt only at zero and
bare `just check` exit 0. Initially 36 of 58 cases failed (14 new regressions,
22 strengthened filesystem cases); a pending-answer regression also failed
before its fix. Reader-issued baselines replace mutable provenance. Locked
validation preserves reviewed inputs; real-reader preflight and final reload
inside rollback enforce equivalent meanings, prescriptions, identity reservations
and findings. A retired-id loss regression also failed before its correction;
saves with unrebuildable reservations now refuse until durable records exist.
Allocation changes refuse, unrelated edits pass; bare lists cannot save, modes
are restored and lock metadata stays outside the base. Both layouts share one
base-file placement rule. Shared invariant includes revised T1 and approved
nonfinite literals. Reader consistency (3A) remains unimplemented, with three
owner alternatives and the smallest marked in [round 2](P3-writer/README.md).
No golden, KB or tracker changes. The expanded writer suite passes 82 cases;
final bare gate and full-suite counts at handoff.

Slice 16, atomic candidate writer (2026-12-14, ogy-108i): **untested as an
agent eval**. Primary metric: acceptance regression failures; adopt only at zero
and bare `just check` exit 0. The initial tests failed before the writer existed.
Contention, stale inspection, R1/R3 refusal, preview provenance (ogy-fmjr),
publication exceptions and exact rollback, literal round trips and U+0085
refusal (shelf-akdx) are covered. Revised T1 reloads with 38 entries and the
same 14 handling/timing findings. No golden or KB changes. Catchable exceptions
are exercised, not SIGKILL or power loss. See [writer validation](P3-writer/README.md).
All 43 writer cases pass in the full 2,922-test run; 38 shell scenarios pass.
Removing the preview-baseline guard causes four expected failures, then it is
restored. Bare `just check` exits zero; final unchanged-tree gate at handoff.

Superseded selection continuity, round 2 (2026-12-14; ogy-maqz): **untested
as an agent eval**. Because fix-the-class, the existing projection provenance
remembers when a step withdraws or replaces its original inline mirror. That
mirror cannot regain an exemption when an inner step selects its ID again.
The original answer remains available for assignment comparisons; the existing
C1 validator reads continuity for membership and coordinated renames. Projection
deduplication includes continuity, so equivalent entry contents cannot erase it.
No second validator, reviewed-history reader or rule is added.
Primary deterministic metric: selection regression failures. Adoption requires
zero failures, exact C1 occurrences and readiness exits across encodings, both
paths and history sources, preserved history and prescriptions, retained-mirror
controls and gl5x/cei8/baseline cases green, unchanged golden data and bare
`just check` exit 0. `tests/test_v3_assignments.py` adds 96 cases: an outer
withdrawal or replacement followed by a nested dangling selection or coordinated
rename, with superseded/pending history and explicit/active/inactive mirrors.
Before correction, 32 inactive-mirror cases failed (Astra's 8 A1 and 8 B1 cases,
plus their pending-history counterparts); all 64 explicit and active controls
passed. After correction, all 594 focused protection, assignment and patch
cases pass. No agent comparison, blinding or capture metric was run; final gate
validation is reported at handoff.

Superseded selection collisions (2026-12-14; ogy-maqz): **untested as an agent
eval**. Because fix-the-class and storage-is-a-projection, non-surviving history
exempts only its unchanged original inline mirror. The existing C1 validator
uses gl5x's `selection_origins` provenance for fully superseded choices as well
as pending ones; an effective-history flag cannot exempt a newly projected pick.
No validator, history reader or rule is added. Primary deterministic metric:
selection regression failures. Adoption requires zero failures, exact C1
occurrences and readiness exits on direct/preview and nested paths, unchanged
history and prescriptions, gl5x/cei8/baseline cases green, unchanged golden data
and bare `just check` exit 0.
`tests/test_v3_assignments.py` extends the existing collision matrix with 40
fully superseded-history cases across explicit/mirrored encodings, both history
sources, simultaneous changes, both nested orders for dangling picks and a
nested coordinated rename. All 40 new cases failed before correction; all 80
pending-history and no-history controls passed. After correction, all 498 focused
protection, assignment and patch cases pass. No agent comparison, blinding
or capture metric was run; final validation is reported at handoff.

Pending mirrored selection, round 2 (2026-12-14; ogy-gl5x): **untested as an
agent eval**. Because fix-the-class, pending history exempts only an unchanged
original inline mirror, identified through existing `selection_origins`.
The same C1 validator and reviewed-history reader still own selection checks;
fully displaced effective choices retain their existing treatment. Astra's A1
(fresh dangling pick matching pending history) and B1 (coordinated rename matching
pending history) exposed the first correction's excessive exclusion.
Primary deterministic metric: selection regression failures. Adoption requires
zero failures, exact C1 occurrences and readiness exits on direct/preview paths,
unchanged reviewed history and prescriptions, original gl5x and cei8 cases green,
unchanged golden data and bare `just check` exit 0.
`tests/test_v3_assignments.py` adds 80 cases: both history sources and original
mirror states, with/without pending history, simultaneous changes, both nested
orders for A1 and a nested coordinated rename for B1. All 40 pending-history
cases failed before correction; all 40 controls passed. After correction, all
458 focused protection, assignment and patch cases pass. No agent comparison,
blinding or capture metric was run; final gate validation is reported at handoff.

Pending mirrored selection (2026-12-14; ogy-gl5x): **untested as an agent
eval**. Because storage-is-a-projection and fix-the-class, the existing C1
validator reads the full reviewed history when excluding non-effective inline
mirrors, including pending and fully displaced choices. No second validator or
history reader is added. Primary deterministic metric: selection regression
failures. Adoption requires zero failures, exact C1 findings for effective
controls, preserved pending history, existing cei8 and reviewed-baseline cases
green, unchanged golden data and bare `just check` exit 0.
`tests/v3_protection.py`, collected through `tests/test_v3_protection.py`, adds
32 cases across explicit/mirrored encodings, direct/preview paths, both history
sources, effective/pending answers and retained/cleared mirrors. Before the fix,
the four retained pending mirror cases failed and the other 28 passed. After
correction, all 378 focused protection, assignment and patch cases passed. Agent
comparison, blinding and capture metrics were not run; this is a deterministic
regression, not an agent eval. Final validation is reported at handoff.

Reviewed evidence baseline, round 4 (2026-12-14; ogy-vm8j): **untested as an
agent eval**. Because fix-the-class, a replacement selection supplies the proposed
approval comparison without borrowing fields from its deselected rewrite. The
same reader still retains both inputs for assignment conflicts. Reviewed evidence,
supersession, traversal and the single C1 validator remain unchanged.
Primary deterministic metric: A7 regression failures. Adoption requires zero,
exact C10a findings and readiness exit 1 on both paths, preserved reviewed history
and prescriptions, unchanged golden data and bare `just check` exit 0.
`tests/test_v3_assignments.py` adds 48 cases: unit-only and empty-effect
replacements, with and without a rewrite, across three encodings, two paths and
simultaneous/nested projections. All 24 rewrite cases failed before correction;
all 24 unchanged-option controls already passed. After the one-line correction,
the focused suite passes 521 cases, including all A5/A6 and cei8 scenarios.
Final gate results are reported at handoff. No agent comparison or capture-quality
measurement was run.

Reviewed evidence baseline, round 3 (2026-12-14; ogy-1vrk, ogy-vm8j):
**untested as an agent eval**. Because fix-the-class, combine rewrites, selection
changes and withdrawals independently in the existing proposed-prescription
reader. Assignment conflicts retain rewritten effects after withdrawal; proposed
approval comparisons omit the withdrawn answer's support. This adds no reviewed
baseline or C1 validator and changes no supersession or traversal owner.
Primary deterministic metric: A5/A6 regression failures. Adoption requires zero,
exact findings and readiness exits on direct and preview paths, preserved reviewed
answers and prescriptions, unchanged golden data and bare `just check` exit 0.
All 20 new cases in `tests/test_v3_assignments.py` failed before the correction:
12 switch cases across inline/explicit/mirrored encodings and eight withdrawal
cases across inline/mirrored encodings, each simultaneous and nested. The corrected
focused run passes 473 cases, including round-2 A3 independent rewrites and all
38 cei8 selection cases. Final gate results are reported at handoff. No agent
comparison or capture-quality measurement was run.

Baseline/cei8 merge validation (2026-12-14): **untested as an agent eval**.
Because one-owner-per-fact, `reviewed_sources` supplies surviving reviewed
origins to both traversal and the single C1 selection validator. Hypothetical
origins remain separate, and C1 reads the original mirror through the same typed
selection reader used by candidate provenance. The 38 cei8 selection cases and
40 baseline cases remain in `tests/test_v3_protection.py`; shared setup moved to
`tests/v3_protection.py` to keep the combined test file within its line cap.
Two baseline fixtures now provide the decision their independent reviewed answer
names; no C1 or readiness assertion was weakened. All 345 focused protection,
assignment and readiness cases pass. Adoption requires zero failures, unchanged
golden data and bare `just check` exit 0; final gate status is reported at handoff.

Reviewed evidence baseline, round 2 (2026-12-14; ogy-cky1, ogy-vm8j,
ogy-1vrk, ogy-5rip, ogy-7mg4): **untested as an agent eval**.
Because fix-the-class and one-owner-per-fact, keep the single reviewed baseline
and derive changed hypothetical choices from original candidate effects. The
existing provenance map now retains original options and inline selection;
it does not capture a second reviewed history. `hypothetical_selection` is the
shared reader for traversal, comparison and readiness display. Hypothetical
prescriptions have a distinct type and structural identity, so arbitrary reviewed
answer ids cannot collide with them. Independent answers survive clearing another
answer's inline mirror. Pre-existing candidate/evidence differences remain inert
through unrelated edits. Fresh ambiguous selections are compared independently.
Primary deterministic metric: review regression failures. Adoption requires zero,
exact findings and readiness exits on both paths, retained history, unchanged
golden data and bare `just check` exit 0.
`tests/test_v3_protection.py` adds 40 cases for Astra A1–A4 and C1–C2, including
the collision control whose reviewed id equals the hypothetical option id and
six controls that rewrite and deselect the same option simultaneously.
Every finding was observed red before correction. Restoring the whole-decision
withdrawal reproduces four failures with four explicit-history controls passing.
Before those six companions, the corrected focused run passed 455 cases across protection, readiness,
assignments, approvals, inspections and patches. The existing five bead repros
remain covered. Final gate results are reported at handoff. No agent comparison
or capture-quality measurement was run.

Reviewed evidence baseline (2026-12-14, ogy-cky1, ogy-vm8j, ogy-1vrk,
ogy-5rip, ogy-7mg4): **untested as an agent eval**.
Because fix-the-class and one-owner-per-fact, reuse ukkg's `reviewed_answers`
through one history reader for inline and explicit encodings. Prescriptions,
inspection bindings, approval and protection use that original history; proposed
prescriptions are comparison inputs only. Readiness retains its local hypothetical
display without changing approval. No second stored baseline is introduced.
Primary deterministic metric: regression failures. Adoption requires zero,
unchanged golden data and bare `just check` exit 0.
The 33 added cases in `tests/test_v3_protection.py` cover direct and protected
preview paths, inline/explicit/mirrored history, absent supersession ids, rewrites,
removals, multiple active answers with and without an echo, inspection and a
standalone projection. The first 30 cases reproduced 23 failures before the fix;
the independent standalone regression also failed with the original evidence
reader restored. The 343-case focused suite passed before adding that standalone
guard. Existing nested approval checks remain independent so an outer failure
cannot hide a scoped inner failure. The live-options scenario now constructs its
reviewed input directly rather than resetting history on a hypothetical snapshot.
The full gate caught an existing identity-reservation scenario: newly selected
hypothetical choices must remain structural traversal origins without becoming
reviewed evidence. The shared introduced-answer reader now supplies those origins
and comparison inputs. Bare `just check` exits 0: 2,957 Python tests and 38 shell
scenarios pass, including unchanged frozen CLI comparisons. Golden data is
unchanged. No agent comparison or capture-quality measurement was run.

Reviewed option membership (2026-12-14, ogy-cei8): **untested as an agent eval**.
Because storage-is-a-projection and one-owner-per-fact, validate raw inline and
effective history selections together in the assignment checker; remove the
inline-only answer check. Primary deterministic metric: regression failures.
Adopt only when inline, explicit and mirrored encodings each report exactly one
`C1.answer-option` for a projected removal on direct and preview paths, frozen
CLI data stays unchanged and bare `just check` exits 0. The six-case scenario in
`tests/test_v3_protection.py` initially fails both explicit-only paths; the other
four cases are passing controls. All six pass after the fix. The superseded
creation control now includes the option its explicit answer names, retaining
its identity/replay assertions. Two assignment fixture builders likewise now
give reviewed options ids and retain those ids in current options, preserving
their supersession, reference and single-projection assertions. The focused
protection, patch, assignment and readiness run passes 293 cases. All 12 frozen
CLI comparisons pass without golden changes. Bare `just check` exits 0 with
2,908 Python tests and 38 shell scenarios passing.
No model comparison or capture-quality metric measured.

Round 2 (base `d43652e2`, ogy-cei8): **untested as an agent eval**.
Primary deterministic metric: reviewed-selection regression failures; adopt at
zero with the original six cases, unchanged golden data and bare `just check`
exit 0. Ten cases fail before correction: nested alpha/beta masking on both
paths, cleared inline assent on direct readiness, full supersession on both
paths and coordinated renames on five of six encoding/path combinations.
Two further full-supersession cases with the old answer mirrored inline fail
before their correction. All 28 selection cases now pass, with partial
supersession and genuinely empty choices retained as controls. C1 reads the
existing preserved reviewed answers, reuses `projection_sources` to exclude
fully displaced choices and `Record.selected` for unique membership, follows
projected selections and includes each selected id in its finding occurrence.
The focused protection, assignment, patch, readiness and CLI run passes 429
cases, including all 12 frozen datasets without golden changes. Final gate
status is reported at handoff. No changes to candidates, prescriptions or
approval checking; pending answers mirrored inline remain out of scope.

Round 3 (base `5c27f1e4`, ogy-cei8): **untested as an agent eval**.
Because fix-the-class and one-owner-per-fact, restrict projected rename
substitution to the original mirrored selection; without an original mirror,
only a sole reviewed selection is unambiguous. Keep deduplication by
`(decision, selection)` and preserve every independently surviving choice.
Primary metric: selection regression failures; adoption requires zero,
unchanged frozen CLI data and bare `just check` exit 0. Mirroring `new` in the
partial-supersession scenario fails on direct and preview paths before the fix.
The independent value/unit reproduction likewise fails on both paths when
the unit option is removed while the value is mirrored. All four now pass.
The expanded mirror/supersession matrix and independent-choice scenario retain
full displacement and removal controls; renaming the mirrored value while
keeping the independent unit remains ready. All 24 targeted cases pass.
The earlier focused run passes 437 protection, assignment, patch, readiness
and CLI cases, including 12 frozen datasets without golden changes. Final
gate results are reported at handoff. No new evidence source or changes to
candidate projection, prescriptions or approvals; no agent metric measured.

Projected readiness meaning (2026-12-14, ogy-ukkg): **untested as an agent eval**.
Because one-owner-per-fact, readiness reuses `effective_content` and its existing
prescription projection for displayed decision meaning; approval and recorded
choices keep the original evidence source. Question: does selecting three days
over reviewed five display three without granting approval? Primary deterministic
metric: readiness regression failures. Adoption requires zero, preserved snapshots
and answer history, unchanged golden CLI data and bare `just check` exit 0.
`tests/test_v3_readiness.py::test_projected_selection_displays_meaning_apart_from_reviewed_approval`
starts with explicit five-day evidence and matching inline assent, projects a
three-day selection and checks separate meaning and approval with cold and warm
views. The original repro failed before the display change; it passes afterward.
Round 2 withdrew the `answers=None` fallback after seven cases failed on
`d634de0c`; it preserved supersessions but captured evidence too late and replaced
every active answer when inline assent was absent. Round 3: eight cases failed
on `84e32b10`, covering nested same-id rewrites, multiple effective answers in
explicit-only and mirrored encodings, reverts and duplicate option ids.
At the first `option_snapshot` boundary, capture original reviewed answers,
including inline-derived and explicitly empty history, before any projected edit.
The existing parser's answer reader remains shared by assignments and capture.
Round 3 removed the stored selection pair and independent option lookup, but
mistook an inline selection already different from reviewed evidence for a new
hypothetical selection after an unrelated preview or an empty projection.
Round 4: both regressions failed on `5cf96cf7` before correction. When projection
first touches a decision, retain its original selected effect, including absence.
Read the current option only through `Record.selected()` and compare with that
original effect using `OptionProjection.same_effect`. Untouched decisions and
unchanged selected effects cannot introduce a hypothetical label; reverting
clears it. Store no copy of the current selection. Invalid duplicate ids select nothing.
Only a unique applicable effective answer is replaced in the temporary display
view inside `meaning`; ambiguous history survives and the hypothetical option is
shown separately. Identities, supersessions, inactive and unrelated answers remain.
Approval and recorded choices read original evidence; approval and protection
cannot consume the local hypothetical view. The boundary keeps reviewed evidence
and original effects separate: existing inline/reviewed differences are not
projection effects. The inspected unrelated-edit and empty-projection scenarios
preserve decision data, full history, inspection bindings, zero findings and
readiness exit 0. Additional controls cover an unchanged decision touch and a
selection change followed by a return to a pre-existing mismatched baseline.
All 18 earlier readiness cases and frozen CLI comparisons remain green.
Golden data is unchanged. Final gate results are
reported at handoff. No model arms, blind scoring or agent metric claimed.

Nonfinite approved literals (2026-12-14, ogy-uy2y; cleanup ogy-9c1q): **untested as an agent eval**.
Because fix-the-class and one-owner-per-fact, encode nonfinite floats as typed
`float.hex` tokens and retain the single `same_literal` comparison. Primary
deterministic metric: regression failures. Adoption requires inspected unrelated
edits to pass for `.nan`, `.inf`, `-.inf` and a nested list in inline and explicit
answer encodings; parameter and chosen-option replacements must still fail R3,
including signed-zero rewrites. The eight scenarios in `tests/test_v3_protection.py`
and nine added literal/fingerprint cases in `tests/test_v3_model.py` failed before
the fix (17 failures). All 147 protection/model cases passed with the encoding
fix before removing the redundant prescription fingerprint loop. That loop
compares prescriptions derived solely from the same frozen answer source;
the regression also checks prescription identities and literal values survive
projection. `check_history` retains replacement protection. Finite encodings and
golden CLI data are unchanged. After loop removal, 285 focused cases pass;
bare `just check` exits 0 with 2,791 Python cases and 38 shell scenarios passing.
Round 2 (base `d9a08ae8`): Astra found the removed loop also checked
fingerprintability. A lone surrogate prescribed through `says` and a hexadecimal
integer beyond the decimal conversion limit both saved instead of receiving R1.
Four YAML-input regressions (each input, inline and explicit answers) failed on
that base. Keep one fingerprintability pass over surviving prescriptions in
`protect_batch`, using the existing encoder and transaction R1 conversion;
the comparison stays removed. Schema validation owns shapes, not fingerprint
encoding limits, so it gets no second check. All 289 focused protection, model,
inspection and CLI cases pass after the correction; golden data is unchanged.
Adoption also requires bare `just check` exit 0.
No model arms, blind scoring or agent metric claimed.

Slice 15 round 7, explicit effect identities (2026-12-14, ogy-oweq): **untested
as an agent eval**. The owner's two refusal decisions replace the round-6 sharing
extension. Eight direct/filled-list refusal cases failed before the code change;
explicit-target and reorder controls passed. Allocation and transaction suites:
185 passing cases. Existing retirement, explicit-reservation, fill and sparse-patch
guards remain. Seed provenance and propagation are removed; shared validation owns
R1. Adopt at zero failures and bare `just check` exit 0; final gate at handoff.
No KB or golden-data edits. See [round 7](T1-capture/revised/README.md#round-7-explicit-effect-identities).

Slice 15 round 6, complete reservation pools (2026-12-14, ogy-oweq): **untested
as an agent eval**. Primary metric: reservation and seed-identity failures across
combined, reversed and split previews. Adopt at zero, unchanged round-4/5 guards
and bare `just check` exit 0. Fourteen intended failures before the fix; initial
combined/reversed seed controls pass. Explicit effect entry addresses reserve
base-wide ids, including null targets. Detached generated seed provenance keeps
anonymous hypothetical identities out of explicit reservation pools. Expanded
focused suites pass 474 cases; final gate status is reported at handoff. No spec
or proposed decision edits. See [round 6](T1-capture/revised/README.md#round-6-complete-reservation-pools).

Slice 15 round 5, live parts versus hypothetical references (2026-12-14,
ogy-oweq): **untested as an agent eval**. Primary metric: retirement/allocation
regression failures; adoption requires zero and bare `just check` exit 0.
Six retirement cases and two combined-batch cases failed before the fix; split
and explicit-option controls passed. All ten now pass, plus a control that never-live
references are not retired. Allocation and transaction suites: 153 cases green.
No spec or proposed decision change. See [round 5](T1-capture/revised/README.md#round-5-live-identities-and-hypothetical-references).
Bare `just check` passed: 2,756 Python tests and 38 shell scenarios; `ogy check` is clean.

Slice 15 round 4, main behavior preservation (2026-12-14, ogy-oweq): **untested as an agent eval**.
Because one-owner-per-fact, supplied field validation uses the full schema after
id allocation, while authored patches retain their deletion semantics. Binding is
once; direct fills retain main's acceptance and the known ogy-ul5v reload mismatch.
One qualified registry replaces the global local-id pool, reserves retired local
ids and fact/state keys, and preserves owner and batch independence. Canonical
multiset seeds restore unconditional reorder stability; ambiguity remains R1.
Allocation errors retain their member address and index. Spec changes that reversed
main are reverted. The earlier fill-restoration and review-correction records below
are superseded where they asserted blanket reloadability or recursive binding.
Primary metric: contract/identity failures; adoption requires zero and bare `just check`.
Nineteen valid initial regressions, one alternative-order companion and one raw-marker
parser control were seen red; the expanded focused run passes 308 cases. The raw
marker helper also retains main's behavior. No owner answer or model metric measured.
See [round 4 and separate bug notes](T1-capture/revised/README.md#round-4-preserve-main).
ogy-ul5v and shelf any-yaml U+0085 loss remain separate; no tracker write was made.

Approved fill-boundary restoration (2026-12-14, ogy-oweq): **untested as an agent eval**.
Because one-owner-per-fact, the ordinary entry validator owns the emitted-literal
boundary; the blanket unbound-fill walk is deleted. Missing option-effect inputs
retain their markers, including whole `sets` and nested fields. Projected values
retain C6a. Markers outside effects refuse with R1, preserving the A1 fix. The spec
restores its approved missing-input and unresolved-hole wording. Primary metric:
fill-boundary regression failures; adopt at zero, unchanged allocation/R2/R3
coverage and bare `just check` exit 0. Six explicit/anonymous CLI round-trip cases
and one restored import case fail before the fix. All seven pass in the 153-case
focused run. See [restoration](T1-capture/revised/README.md#approved-fill-boundary-restored).
No new mechanism, owner answer, model arms or capture-quality measurement.

Candidate allocation review correction (2026-12-14, ogy-oweq): **untested as an agent eval**.
Because fix-the-class and one-owner-per-fact, the existing batch path binds complete
content before allocation and rejects unresolved fills before output. Ordered content
is retained; anonymous duplicates require explicit ids. The snapshot retains known
ids across previews and allocation reads available removed-part reservations. Durable
removal history remains slice 18. The existing list replacement semantics are pinned
and defined in design §6; no list-by-id patch path is added. The ordinary entry validator
checks emitted literals. Nonfinite allocation seeds are encoded exactly without changing
protected-prescription fingerprinting (ogy-uy2y). Bootstrap refuses file ancestors.
Primary deterministic metric: review acceptance failures; adoption requires zero and
bare `just check` exit 0. Before fixes: 26 review cases red, two further class companions
red, then four T1 mutation guards red. All pass in the 311-case focused run; the
expanded allocation/replay suite has 42 passing cases, and fourteen schema sweeps
round-trip every emitted entry through `read_entry`. T1 checks
complete retained parameters, consumers and individual call obligations against frozen
Sol, not just counts. See [review correction](T1-capture/revised/README.md#review-correction).
No owner answers, model arms, blinding, scoring or capture-quality measurement.

Candidate batches and identities (2026-12-14, ogy-oweq): **untested as an agent eval**.
Because one-owner-per-fact, allocation feeds the existing batch preview and R1–R3
checks; no second projection, writer, authority or receipt path is introduced.
The eight initial acceptance cases were red before implementation. A ninth T1
case was red before generating the revised capture. All nine now pass, with
89 CLI/allocation cases and all 2,690 gate Python cases green. The approved fold reduces
Sol's 54 entries and 20 parameters to 38 entries and four parameters, preserving
all fourteen call handling/timing findings and the unknown owner deadline.
Primary metric and adoption rule: zero deterministic acceptance failures and bare
`just check` exit 0. This is a replay of frozen capture, not a new blind agent run;
no capture-quality or over-asking measurement is claimed. Original arms unchanged.
V1 put duplication is left for phase 5. See [revised T1](T1-capture/revised/README.md).

Inline approval evidence (2026-12-14, ogy-leym): **untested as an agent eval**.
Because one-owner-per-fact, pass pre-projection prescriptions into the existing
approval checker while retaining its projected check. Question: can a candidate
rewrite its own inline approval? Primary deterministic metric: protection
regression failures. Adoption requires zero, the exact original C10a rule,
subject and field on both paths, unchanged frozen CLI data and bare `just check`
exit 0. Scenarios in `tests/test_v3_protection.py` cover new-field self-approval,
inline answer withdrawal, conflicting selection, pending history followed by a
protected edit, and inline/explicit/empty-history previews. A focused helper
compares full returned history and raw inline assent through an unrelated edit.
The A15 follow-up compares returned histories across inline, explicit and mirrored
encodings. Its nested remote-policy repro fails on `5250329a`: an out-of-scope
outer approval finding suppresses an in-scope inner finding and readiness exits
0 instead of 1. Compare projected and frozen evidence independently with the
existing traversal and approval checker, then deduplicate. Adoption also requires
both findings to survive, with only the inner one scoped to `flow/launch`.
The original direct case failed before the patch. Bare `just check` passes,
including all protection controls and frozen CLI comparisons; golden data is
unchanged. No model arms, blind scoring or agent metric claimed.

Historical reads and frozen CLI output (2026-12-14, ogy-8uky): **untested as an agent eval**.
Because one-owner-per-fact, restore the reader byte for byte from `origin/main`
(02df732b) and return optimisation-only snapshot fixtures to main's interface.
Remove ogy's second tree resolver, prefetch and cache; shelf alone owns literal
path resolution, ancestor and blob validation, retries and refusal ordering.
The lower-call optimisation is withdrawn under the bead's written-reason exception:
the pinned `Repo.read_regular_many` cannot reuse validated tree metadata. Lower
counts belong in a batched validated-tree read in git-porcelain; the owner will
file the shelf bead. No shelf change is made here.
Assert main's actual 12/13/13/13 calls for zero/one/two/48 ledgers, one blob batch
and all ledger ids, plus four calls for missing directories. Keep independent
competing-refusal, missing-blob, authoritative-tree and removed-ledger regressions;
remove only optimisation-specific cache and seven-call expectations. Round-4
refusal-order, lazy-read and recovery repros failed under the withdrawn resolver.
The normal pytest test `tests/test_v3_cli.py::test_frozen_cli_output` retains 285
exact exit/stdout/stderr comparisons from 12 unchanged files under `tests/golden/v3`.
No baseline revision, second source copy or standalone comparison command is needed.
Adoption requires unchanged output, main-compatible regressions and bare `just check`.
See [evaluation](P3-historical-reads/README.md). No speedup, timing benchmark,
model arms, scoring or agent metric claimed.

Unified literal comparison merge (2026-12-14, ogy-sr4b and ogy-dqfo): **untested as an agent eval**.
Because one-owner-per-fact, one recursive `same_literal` uses `float.hex` for every
float: signed zero stays distinct and NaN is reflexive. The duplicate finite-only
canonical-JSON branch and its unused imports are removed. Both branches' eval
records are retained. Primary deterministic metric: comparison/protection/traversal
regression failures; adoption requires zero and bare `just check` exit 0.
Focused validation: 194 cases pass, including dqfo's signed-zero rewrites in both
directions and sr4b's NaN and depth regressions. The ogy-uy2y probe still refuses
unrelated inspected edits for NaN/infinity with inline/explicit answers: all four
report R1 because protection fingerprints nonfinite prescriptions through canonical
JSON. Fixing that requires a change beyond literal comparison and is left untouched.
No new passing regression is claimed for ogy-uy2y; no agent metric measured.
Full gate results are reported at handoff.

Projected state identity (2026-12-14, ogy-sr4b round-2 correction): **untested as an agent eval**.
Because fix-the-class and error-first, deduplication compares the actual resulting
entries, errors and identity reservations with the immediately preceding projected
state and sibling results. It never compares with every ancestor. Literal identity
uses typed recursive comparison with `float.hex`, so NaN is reflexive and signed
zero stays distinct. One `projection_sources` and `projection_steps` pair serves
check and inspection; both consume the same projected snapshots. The separate
candidate-only check pass, raw candidate generator, ancestor suppression and
inspection-only empty-option filter are removed. All checks run in the one walk;
no-op options expose the base state, and fully superseded prescriptions are
filtered at the source. Empty edited candidates remain real binding alternatives.
Primary deterministic metric: acceptance failures; adoption requires zero, retained
step/depth bounds, the six-line readiness list and green bare repository and KB gates.
The nine replay cases show six failures and three controls before repair, then all
pass: reserved identity restoration, NaN branching, both signed-zero answer orders,
empty/omitted effects, infinities and an explicit base-value control. Six companion
cases cover self-selecting creation at depths 1/32 in unanswered, inline and history
modes; two failed on an intermediate implementation, before it compared against the
preceding step's input and actual output. All 1,366 v3 tests now pass.
See [acceptance](P3-readiness/README.md#projected-state-identity).
No agent comparison or capture-quality measurement; final gate results are reported at handoff.

Equivalent projections across answer origins (2026-12-14, ogy-sr4b review correction): **untested as an agent eval**.
Because fix-the-class, origin comparisons and effect comparisons are separate:
an origin is compared with its own parent, then the same choice's identical
`sets` are projected once per branch across candidate and prescription origins.
The repeated-option guard uses that same effect comparison. Label-only edits
compare with complete reviewed effects, so they cannot restore superseded fields.
`inspections.binding_value` and `check_links` share `projection_steps`; genuinely
different candidate and reviewed effects under one id yield an unresolved binding.
The old merged binding reader is removed. Its inspected-target, empty-option and
surviving-prescription jobs remain in the shared selection and binding resolver.
Primary deterministic metric: acceptance failures; adoption requires zero,
linear inline/history steps, unchanged depth and disclosure boundaries, and green
bare `just check` and `just ogy check`. Before repair: 14 failures and 11 controls
pass in the selected review suite; after repair all pass (106 focused cases total).
Astra A1 at depths 2/4/8/10 takes 3/15/255/1,023 projections before and 2/4/8/10
after. B1's self-selecting depth 32 returns 0 instead of 3; ordinary depth 33
still refuses. Sonnet C reproduces a false R1 in both answer orders and is fixed.
Sibling and step bounds cover inline answers and explicit history at 1/2/4 choices.
See [acceptance](P3-readiness/README.md#equivalent-projections-across-answer-origins).
No model comparison or agent metric measured; full gate results are reported at handoff.

Nested candidate identity collision (2026-12-14, ogy-sr4b): **untested as an agent eval**.
Because fix-the-class and error-first, identity traversal carries candidate or answer
origin through every projection. Candidates compare only with their own parent
candidate; surviving prescriptions retain their answer ids. The A1 collision now
reports R1 and exits 3 in both answer orders, with unchanged, labelled and fresh
nested ids. The exact survivor-match companion remains projected; independent
siblings stay at the root. Primary deterministic metric: acceptance failures;
adoption requires zero, unchanged fixture exits and readiness disclosure, and green
`just check` and `just ogy check`. Nine regressions fail with the old traversal;
the two fresh-id controls already pass. All eleven now pass. The 1/2/4-choice
step bounds are 9/17/33 checker observations (at most four projections per choice).
Six frozen fixture roots retain all sixteen plain/readiness exit codes, including
the archived pet-shop captures. See [acceptance](P3-readiness/README.md#candidate-and-prescription-origins).
No model comparison or agent metric measured.
Validation: bare `just check` exits 0 with 2,692 Python tests and 38 shell
scenarios green; `just install` and `just ogy check` exit 0. Caps and the exact
six-line readiness disclosure pass unchanged.

Two v3 cut-downs, FIX-FIRST repair (2026-12-14, ogy-dqfo): **untested as an agent eval**.
The initial cut missed fingerprint-sensitive prescription checks and fixed
answer sources. The bare pre-fix gate reproduced five failures: signed-zero
rewrites in both directions, an inline self-approving projection, and scalar
and nested signed-zero comparisons. Canonical comparison and prescription
fingerprints are restored; base answers are fixed before projection, including
an explicit empty tuple. Removed the redundant fault identity map, unreachable
answer-equality branch and duplicate removed-id scan. See the
[review repair and comparison audit](P3-two-cuts/README.md#fix-first-review-repair).
Regression coverage runs through bare `just check`; no agent metric measured.

Two v3 cut-downs (2026-12-14, ogy-dqfo): **untested as an agent eval**.
Removed the synthetic batch authority/grant/receipt model and duplicate-option
hints. R3 baseline protection, typed fill markers and the single-option hint stay;
`defers` stays because the work display depends on it. No readiness blocker is
removed; the six-line not-checked list is unchanged. See the
[acceptance record and slice-row before/after](P3-two-cuts/README.md).
No agent metric measured or adoption claim made.
Validation: `just install`, bare `just check` (2,627 Python tests and 38 shell
scenarios) and `just ogy check` passed. The finding-registry guard stayed intact.

Six v3 strikes, CLI readiness early-return disclosure (2026-12-14, ogy-ss29): **untested as an agent eval**.
Loader integrity refusals and invalid readiness targets bypassed the fixed list.
Three public-CLI regressions failed before repair on the absent six lines, with
exit codes already correct (3, 1, 1). One shared function now renders the list for
the normal display and early returns, including repository/load exceptions.
Tests compare the exact ordered list, so omissions and duplicates fail. Primary
metric: acceptance failures; adoption requires zero and both gates green.
Final bare `just check`: 2,681 Python tests and 38 shell scenarios pass;
`just ogy check` exits 0. All three CLI cases were seen red and now pass.
Acceptance failures: zero. The existing invalid-target metadata test passes
unchanged; lint, types, dependencies, architecture and caps pass.
See [CLI acceptance](P3-six-strikes/README.md#cli-readiness-early-return-disclosure).
A1 remains in ogy-sr4b. No model comparison or agent metric measured.

Six v3 strikes, unconditional disclosure (2026-12-14, ogy-ss29): **untested as an agent eval**.
The owner replaced applicability detection with a fixed list of all six unbuilt
checks on every readiness claim. Shared traversal is restored to HEAD; unbuilt.py
and applicability tests are deleted. Six acceptance cases assert the fixed list;
C10a still blocks independently. D1 guards and D2 spec fixes remain. Round-5 A1
also fails on exported HEAD in both answer orders (exit 0 rather than 3).
Primary metric: acceptance failures; adoption requires zero and both gates green.
Final bare `just check`: 2,678 Python tests pass; only the two A1 answer-order
cases fail. Lint, types, dependencies, architecture and caps pass; shell scenarios
are not reached. `just ogy check` exits 0; required three-file diff is empty.
Acceptance failures: two; adoption criterion not met. The structural repair awaits
scope clarification because HEAD also fails. This supersedes earlier scoped
applicability conclusions. See [acceptance](P3-six-strikes/README.md#unconditional-disclosure-and-round-5-structural-repro).
No model comparison or agent metric measured.

Six v3 strikes, fourth replay repair (2026-12-14, ogy-ss29): **untested as an agent eval**.
Multiple parent records sharing a decision and option id previously caused
unchanged independent siblings to nest. The shared traversal now compares every
corresponding parent record, retaining genuine nested changes. Four regressions
were seen red: outside-scope disclosure, partial-supersession answer order,
independent sibling nesting, and 324 steps instead of eight for four choices.
A genuine-change control remains covered. Primary metric: acceptance failures;
adoption requires zero and both gates green. See
[fourth replay acceptance](P3-six-strikes/README.md#fourth-replay-corrections-b1-b2).
Final validation: bare `just check` exits 0 with 2,711 Python tests and 38 shell
scenarios; `just ogy check` exits 0. All four required regressions were seen red
and now pass; the genuine-change control passes. Expanded acceptance failures
are zero, superseding earlier incomplete conclusions. No model comparison or
agent metric measured.

Six v3 strikes, third replay repair (2026-12-14, ogy-ss29): **untested as an agent eval**.
Paired regressions expose id-dependent waiting-effect disclosure and wording
scope changing at answer activation. Changed candidate effects now project even
under reviewed ids; unchanged superseded historical effects stay excluded.
Matched prose supplies C3a scope across projection qualification and activation.
Tests pair reused/fresh ids in plain, deferred, superseded and nested edits,
pair outside/inside prose before/after activation, and exclude historical effects.
Both paired regression functions were seen red before repair. Primary metric:
acceptance failures; adoption requires zero and both gates green. See
[third replay acceptance](P3-six-strikes/README.md#third-replay-corrections-a-b).
Final validation: bare `just check` exits 0 with 2,706 Python cases and 38 shell
scenarios; `just ogy check` exits 0. Both paired regressions were seen red before
repair; expanded acceptance failures are zero. Previous incomplete conclusions
are superseded. No model comparison or agent metric measured.


Six v3 strikes, replay repair (2026-12-14, ogy-ss29): **untested as an agent eval**.
The previous expanded acceptance set missed surviving effective declarations,
unchanged outside inputs imported through candidate patches, and inapplicable
C3a substitutions. Seven replay cases failed before repair. Disclosure now shares
`Projection.difference` and recursive traversal with the checker, begins with the
effective snapshot and applies the same readiness scope filter to actual inputs.
C3a requires a non-blank normalized whole-word match in typed scoped prose;
no struck findings are restored. Question: truthful scoped disclosure. Primary
metric: acceptance failures; adoption requires zero plus both gates green.
See [replay acceptance](P3-six-strikes/README.md#replay-corrections-a-b1-b2).
Final replay validation: bare `just check` exits 0 with 2,699 Python cases and
38 shell scenarios; `just ogy check` exits 0. All seven replay repros were seen
red before repair; expanded acceptance failures are zero. This supersedes the
two earlier incomplete conclusions. No model comparison or agent metric measured.


Six v3 strikes, FIX-FIRST repair (2026-12-14, ogy-ss29): **untested as an agent eval**.
Astra's A1/A2 disclosure repros extend the earlier incomplete acceptance set:
recursive scoped option declarations and a snapshot-wide glossary substitution
used by scoped prose. D1 restores independent raw-choice, real replacement-object
and contract-runner shape guards; D2 removes obsolete verification-mode prose.
Primary deterministic metric: acceptance failures; adoption requires zero and
both gates green. Frozen pet-shop/T1 fixtures remain unchanged. No agent arms,
scorers, question budget or agent metric. See [acceptance record](P3-six-strikes/README.md#fix-first-review-corrections-a1-a2-d1-d2).
Validation: bare `just check` exits 0 with 2,684 Python cases and 38 shell
scenarios; `just ogy check` exits 0. All seven new disclosure regressions were
seen red before repair. Expanded acceptance failures: zero; this supersedes
the earlier incomplete zero-failure conclusion. No agent metric measured.


Six v3 strikes (2026-12-14, ogy-ss29): **untested as an agent eval**.
Acceptance record and exact slice-row changes: [P3-six-strikes](P3-six-strikes/README.md).
Decisions `software/ontology/decision/v3-proposed-sections` and `software/ontology/decision/v3-ready-unbuilt-checks` govern the removal. Question: can the six pure strikes
remove their implementations while readiness truthfully names agreed but unbuilt checks?
Primary deterministic metric: acceptance failures; adoption requires zero plus
`just check` and `just ogy check` exit 0. No agent arms, runs, scorers, question budget
or capture-quality measurement. Frozen scenarios: T1 and pet-shop, unchanged.
Six readiness scenarios in `tests/test_v3_readiness.py` replace the removed blockers
with explicit not-built disclosure; C10a still blocks independent unapproved meaning.
Source/contract declarations, collision and reservation checks, waiting, deferrals
and approval/authority work remain. The two cut-downs stay in ogy-dqfo.
Validation: `just install`, `just ogy check` and bare `just check` exit 0;
2,663 Python cases pass. Deterministic acceptance failures: zero. The six new
readiness cases failed before implementation. No agent metric measured.


Durable v3 id reservations (2026-12-13, ogy-sr30): **untested as an agent eval**.
Because deterministic-first, v3 reads removed ledgers from the checked snapshot,
using the shared `ogy.removed.parse` reader and `collision_key` for global ids.
Historical ledgers join the existing regular-file batch; working reads use the
checkout. `tests/test_v3_snapshot.py` covers removal and recreation commits,
HEAD/explicit commit/working-copy R1 refusals, case folding and Unicode
normalization, multiple ledgers, malformed files, absent ledgers and an entry
whose id is `removed` (its kind directory distinguishes it from a ledger). The
reservation regression failed before implementation. Malformed envelope keys
and non-string ids now return parser findings rather than crashes. Design-v3
event history remains out of scope until a history adapter exists.
No model comparison or agent metric measured.

Review round 2 (ogy-sr30): **untested as an agent eval**. Because fix-the-class,
`removed.yml` outside v1's reservation home depths is ignored during entry
parsing too, while canonical `kind/removed.yml` entries remain readable.
`tests/test_v3_snapshot.py` checks working-copy/HEAD integrity at those depths
and documents cross-area reuse: v1 permits it, v3 reserves the base-wide id
(design-v3.md:15) and reports R1/R3. `tests/test_v3_git_reader.py` measures
pet-shop HEAD with zero, one and two area ledgers: 12, 13 and 13 Git calls.
The extra call is the additional ancestor-tree depth in shelf's existing batch,
not a per-ledger read. No agent metric measured.

Review round 1 (ogy-sr30): **untested as an agent eval**. Because fix-the-class,
qualified removed parts stay separate from global entry ids and use v1's
`ogy.removed.find_reuse` address/descendant comparison. Snapshot and projection
regressions cover parent, area, kind and case distinctions, nested outcomes,
facts, states, options and flow entries. Ledger discovery uses v1's one- and
two-segment homes, preserving `kind/removed.yml` entry paths. Real temporary
repositories exercise working-copy/HEAD parity for internal symlinks, gitlinks,
directories containing a non-YAML file and invalid UTF-8. Both reported reuse
bugs, the working symlink and the historical directory failed before the fix.
The pet-shop HEAD check retains its asserted maximum of 12 Git calls.
No model comparison or agent metric measured.

Regular historical reads (2026-12-13, ogy-fwke): **untested as an agent eval**.
Because deterministic-first, git-porcelain 0.35.0 owns regular-file validation
through `Repo.read_regular_many`; v3 translates `NotRegularFile` into its existing
R1 refusal and C1c observation wording. Directory-tree and execution-materialization
checks retain their separate contracts. Only git-porcelain changes in the lock;
transitive overrides remain unchanged. Existing real Git regressions cover entry
and base symlinks/gitlinks, directory obstructions, and both regular modes.
An external read-only harness compares 233 CLI results (exit, stdout and stderr)
with exported origin/main sources: T1 and all four v3 fixture directories at
working copy and HEAD, check/readiness/observations/show, plus seven working-copy
gap-decision overlays. All are byte-identical. T1 retains 45 C1c, 14 C4a, 17 C4b,
12 C5d, 2 C5f, 1 C6a and 5 C8a. No model comparison or agent metric measured.
Historical snapshots use one regular-file batch and inherit shelf's unsafe-path
refusals before reading bytes (backslash, newline and segments over 255 bytes).
The pet-shop HEAD check uses 12 Git calls, down from 60 individual reads;
main used five. Four discovery/resolution/listing calls remain, then shelf adds
commit resolution, one root listing, five ancestor-tree batches and one blob batch.
`tests/test_v3_git_reader.py` counts `RealRepo.try_run` and bounds this at 12;
the initial five-call assertion failed with 60 before switching to the batch.
V1 `source.py` historical reads have no equivalent local mode check and remain frozen.

Hook-bound index adoption (2026-12-13, ogy-ujtl): **untested as an agent eval**.
Because deterministic-first, git-porcelain 0.33.0 owns index-path resolution;
one handle supplies affected paths and the staged tree. Real Git regressions
cover default and relative alternate indexes, non-UTF-8 index filenames, unstaged
changes, and a chdir between selection and capture. Rebinding during capture
produces two regression failures; sharing the handle removes both. Review round 1
combines default-index resolution with the cache/tree query, restoring two commands
on the unchanged-commit fast path. Malformed cached paths (empty, non-list, missing,
invalid JSON and non-string elements) fall back to the full staged-tree check;
regressions cover both valid and broken staged contents. Empty index variables
refuse; real diff and staged-tree failures propagate. Git path spelling is preserved. Landing/ref selection,
commit identity and parent handling remain in ogy. Overrides are unchanged.
Frozen T1 retains 45 C1c, 14 C4a, 17 C4b, 12 C5d, 2 C5f, 1 C6a and 5 C8a.
No agent arms, scoring or capture metric measured.

Explicit v3 repository selection (2026-12-13, ogy-ciho): **untested as an agent eval**.
Because fix-the-class, check, show and preview accept `--repo` and `--rev` before
or after the command. Explicit repository paths resolve symlinks before validated
discovery; relative entry directories start there. Revision and source-observation
reads use that repository, without changing cwd or importing v1 code.
Deterministic regressions cover unrelated cwd, nested repositories, symlinked
repository paths, historical reads through checkout symlinks, committed symlink
refusal, outside targets, invalid paths, help and unknown flags. Plain check and
every available flow's readiness output and exit code match byte-for-byte between
cwd discovery and explicit selection on T1, every v3 fixture directory and all
seven gap-decision overlays.
T1 retains 45 C1c, 14 C4a, 17 C4b, 12 C5d, 2 C5f, 1 C6a and 5 C8a.
No agent arms, scoring or capture metric measured.

Round 1 (ogy-ciho), because fix-the-class: working snapshots validate resolved
entry directories, YAML files and base.yml against the selected repository before
reading; preview batch inputs obey the same boundary. Historical snapshots retain
immutable tree mode checks and never follow checkout symlinks. Main also follows
working directory symlinks outside the cwd-discovered repository; snapshots inside
that repository now receive containment checks. Standalone snapshots outside the
cwd repository retain their existing no-`--repo` behavior.
Required check/put directories and command-local `--rev` parsing without `--repo`
are restored. Regressions cover absolute/parent escapes, four symlink boundaries,
all three commands' missing/extra arguments and flag order, and bare repositories.
A direct origin/main comparison found zero differences in 84 byte/exit comparisons
across 42 check/readiness invocations on T1, every fixture and seven overlays;
all seven T1 counts remain unchanged. Untested as an agent eval.

Round 2 (ogy-ciho), because fix-the-class: the working walk selects exactly
main's `rglob("*.yml")` paths, including YAML-named directories, and checks
containment only for selected YAML, existing base.yml and directories traversed.
Ignored file and directory symlinks do not trigger containment; external YAML
still refuses. A frozen main-rule oracle compares selected paths, command exits
and output for ordinary, hidden, nested and symlink cases, with and without
`--repo`; restoring the old walk makes the regression scenarios fail.
All 81 CLI scenarios pass, including the seven frozen T1 counts. Direct comparison
with origin/main passes all 84 byte/exit comparisons across 42 check/readiness
invocations on T1, every fixture and seven overlays. Untested as an agent eval.

Typed commit and checkout path lookups (2026-12-13, ogy-cdhf): **untested as an agent eval**.
Round 1, because fix-the-class: four regressions reproduced before correction.
Evidence containment is checked on the resolved path, but reads use the original
path, retaining filesystem refusal of file/.. and missing/..; the other three
checkout boundaries retain main's existing normalization, covered by six cases.
Malformed remote revisions retain the no-base fallback. Non-landing pushes no
longer probe an unused remote commit. A real Git detached-HEAD scenario covers
gate, pre-commit and both push destinations. Moved-citation and tracker failures
still propagate; tests assert the readable command, exit code and Git diagnostic.
Validation: 69 targeted cases and all 2,945 Python cases pass; the frozen T1
probe retains every count below. Caps pass; no agent eval was run.
Because error-first, four commit probes use git-porcelain `commit`, catching only
`MissingRevision`; failed commands now raise instead of selecting the absent-ref
fallback. Twelve process-boundary characterization cases passed before replacement;
the four failure-propagation cases were then red before implementation, green after.
Infrastructure failures no longer select local land, a full citation search, no
landing push base, or an empty tracker tip respectively. Option-like revisions
raise `ValueError` in moved-citation and tracker lookups; push input falls back.
No new exit-code translation is added: these errors propagate to callers; console
entry points fail with the exception rather than continuing an absent-ref path.
Four checkout boundaries use any-file 0.4.0 `resolve_within`. Regressions retain
parent traversal and symlinked-parent refusals, absolute-path policy, missing-file
handling, CLI/MCP stdin policy and historical reads independent of checkout symlinks.
Frozen T1 retains 45 C1c, 14 C4a, 17 C4b, 12 C5d, 2 C5f, 1 C6a and 5 C8a.
No agent arms, scoring or capture metric measured.

Canonical YAML adoption (2026-12-13, ogy-pf6w, ogy-rumi): **untested as an agent eval**.
Because fix-the-class, 83 exact fixture writes use any-yaml 0.2.0 `replace`;
no matching call needed the merging writer, and authored merge writes are unchanged.
The AST guard covers multiline calls, import aliases and keyword data, and its
repository scan rejects a planted violation. V3 snapshot, base and batch readers
use `load_plain`; v1 mutable and frozen readers are unchanged. Entry and base
regressions preserve R1 for non-text keys, recursive aliases, dates and binary,
with paths `facts[1]`, `facts[0]`, `facts.created` and `facts.blob` respectively.
An atomic-io source override retains the existing baseline because shelf tags
otherwise conflict; yaml-merge remains 0.3.0 at the new any-yaml release source.
Direct comparison against source exported read-only from `origin/main` preserves
all 37 plain/readiness exit codes and output bytes: T1, every live flow in the
three fixture directories and seven gap-decision overlays. No fixture load-error
message changes. Frozen fixture/snapshot bytes are unchanged. T1 retains
45 C1c, 14 C4a, 17 C4b, 12 C5d, 2 C5f, 1 C6a and 5 C8a.
No agent arms, scoring or capture metric measured.

Long source paths (2026-12-13, ogy-t6it, ogy-rkai): **untested as an agent eval**.
Because fix-the-class, ogy adopts git-porcelain 0.32.2's segment-length check;
no ogy code duplicates the former whole-path limit. any-file is absent from
ogy's dependency graph. Two regressions in `tests/test_v3_observations.py`
failed on 0.32.1: a fake committed source and a real Git commit both use a
302-byte repository path with short segments. The real Git scenario deletes
the checkout file, verifies the committed anchor, then refuses a missing anchor.
Both pass on 0.32.2 on Linux; macOS has not been run. Direct frozen T1
verification retains 45 C1c, 14 C4a, 17 C4b, 12 C5d, 2 C5f, 1 C6a and 5 C8a.
No agent comparison ran.

Git lock parent creation (2026-12-13, ogy-yxi0): **untested as an agent eval**.
Because error-first, all three Git-directory lock sites use process-lock 0.7.0
with `create_parent=False` and translate a missing lock parent into the existing
invalid-repository refusal. Three regressions in `tests/test_gitdirectory.py`
bypass discovery validation: migrate, remove and read refuse without creating
the dangling gitdir target. Each reproduced the failure before correction.
Frozen T1 retains 45 C1c, 14 C4a, 17 C4b, 12 C5d, 2 C5f, 1 C6a and 5 C8a.
No agent comparison ran; no agent metric changed.

Historical snapshot directory modes (2026-12-13, ogy-uxh9): **untested as an agent eval**.
Because error-first, `ogy.v3.git_reader.RevisionReader.require_directory` checks
the entries directory and its ancestors before snapshot file selection. R1 names
the obstructing path, mode, requested revision and resolved commit; registered
diagnostic context and exit 3 are preserved. Four Real-Git regressions in
`tests/test_v3_snapshot.py` cover symlinks and gitlinks at the directory and ancestor;
all four reproduced the generic message before correction. Frozen T1 retains
45 C1c, 14 C4a, 17 C4b, 12 C5d, 2 C5f, 1 C6a and 5 C8a.
Acceptance requires bare `just check` exit 0. No agent comparison ran.

Outside-scope diagnostic context (2026-12-13, ogy-q8iz): **untested as an agent eval**.
Because one-owner-per-fact, readiness outside findings now call the same registered
`Finding.details()` path as scoped and plain diagnostics. The outside C6b CLI
regression failed before correction and passes afterward; existing metadata coverage
also checks outside observation lines. All 40 plain/readiness comparisons preserve
exit codes and every non-outside line; 57 outside occurrences form 10 distinct pairs,
listed [before and after](T1-capture/sol/v3-outside-context.md).
T1 remains 45 C1c, 14 C4a, 17 C4b, 12 C5d, 2 C5f, 1 C6a and 5 C8a.
No agent comparison ran; no agent metric changed.

Shared v3 graph algorithms (2026-12-13, ogy-lhq1): **untested as an agent eval**.
Because fix-the-class, `ogy.v3.directed_graph` owns reachability, real-edge path
witnesses, strongly connected components and all-input derivation closure.
`tests/test_v3_directed_graph.py` compares all 66,067 directed graphs with up to
four vertices (self edges included) against an independent transitive-closure
oracle, checks every witness edge, and covers deep graphs and conjunctive supply.
`tests/test_v3_checks.py` permutes every entry order for grounded and ungrounded
fact and reason cycles. Supersession retains its local precedence policy.
The supply regression was seen red after deliberately seeding ungrounded nodes;
the mutation was removed before validation.
All 41 CLI outputs and exit codes for T1, every v3 fixture directory and every
gap-decision variant, including readiness for every flow, match starting HEAD
`915d9d039673a0112a16ff401561c0e454e2bcee` byte for byte. No witness text changed.
Local `main` (`7af2332`) has no v3 package, so parity against main is unavailable.
T1 counts remain 45 C1c, 14 C4a, 17 C4b, 12 C5d, 2 C5f, 1 C6a and 5 C8a.
No agent comparison ran; no agent metric changed.

Test repository isolation (2026-12-13, ogy-ji3o): **untested as an agent eval**.
All 25 Git initialization sites use `tests.conftest.init_repo`; an autouse fixture
isolates config, identity, signing and discovery through shelf's hermetic environment.
Deterministic scenarios in `tests/test_git_environment.py` cover hostile global/system
config, empty repositories, alternate branches, local hooks and ancestor discovery.
The AST guard was seen red with an initialization planted outside the helper.
No agent comparison ran; no agent metric changed.

Duplicate identity rejection (2026-12-13, ogy-5deg): **untested as an agent eval**.
Because error-first and fix-the-class, snapshot construction and replacement rebuild
qualified subjects through checked insertion before indexing. Invalid snapshots stop
before downstream checks and preview protection. Existing registered R1 variants
`duplicate-answer` and `subject-id` retain integrity category, agent repair and snapshot
context; no new code is added. Deterministic scenarios cover both duplicate orders,
loaded and projected subjects, inactive duplicate answers, replacement snapshots and
batch previews. Same local step and outcome IDs in separate flows remain valid.
All 10 plain/readiness fixture command outputs and statuses match exported
`origin/main` 92760ad4; local `main` 7af2332d has no v3 implementation.
T1 remains 45 C1c, 14 C4a, 17 C4b, 12 C5d, 2 C5f, 1 C6a, 5 C8a.
Regression tests: `tests/test_v3_snapshot.py`, `tests/test_v3_findings.py`.
No capture-quality or model comparison was run.

Immutable Git inspection (2026-12-13, ogy-az1i): **untested as an agent eval**.
Because fix-the-class and one-owner-per-fact, `ogy.v3.git_reader` binds discovery,
requested revision, commit identity and guarded lazy/batch tree reads for both
snapshot loading and source inspection. Checkout discovery uses main's
`rev-parse --show-toplevel`, including refusal from inside `.git`; replacement refs
remain disabled for commit, tree and blob reads, matching main. Regular blob modes
are checked before reading bytes; shelf's `unsafe_repo_path` and ogy's credential
exclusions apply to source observations, where main applied them. Shelf's guard
limits total paths to 255 bytes; snapshot entry reads retain main's acceptance of
256-byte paths. The local regular-file
wrapper can switch to the accessor proposed in ogy-fwke; no shelf change made.
`tests/test_v3_git_reader.py` covers scattered Git imports, whitespace inside roots,
both clients and symlink modes. The review regressions for cwd inside `.git` and
a 256-byte repository-relative YAML path both failed before correction and pass
afterward with real Git in pytest temporary directories. Existing replacement
tests cover commit, tree and blob replacements; AST and import-linter guards keep
Git access inside the adapter. Deterministic acceptance: bare `just check` exit 0;
18 plain/readiness command outputs and statuses match exported `origin/main`
891e7e4f across T1 and all v3 fixtures. Frozen T1 retains 45 C1c, 14 C4a, 17 C4b,
12 C5d, 2 C5f, 1 C6a, 5 C8a. No agent or capture-quality measurement performed.

Schema-declared reference classification (2026-12-13, ogy-nsps): **untested as an agent eval**.
Because one-owner-per-fact and fix-the-class, reference descriptors in the v3 schema
own roles, cardinality, target constraints and local scope. Validation and traversal
consume the descriptors; data checks use roles rather than diagnostic path strings.
Deterministic regressions in `tests/test_v3_reference_walk.py` require a traversal
witness for every declared reference, including entry-source variants, reviewed
records, nested patches and literal alternatives. The witness guard rejects a
planted unwitnessed declaration and an unclassified form. Path-format regressions
in `tests/test_v3_checks.py` vary timer, read and write formatting independently
and together; both initial cases failed before implementation. Frozen T1 retains
45 C1c, 14 C4a, 17 C4b, 12 C5d, 2 C5f, 1 C6a, 5 C8a. Plain check and readiness
for all seven T1 flows have byte-identical stdout and matching exit status against
an exported `origin/main` at bc2886f5. Acceptance requires bare `just check`
exit 0. No agent comparison or capture metric measured.

Diagnostic context at construction (2026-12-13, ogy-a0md): **untested as an agent eval**.
Because error-first and fix-the-class, every v3 finding requires snapshot context;
its registered policy requires category, responsible party and action. Missing
context or policy fails during construction, before rendering. Checks no longer
stamp findings afterward. Deterministic regressions in `tests/test_v3_findings.py`
cover all registered variants at worktree, resolved and unresolved revisions,
registry coverage of code uses, and load, readiness, recursion and projection
failures. Missing context and a planted unregistered code were each seen red.
Finding text and rendered format stay unchanged; direct helper results now carry
their input snapshot. Frozen T1 retains 45 C1c, 14 C4a, 17 C4b, 12 C5d, 2 C5f,
1 C6a, 5 C8a.
Acceptance requires bare `just check` exit 0. No agent comparison ran.

Git discovery review correction (2026-12-13, ogy-saye / ogy-7a6p): **untested as an agent eval**.
Because fix-the-class, all six consumers use Git's `rev-parse --absolute-git-dir`
through git-porcelain's `RealRepo.try_run`, restoring ancestor discovery while
rejecting invalid metadata before locking. The directory writer was
`process_lock._try_once`, which creates `key.parent` before opening `ogy.lock`.
Deterministic regressions: `tests/test_gitdirectory.py`, 21 cases seen red before
the fix and green afterward, using pytest temporary directories for ordinary and
linked checkouts, subdirectories, stray ancestor locks and dangling pointers at
write, read and remove surfaces. Frozen T1 counts match 45 C1c, 14 C4a, 17 C4b,
12 C5d, 2 C5f, 1 C6a, 5 C8a. Acceptance also requires bare `just check` exit 0.
No agent comparison or capture metric measured; no shelf changes.

Shelf inspection path adoption (2026-12-13, ogy-saye): **untested as an agent eval**.
Because one-owner-per-fact, source inspection uses git-porcelain 0.32.1's
`unsafe_repo_path` instead of ogy's local path workaround; credential exclusions
remain ogy policy. Resolution overrides retain child-env and stream-proc at the
existing blueprint-v0.43.0 baseline; no other package version changes.
Deterministic acceptance: `tests/test_v3_observations.py` keeps `.github` and
`.gitignore` inspectable, adds `.gitattributes` and `.gitmodules`, and refuses
metadata aliases and absolute paths before blob reads. `just check` must exit 0;
frozen T1 counts must stay 45 C1c, 14 C4a, 17 C4b, 12 C5d, 2 C5f, 1 C6a, 5 C8a.
No agent comparison or capture metric measured.

Watchdog follow-up: **untested as an agent eval**. Because fix-the-class, ogy's
init, history base, locks, review rounds and scratch copies use shelf's checkout-local
`git_porcelain.real_env.git_dir`, matching `RealRepo`, rather than its ancestor-walking
top-level probe. Existing init scenarios reproduced `NotARepo` before the correction;
init and board scenarios now include an ancestor metadata directory explicitly.
The requested shelf tag range contains only commit `8776ae2d` (inspection guards);
`symbolic_ref` and discovery are unchanged. The old lock already resolved 0.32.0.
The earlier green gate (16:03:37, 2,521 tests) preceded `/tmp/.git`'s filesystem birth
at 16:07:25 during the watchdog run. That non-repository metadata directory made
the probe find Git, shared locks and a land obligation where `RealRepo` found none.
`just install` confirmed 0.32.1 with no sync changes; no temporary-path or ceiling
override was used. The six reported failures and two init cases pass after correction;
all seven frozen T1 counts match. Bare `just check` exits 0: 2,524 Python cases and
38 shell scenarios pass, including the six watchdog failures and ancestor regressions.

Projection cache float correction (2026-12-13, ogy-kq1l follow-up): **untested as an agent eval**.
Because fix-the-class, float cache keys use `float.hex()` to distinguish signed zero
and retain literal types, matching the evidence fingerprint's finite-number distinctions.
The fingerprint refuses nonfinite inputs; their cache keys remain stable and cannot
make evidence pass. Deterministic regressions in `tests/test_v3_evidence.py` cover
`0.0` → `-0.0`, `1.0` → `1`, NaN and both infinities, cache reuse and return to finite
inputs. Signed zero and separately constructed NaN reproduced red before correction.
Acceptance requires zero regression failures, `just check` exit 0 and unchanged
frozen T1 counts. No agent comparison or capture metric measured.
Focused validation: 230 cases pass; all seven frozen T1 counts match acceptance.

Projection cache order correction (2026-12-13, ogy-kq1l follow-up): **untested as an agent eval**.
Because fix-the-class, inline decision cache keys preserve mapping traversal order,
list order and literal types at every depth instead of comparing records by meaning.
The pet-shop readiness regression and twelve nested prescription reorderings in
`tests/test_v3_readiness.py` and `tests/test_v3_assignments.py` failed before the fix
and pass after it. Cached and fresh checks must agree and reordered decision evidence
must block with V1a. Acceptance also requires a green `just check` and unchanged
frozen T1 counts. No agent comparison or capture metric measured.
Validation: 2,508 Python cases pass; the frozen T1 probe matches all seven required counts.

Effective answer projection (2026-12-13, ogy-kq1l): **untested as an agent eval**.
`assignments.py` builds and memoizes selected answers, supersession cycles, surviving
prescriptions and reconstructed options on each snapshot. Its readers cover assignments;
call acceptance and grant use (`calls`, `data`); effective references (`graph`, `reasons`);
approval and content comparisons (`approvals`, `evidence`, `definitions`, `choices`);
and readiness, inspections, protection, transactions and computed work. Candidate
validation keeps its separate options view. Record metadata and generic field readers
cannot expose options, answers or sets, including variable keys; only the codec exports
complete stored content at validation, display and fingerprint boundaries.
Follow-up: typed options and answers are detached read-only records; effects expose
nested mapping proxies and tuples. Mutable metadata exports and prescription values
are detached copies. Candidate builders thaw effects into new records; fixture edits
explicitly replace option data instead of mutating typed views. The pet-shop regression
rejects in-place edits after caching and compares prescriptions and approval findings
before and after a fresh preview. Additional regressions cover nested collections,
metadata exports, prescription exports and snapshot-local cache identity.
Deterministic acceptance: `tests/test_v3_assignments.py` compares assignment fields,
grant use and effective edges for empty history, replacement and partial supersession,
counts one build per snapshot and checks a candidate-only defect under a reviewed id.
`tests/test_v3_model.py` exercises variable keys against every generic reader.
Frozen T1 retains 45 C1c, 14 C4a, 17 C4b, 12 C5d, 2 C5f, 1 C6a and 5 C8a.
Adoption requires `just check` exit 0. No model comparison or agent metric measured.
Initial validation: `just install` and `just check` exit 0; 2,503 Python cases and 38 shell
scenarios pass. Frozen T1 plain check exits 0 and readiness for `flow/launch` exits 1.
Follow-up validation: the three added regression cases and retained completion scenario
pass in the 141-case focused run; frozen T1 counts are unchanged.

Independent readiness closure (2026-12-13, ogy-3cqi): **untested as an agent eval**.
Deterministic coverage in `tests/test_v3_readiness.py`: 36 generated snapshots combine
three grant depths, accepted/unanswered/rejected choices and four defect variants.
A test-side relational fixed point and fault enumerator read only generated entries;
they compare exact finding identities, scope membership and CLI status. Unrelated
defects share areas but never enter the closure. Both a dropped nested grant edge
and an empty finding result fail the same assertion. The existing 30-case granting
table now checks finding inclusion/exclusion for unanswered and rejected variants too.
Focused validation: 68 passing cases; frozen T1 retains 45 C1c, 14 C4a, 17 C4b,
12 C5d, 2 C5f, 1 C6a and 5 C8a. No readiness bug found; no checker changes.
Adoption requires `just check` exit 0. No model comparison or agent metric measured.
Validation: `just check` exits 0; 2,494 Python cases and 38 shell scenarios pass;
`just ogy check` exits 0. Both test files remain under 800 lines.

Exact tracker flags (2026-12-13, ogy-fi13): **untested as an agent eval**.
Question: can a flag prefix enable tracker writes? Deterministic acceptance in
`tests/test_ogy_beads.py` parses directly without tracker access: `--appl` and
`--tra tracker` must exit 2, exact `--apply` must parse, and help must print usage.
The AST guard covers parser constructors and subparser factories in `src/`, `tools/`
and `scripts/`, including imported and assigned aliases; a runtime traversal checks
shared helpers and every generated subparser. Both prefix cases and the repository
guard reproduced red before the fix; all ten focused checks pass. Adoption requires zero deterministic
failures and `just check` exit 0. No model comparison or agent metric was measured.

Historical snapshot file modes (2026-12-13, ogy-ovtp): **untested as an agent eval**.
Question: does every historical entry and base read reject nonregular tree entries before
decoding while preserving revision identity? Deterministic acceptance failures: zero;
eight rejection cases reproduced red before the fix. `tests/test_v3_snapshot.py` passes
66 cases, including real Git symlinks and gitlinks at both entry and base paths,
both regular modes, check/show R1 output, requested revision and resolved commit SHA.
Adoption requires `just check` exit 0 and the unchanged frozen T1 counts, observed as
45 C1c, 14 C4a, 17 C4b, 12 C5d, 2 C5f, 1 C6a and 5 C8a.
No model comparison or capture metric was measured.

Phase 3 barriers and readiness (2026-12-13, ogy-f1eo / ogy-ldge, slice 14):
**untested as an agent eval**. Question: can one full check compose save eligibility,
integrity-only handoff and scoped independent claims without implying receipt-backed
approval? Primary metric: deterministic acceptance failures; adoption requires zero,
`just check` exit 0 and unchanged frozen T1 counts. The acceptance tests were seen
red against the previous CLI. T1 now exits 0 plain and 1 ready; findings remain
12 C5d, 2 C5f, 14 C4a, 17 C4b, 1 C6a, 45 C1c and 5 C8a.
Coverage, prior exit dependencies and proposed display choices:
[P3-readiness](P3-readiness/README.md), `tests/test_v3_readiness.py` and the existing
P5/projection regressions. No model comparison or capture metric is claimed.
Later receipt validation and the T1 fold remain the plan's next boundaries.
Validation: `just check` exits 0, 2,373 Python cases and 38 shell scenarios pass;
`just install` and `just ogy check` exit 0. Deterministic acceptance failures: zero.
Review follow-up: nested identity prescriptions (including ancestor ids) and
projected V1a evidence display regressions were seen red, then repaired; expanded
targeted suite: 243 passing cases. An existing effective-prescription case also
guards identical-content recursion stopping; readiness/assignment suite: 112 passing.
Final review `just check` exits 0: 2,434 Python cases and 38 shell scenarios pass;
T1 plain 0, readiness 1, all seven counts unchanged; `just ogy check` exits 0. Still
untested as an agent eval; details in [P3-readiness](P3-readiness/README.md).

Phase 3 computed work (2026-12-13, ogy-1ebi, slice 13): **untested as an agent eval**.
Question: can snapshot findings and effective decision facts derive overlapping work
labels while preserving agent research, parked holes and independent pending/effective
meaning? Primary metric: deterministic acceptance failures; adoption requires zero,
`just check` exit 0, and frozen T1 counts 14 C5d/C5f and 32 C4/C6 unchanged.
Coverage: `tests/test_v3_work.py`; existing finding/readiness assertions in
`tests/test_v3.py` and `tests/test_v3_checks.py` now select finding metadata rather
than treating the appended work display as diagnostics. The initial gate failed on
the absent work module. The first implementation preserved findings but exposed
32 failures in those two output selectors; the selectors retain all finding checks.
T1 probe: hole 46, to ask 18, waiting 5, parked 0, settled 0; counts overlap per work
item (finding obligations plus decision facts). Its 31 reason findings remain agent
research. Observation 45 and single-option hints five are unchanged.
Proposed choices and plain-loading settlement limits are in `design-v3.md`,
"Computed work display (proposed, slice 13)". No model comparison, owner-load metric,
production receipts or durable history activation is claimed.
Corrected `just check` exited 0: 2,358 Python cases and 38 shell scenarios passed,
including 19 computed-work cases. `just install` and `just ogy check` passed.
Final review reproduced and corrected a same-id proposed effect change missing its
waiting label; the regression compares effects with the shared typed choice reader.
The effective-view AST guard also caught direct selection in the new consumer;
proposal selection now stays at the existing candidate-accessor boundary.
Review corrections: candidate projections no longer unsettle unchanged approved
meaning when they reuse its option id; effective deferrals also park a decision's
own waiting item. Every work-display line now begins `status:` so the original
finding-code probe remains stable. Three regressions were seen red, then green
(23 computed-work cases). The T1 probe preserves exactly 45 C1c, 14 C4a, 17 C4b,
12 C5d, 2 C5f, 1 C6a and 5 C8a; its status headline is unchanged. These corrections
remain **untested as an agent eval**.

Slice 12 security corrections (2026-12-13, ogy-1w4a; typed accessor guard ogy-kq1l):
**untested as an agent eval**. Primary metric: deterministic regression failures;
acceptance requires zero, `just check` exit 0, and T1 counts 14 C5d/C5f, 32 C4/C6,
45 C1c and five C8a unchanged. Five new regression cases failed before correction.
Coverage: `tests/test_v3_protection.py` (final projection, raw activation, unresolved
whole effects, returned removal reservations, owner and delegated happy paths) and
`tests/test_v3_model.py` (typed accessor and a seeded AST guard against bypass reads).
Loading trust remains deferred to rows 19 and 21; durable reservations to ogy-sr30.
No agent comparison or owner-load measurement was run.
Corrected `just check` exited 0: 2,339 Python cases and 38 shell scenarios passed.
T1 stayed at 14 C5d/C5f, 32 C4/C6, 45 C1c and five C8a. `just ogy check` passed.
The size gate counts token-bearing source lines, excluding blanks, comments and
docstrings; `links.py` now has 396 physical lines and 350 counted source lines.

Phase 3 R3 protected meaning (2026-12-13, ogy-1w4a, slice 12): **untested as an agent eval**.
Question: do forged assent, protected-history edits, unresolved activation and exceeded
authority refuse the entire batch while legitimate owner/delegated answers pass?
Primary metric: deterministic acceptance failures; adoption requires zero, `just check`
exit 0 and unchanged frozen T1 counts (14 C5d/C5f, 32 C4/C6).
Coverage: `tests/test_v3_protection.py`, including shop five → proposed/pending three.
Initial gate failed on the intentionally absent R3 module. Interface choices are marked
proposed in `docs/thoughts/rethink/design-v3.md`. No agent comparison or owner-load
measurement was run. The full gate passed 2,319 Python cases and 38 shell scenarios.
Final review added a distinct-identity regression for multiple historical options;
the acceptance threshold remains zero failures after that correction. T1 is unchanged:
14 C5d/C5f, 32 C4/C6, 45 C1c and five C8a. `just install` and `just ogy check` passed.
Final corrected `just check` exited 0: 2,320 Python cases and 38 shell scenarios passed,
including 47 protected-meaning cases. Grants and receipts remain synthetic trusted
snapshot inputs; production issuance, persistence and authority integration are later slices.

Slice 11 review corrections (2026-12-13, ogy-9ncx): **untested as an agent eval**.
Primary metric: deterministic regression failures; acceptance requires zero,
`just check` exit 0 and frozen T1 counts 14 C5d/C5f, 32 C4/C6, 45 C1c, five C8a.
The initial gate reproduced ten regression failures: missing inspection coverage,
unmarked preview eligibility, repeated-answer bindings and main-ordered evidence.
Saving validation now requires coverage per member; unchecked previews cannot save.
Binding selection ignores empty superseded projections beside a surviving projection.
Prescription order stays intact for evidence; fingerprint canonicalisation alone
ignores effective-prescription order. Coverage is in `tests/test_v3_inspections.py`
and `tests/test_v3_evidence.py`. T1 counts were checked and remain unchanged.
The corrected gate passed all behavioral cases; its sole failure was the finding-site
guard rejecting a conditional variant expression. That site now uses the required
explicit variant lookup. No agent comparison or owner-load metric was measured.
Final `just check` exited 0: 2,273 Python cases and 38 shell scenarios passed.

Phase 3 R2 stale inspection (2026-12-13, ogy-9ncx, slice 11): **untested as an agent eval**.
Question: do stale inspected targets, absence assertions and displayed bindings refuse
the entire preview, while unrelated edits pass? Primary metric: deterministic acceptance
failures; adoption requires zero, `just check` exit 0, and unchanged frozen T1 counts
(14 C5d/C5f and 32 C4/C6). `tests/test_v3_inspections.py` covers shop hold changes,
case/NFD collisions, typed canonical fingerprints, effective option projections,
field-specific bindings, whole-target scope, malformed records and CLI nonwrites.
Initial gate failed on the absent inspection module. Whole-target scope and the
batch-carried interface are documented as proposed, slice 11 in design-v3.md.
The next gate found the marker-classification guard; tagged serialization and absence
classification now live in `values.py`. The first complete gate passed all 29 initial
inspection cases: `just install` and `just check` exited 0 (2,261 Python tests and
38 shell scenarios). The expanded 30-case suite also requires effective no-effect options
to display unchanged targets, retaining those options in the shared projection view.
Adoption requires this expanded suite and the final gate green. Frozen T1 retains
14 C5d/C5f, 32 C4/C6, 45 C1c and five C8a findings; no count changed.
No agent comparison, capture-quality or owner-load metric was measured.

Slice 10 effective identity projection correction (2026-12-13, ogy-xjmg): **untested as an agent eval**.
Question: do reservation and collision checks ignore superseded creates while retaining effective
and unanswered alternatives? Because one-owner-per-fact, projections reuse `assignments.py`'s
surviving prescriptions rather than introducing another supersession filter.
Primary metric: deterministic regression failures; adoption requires zero, `just check` exit 0,
and unchanged T1 counts: 14 C5d/C5f, 32 C4/C6, 45 C1c and five C8a.
Two of six new transaction cases reproduced red (superseded reservation and collision);
the effective and unanswered controls already refused R1 correctly. All 141 focused
transaction, assignment and choice cases passed after correction, including frozen T1.
The first full gate caught an import cycle; the effective-view function is now supplied
by the existing check composition root. Expanded regressions require candidate semantic
checks and unreviewed alternatives of answered decisions to remain projected; only
identity checks use the surviving prescription view. Duplicate answer ids still fail R1
before projection. No owner answer or agent metric was measured.

Slice 10 review corrections (2026-12-13, ogy-xjmg): **untested as an agent eval**.
Primary metric: deterministic regression failures, required zero and `just check` exit 0.
`tests/test_v3_transactions.py` reproduces projected reservation bypass, loader/preview
area disagreement and unbound record-fill crashes; six cases failed before correction.
Direct and projected identities now share reservation/collision validation. The shared
area schema admits `unknown` (proposed, slice 10); unbound record fills remain holes.
The regression table walks every declared patch field with a fill and with `unknown`.
The first gate found a recursive helper annotation error and a return-count lint error;
both are corrected. Two existing tests rejected an initial area-schema narrowing;
the final rule preserves their explicit unknown-placement contract instead.
No agent comparison, owner answer or capture metric was measured.
Focused transaction/model acceptance after correction: 141 cases passed. T1 retains
14 C5d/C5f, 32 C4/C6, 45 C1c and five C8a findings.
Final `just check` exited 0 with 2,226 Python cases and 38 shell scenarios passing;
test-helper lazy-import lint and ordering findings were corrected before that run.

Phase 3 R1 transaction integrity (2026-12-13, ogy-xjmg, slice 10): **untested as an agent eval**.
Question: can a candidate batch reject structural errors atomically while keeping semantic holes?
Primary metric: deterministic acceptance failures; adoption requires zero and `just check` exit 0.
`tests/test_v3_transactions.py` covers a mid-batch shop failure with byte-identical files and
unchanged memory, T1 partial saveability, whole-batch link resolution, duplicate/case/Unicode
identities, patch types, schema-bound fills, exact flags and R1 agent responsibility.
Initial test collection was red for the absent transaction API; the first implementation
exposed a missing structured collection field path, now corrected. Interface choices are
marked proposed in design-v3 §3. No agent comparison, capture trial or owner answer ran.
Focused acceptance: 37 transaction cases passed. The full gate's first run passed
2,196 Python cases but rejected lint and test-data annotations; these were corrected.
Additional coverage checks imported whole-sets fills, malformed nested patch targets,
reserved removed ids and null supplied to a boolean fill (R1, unlike explicit patch deletion).
T1's CLI probe retains 14 C5d/C5f, 32 C4/C6, 45 C1c and five C8a findings; exit 1
still reflects its existing blockers. Final `just check` exited 0: 2,199 Python tests
and 38 shell scenarios passed, with lint, types, architecture and size checks green.

Slice 9 whole-sets fill correction (2026-12-13, ogy-z5gn): **untested as an agent eval**.
`child("sets")` erased a typed whole-sets `FillValue` during effect comparison and
single-option fill detection. Both readers now retain the typed value; target
enumeration in assignments and links still correctly has no targets for an unbound fill.
Three of four new deterministic cases reproduced red; all 32 choice cases now pass,
including equal versus distinct fill names and the frozen T1 counts: 14 C5d/C5f,
32 C4/C6, 45 C1c and five C8a. Adoption also requires `just check` exit 0.
The first full gate found a test-data type annotation error, now corrected.
No agent arms or capture-quality metric were measured.

Slice 9 review corrections (2026-12-13, ogy-z5gn): **untested as an agent eval**.
Root cause: independent knownness checks excluded unknown but admitted unbound fills.
Deterministic regressions in `tests/test_v3_choices.py`, `tests/test_v3_model.py`,
`tests/test_v3_approvals.py` and `tests/test_v3_evidence.py` cover structural/scoped
C5c, C10a, V1a, every declared patch field and the knownness architecture guard.
The guard was seen red with a sentinel-only check planted in flows, then green
after restoring `is_known`. Adoption requires `just check` green and unchanged
T1 counts: 14 C5d/C5f, 32 C4/C6, 45 C1c and five C8a hints.
The T1 CLI probe retains exactly those counts (exit 1 for its existing blockers).
The full Python test gate passed 2,158 cases; final gate validation also checks
the corrected import ordering. The only initial gate failure was import sorting.
No agent arms or capture-quality metric measured this correction.

Phase 3 coverage and choice hints (2026-12-13, ogy-z5gn, slice 9): **untested as an agent eval**.
Question: do C7a/C8a surface unanswered pains and weak alternatives without blocking
check or readiness or changing C6b consumers? Primary metric: deterministic acceptance
failures; adoption requires zero, `just check` green, five T1 single-option hints and
unchanged blocking counts. No agent arms, scoring or capture-quality comparison ran.
Seventeen of the initial 22 scenarios failed before implementation.
`tests/test_v3_choices.py` covers effective named deferrals versus pending/unchosen ones,
typed literal comparisons, missing alternatives, pair identities, fill-in versus unknown,
plain/scoped exit codes and full-check option projection with parent differences.
The proposed interpretations and field marker are recorded in design-v3's slice 9 section.
Frozen T1 adds exactly these hint lines (the displayed metadata is omitted here):

```text
C8a decision/live-access single option without a fill-in; provide alternatives
C8a decision/refresh-policy single option without a fill-in; provide alternatives
C8a decision/resume-eligibility single option without a fill-in; provide alternatives
C8a decision/selection single option without a fill-in; provide alternatives
C8a decision/worker-restrictions single option without a fill-in; provide alternatives
```

Blocking counts remain 14 C5d/C5f, 32 C4/C6 and 45 C1c; 96 findings total.
No T1 entry changed. No grants are implemented; the T1 fold's decision 2 may change
who answers hints later.
Focused validation after the parser/value extraction: 133 scenarios pass across
`test_v3_choices.py`, `test_v3_model.py` and `test_v3_evidence.py`; the 26 coverage/choice
cases include typed list order, equal removals, equal deferrals and an immutable reviewed
deferral after candidate edits. The first full gate passed 2,113 tests and failed only
the spelling of the new type, now renamed `FillValue`. Typed values moved to
`src/ogy/v3/values.py` to retain the source-file cap. `just install` exits 0.
The next gate passed 2,117 tests but rejected a redundant import alias, now removed.
The corrected `just check` exits 0: 2,117 Python scenarios and 38 shell scenarios pass,
with lint, types, architecture and source caps green. Deterministic acceptance failures:
zero. `just ogy3 check evals/T1-capture/sol/entries` exits 1 for the preserved 91
blocking holes, with exactly the five new hints above. `just ogy check` exits 0.

Slice 8 review corrections (2026-12-13, ogy-pl2c): **untested as an agent eval**.
Primary metric: deterministic acceptance failures; adoption requires zero regression
failures, `just check` green and frozen T1 unchanged. Four regression cases failed
before correction: a combining mark after stock, an option replacing stock with goods,
and a second route without via whose access text is empty or whitespace-only.
All 35 cases in `tests/test_v3_definitions.py` now pass. C3a uses NFC/case-folded
word identity with its glossary owner and treats Unicode marks as word characters.
C2b owner pairs and C5h route IDs are also tested as independent identities.
Every declared entry receives route checks independently of via. Frozen T1 remains
91 findings: 14 C5d/C5f, 32 C4/C6 and 45 C1c. No agent comparison ran.
The first gate passed tests but found two type errors in the new route fixtures;
their entry lists now use typed record data rather than appending to a union value.
`just install` and the corrected `just check` exit 0; the gate passes 2,091 Python
scenarios and 38 shell scenarios. Deterministic acceptance failures: zero.

Phase 3 definition and route hints (2026-12-13, ogy-pl2c, slice 8): **untested as an agent eval**.
Question: do literal definition, avoided-word and route hints surface the shop cases without
blocking check, readiness or loading? Primary metric: deterministic acceptance failures;
adoption requires zero, `just check` green and frozen T1 unchanged. No agent arms or scoring ran.
`tests/test_v3_definitions.py` covers duplicate term/fact owners, allowed words, case and
canonical Unicode equivalence, whole-word boundaries, quoted/code text, typed unknown,
effective content and parent-diffed options, route participant/access gaps and registry severity.
Eleven of the first seventeen cases failed before implementation. The completed suite has
25 cases. The unmodified shop is the negative probe; independent changes introduce stock,
an identical competing animal definition and a route from a visitor to the clerk's action.
Each hint remains save/load compatible and nonblocking in plain check and readiness.
Frozen T1 retains 91 findings: 14 C5d/C5f, 32 C4/C6 and 45 C1c; no count changed.
Proposed slice 8 matching choices are in `docs/thoughts/rethink/design-v3.md`.
The first full gate exposed one type-narrowing error and two Unicode string lint errors;
these were corrected. A broadened duplicate-fact scenario also needed an explicit reason
for its new data owner, so that its C4c hole did not confound the nonblocking hint test.
All 25 focused cases pass. `just install` and `just check` exit 0; the full gate passes
2,081 Python scenarios and 38 shell scenarios, including the P5 and shared-path guards.
No agent comparison or capture-quality metric changed.

Slice 7 repeated selection and containment notice (2026-12-13, ogy-zq78): **untested as an agent eval**.
Deterministic adoption requires zero regression failures, `just check` green and frozen T1
retaining 14 C5d/C5f, 32 C4/C6 and 45 C1c. Nine regression cases initially failed:
eight identical/different repeated `--run` selections across separated and equals forms,
plus the missing JSON scope notice. Repeated flags now fail before snapshot loading;
the scope notice states that evidence reports the run exit and detached descendants are
not tracked. Containment is unchanged; design-v3.md documents the declared runner boundary.
Frozen T1 retains all stated counts. `just check` exits 0, with 2,056 Python scenarios
passing, including the nine regression cases. No agent comparison ran.

Slice 7 security review corrections (2026-12-13, ogy-zq78): **untested as an agent eval**.
Deterministic adoption requires zero regression failures, `just check` green and frozen T1
retaining 14 C5d/C5f, 32 C4/C6 and 45 C1c. The expanded `tests/test_v3_execution.py`
initially reproduced 50 failures; all 220 scenarios pass after correction. Coverage includes
case-folded and canonically equivalent Unicode destinations (directories and file/directory
conflicts included), rejection before copying or reading blobs, copied runner Git blob identity,
empty and conflicting execution flags in both orders, missing required runner as R1, late
success/failure despite a shelf completion report, and child/grandchild cleanup on timeout.
Every launched test adapter is a fixture under `tmp_path`. Shelf is unchanged; its polling
deadline defect is in `packages/stream-proc/src/stream_proc/runner.py:71`.
Frozen T1 retains 12 C5d, 2 C5f, 14 C4a, 17 C4b, 1 C6a and 45 C1c, with no V1 findings.
The first full gate also exposed two reference-test contracts missing their now-required
runner; those fixtures now declare one while preserving their missing-reference assertions.
All 2,048 Python scenarios pass in the full test gate. Final adoption still requires
`just check` exit 0 at handoff. No agent comparison or capture-quality metric changed.

Phase 3 V1b selected execution (2026-12-13, ogy-zq78, slice 7): **untested as an agent eval**.
Question: can an explicit trusted revision adapter report bound results without implicit execution?
Primary deterministic metric: acceptance failures, required zero; adoption also requires
`just check` green and frozen T1 retaining 14 C5d/C5f, 32 C4/C6 and 45 C1c findings.
`tests/test_v3_execution.py` exercises the shop expiry-boundary fixture, pass, fail,
timeout/unavailable, untrusted/not-run, revision-only trust and code, minimal launch environment,
temporary writes, unsafe-tree refusal before blob reads, exact flags, selection validation,
nonexecution in plain check/readiness/help and JSON V1a evidence display. An existing failed
claim initially shadowed a passing rerun; the CLI regression now verifies replacement of
the selected in-memory claim while preserving other claims. Initial collection
failed for the absent execution module. All 41 execution scenarios now pass; `just install`
and `just check` exit 0, with 1,869 Python scenarios green. Frozen T1 is unchanged:
12 C5d, 2 C5f, 14 C4a, 17 C4b, 1 C6a and 45 C1c, with no V1 findings.
The proposed configuration and result protocol are in design-v3.md, “proposed, slice 7”.
No agent arms, blind scoring or capture-quality measurements ran. Follow-up: durable
evidence persistence and authority remain later phase 3 rows. No tracker actions or KB answers.

Slice 6 review corrections (2026-12-13, ogy-olcg): **untested as an agent eval**.
Deterministic adoption requires zero regression failures, `just check` green and frozen T1
retaining 14 C5d/C5f, 32 C4/C6 and 45 C1c. The initial review scenarios produced five failures:
superseded decision-hosted evidence, absent/null input values, whitespace runner and the raw-choice
access guard. Evidence now binds effective prescriptions through assignments.py; inputs require
known content and a present parameter value; blank host, runner and code bindings fail R1.
The guard covers raw choice reads outside the effective builder and candidate/model parsers.
Call acceptance, grounding and data links now consume effective answers too. The v3 suite passes
584 scenarios, including 58 evidence scenarios; frozen T1 retains all counts. This partially
addresses ogy-kq1l: a single immutable projection per snapshot and durable history derivation
remain outside this slice. Repository validation: `just check` exits 0.
No agent runs, scoring or capture metrics changed.

Phase 3 V1a evidence freshness (2026-12-13, ogy-olcg, slice 6): **untested as an agent eval**.
Question: can a recorded result certify only its exact host, inputs, runner and commit snapshot?
Primary deterministic metric: acceptance failures, required zero; adoption requires `just check`
green and frozen T1 retaining 14 C5d/C5f and 32 C4/C6 findings. `tests/test_v3_evidence.py`
covers independent binding mutations, unavailable and unknown bindings, type-only changes,
five-day evidence versus the three-day option projection, immutable revision-reader wiring,
agent rerun work, complete occurrence paths, detached records and plain-check nonexecution.
The initial test collection failed because the evidence module did not exist; 48 focused cases
now pass. Explicit in-memory claims/results are documented as “proposed, slice 6” in design-v3.md.
Disabling V1a in memory makes 45 of 48 scenarios fail. Frozen T1 retains 91 findings:
12 C5d, 2 C5f, 14 C4a, 17 C4b, 1 C6a and 45 C1c; no V1a additions.
No agent arms, blind scoring or capture-quality measurement ran. Execution remains slice 7.

Slice 5 schema-typed unknown regression (2026-12-13, ogy-iyeb): **untested as an agent eval**.
Primary deterministic metric: regression failures, required zero; adoption also requires `just check`
green and frozen T1 retaining 14 C5d/C5f, 32 C4/C6 and 45 C1c findings. Loaded `says` and `label`
equal to `unknown` and the raw-comparison guard reproduced three failures before the fix.
Schema types now govern sentinel parsing, including effective answer patches; consumers read typed
values. Tests cover every text field, unresolved reasons, references, values and picks, literal prose
approval, and the absence of raw sentinel comparisons outside the parser. Existing missing-description
scenarios now use empty text; synthetic unresolved values use the sentinel or schema parser.
The focused v3 suite passes 526 scenarios. Frozen T1 retains exactly 14 C5d/C5f, 32 C4/C6,
45 C1c and no C10a findings.
No agent arms, blind scoring or capture-quality measurement ran.

Phase 3 C10a approved meaning (2026-12-13, ogy-iyeb, slice 5): **untested as an agent eval**.
Question: does claimed meaning match surviving effective answer content without approving pending proposals?
Primary deterministic metric: acceptance failures, required zero; adoption requires `just check` green
and frozen T1 preserving 14 C5d/C5f, 32 C4/C6 and 45 C1c findings. Scenarios in
`tests/test_v3_approvals.py` cover missing approval only on explicit requests, effective five days
beside pending three, changed meaning, bounded supersession, ordered and typed values, nested
paths, removed fields, unknown sentinels, owner responsibility and parent-diffed option projections.
Initial collection failed for the absent claim input. Disabling C10a in memory subsequently
made 14 of 20 scenarios fail, confirming the guards observe the missing behavior.
Frozen T1 retains 91 findings: 12 C5d, 2 C5f, 14 C4a, 17 C4b, 1 C6a and 45 C1c; no C10a.
Choice: explicit in-memory entry-field requests, documented as “proposed, slice 5” in
`docs/thoughts/rethink/design-v3.md`. No agent arms, blind scoring or capture-quality measurement ran.
Follow-up: durable history and authority projection remain planned in phase 3 rows 17–19 and 26;
claim display remains row 14. No tracker action or KB answer is part of this slice.

Slice 5 review (ogy-oh0h, ogy-oxop): **untested as an agent eval**. Five new approval cases
reproduced red: absent/unknown picks selecting a reserved option, and nested rewrites between
boolean, integer and float literals. The superseded `answer.chose` claim already failed correctly
and now has an explicit regression. `tests/test_v3_model.py` checks recursive typed comparison;
`tests/test_v3_snapshot.py` covers reserved ids on load/projection, typed unresolved fields,
unknown references without shared graph nodes, deletion null and quoted prose round trips.
`tests/test_v3_checks.py` keeps unresolved moves incomplete and prevents unknown targets from
satisfying a state's onward-action obligation. Frozen T1 retains all 91 findings with the counts above.
One comparator now serves prescriptions, approval, option rewrites and reviewed call content;
one typed selection method serves all local pick consumers. Existing sibling and self-patch
regressions remain in `tests/test_v3_patches.py`. Adoption still requires the gate and unchanged
T1 counts above; no agent measurement ran.

Stable v3 finding identities (2026-12-13, ogy-nmch): **untested as an agent eval**.
Question: do registered rule variants and structured occurrences preserve independent failures
without treating diagnostic rewording as a change? Primary deterministic metric: acceptance
failures, required zero; adoption requires `just check` green and frozen T1 retaining 14 C5d/C5f,
32 C4/C6 and 45 C1c findings. `tests/test_v3_findings.py` covers missing descriptions beside
missing starts, two unexplained guards, rewording without a delta, registered emit sites and
duplicate answer ids. The first three defect scenarios reproduced red before implementation.
`tests/test_v3_snapshot.py` covers atomic rejection of duplicate qualified subjects in loaded
and projected inputs, preservation of the original index and repeated local ids across flows.
The deterministic T1 probe retains 91 unique keys: 12 C5d, 2 C5f, 14 C4a, 17 C4b, 1 C6a and
45 C1c. No hidden T1 collisions were exposed; no counts rose. No agent arms, scoring or
capture-quality measurement ran; agent effectiveness remains unmeasured.
Review follow-up: both supplied regressions were seen red: reviewed outcomes in an added
option vanished from the delta (readiness returned zero), and duplicate chosen option ids
in a projection raised `ValueError`. Regressions now cover both loaded and projected ids,
full nested option/patch/map/list paths, and alias-safe runtime constructor validation.
The occurrence audit also restored step/outcome prefixes for guards, moves and coverage.
These remain deterministic checks, **untested as an agent eval**.

Phase 3 C9d conflicting assignments (2026-12-13, ogy-vsf9, slice 4) is **untested as an agent eval**.
Question: do effective prescriptions detect incompatible overlaps without activating pending proposals?
Primary deterministic metric: acceptance failures, required zero; adoption requires `just check` green
and frozen T1 preserving its 14 C5d/C5f, 32 C4/C6 and 45 C1c findings. Scenarios in
`tests/test_v3_assignments.py` cover equality, sparse fields, ordered lists, typed literals, removals,
explicit answer/target/field supersession, pending answers, order independence, supplied reviewed
content, parent-diffed options and closure reach. Conflict cases and parent supersession/closure
cases were seen red first. The shop probe keeps agreed five days while three is pending.
No agent arms, scoring or capture metric ran. In-memory answer projection and comparison choices
remain proposed in `docs/thoughts/rethink/design-v3.md`; durable history is outside slice 4.
Review regressions (untested as an agent eval): readiness reads only surviving reviewed
prescriptions; obsolete superseded references cannot import C6a. Two- and three-member
supersession cycles produce an owner-facing C9d and preserve every conflicting value.
All five regression cases were seen red first in `tests/test_v3_assignments.py`.
Replay C adds candidate old/new options to the ready shop: answered decisions follow only
effective prescriptions after supersession, while unanswered decisions still follow every option.
Both closure and CLI readiness are covered in `test_ready_shop_follows_only_live_decision_options`;
the answered case reproduced the stale candidate reference before the fix. Untested as an agent eval.
Phase 2 closure scenarios in `tests/test_v3.py` now require rejected candidate references to stay
outside answered closure, retaining all unanswered options and effective accepted-gap references.

Phase 3 C1c observations (2026-12-13, ogy-kmhq, slice 3) are **untested as an agent eval**.
Question: can sources be inspected at immutable revisions without checkout leakage or blocking
structure? Primary deterministic metric: acceptance failures, required zero; adoption also requires
`just check` green and all 46 frozen T1 finding identities preserved. The new source scenarios were
seen red before implementation. They cover revision/location/anchor holes, unavailable trees/blobs,
checkout file and directory symlinks, committed non-files, unsafe paths, parent-diffed options and
observation-only blocking. T1 adds exactly 45 C1c findings at unknown source revisions, keeping its
14 C5d/C5f and 32 C4/C6 findings. [Probe and finding list](T1-capture/sol/v3-observations.md).
No agent arms, scoring or capture metric ran. Source syntax remains proposed in design-v3.md.
Review regressions (untested as an agent eval): commit, tree and blob replacement refs cannot
certify source anchors or alter `--rev` entries; `.github/` and `.gitignore` sources are inspected.
All five new replacement/path scenarios reproduced red before the fix. The shared repository
factory disables replacements through shelf's per-instance environment; process environment is unchanged.

Slice 2 replay D (2026-12-13, ogy-3eqp) is **untested as an agent eval**.
Question: do R1 refusals preserve the requested revision and every known resolved commit?
Primary deterministic metric: acceptance failures (required zero); adoption requires `just check`
green and frozen T1 retaining 14 spawn plus 32 C4/C6 findings with unchanged identities.
`tests/test_v3_snapshot.py` covers both `check` and `show`: unsupported saved `ogy-v99`
base, unavailable revision, and missing tree or entry directory after resolution. The base and
unavailable-revision cases were seen red first. No agent arms, scoring or capture metric ran.

Phase 3 structured claim findings (2026-12-13, ogy-3eqp, slice 2) are **untested as an agent eval**.
Question: can claim category, snapshot, repair responsibility and next action be added without
changing finding identities, option differences or explanation edges? Primary deterministic metric:
acceptance failures, required zero; adoption also requires `just check` green and frozen T1 retaining
14 C5d/C5f plus 32 C4/C6 findings. New scenarios in `tests/test_v3_findings.py` were seen red first.
Coverage includes all four claim categories, hints and integrity, explicit snapshot propagation,
option-parent differences, message-independent repair instructions and CLI display. Existing P5
regressions remain required. No model arms, scoring or capture metric was run; the agent-eval
protocol remains unrun. Repair responsibility is proposed in design-v3.md, not an owner answer.

The slice 2 authority review fix (2026-12-13) remains **untested as an agent eval**.
Question: do answer-only repairs reach the owner while structural repairs retain agent responsibility?
Primary deterministic metric: acceptance failures (required zero); adoption also requires `just check`
green and identical frozen T1 finding identities (14 call and 32 C4/C6 findings).
Nine regressions were seen red before the fix: unknown expiry/deadline, missing/malformed/invalid
answer selections, accepted limitations, loader R1 on both commands and invalid-readiness C1 metadata.
A dangling-reference regression passes. No grant is inferred; the default grant awaits T1 fold decision 2.
Coverage: `tests/test_v3_findings.py`; no agent arms, scoring or capture metric was run.

Phase 3 snapshot context (2026-12-13, ogy-sh1w) is **untested as an agent eval**.
Deterministic acceptance: `tests/test_v3_snapshot.py` rejects unsupported formats
and unavailable revisions, changes grounding through the constitution selector,
preserves context in option projections, and reads T1's base and entries from one
explicit snapshot. New cases were seen red before implementation. Frozen T1 keeps
14 C5d/C5f and 32 C4/C6 findings. Adoption rule: all acceptance cases and `just check`
must pass; no capture metric, model comparison, or approval/history claim is made.
Question: can snapshot selection change context without silently mixing versions?
Primary deterministic metric: acceptance failures, required zero. No agent arms or
runs were conducted; the agent-eval protocol remains unrun.

Slice 1 review regressions (`tests/test_v3_snapshot.py`, ogy-sh1w) cover sibling
context for relative, absolute and default directories, including `..`, and reject
unsupported revision context despite a valid working-copy symlink target.
Both bypasses were reproduced before the fix. These are deterministic regressions;
the change remains untested as an agent eval, with the same zero-failure adoption rule.

Slice 1 second review regressions (`tests/test_v3_snapshot.py`, ogy-sh1w) cover
repository discovery from the process directory when the target links to another
repository, lexical containment, and refusal of tree and blob revisions (exit 2).
The new scenarios failed before implementation; commit selection now precedes all
tree reads. Untested as an agent eval; the zero-failure adoption rule and frozen
T1 counts remain unchanged.

Status: **record**. One row per eval, newest first. Each row: the question, the arms, n, what moved, the verdict and
what it left open. Metric definitions and their history: [metrics](metrics.md). How to run one: [protocol](README.md).
Full outputs stay in the eval's own folder under `evals/`; probes are in `docs/probes/`.

| Eval | Question | Arms (n) | What moved | Verdict | Left open | Folder |
|---|---|---|---|---|---|---|
| (untested) 2026-12-15 | ogy-e9kc: the v3 check of a large base is faster; the ten-second target is not yet met | none: a speed change to the v3 checker, not an eval | `Snapshot.derive` (a projected option snapshot adds only the entries its effects touch, from an index `check` rebuilds once; any other snapshot is rebuilt in full as before), one check per projected state, `same_projection` compares entries by identity first, identity clashes by lookup, `Record.value` reads one key, `Finding.identity` computed once | Untested as an agent eval. Findings were compared with `origin/main` only where it finishes: byte-identical (391 findings, with details and identities) on a 250-entry slice of the converted own base, and the same count (354) at 200 entries; at 400 and 651 entries there is no baseline. Processor time on that base (651 entries, converted by the PR #93 converter from `docs/kb`): 200 entries 22 s to 1.1 s; 651 entries more than ten minutes (lane D's run, stopped) to about 27 s. `tests/test_v3_check_scaling.py` counts checks and entry additions on a grown pet shop (both counts fail on the old code; the check count also fails when projection is skipped), compares incremental projection with a full rebuild on five cases, and covers an in-place edit, a repaired duplicate step and the expiry of the trusted index | The target (under 10 s at 651 entries) is **not met**: the whole `plain_check` (about 0.2 s) still runs once per projected state (138 states), and the flow, state and per-entry checks rebuild their indexes each time; the next step is checking a projected state incrementally |
| (untested) 2026-12-15 | ogy-v6jr, ogy-6vmo: bats negations that can fail; tests that run the v3 CLI read a per-worker copy of the fixtures | none: test-only change; no ontology, skill, checker or eval script changed | `run ! grep` in the four `tests/shell` suites (`bats_require_minimum_version 1.5.0`); session fixtures `v3_fixtures` and `t1_capture` in `tests/conftest.py` copy `tests/fixtures/v3` and `evals/T1-capture` once per worker | Untested as an agent eval; proved by shellcheck clean on `tests/shell`, a mutation of each negated assertion failing its test, and 20 parallel runs of the v3 suite (2782 tests each) all passing | The CLI takes an exclusive lock on the folder it reads, so two workers on one shared fixture got `base busy` (the flake in `test_changed_shop_hold_rejects_entire_batch`); the `--rev HEAD` cases still read the repository's own folder because they read Git |
| (untested) 2026-12-15 | ogy-x2sn: tests and eval scripts leave no temporary folders behind | none: the naming eval's scripts (`evals/naming/v2/run.sh`, `score.sh`) only gain `trap 'rm -rf "$work"' EXIT`; their results and scoring are unchanged | A session-scoped conftest fixture gives the test session its own `TMPDIR` and fails the session at its end when anything is left in it | Untested as an agent eval; proved by a probe test that leaked one `mkdtemp` (fails serial and under xdist), two full runs with a private `TMPDIR` (4293 tests, nothing left), and the bats suites with a teardown that the traps' removal fails | The ~1,350 `/tmp/tmp.*` folders on the RAM disk came from the two scripts' `mktemp -d` (each held `answer.md`, `key.md`, `exercise.md`); the bats suites run the scripts with `TMPDIR` inside the test folder and fail a test that leaves anything in it (removing either trap fails its suite: 9 and 5 tests). The pytest guard sees only what the test session makes, not other gate steps
| (untested) 2026-12-15 | ogy-tk6v: every input path the v3 help documents for `put` is tested end to end through the CLI (`--file`, YAML and JSON, preview and save); a tripwire fails when the help documents standard input or a verb is added without its input-path tests | none: tests only | The paths are read from the parser; `--file -` is refused cleanly while standard input is undocumented | Untested as an agent eval; proved by `tests/test_v3_input_paths.py` (mutations checked: the help gains a stdin line; a new `--batch` argument) | v3 has no `answer` verb yet and `put` documents no standard input; the tripwire says where to add them. ogy-zsdu rides along: the pinned-description test compares with stdio minus exactly the two flag fragments
| (untested) 2026-12-15 | ogy-a7ki: a pinned `build_v3` tool's description no longer names `--repo` or `--rev` | none: tests only | The usage line argparse-mcp puts in each description loses `[--repo REPO]` and `[--rev REV]` when the server is pinned; the stdio server keeps them | Untested as an agent eval; proved by `tests/test_mcp_v3.py` (one mutation checked: the rewrite removed) | The rest of the usage text is argparse-mcp's own |
| (untested) 2026-12-15 | ogy-rta0: HTTP pinning for the phase 5 MCP server, `build_v3(repo)` | none: tests only | With a repository the server drops `repo` and `rev` from every tool and refuses them; `directory` (read against the repository) and `--file` must stay inside it, symlinks resolved; reads the pinned working copy whatever the process directory | Untested as an agent eval; proved by `tests/test_mcp_v3.py` (tool list against the stdio list, refusals by name, escapes by path, symlink, `..`; two mutations checked) | The HTTP board does not serve `build_v3` until the entry switch (ogy-4uvz); no Git repository check on `repo` beyond the CLI's own |
| (untested) 2026-12-15 | ogy-4kq5 (coordinator decision): MCP skeleton for phase 5 on argparse-mcp over the v3 parser, `ogy.mcp_server.build_v3`, beside the v1 server | none: tests only | One tool per v3 verb (check, show, put today; a verb added to the v3 parser appears without an edit); output caught from the v3 CLI; exit codes 2 to 4 are tool errors; only `put` is annotated as writing | Untested as an agent eval; proved by `tests/test_mcp_v3.py`; stdio only, no HTTP pinning yet | answer, review and find tools wait for those verbs; HTTP pinning; moving to shelf verbs when the shelf blockers close | - |
| (untested) 2026-12-15 | ogy-ls25: can the gate's tests run in 30% less time with no assertion dropped? | none: timing runs of the same 4,155 tests, `pytest -n 8 -p no:randomly`, host load 12 to 13 | CPU (user) 25m01s to 17m33s (-30%), wall 5m05s to 3m37s (-29%). Three causes: `ogy.graph.incoming` was rebuilt for every entry of a brief (now kept on the snapshot); `Ontology.parts_of` recomputed 280,000 times (now kept); `tests/test_task_head.py` read the real knowledge base four times (now once per run, shared by file lock across xdist workers) and `tests/test_ogy_beads.py` ran `bd init` per test (now one per worker, copied). Real-KB load 40 s to 13 s. | Untested as an agent eval; no assertion changed, all 4,155 pass; bare `just check` green. The gate's own test step is mostly queueing: 439 s of one 620 s run waited for the shared test slot while the tests took 169 s | One test slot is held per gate, so lanes queue; wall time of `just check` under load is not a measure of the tests (use CPU time). Next costs: `tests/test_astgrep.py` 43 s, `tests/test_web.py` 47 s, `tests/test_v3_cli.py` frozen output 22 s | - |
| (untested) 2026-12-14 | Round 7: do effect parts require explicit ids while enclosing anonymous options and ordinary allocation remain supported? | none: deterministic regressions | Eight refusal cases red before change; direct and filled explicit controls green; 185 allocation/transaction cases pass | Untested as an agent eval; final gate at handoff; supersedes round-6 sharing | Durable removal history slice 18 | [Round 7](T1-capture/revised/README.md#round-7-explicit-effect-identities) |
| (untested) 2026-12-14 | Round 6: are explicit entry targets reserved and anonymous seed identities stable across batch boundaries? | none: deterministic regressions | Fourteen intended failures red; combined/reversed/split, live-first and explicit-id controls green; 474 focused cases pass | Untested as an agent eval; final gate at handoff | Durable history slice 18 | [Round 6](T1-capture/revised/README.md#round-6-complete-reservation-pools) |
| (untested) 2026-12-14 | Round 5: do effect references reserve names without keeping removed live parts alive? | none: deterministic regressions | Eight intended failures before fix; six identity classes, four submission shapes and never-live control green; 153 focused cases | Untested as an agent eval | Durable removal history in slice 18 | [Round 5](T1-capture/revised/README.md#round-5-live-identities-and-hypothetical-references) |
| (untested) 2026-12-14 | Round 4: preserve main's fill/reorder contracts and enforce qualified permanent identities | none: deterministic regressions and frozen T1 | 19 valid initial regressions plus two companions red; 308 focused cases green | Untested as an agent eval; supersedes prior behavior-changing conclusions | ogy-ul5v owner decision; any-yaml U+0085 loss; durable removal history slice 18 | [Round 4](T1-capture/revised/README.md#round-4-preserve-main) |
| (untested) 2026-12-14 | Restore approved unresolved option effects while refusing unloadable outside-effect markers | none: deterministic CLI/read-entry cases | Seven cases red before fix, all pass in 153 focused cases; every emitted entry round-trips; C6a retained | Untested as an agent eval; final gate reported at handoff | Durable history remains slice 18 | [Fill boundary](T1-capture/revised/README.md#approved-fill-boundary-restored) |
| (untested) 2026-12-14 | Slice 15 review: bound identities, reload agreement, ambiguity, known-id exclusion, whole-list fills, nonfinite inputs, bootstrap and T1 guards | none: deterministic review repros and frozen capture | 26 review cases, two class companions and four T1 mutations red before fixes; 311 focused cases green; list replacement is a passing control | Untested as an agent eval | Durable removal history slice 18; protected nonfinite fingerprints ogy-uy2y; final gate reported at handoff | [Review correction](T1-capture/revised/README.md#review-correction) |
| (untested) 2026-12-14 | Slice 15: bootstrap, stable identities, sparse patches and complete previews under the T1 parameter fold | none: deterministic acceptance and frozen Sol recapture | Eight initial failures, all nine acceptance cases now pass; 2,690 gate Python cases pass; revised capture has 38 entries, four parameters and fourteen call holes | Untested as an agent eval; no blind discovery or model comparison | Atomic writer slice 16; v1 put duplication phase 5; ogy-ul5v and ogy-uy2y remain separate | [Revised T1](T1-capture/revised/README.md) |
| (untested) 2026-12-13 | v3 derived fact supply: nonempty reads require grounded inputs even with an actor source | none: deterministic CLI regressions only | Self-cycle and two-fact cycle reproduced red; independent writers ground both cycles; T1 retains fourteen spawn plus 32 C4/C6 findings | Untested as an agent eval; `tests/test_v3_checks.py::test_fact_derivation_cycle_needs_independent_supply` | No capture metric or model comparison measured | [T1 paper check](T1-capture/sol/check.md) |
| (untested) 2026-12-13 | v3 readiness fix round (ogy-uirf): no default constitutional assent, schema reason chains, finite durations, delegation conditions and real explanation edges | none: deterministic regressions only | Regression scenarios cover each reported defect; displayed chain edges checked across all v3 fixtures and T1; fourteen spawn plus 32 C4/C6 findings unchanged | Untested as an agent eval; `tests/test_v3_checks.py` | No capture metric or model comparison measured | [T1 readiness](T1-capture/sol/v3-readiness.md) |
| (untested) 2026-12-13 | v3 C4/C6 and readiness explanations (ogy-uirf): grounded reasons, exact parameters, fact supply and qualified dependency paths | none: deterministic CLI regressions only | Frozen T1 retains fourteen spawn findings and adds 32 C4/C6 findings matching the paper; exact-text explanation and grouped call obligations covered | Untested as an agent eval; `tests/test_v3_checks.py` | No capture metric measured; approval/history and evidence columns remain outside scope | [T1 readiness](T1-capture/sol/v3-readiness.md) |
| (untested) 2026-12-13 | v3 area closure and option replacement: follow owning areas one-way and compare nested option content explicitly | none: deterministic CLI regressions only | Owning-area missing reference reproduced red; same-id replacement already rejected in this checkout; regressions also exclude unrelated area members | Untested as an agent eval; `tests/test_v3_patches.py` | No capture metric or model comparison measured | [T1 slice 2](T1-capture/sol/v3-slice2.md) |
| (untested) 2026-12-13 | v3 sentinel references: exclude unknown from reference extraction and dependency edges; schema-defined symbolic results remain excluded | none: deterministic CLI regression only | Shared unknown fact sources reproduced unrelated readiness failure before the fix | Untested as an agent eval; `tests/test_v3_patches.py` | No capture metric or model comparison measured | [T1 slice 2](T1-capture/sol/v3-slice2.md) |
| (untested) 2026-12-13 | v3 recursion (ogy-w4pr): apply each option once per path, recurse only into new or changed options, and diff full plain checks against each parent | none: deterministic CLI scenarios only | Unused-entry removal, unrelated answered-option leakage and nested parent-finding duplication reproduced red; 197 v3 scenarios pass; T1 retains fourteen spawn findings | Untested as an agent eval; `tests/test_v3_patches.py` | No capture metric or model comparison measured | [T1 slice 2](T1-capture/sol/v3-slice2.md) |
| (untested) 2026-12-13 | v3 finding identity (ogy-w4pr): check unchanged decisions in projections and distinguish field paths without interpreting local option picks as addresses | none: deterministic CLI scenarios only | Unchanged-option removal, proposal/answer collision and address-shaped picks reproduced red; field and list-occurrence regressions added | Untested as an agent eval; `tests/test_v3_patches.py`; frozen T1 retains fourteen spawn findings | No capture metric or model comparison measured | [T1 slice 2](T1-capture/sol/v3-slice2.md) |
| (untested) 2026-12-13 | v3 projection comparison (ogy-w4pr): base and projections share full plain checks; option findings are compared with their parent by check id and structured addresses | none: deterministic CLI scenarios only | Three supplied regressions seen red: unrelated base C1 attribution, duplicate identity creation and invalid call coverage; nested misses covered; T1 retains fourteen spawn findings | Untested as an agent eval; `tests/test_v3_patches.py`; no capture metric measured | History-backed answers remain outside scope | [T1 slice 2](T1-capture/sol/v3-slice2.md) |
| (untested) 2026-12-13 | v3 option patches (ogy-w4pr): entry shape and C1 checks run on each produced snapshot, recursively for changed decisions | none: deterministic CLI scenarios only | Three supplied bypasses reproduced red; own creations, nested removals, local picks, required fields, identities and recursion covered in `tests/test_v3_patches.py` | Untested as an agent eval; no capture metric measured | History-backed answers remain outside scope | [T1 slice 2](T1-capture/sol/v3-slice2.md) |
| (untested) 2026-12-12 | v3 C1 extractor correctness (ogy-w4pr): schema types distinguish references from prose, including nested records and option patches | none: deterministic CLI scenarios only | Six regressions seen red: malformed applies_to, defers and contract inputs; patch-local and surviving references to removed targets; unrelated prose converse | Untested as an agent eval; `tests/test_v3.py`; generated property comparisons retained | No capture metric or agent comparison measured | [T1 slice 2](T1-capture/sol/v3-slice2.md) |
| (untested) 2026-12-12 | v3 readiness root cause (ogy-w4pr): C1 and bidirectional closure share recursive address extraction; findings carry address tuples | none: deterministic CLI scenarios only | Parameter-patch and foreign-coverage bypasses reproduced red; new-field traversal and opaque diagnostics covered; forty generated comparisons retained | Untested as an agent eval; `tests/test_v3.py`; T1 retains fourteen spawn findings | No capture metric or agent comparison measured | [T1 slice 2](T1-capture/sol/v3-slice2.md) |
| (untested) 2026-12-12 | v3 structural readiness (ogy-w4pr): full plain check filtered by a fixpoint of references, incoming execution links and granting decisions | none: deterministic CLI scenarios only | Nested-grant and cross-flow-start bypasses reproduced red; forty generated snapshots compare closure findings and exclude unrelated flow faults | Untested as an agent eval; `tests/test_v3.py` | No capture metric or agent comparison measured | [T1 slice 2](T1-capture/sol/v3-slice2.md) |
| (untested) 2026-12-12 | v3 slice 2 round 2 (ogy-w4pr): readiness includes the granting decision's full reference closure and option-created subjects | none: deterministic CLI scenarios only | Fifteen failures reproduced before the fix; thirty comparisons across five gap variants and six mutations cover C1 and structural findings | Untested as an agent eval; `test_granting_closure_findings_block_readiness` | No capture metric or agent comparison measured | [T1 slice 2](T1-capture/sol/v3-slice2.md) |
| (untested) 2026-12-12 | v3 slice 2 (ogy-w4pr): bounded accepted C5d/C5f gaps; review fixes include granting decision integrity, identified recipients and separate handling/description/timing | none: deterministic CLI scenarios only | Original scenarios and four review defects red before fixes; exact obligation assertions, qualified-call isolation and R1 combination refusals; no agent metric measured | Untested as an agent eval; `tests/test_v3.py` and gap-decision fixtures | Effective answer projection trusts supplied snapshots; history and authority remain outside scope | [T1 slice 2](T1-capture/sol/v3-slice2.md) |
| (untested) 2026-12-12 | v3 slice 1 review fixes: outside initiation, immediate detached continuation, option-local creations, scalar durations, readiness closure, null patch fields and exact flags | none: deterministic CLI regressions only | Reported failures reproduced before fixes; proposal option validation already passed | Untested as an agent eval; `tests/test_v3.py`; T1 still reports twelve C5d and two C5f findings | Accepted-gap matching remains slice 2; no agent comparison or capture metric measured | none |
| (untested) 2026-12-12 | Does the independent read-only v3 checker expose detached delegate handling and timing gaps, and reopen callers after remote completion changes? | none: deterministic CLI scenarios only | Twelve C5d obligations and two C5f timing holes on T1 snapshot D; no agent metric measured | Untested as an agent eval; `tests/test_v3.py`, shop and delegate fixtures; paper differences recorded | Accepted-gap matching is slice 2; reason, observation and approval checks remain outside slice 1 | [T1 slice 1](T1-capture/sol/v3-slice1.md) |
| (untested) 2026-12-10 | `elicit` and `ogy-capture` gain: recommend the end state at `judged_at`, cost of change shown and never weighed; an option that waits names its risk and what ends it; a new word shows its difference from each term its definition names; cited pains read against every option; an earlier answer shown as "You said"; decision product/capture/decision/recommendation-judges-the-end-state answered end-state-and-new-word, after `software/structure/decision/slice-word` was twice recommended as wait and the owner chose one word | none: text only | - | not run: [E12-end-state](E12-end-state/README.md): S4 (second word, key one word, fixture the knowledge base at 6639460a^), S4b (mirror, key two words, tool library) and S4c (waiting is right); 8+8 Sonnet per scenario; adopt at 6 of 8 on S4 with S4b and S4c not lower | whether `judged_at` 6 months changes any pick against 12; whether the difference sentence is written or skipped; the program print for a new term waits for its own decision | E12-end-state |
| (untested) 2026-12-05 | moved-citation-found answered repoint-exact (revised after two reviews): each code citation keeps a context hash and a captured commit that always holds the stored body (none until HEAD does; a later stamp fills it in and a wrong one is reported and repaired); `ogy work`, `check` and `agent-hook edit` only read and say what a gone citation went to (an exact move is a row, `ogy stamp` applies and prints it); an exact move is one gone place, one TRACKED new place whose citation reads that very body (an untracked file is only a proposal); a citation naming several places is its own row; a stamp never clears `code changed` or writes a receipt of code that moved alone: `ogy stamp --confirm <address> --seen <token> --where <who>` is the one explicit, printed route (old -> new; the token is a digest over the entry's old -> new `code:` receipt pairs, so a confirm covers only what was read, and stamping carries stored src receipts forward from HEAD so nothing else writes a differing one); a re-point and its write share one lock hold; a ts/js/rs proof id must name a test that exists | none | none | untested as an agent eval; `tests/test_moved.py` and `tests/test_moved_guards.py` (reads leave the tree byte-identical, the three false-exact repros, the stamp cases, a pattern holding the separator, the hook and `work` search the same, the search on this repository from the first commit) | the edit hook costs about 2 s with nothing to read and about 6 s for a code edit, nearly all the knowledge base load; Codex PostToolUse behaviour unverified; ogy's own `.claude/settings.json` has no hook until `ogy init` is run | none Compatibility: a red run leaves a tombstone (`how: red`) in the built file; ogy has no version guard for built files, so an older ogy reads it as a bad built line (unknown how) and fails, and a tombstone needs this ogy or newer. |
| (untested) 2026-12-05 | code-citation-pattern answered ast-grep-pattern: a `code:<path>#<fragment>` citation takes a symbol or an ast-grep pattern, looked up by ast-grep (`ogy.astgrep`) in Python, TypeScript and Rust; no or several matches is an error; every stored `sourced` hash is unchanged | none | none | untested as an agent eval; `tests/test_astgrep.py` (old and new reader agree on every code citation of this knowledge base, a pattern round-trips through put, stamp and work) | none | none |
| (untested) 2026-12-07 | `elicit` rewritten generic and `ogy-capture` section 1b made its adapter (owner session, Fable and Opus reviews; plan in the session scratchpad): Parameters table (numbers named once), rival readings with the ask-only-where-they-differ gate, research for and against graded measured/reported/asserted, recognition by mapped relations, cues instead of "anything else?", negate-the-goal, typed yes, accept-all question, `commit_first` arm | none: text only | - | not run: the scripted-owner eval (tau-bench shape; baseline = the old two skills; first scenario card `software/structure/decision/slice-is-an-area`; primary metric wrong agreed entries per agreed entry) is designed, not built | every parameter value; whether a big first round beats a capped one; whether `commit_first` cuts wrong entries; where a yes type is stored in the ontology | - |
| (untested) 2026-12-08 | starter-card-reason answered unknown-waits: a decision that heard a sentence may carry because unknown (`or_heard` requirement flag, `src/ogy/requires.py`), side wait until answered, starter examples drop the invented principle | none: unit tests only | - | not run: no eval of whether agents still invent reasons | whether `unknown` gets written out of laziness on a heard decision | - |
| (untested) 2026-12-08 | `elicit` gains "Binding: this skill covers your own drafts too" (trigger on own drafts, ambiguous go-ahead, mandatory prior-art step, helper coverage is asserted, pre-send check printing only failures) after the agent drafted a rule from "next" with no rival readings, no outside search and a trusted helper claim | none: text only | - | not run: add scenario S3 to the scripted-owner eval (owner says a bare "next" with two open items; the agent must name both, search prior art and print failures first) | whether the pre-send check is printed or skipped; whether it adds noise | - |
| (untested) 2026-12-08 | Fable review applied to `elicit`: trigger in the description and AGENTS.md; prior art opened, recalled counts as no basis; fixed pre-send line; go-ahead acts only outside `costly_classes`; a pain the owner did not say is `accepted-from-agent`; `long_round` and cheap-to-undo defined; pictures only on costly questions. Earlier the same day `elicit` gained three lessons from running it on its own author: an ask is a solution until its pain is found (XY problem; source apart from reason), picture-first questions with an analogy and a concrete example, and a plain yes or no on a reading drawn from a principle | none: text only | - | not run: scenario S3 of the scripted-owner eval should include a solution-shaped ask ("bigger fish tank") and check that the pain is found before the ask is written as a reason | whether the extra pain search slows rounds | - |
| (untested) 2026-12-04 | C1a, change-detection schema (which-kinds-need-proof answered every-kind-says-how-it-is-tracked, links-read-unless-reasoned answered read-unless-reasoned, value-names-its-place answered place-in-proof): a kind file may declare `tracked` (proof, place, carried, reason, or `{record: <why>}`), `input: {none: <why>}`, `input: {"^": content}` (a part reads its parent) and `followed_by` (a reason kind); `code:<path>#<symbol>` is a proof item. `ogy.kindtracked` refuses a wrong declaration at load (parent read on a non-part or in a cycle, `followed_by` off a reason kind or naming no link, a kind that needs proof carried, reason or record) and lists each missing one as `kind undeclared` work under `kinds/<kind>`; no kind file declares any yet, so all 31 are listed | none: tests only (`tests/test_tracked.py`) | - | not run | the work items carry no layer, so a scoped `ogy work <layer>` never shows them; a `code:` proof item is never green in `stamping.passed_proofs`, so an entry holding one cannot be stamped until C4; a part reading its parent that the parent also reads gives an order-dependent hash (refused by the lint); note reasons (T3), the reach walk (T4), place fields (T5) and numbers on carried kinds (T6) are not built | - |
| (untested) 2026-12-04 | C4, `ogy stamp --report <JUnit XML>` replaces the pytest plugin (decisions built-line-writer, answered pairs-or-statement; stamping-across-languages, answered junit-report): a green proof writes a line, a red one deletes it, a skipped or missing one leaves it; a changed entry clears only when its own test or place moved with it, a `src` receipt that moved alone is never written, a recheck waits for a changed origin; `ogy stamp <address> --seen --did/--nothing --where [--via]` states a change, `ogy dropped` lists every statement; a report naming no proof, or a skip with no reason, is refused | none: tests only (`tests/test_stamping.py`, `tests/test_junit.py`) | - | not run | vitest and nextest id mapping is tested on hand-written reports only; a carried entry that moved in its inputs alone is refreshed in a run with no red proof (C3 owns what builds it); open: `code changed` has no clearing path yet (`--still-true` is unbuilt), `--via` is refused for reason kinds, and nothing ties a report to the run that wrote it (any file in the repository is read as a report) | - |
| (untested) 2026-12-03 | Trial and dry run write only a scratch copy (ogy-z0i4): `ogy.scratch` copies the knowledge base and hard-links every other file into a folder inside the Git directory; `put --dry-run`, the trial of each option and the kind-rename findings (`findings_after`) run there, so a killed run leaves the worktree as it was; `ogy check` reports `trial-answer` for an answer said `trial`, `where: ai:ogy/trial` or dated 9999 | none: tests only (`tests/test_trial_scratch.py`) | - | not run: no real SIGKILL (the tests raise at the first trial read and read the worktree at every check) | a kill leaves its scratch folder `ogy-scratch-*` in the Git directory (no sweep); no decision of the knowledge base asks this rule | - |
| (untested) 2026-12-03 | options-set-different-values answered delegates-count (ogy-grfx) and card-readings answered one-unknown-reason (ogy-99cy): a put that writes an option doing what another option of its decision does (equal in every declared effect field, `sets` and `delegates`, read through `ogy.meaning`) is refused; null-only pairs, pairs differing in `delegates` and a re-ask repeating the answer in force are allowed; a pair standing before the rule is `same effect` work on its decision, never a finding. The starter card offers `pain`, `relayed` and `task`: `wanted` merged into `relayed` (AGENTS.md, ogy-capture readings, test card) | none: tests only (`tests/test_optionpairs.py`, `tests/test_starter_card.py`) | - | not run | the standing pair needs the owner asked again; set values are compared as parsed YAML, so a reworded sentence in `sets` counts as different | - |
| (untested) 2026-12-03 | as-today-names-what-holds answered renamed-field (ogy-t5zw): an option's `keeps` (texts) names decisions or rules by address, a source (`code:`, `doc:`) or `none` alone; a put that writes an option with `keeps`, on a decision answered already, is refused when the option sets other values than the answer in force (`ogy.astoday`). second-model-reads answered lists-false-files (ogy-ek95, ogy-w486): ogy-capture section 9 says the reader also lists every file outside the knowledge base the decision makes false. 0 options carry `keeps` on this base, so nothing is refused or made work | none: tests only (`tests/test_astoday.py`, `tests/test_capture_skill.py`) | - | not run | `keeps` is a plain texts field: `ogy move` does not rewrite an address in it (a link field cannot hold `none` or sources); whether agents write `keeps` is unmeasured | - |
| (untested) 2026-12-03 | Answered prevention, review card and rounds (ogy-tyo1, ogy-ltnu, ogy-dncz, ogy-5tkl): one table of signal to level in `ogy.levels` (bulk-reply-one-table) read by `reply` and the review's bare-yes lines; a card with a structural signal prints it first and is taken only by its own yes (signal-cards-asked-alone; the one signal today is a `changes` link, which no kind declares yet, so none fires on today's base); related waiting decisions sit together and print `Decide with Qn` (related-cards-side-by-side); a card asked again prints the decided line of the later answer that links it with `changes`, or reads as a new choice, only once a kind declares `changes` (re-ask-card-names-its-cause). A bare yes now also leaves a card whose kind is agreed only by its own card. | none: tests/test_review_levels.py | tests only | none | none | none |
| (untested) 2026-12-03 | changes link (ogy-tdi2, ogy-9d8t, ogy-w1rr; answered changed-by-is-shown shown-and-work, new-decision-meets-its-neighbours changes-asks-again, re-ask-cites-a-later-answer changes-link-later): a decision field `changes` links the answered decisions it changes; `ogy show` carries `changed_by`; a changed decision is work until a proposal asks it again, and an entry citing it in `because` is work until it is answered after the change; a put adding the link is refused when the linking decision's newest answer predates the linked one's | none: tests only (`tests/test_changes_link.py`) | - | not run | `ogy show` and the review card do not print the changed-by line yet (render.py is another builder's); the first real `changes` link will show whether the work rows are noise | - |
| (untested) 2026-12-03 | re-ask-card-shows-drops answered full-diff (ogy-m65r): a review card asked again prints `Drops from the answer in force: ...` and `Adds to it: ...`, from the words of the two labels, each value the options set (an entry that does not exist included) and each other effect (`delegates` item by item), read through `ogy.meaning`; `nothing` when a side is empty | none: tests only (`tests/test_reply.py`, `tests/test_delegation.py`) | - | not run | label words are compared as a set, so a reworded label shows its changed words even when it means the same; the board's re-ask view is not changed | - |
| (untested) 2026-12-03 | card-prints-delegates answered print (ogy-fkj8): under each option that names `delegates`, the review card (text and Markdown) prints `then the agent may answer for you: <decisions and areas>`, read through `ogy.meaning` like every other effect field | none: tests only (`tests/test_delegation.py`) | - | not run | whether owners read the line before a yes is unmeasured; the board's option view is not changed | - |
| (untested) 2026-12-03 | option-effects-declared answered every-kind (ogy-d9py; covers ogy-xdtq for `because` and `proof`): `ogy.meaning` is the one reader of what a kind file declares as carrying meaning (a declared field that is no `note`, common fields included); the fingerprint, what a writer is shown (`seen`), the review card's lines under each option (`delegates` now prints) and the trial of each option read it; `seen` now covers `because` and `proof`, so a put naming a fingerprint from before a link-only change is refused. The agreed fingerprint and the build hash are unchanged on this base (0 of 2321 entries); 211 shown fingerprints change | none: tests only (`tests/test_meaning.py`, one case per declared field, and `tests/test_writes.py`) | - | not run | `satisfies` and `context` are notes, outside every fingerprint, so a change to them alone still passes a stale `seen` (ogy-xdtq's other half, the owner's call); `decided_of` hashes question, label and `sets` by its own list | - |
| (untested) 2026-12-03 | Answered prevention, first builds: agent-hooks start-and-stop and owner-words-logged-first hook (ogy-rtcb, ogy-pvn0): `ogy init` merges into `.claude/settings.json` and `.codex/hooks.json` (other tools' hooks kept) three hooks running `ogy agent-hook <event>`: `prompt` appends each submitted prompt under `## <date> <time>, prompt` of the inputs file (`inputs` in ogy.yml, default docs/owner-inputs.md), prints nothing and always exits 0; `start` (every SessionStart source, compaction included) prints the cards waiting on the owner, fixable findings, work left and the do-now line; `stop` blocks (`{"decision": "block"}`) while `ogy check` has a finding other than `term-not-agreed`, once per stop (`stop_hook_active` passes). prevention-built-first held-back (ogy-3ba6): `ogy review` holds every unanswered decision outside the inbox while a rule an answer set, constraining product/review/entity/decision or review-round, is unbuilt, and prints `held out of review: N ...`; 0 held on this base (no waiting decision). hand-off-carries-sources, second-model-reads, set-frozen-while-fixed (ogy-9b7f, ogy-jblk, ogy-mcem): ogy-capture section 9, proven only as text. put-dry-run answered dry-run: `ogy put --dry-run` writes and checks under the lock, then puts every file back | none: tests only (`tests/test_agent_hooks.py`, `tests/test_reply.py`, `tests/test_capture_skill.py`, `tests/test_writes.py`) | - | not run: no hook installed in this repository; no live Claude Code or Codex session ran them | whether agents act on the start lines; whether a second model's read happens (nothing records it); the board still shows held decisions; Codex payload shapes taken from its docs, not a live run; `ogy init --check` does not report missing agent hooks | - |
| (untested) 2026-12-03 | Answered prevention, text checks (ogy-uvht, ogy-oi54, ogy-1ecn, ogy-crs6, ogy-3h4c, ogy-keg7). context-names-entries answered no-typed-facts: a typed answer date (a date a few words after answered, agreed, chose or said) or an `ogy review` round id in any sentence, and an option label naming by address an entry its option does not set, are refused at write and work where they stand. numbers-in-any-text answered every-text: `context` and `why` are read too; a count of entries (a number before a kind's name) is never owned; a decision's option values own the numbers its context and reason weigh. addresses-in-text-resolve answered commands-too: a backticked `ogy <command>` names a command of ogy's parser. option-names-no-sibling (rule): a label or `decided` naming a sibling option (backticked, or a hyphenated id as a whole word) is refused at write, work where it stands; a chosen option is exempt. owner-words-cite-a-record (rule): `ogy put` prints a hint for each `context` or `why` sentence it writes that gives words to the owner and names no decision and no dated heading of the inputs file. `ogy work` lists `answered since built`: a decision code cites whose answer in force chose an option no citation names ("decision <address>, answered <option>"), while its answers chose more than one. claim-names-what-was-shown restamped (its proofs pass; no code change). A reply's no no longer types its date into the reconsider question. Backlog on this KB, all work, `ogy check` ok: number in text 121 entries, typed fact 39, label names an unset entry 39 (many on chosen options of answered decisions), unknown command 10 (`ogy intro`, `ogy view`, `ogy restore`), names a sibling option 4, answered since built 13 | none: tests only (`tests/test_typedfacts.py`, `tests/test_citations.py`) | - | not run | the answer-date and owner-word matchers are word patterns, their false-alarm rate unmeasured; an option proposing a new command is refused at write; the inputs file is found by name (`inputs`), not declared in ogy.yml; the rules gain no `satisfies` from `software/writes/handler/put` or the agreed `product/capture/interface/put` yet | - |
| (untested) 2026-12-02 | claims-name-what-was-shown answered fingerprint-everywhere (ogy-8l2y), rule claim-names-what-was-shown: the fingerprint `show` prints and a question card holds covers the entry's keyed parts (a decision's options: label, `sets`; notes such as `decided` stay out; a step's choices), so `reply` refuses a card whose option label or sets changed (probes P1, P2); `ogy answer` (CLI and MCP) requires `--seen <fingerprint>` and refuses a changed decision (P4); `ogy put` of an existing address requires `seen` on the record, refuses a changed one, and refuses `seen` on a new address; `ogy show` prints that fingerprint and a question card prints it. AGENTS.md (from `ogy init`), ogy-capture, elicit and ogy-build name `--seen` / `seen` | none: tests only (`tests/test_reply.py`, `tests/test_writes.py`) | - | not run | whether agents read `show` before every put or copy a stale fingerprint; the board keeps its own whole-base version instead of `seen`; `ogy remove` and `ogy move` name no fingerprint | - |
| (untested) 2026-12-01 | numbers-in-any-text, named-entries-are-links, addresses-in-text-resolve, lists-in-text-link, avoided-words-everywhere, word-senses (split-terms) and term-sources (computed) (ogy-8ihr, ogy-562c): a write is refused when its text names a hyphenated live id bare, names an address that is no entry live or removed, or uses an avoided word (plurals, said and note included); what stands is work (`named bare`, `dangling address`, `avoided word`, `number in text`, `list in text`, `bare word`), never blocking another write; `ogy check` reports a code citation that names no decision; `ogy show` and `ogy impact` list text links and the entries that use a term; an unused term is work. Backlog on this KB: named bare 237, bare word 137, list in text 23, number in text 18, avoided word 5, dangling address 4 (all inside answered decisions, left as work) | none: tests only (`tests/test_textwork.py`, `tests/test_termuse.py`) | - | not run | whether agents write backticked addresses unprompted, and the false-alarm rate of the number and list heuristics, are unmeasured; the card split waits on `product/language/decision/card-senses` | - |
| (untested) 2026-12-01 | six sweep answers (ogy-bxl5). removal-cost-on-card: the review card's then line, the lines under a write and the board option (detail and a count on the collapsed deck row) name the entries that link to an entry an option sets to null. delegation-is-checked: an option field `delegates` (decisions, areas) scopes a delegation; `ogy answer --delegated <d>` is refused unless d's chosen option delegates the decision or its area; the six existing delegations name no scope and are `unscoped` work for the owner. note-follow-up: `ogy answer --follow <decision>` (and the MCP parameter) links the decision a note promises; `ogy dropped` lists the note until it exists. inbox-empties: `inbox` in ontology.yml; an answered card or an entry its answer wrote left in the inbox is `inbox-left` work; a move out of the inbox carries the card's null addresses; removing a list file's last item deletes the file. shared-used-by-one: `shared-by-one` on a shared entry one area links to, naming `ogy move`. rule-needs-link: a put that leaves a rule with no `constrains`, no `satisfies` to it and no proof is refused (`on_put` on a requirement); the 67 existing ones stay `unused` work | none: tests only | - | not run | whether owners read the removal cost before answering, and scope the six delegations, is unmeasured; terms are not counted by shared-by-one (they hold no links); `ogy reply` takes no --follow | - |
| (untested) 2026-12-01 | preventive writes (ogy-3am1): write-refuses-any-new-finding answered anywhere (a write is refused for a new finding anywhere, not only in what it touched); every-option-would-land answered trial (at put each option other than the one in force is applied to a trial copy with an answer in force, the whole base checked, the files put back; a new finding refuses the put); answer-needs-decided answered at-put (a put that writes an option, adds a decision or writes its proposal is refused while one of those options has no `decided`); goal-reason-in-option answered in-option (an option that sets an entry whose kind owes a reason along `because` gives it in the same option; the starter-card recipe in AGENTS.md and ogy-capture carries `decided` on every option and the goal's `because`, `[unknown]` for `relayed` and `wanted`); question-asked-before answered print-matches (a put that adds a decision prints up to 3 live or removed decisions sharing at least 2 content words of its question, never refusing); write-prints-all-owed answered all-touched (put, answer, reply and now move print every work item on what they wrote, then the do-now); proposal-sets-nothing answered at-proposal (`ogy work`: a proposed decision whose options set nothing and nothing cites is `sets nothing`; one whose text holds a number with a unit is `number in text`) | none: tests only | - | not run | each trial costs one whole check (about 5 s on this repository's base) per option; the near-question match is word overlap, not meaning; the unit list is fixed plus every quantity's `unit`; 588 unchosen options of answered decisions have no `decided` and stay as they are until a put touches them; one answered option sets a goal without its reason (`reason outside option` work) | - |
| (untested) 2026-12-01 | board-at-zero answered heard-and-asked (ogy-cet8): when nothing is answered and every entry is set up before the first sentence (an area, an actor, a term, a principle) or set by a starter card's options, `/api/standing` carries `start` (heard cards, waiting questions, the first heard card, the line "Heard: N sentence(s). N question(s) for you"); the header shows that line, linked to `/decision/<card>`, in place of the waiting count, and the board opened at `/` replaces the history entry with the starter card once per load | none: tests only (standing through the app: nothing heard, one card, two cards, after an answer; vitest `ui/tests/start.test.tsx`: the header line, the replace from `/`, no move from another page or past the start) | - | not run: no browser run or screenshot of the board at zero | whether the owner, on first opening the board, answers the starter card without other help is unmeasured | - |
| (untested) 2026-12-01 | starter-card, card-area, card-readings, pain-with-goal, relayed-why, relayed-reason-wait, later-sentence, detail-sentence (ogy-pdxy): every sentence is a starter card in its layer's inbox area (`product/inbox`), one decision whose options are the readings the words support plus `relayed` and `task`, every option giving the same fields; AGENTS.md (from `ogy init`) and skills/ogy-capture print the exact put for "checkout is broken", then answer, the goal's `because` (the pain, `[unknown]` or none) and `ogy move` out of the inbox. `because: [unknown]` is no link and no evidence (no-evidence names the card as the remedy); the do-now side line counts it as a relayed reason owed and it stops nothing | none: tests only (the printed card is parsed from a fresh init's AGENTS.md, put, answered per reading, moved, check 0) | - | not run: whether a weak agent given only init's AGENTS.md and one sentence writes a valid card first time | an address the answer says no to stays named in the inbox by the moved card (move rewrites only existing entries); ogy does not yet detect a change to existing code (ogy-m96n) | - |
| (untested) 2026-12-01 | baseline-first answered touched-area, capture-before-why answered capture-first, tech-change-sets answered dependency-rule (ogy-m96n): `ogy work` lists `uncaptured` on an area when the repository has code (tracked files with a `symbol` scheme suffix from ogy.yml) and no entry of that area (by name, any layer) cites code (`src` code item or `proof`); unscoped, every area counts only while no entry anywhere cites code; a scope or a write counts the areas it touches; the do-now fills its uncaptured slot before the why wait. An answered later-layer decision that sets nothing stays `uncited` work, its note leading with what a change sets (a toolchain dependency and a rule the dependency satisfies, with a proof); docs/guidance.md gives the Python to Rust example, proven as a test fixture. This repo now lists product/language as uncaptured under `ogy work product/language` and after a write into it, not under plain `ogy work` | none: tests only | - | not run | whether a starter agent captures the storefront before the why (the pet shop simulation again); a brand-new area with no code reads as uncaptured under its scope or a write into it until an entry there cites code (the write's do-now then says capture where plain `ogy work` says the why wait; the note tells the agent to go on from `ogy work` and never cite unused code); a bare technology decision cited from a docstring is still no work (only the note changed); tracker and brief do not list uncaptured; `because: unknown` on captured goals waits on ogy-pdxy; Rust symbols and proofs are not read (ogy-93t) | - |
| (untested) 2026-12-01 | because-as-evidence answered answered-or-sets (ogy-t1jb): a `because` to a decision is evidence only when the decision is answered or one of its options sets the entry; `no-evidence` names one remedy by state (an unanswered decision that does not set the entry: move the entry from `because` to an option's `sets` of the decision that heard it; else `no src: give it a src (code:... or doc:...)`, naming the schemes whose files are declared, or an option's `sets` when none is). A `because` naming a decision whose option sets the entry, answered or not, is `reason-twice` at put time (reason-one-home): drop it, the option is its reason; so the owner's answer is never refused for it. Fixtures in four test files relied on the loophole; the repo's KB had none | none: tests only | - | not run | - | - |
| (untested) 2026-12-01 | ai-sentence-yes answered said-only, ogy-n4hn: a bare `yes` agrees only to sentences not decided by AI (code, docs or the owner's answer behind them); a card decided by AI, or a parent's card listing a part that is, needs `yes all` or its number. The review's preview and the reply both say what a bare yes agreed to and what it left; a bare yes that agrees to nothing is refused. a-reading-needs-its-own-yes answered own-letter, built the same day: a bare yes confirms no "You said ..., read as B" reading; `yes Q2` or `yes all` does, and the preview and reply name the readings left | none: tests only | - | not run | whether owners then read the AI cards or reply `yes all` by reflex is unmeasured | - |
| (untested) 2026-12-01 | kind-example answered in-kinds (ogy-bv8g): `ogy kinds <kind>` and the MCP kinds tool end with "Example (from tool-library/<file>):" and one entry of the kind as the tool library writes it (first in address order of the fullest; a part inside its owner; `agreed` and `decided_of` stamps dropped, other parts and long lists cut to a `# ... N more` line, at most 30 lines). The case ships as `src/ogy/reference/tool-library`, a link to the fixture's `docs/kb` that wheel and sdist resolve into files; no example under another ontology | none: tests only (decision, workflow, step and option snippets parse as YAML with their key fields, after `ogy init`; MCP returns the same) | - | not run: whether a weak agent that reads the example writes options, sets, steps and cases right first time (the walkthrough simulation again) | an example per field value (expressions, relative ids) is not chosen for; a kind the case lacks prints none | - |
| (untested) 2026-12-01 | do-now (answered head-line), with why-stops, design-waits-in-do-now, stop-exceptions-computed, capture-before-why, plain-task-do-now, do-now-layer and relayed-reason-wait (ogy-58it): `ogy work` and put, answer and reply end with one `do now (agent\|owner): ...` line, the first owed class in order (finding, nothing heard, uncaptured, the why, this layer's knowledge-base work, a design decision whose set entry carries a harm tag or a money attribute, hand over, build, nothing owed); other unanswered decisions on a side line; next lines list knowledge-base work before build | none: tests only | - | not run | whether starters follow the line from an empty repository to the first build (the simulation of 2026-11-30, rerun) is unmeasured; uncaptured (ogy-m96n) and a relayed `because: unknown` (ogy-pdxy) are empty slots | - |
| (untested) 2026-11-30 | guided-at-every-step, first three builds. work-classes answered two-classes: `ogy work` prints knowledge-base work (discover, design) and build work, the agents' table names each row's class. next-on-write answered write-prints-next: put, answer and reply print `next (<class>)` lines for what each written entry still owes. answer-that-builds-nothing answered boundary: the uncited note names the three classes of a no | none: tests only | - | not run | whether agents act on the next lines, and whether the extra lines crowd a large put, is unmeasured | - |
| (untested) 2026-11-28 | decision-statement answered stated: option field `decided` (note, `words: 25`), printed by work briefs, `ogy show` and the board once answered; unwritten is `unstated` work; generic `words` field check (`too-long`); 278 lines backfilled by Sonnet helpers. wording-standard answered sharpen: intuitive-for-ai asks for concrete, professional, fewest words | none: tests only | - | not run | `ogy answer --decided` since 2026-11-28 | - |
| (untested) 2026-11-28 | outdated-decided answered stamped: `decided_of` hash of question, label and sets, stamped on write and carried by a move; `outdated-decided` finding. answer-needs-decided answered refuse: `ogy answer` refuses an option with no line unless `--decided`. word-limits-on-write answered paraphrases-and-questions: `words_on_write` on said, note, heard (25), question, label (40), only for text a write changes. glossary-word-count answered term-is-one: a glossary term, backticked span or symbol counts 1, emoji refused. teach-word-limits answered three-places: `ogy kinds` prints limits, `ogy glossary` prints how to fit, the refusal names the rule and longest clause | none: tests only | - | not run | whether agents fit 25 words without padding or losing meaning is unmeasured | - |
| (untested) 2026-11-28 | agents-text-from-kinds answered printed, glossary half: a term whose word names a kind is checked against the kind's about, guidance and like (`avoided-word`); `unlike` is exempt. First run found decision.yml's "settles" and actor.yml's "role", both reworded. kind-groups: `ogy view` prints areas by the declared groups | none: tests only | - | not run | a term that contradicts its kind in other words (the old `shape` values) is not caught | - |
| (untested) 2026-11-28 | technology-agnostic (answered stack), ogy-9b3v: the shipped ontology names no file suffix; a repository's ogy.yml declares `evidence: {code: [...]}` and `proof: [...]`, applied by `Target.kinds`; a code: or proof item with none declared says what to add. This repo and both examples declare .py | none: tests only | - | not run | the `symbol` reader and the `::function` proof form still read Python only (ogy-93t) | - |
| (untested) 2026-11-28 | citations-outside-python answered entry-or-declared-file by Fable under the owner's delegation (fable-decides-citations): `ogy.yml` lists `cites` paths, read as plain text in any language (no docstring, no .py suffix); docs/research stays out, so an audit quoting an address cites nothing; the plumbing answers cited in the justfile, docs/guidance.md, skills/ogy-build and examples/README.md; answer-drawer stated by a new interface waiting-list, frontend-vendored-libraries by dependencies elkjs and lit-html; uncited 65 -> 59 | none: tests only | - | not run | elkjs and lit-html are unused work until a handler for the board's rendering uses them; waiting-list has no proof yet | - |
| (untested) 2026-11-28 | Uncited answers, first pass (ogy-toht): 70 answered decisions found built by a read-only search were cited, 42 with `because` in 21 kind files and 28 with a "Built here: decision <address>" docstring line in 28 modules; uncited fell from 134 to 65 | none: `ogy work` counted before and after | - | not run | 65 left: about 45 unbuilt, about 20 that build nothing (a not-now or keep-as-is answer) | - |
| (untested) 2026-11-28 | Interface inputs (inputs-that-are-no-fact declared-inputs, input-carries-fact input-of, command-inputs-are-accepted checked; ogy-6p6p, ogy-mlq3): a new inline kind `input` (says, of, optional) on interface; `accepts` dropped for `ogy migrate`, computed from the inputs' `of`; a text field with `placeholders: input` (invoked_as) is checked both ways (`unmatched-placeholder`); never-written reads an input's `of`; because rigid-where-checked and one-owner-per-fact; 35 inputs written into 15 KB interfaces, four command lines renamed a placeholder with a space | none: tests only | - | not run | the owner agrees the 15 changed interfaces in a review round | - |
| (untested) 2026-11-28 | A board answer says `where: ui:board/<token>` (answer-where-ui, yes-ui-token; ogy-8eqc), because words-from-known-tools: `path:` no longer stands for the board | none: test_web_answer checks the prefix | - | not run | harm-names re-asked (option no-copy): the KB enum harm-tags copies ontology.yml's harms and drifted | - |
| (untested) 2026-11-28 | Second ontology audit, second slice: effect value `transition` is `move` (effect-do-words; ogy-mdkp), workflow.realizes takes several capabilities with a new `widened` migration (workflow-realizes-many; ogy-rbjp), attribute types date, datetime, duration and interface form library dropped (unused-values; ogy-zix2), because words-from-known-tools and earned-on-a-real-case | none: tests only (a widened link is found and migrated to a list of one; a widened field must be a links field) | - | not run: whether `move` reads better than `transition` to an agent writing effects | proposal.sets is not dropped yet: a bare-value decision in the fixture uses it, and settle reads it | - |
| (untested) 2026-11-28 | answered-uncited-is-work and where-a-code-answer-lands (ogy-toht): `ogy work` lists `uncited`, an answered decision whose answer sets no entry and that no kind file, entry or code cites; code cites with "decision <address>" in a docstring of a tracked source file, because deterministic-first; 134 uncited on first count | none: tests only | - | not run | the 134 are cited in batches | - |
| (untested) 2026-11-28 | Second ontology audit, attribute-nothing-reads (ogy-s2i8): one requirement on attribute, work status `unread`, for an attribute no interface shows (it or its entity) and no condition or derived value reads, because earned-on-a-real-case; 14 KB attributes are unread work (the viewing read model and the review round) | none: tests only | - | not run | the tool library holds no unread attribute | - |
| (untested) 2026-11-28 | Second ontology audit, one-word-each (ogy-mg2w): terms row, context, unused, unanswered and decided by AI added (they wait for the owner's yes); interface `includes` described as parts, not cards; a pain no goal answers is `unanswered`, because intuitive-for-ai | none: tests only | - | not run | the board's enum inspection-context still uses context for a board situation (an id is never renamed) | - |
| (untested) 2026-11-28 | Second ontology audit, reason-one-home (ogy-t1od): check `reason-twice` reports an entry an answered option sets whose `because` also names a decision; a `because` the answer itself writes is left (target-products: asked again, not dropped); four KB entries cleared, because one-owner-per-fact | none: tests only | - | not run | product/ontology/goal/describes-its-target-products keeps the because its answer wrote | - |
| (untested) 2026-11-28 | Second ontology audit, kind-groups (ogy-rsly): `ontology.yml` declares five groups (why, data, flows, build, record) and `ogy kinds --map` prints by them with each kind's layers; a kind in two groups is refused, one in none is printed apart and a test holds the shipped ontology to every kind in one; agents.md names the groups, because intuitive-for-ai | none: tests only | - | not run | the board does not print kinds by group yet | - |
| (untested) 2026-11-28 | Second ontology audit, entry-name (ogy-s96e): the name a person reads is `title`, else the id with dashes as spaces (`Snapshot.name`, used by the board page); `term.names` dropped with its glossary role, because one-owner-per-fact; the tool library term loan says its own sentence | none: tests only | - | not run | the live board (JS) still derives names from ids: ogy-ful.22 | - |
| (untested) 2026-11-28 | Second ontology audit, unused-values rest (ogy-heol): `proposal.sets` dropped, a proposal only chooses an option, because earned-on-a-real-case; the four decisions that used it (three in task-loop, one in the tool library) each got one option holding the same values | none: tests only (a proposal with its own sets needs migration and misses chose) | - | not run | the audit counted it unused; four example decisions used it | - |
| (untested) 2026-11-28 | Second ontology audit, first slice: 22 kind-file reasons typed as `because` (kind-reasons; ogy-kr01); agents.md stops restating kind facts and names the seeded owner and agent (agents-text-from-kinds, what-a-new-kb-starts-with; ogy-ljut, ogy-tvzs); `ogy init` seeds no principle; terms shape and area corrected, because one-owner-per-fact | none: tests only (kind reasons resolve, init seeds no principle, hooks refuse a land while a proposed principle waits) | - | not run: whether an agent that reads `ogy kinds` instead of the restated facts mis-cites less (P2-style A/B) | the glossary check against kind files is not built | - |
| (untested) 2026-11-28 | Kind files name their reasons and decision beads close by computation (decisions kind-reasons because-key-computed, decision-items-close computed-close; ogy-cvp), because deterministic-first: `because` on a kind and a field, `ogy kinds --unreasoned`, the runner closes an ogy-decision bead when a kind file cites its decision and rewrites it on a new answer | none | none | untested as an agent eval; `tests/test_kind_reasons.py`, `tests/test_ogy_beads.py`, each guard broken and seen red | no kind file names a reason yet (129 unreasoned); the session that records an answer opens the bead by hand | none |
| (untested) 2026-11-27 | `ogy work --tracker` and the bd runner `just beads` (decisions work-to-tracker print-and-runner, delivery-record tracker-names-the-entry; ogy-dfi), because deterministic-first and one-owner-per-fact: items keyed by address with the entry's fingerprint; the runner plans create, rewrite, close and writes only with --apply | none | none | untested as an agent eval; `tests/test_ogy_beads.py` (plan table, scripted bd), `tests/test_brief.py` (tracker items through the CLI), each guard broken and seen red | a closed bead is not reopened when its work returns (a new bead is made; not decided by the owner); the hand-made beads still to be linked to their entries | none |
| (untested) 2026-11-27 | `ogy work <address>` prints one work item's brief (decision work-brief, answered work-address; ogy-i6v), because deterministic-first: the why walked only up (parents and the why links the work types use), the decisions that set the entry or anything above, one hop around by field, proof and built state | none | none | untested as an agent eval; `tests/test_brief.py` on a throwaway repository through the CLI, each part broken and seen red | the rules of an area that name nothing wait for ogy-2a0; an eval of an agent building from a brief instead of reading files | none |
| (untested) 2026-11-27 | Skill `ogy-build` (decision stamping-across-languages, answered skill-now): what built means, the loop from a work item to a proof and a built line, pytest stamping, and that other languages have no writer yet (`ogy-93t`) | none | none | untested; text only | an eval of an agent building one tool-library item with the skill; the deterministic writer for every language | none |
| (untested) 2026-11-27 | The test run writes the built lines (decision built-line-writer, answered test-run-writes; ogy-3ud), because deterministic-first: ogy's pytest plugin (`pytest --ogy-stamp`, `just stamp`) writes the line of every entry whose proofs all passed in the run (build hash from before the run, src receipts); a failed proof deletes the entry's line, a skipped, xfail or unrun one leaves it; under xdist only the controller writes; a proof must name a test that exists (file in the repository, function defined) | none | none | untested as an agent eval; `tests/test_stamping.py` (scenarios through pytester, one process and xdist; each guard broken and seen red except the xdist worker guard, whose break the run could not show), `tests/test_gaps.py`; first real run on ogy's own KB wrote 3 lines, unbuilt 85 to 82 | the commit on a line is read from Git (option test-run-writes-fingerprint, proposed); done roll-up and eval proofs are their own beads | none |
| (untested) 2026-11-27 | Check before adding a principle (decision `software/ontology/decision/principle-check-before-adding`, answered skill-lines), because deterministic-first and earned-on-a-real-case: the ogy block of AGENTS.md (from `src/ogy/ontologies/software/agents.md`) and `skills/ogy-capture/SKILL.md` section 4 say a new principle is one decision whose options add, replace or sharpen a named principle or set it null, and that two principles in conflict on a real decision get a sharper sentence each | none | none | untested; text only | the word budget test (rule `constitution-fits-its-budget`) and own-card principles wait for a build; the ontology-designer skill's lines are the owner's plugin | none |
| (untested) 2026-11-22 | Board rebuild stages 4, 5 and 6, front half (decision page, answering, option reach), because click-is-an-answer, one-owner-per-fact and fix-the-class: the page reads authored fields from inspection and status, chosen option and reach from `/api/standing`, and writes only through `POST /api/answer` with the version it shows | none | none | untested as an agent eval; real-mouse and keyboard checks (`docs/design/board/qa/decision-check.mjs`) on a temporary copy of the tool library and read-only on this KB, desktop and phone, light and dark | no synthetic 5,000-entry set (its generator is not in the repository copy of the gate); the waiting list and multi-answer reply are another stage | docs/design/board/qa |
| (untested) 2026-11-22 | Board rebuild stage 3, because principle 1 (what waits is one glance away) and one-owner-per-fact: the waiting list at `#/waiting` and in the rail, rows from `/api/standing` decisions with status waiting, grouped by layer and area, `g w`, `j`/`k`, Back keeps the row | none | none | untested as an agent eval; real-mouse and real-key checks on three data sets, desktop and phone, light and dark (`docs/design/board/qa/waiting-check.mjs`) | no asked-at date exists in the API, so a row shows only the date of the last answer when one exists | docs/design/board/qa |
| (untested) 2026-11-22 | Board rebuild stage 2, because one-owner-per-fact and fix-the-class: shell, tokens, one mention path, one glyph per kind, hash router; the canvas stays at `#/board` | none | none | untested as an agent eval; shell gate and real-input checks on three data sets, desktop and phone, light and dark | canvas excluded from the gate until stage 7; links to lists that do not exist yet are not drawn | session scratchpad/board-qa, docs/design/board/qa |
| (untested) 2026-11-22 | Board rebuild stage 6, server half: every decision option in `/api/standing` carries `reach`, the entries `ogy impact` returns for what it sets (links out and links in, set entries left out, sorted, 50 at most with `count` and `truncated`), because one-owner-per-fact; cached with the standing read by input identity | none | none | untested as an agent eval; `tests/test_web_standing.py` compares each list with `ops.run_impact`, the explicit empty case, truncation, one computation per input and the whole-KB time and size | an option that sets entries not yet written gets `sets: []`; options of one decision name the same addresses (uneven-options), so their lists are equal unless they set different fields; front end half (stage 6 rendering) not done | none |
| (untested) 2026-11-22 | Board rebuild stage 1 (ogy-ful.32): standing facts over the API, because one-owner-per-fact; status overview owns entry classifications and show owns decision status | none | none | untested as an agent eval; two HTTP scenarios cover CLI parity, all decisions, delegation, authentication, repository lock, 304 and answer freshness; just test: 608 passed, 2 warnings; 80 browser assertions across both KBs, desktop/phone, light/dark; eight screenshots inspected | just check blocked by missing Biome 2.6.8 lock/binary; existing S3 checker fails exact DOM address inventory; static front end untouched; F1/F4/F10/F11/F16/F18/F98/F104 data side only; option reach deferred to stage 6 | /tmp/standing-qa/results.json |
| (untested) 2026-11-22 | Board rebuild stage 0 (ogy-ful.31), because fix-the-class: external CDP gate for overlap, type and forbidden viewer words | none | none | untested as an agent eval; blank heading passes 12 runs; 8 real-board runs fail on 10px text (6 also exceed five sizes); all 8 screenshots inspected; just test: 606 passed, 2 warnings | F118 remains open: first synthetic lending-02 put refused copied agreements and answer histories, so generation stopped as instructed; 4 synthetic screenshots unavailable; existing S3 checker fails exact DOM address inventory; just check fails Biome tool pin (2.6.8 absent from mise.lock, executable unavailable) | session scratchpad/board-qa (baseline.txt, results.json, synthetic.txt) |
| (untested) 2026-11-22 | S3 stage 3 draws inspection entries without edges, because one-owner-per-fact; measured layouts depend on data and detail class, with one mention path and row-local E1 badges | none | none | untested as an agent eval; scratchpad Chromium scene measurements and repository gates only; see docs/board-draw.md | Stage 4 edges and interactions; missing Biome 2.6.8 remains coordinator-owned | none |
| (untested) 2026-11-22 | S3 stage 2 adapts inspection v2 into board entries, parts and relations, because one-owner-per-fact; area counts expose every address, document replacement preserves surviving view state, and locked reads memoize encoded inspection by input identity | none | none | untested as an agent eval; HTTP regression in tests/test_web_cache.py and scratchpad Chromium checks on both KBs | Stage 3 drawing; Biome installation and lock remain coordinator-owned | none |
| (untested) 2026-11-22 | Harden serve and inspection against adversarial findings 1-16, 21-22, because fix-the-class; scoped sessions, HTTP pinning, read isolation, typed YAML, full-input cache identity, private token lifecycle | none | none | untested as an agent eval; original HEAD fails 32 regression cases, one duplicate-header case already refuses; regression and quality-gate results recorded in ogy-btz | Shelf release is coordinator-owned; consumer workaround documented in docs/serve-hardening.md; findings 17-20 intentionally excluded | none |
| (untested) 2026-11-22 | Adopt shelf snapshot `blueprint-v0.12.1`: GitHub heading views replace removed Markdown mode arguments; `any-local-service` owns authority checks, browser authentication, health and serving, because one-owner-per-fact; Beads hooks use routine sync and inherit the Git remote; obsolete knowledge overrides removed | none | none | untested as an agent eval; regression coverage in `tests/test_evidence.py`, `tests/test_review_pages.py` and `tests/test_web.py`; blueprint and import-linter check configuration | No agent comparison run; shelf release and pins supplied by the coordinator | none |
| (untested) 2026-11-22 | S2 loopback board API reuses inspection and the existing MCP tools in one process, because one-owner-per-fact; health precedes authentication, browser navigation exchanges a token for a cookie, and reads reload the worktree | none | none | untested as an agent eval; acceptance covered by `tests/test_web.py`, `tests/test_view.py` and the MCP contract | S3 front end, S4 answers; shelf promotion deferred by the task's prohibition on git writes and worktree creation | none |
| (untested) 2026-11-22 | S1 inspection library preserves resolved entries, list parts, typed link occurrences and ontology descriptors with explicit absence and content version identities (because storage-is-a-projection and one-owner-per-fact); no CLI or MCP surface added | none | none | untested as an agent eval; acceptance covered by `tests/test_inspect.py` on the tool library and ogy's KB | Derived inspection models and write-lock version enforcement belong to later beads | none |
| (untested) 2026-11-21 | Init refusal gaps: an `ogy.yml` (or `$OGY_CONFIG` file) that is not UTF-8 or cannot be read was exit 2 "bad settings"; `ogy init` now refuses it (exit 3, by name, before any write) like the other files, and `init --check` reports it as a line. Through `ogy put`, the case `unreadable` of `software/setup/workflow/init-reads-its-files` adds a file that cannot be read, a folder where init writes a file, and an unknown ontology (a usage error, nothing written), each run against the code first | none | none | untested; behaviour covered by `tests/test_init.py` (non-UTF-8 ogy.yml refused, failed first; a folder at AGENTS.md, .mcp.json or a hook file refused) | a bad-YAML ogy.yml stays a usage error; the owner's agreement on the reworded case | none |
| (untested) 2026-11-21 | Review fix through `ogy put`: in `product/removal/workflow/remove-entry`, step `check`, the case `bad-why` no longer says a removed item may be the reason (`removal.remove` passes `check_why` only the live decisions; such a why is refused "is no decision"); `single-part` says the entry is of a kind its parent holds only one of (`Holds.ONE`); a new case `blank-why` (order 0) for the blank reason `remove` refuses first. Other agreements kept; the step goes back to the owner's queue | none | none | untested; each case checked by running `ogy remove` on a copy (exit 3 with the code's reason) | the owner's agreement on the reworded step | none |
| (untested) 2026-11-21 | Review fix: commit 0e89fd5 had rewritten the option `shared-area` of `product/language/decision/shared-entries-home` after the owner chose it three times; its `sets` is restored through `ogy put` ("ogy check enforces it"). A new option `guidance` (placement is guidance; `layout.py` checks only which kinds live in `shared`) is answered by the coordinator under `judgement-delegation`; the rule's sentence is unchanged and still true. The owner's answers stay as history. The option `examples-first` of `smaller-next-step` was rewritten the same way after the owner chose it; left for the owner | none | none | untested; the rule's sentence checked against `src/ogy/layout.py` | `examples-first`: the owner's chosen text, or a precise one (a rule is unused only when nothing satisfies it and it constrains nothing) | none |
| (untested) 2026-11-21 | MVP cut doc records the owner-delegated decisions: (a) built lines stamped by the agent through a new command after the proof passes, ogy runs no tests, code-captured entries start unbuilt and are stamped in one batch, row 2 S-M; (b) task-loop's `just check` runs `ogy check --landing` scoped to a land (factory Git calls set core.hooksPath=/dev/null), prek stays the commit hook; (c) the init hook change, built; (d) the wiring adds a commit-time check. Nothing of (a), (b) or (d) is built | none | none | untested; records only | the stamp command and the task-loop wiring | none |
| (untested) 2026-11-21 | Prose-rules review: every L-item has its fate (docs/reviews/2026-11-20-prose-rules.md, "Listed: decided"). Held with a trigger and the four reviews' evidence: L1-L3 as one note on ogy-yy9.2, L5 ogy-yy9.84 (0 of 112 decisions have one option; an answered fill-in has one), L6 ogy-yy9.85, L11 ogy-yy9.86; L4 superseded by the corrected rule; counts 3 built, 6 held, 4 prose decided | none | none | untested; records only | the six held items wait on their triggers | none |
| (untested) 2026-11-21 | Prose-rules L-items decided by the coordinator under the owner's delegation (`judgement-delegation`), each a decision through `ogy put` and `ogy answer --delegated`: L10 `goal-realized-by-capability` work (goal.yml's `unused` requirement restored; 0 goals on ogy's KB read it); L9 `dependency-choice-is-a-decision` prose; L8 `handler-performs-rows-without-effect` may (handler about and guidance no longer say only rows with an effect); L7 kept as prose (table row corrected). L4: the rules `shared-entries-home` and `examples-before-kinds` (and the options in force that set them) no longer claim a check that does not exist. A scan of every rule's says found two more unbuilt claims, listed on bead ogy-yy9.87, not reworded: `term-use-is-computed` (a term no area uses is an error) and `who-may-say-yes` (a second human actor is a finding) | none | none | untested; `tests/test_requires.py` (a goal no capability realizes is unused work) | the two listed claims: build the check or reword with the owner | none |
| (untested) 2026-11-21 | Card rewrites through `ogy put`, owner-delegated: remove-entry's end `removed` in two plain sentences; its step `check` gains the two refusals `removal.remove` makes (the single part of a parent; a why or replacement that names nothing live), closing bead ogy-yy9.72; `init-reads-its-files` reads ogy.yml, AGENTS.md, CLAUDE.md, the prek config and core.hooksPath too, its refusal case lists every refusal init now makes, and the end `refused` says the refusal says what is at fault (true after the init fixes; a bad ogy.yml is a usage error, also before any write); the term `proof` reworded. Agreements kept; the sentences go back to the owner's queue | none | none | untested; sentences checked against `src/ogy/removal.py`, `src/ogy/init.py` and `tests/test_init.py` | the owner's agreement on the reworded sentences | none |
| (untested) 2026-11-21 | Decision `init-hook-owner`, answered follow-the-repo by the coordinator under the owner's delegation (`product/review/decision/judgement-delegation`): with a prek config `ogy init` merges one pre-commit entry running `ogy hook pre-commit` (kept when one already runs it, as ogy's `just ogy hook pre-commit`; comments kept, `any_yaml.append_item`) and leaves core.hooksPath alone; pre-push stays in the gate's own entry and the doctor asks for none, but reports a core.hooksPath that hides prek's hooks. Without a prek config it writes `.githooks` as before and refuses when core.hooksPath points elsewhere. The option's label said one entry per stage; corrected through `ogy put`. The ontology's agents block says "a gate script" as ogy's AGENTS.md already did, and init refreshed ogy's own block, so `ogy init --check` passes here | none | none | untested; behaviour covered by `tests/test_init.py` (merge, idempotence, kept entry, doctor lines, three bad configs and a foreign core.hooksPath refused before any write) | a prek config named other than `.pre-commit-config.yaml`/`.yml` (`prek.toml`) is not read | none |
| (untested) 2026-11-20 | Init bugs, owner-delegated: an AGENTS.md, CLAUDE.md, `.mcp.json` or `.claude/settings.json` that is not UTF-8 was a traceback; now a refusal naming the file, before any write, and a doctor line. A file standing where init needs a folder (`.githooks`, `.claude`) crashed after `ogy.yml`, the knowledge base and AGENTS.md were written; now every path init writes is checked first and refused by name. A remote with no default branch (`NO_REMOTE_LAND`) was already a refusal | none | none | untested; behaviour covered by `tests/test_init.py` (each refusal writes nothing, core.hooksPath unset) | none | none |
| (untested) 2026-11-20 | Follow-up to the landed base: a test of each way `target.landed` finds what has landed (main's upstream on a remote not named origin, origin/main with main tracking it, origin/main with no upstream); README's `migrate` row and AGENTS.md say a migration takes out a removed item no removal writes now | none | none | untested; behaviour covered by `tests/test_land_base.py` | none | none |
| (untested) 2026-11-20 | Root fix, owner's yes: a push of main was refused (`bad-snapshot`: the option `unknown-result` of `no-answer-path`, born and dropped in local commits on main, was recorded because the removal base was local main; the land check compares with origin's main). Every base reader goes through `target.landed` (the land branch's upstream, else `origin/<land>`, else the local land branch) by way of `merge_base`: `check` with no `--base`, the gate, pre-commit, a pushed non-land branch, the removal base of `remove`, `put --why`, `answer` and `migrate`; a land push still reads the remote's old sha, the same commit when fetched. `ogy migrate` takes out, and prints, a removed item no removal writes now (not in the base's ledger, its entry not in the base, not a starter: `removal.unrecorded`), which dropped the bad item; Git keeps it | none | none | untested; behaviour covered by `tests/test_land_base.py` (the owner's scenario with a remote: no item written, the land push passes; migrate drops only the unrecorded item, keeps one the base had and one the base's ledger holds) | a stale `origin/<land>` (nothing fetched) is read as landed; a push to a remote other than the upstream or origin; the id `unknown-result` is free again | none |
| (untested) 2026-11-20 | Affected-file selection (decision check-every-commit, answer affected-only, owner): the pre-commit hook does no work (two Git commands, no entry read) when the commit changes neither `docs/kb` nor a file its `src` items cite; the cited paths are kept per KB tree id in the Git directory, and with none kept the hook checks | no eval: tooling change | - | tests: `tests/test_hooks.py` (a bound of two Git commands; a cited file, a KB change and a missing cache are all checked) | the skip trusts that HEAD's knowledge base was checked; the gate and the push still check the whole tree; whether the cached paths go stale when `ogy.yml` evidence schemes change is untested | |
| (untested) 2026-11-20 | Gate-kit migration (blueprint 0.5.0 then 0.6.0, owner): `just check` is the kit's gate with one lint preset; `ogy.entry` is the entry point (cli and mcp_server no longer import each other); every eval script (`blind.py`, `check-run.py`, `guess-rate.py`, `blame-list.py`, `tally.py`) answers `--help` and refuses an unknown flag; the MCP tool list is a committed snapshot with all four annotation hints on every tool; no behaviour of a command changed | no eval: checker, tooling and wire-contract change only | - | tests: `tests/test_eval_scripts.py`, `tests/contracts/test_tool_list.py`, `tests/test_stdio_serves.py`, bats under `tests/shell` | the eval scripts' outputs are unchanged, but no counted run was repeated on them | |
| (untested) 2026-11-20 | Review fix: the elicit and ogy-capture skills named the third read-back group "assumed", a word the term `proposal` avoids; both now say "proposed", as the glossary's read-back does (said, concluded, proposed), in the read-back steps and in their output lists | none | none | untested as a skill step | the computed field `assumed` in the software ontology keeps its name | none |
| (untested) 2026-11-20 | Review fix, wording through `ogy put`: the end `removed` of `product/removal/workflow/remove-entry` adds that an entry `ogy init` starts with is always recorded (as `removal.recorded` does); the term `proof` says "what an entry says", not "a rule or quantity" (quantity needs no proof since D15). Agreements kept; both sentences go back to the owner's queue | none | none | untested; sentences checked against `src/ogy/removal.py` and the kinds' `needs_proof` | the owner's agreement on the two sentences | none |
| (untested) 2026-11-20 | Review fix: `ogy init` read AGENTS.md, CLAUDE.md, `.mcp.json` and `.claude/settings.json` and checked their shape (mcpServers and permissions objects, permissions.deny a list) only after writing `ogy.yml`, the knowledge base and AGENTS.md, so a `.mcp.json` of `{"mcpServers": []}` left those written and refused with exit 3. Now every read and shape check runs before the first write, as the module promises, so `init-reads-its-files` holds | none | none | untested; behaviour covered by `tests/test_init.py` (each shape fault refuses and writes nothing, core.hooksPath unset) | an AGENTS.md that cannot be decoded still fails as an error, not a refusal, though before any write | none |
| (untested) 2026-11-20 | Sweep follow-up: the goal requirement taken out (no prose or decision said a goal must be realized; listed as L10); the capability one waits on the unanswered decision `capability-realized-by-workflow` (proposal: work); the review covers the whole README, docs/guidance.md and docs/agents (11 listed, 21 prose); guidance.md no longer calls an unused rule an error; a home path left the MVP cut doc | none | none | untested; `tests/test_requires.py` also asserts the no-answer work is the row's own layer's | the owner's answer on B2 and L10 | none |
| (untested) 2026-11-20 | Sweep of prose rules a check could read (skills, README, docs/guidance.md, kind guidance): 3 built (no-answer path, capability with no workflow, goal with no capability), 24 already checked, 9 listed for the owner, 20 stay prose; the table is docs/reviews/2026-11-20-prose-rules.md | none | none | untested; a read-only inventory | the 9 listed items (L1-L9) | none |
| (untested) 2026-11-20 | Sweep, theme realizes: the capability guidance said in prose only that a workflow realizes a capability, and nothing read that a goal is realized. Now work: a capability no workflow realizes (`no-workflow`), a goal no capability realizes (`unused`); the prose left the guidance | none | none | untested; behaviour covered by `tests/test_requires.py` | 7 new work items on ogy's own KB (capabilities with no workflow yet, goals with no capability) | none |
| (untested) 2026-11-20 | Beads: ogy-yy9.29 notes M4 settled (refused as a result, a failure end plus the no-answer rule); ogy-yy9.2 reduced to the rule with what is left noted, kept open, related to .29; ogy-yy9.5 notes question 3 automated; the MVP cut doc's row 3 marked done | none | none | untested; records only | .2's reads of outside facts and closed rerun value | none |
| (untested) 2026-11-20 | The capture skill's hazard pass drops its question "what if we cannot tell whether it happened?" and points to `ogy work` (`no-answer-path`), so the check is the only copy of the rule; six questions remain | none | none | untested as a skill step | whether captures still raise no-answer cases a check cannot see (an outside fact read, not told) | none |
| (untested) 2026-11-20 | On `proposed-words`: the decision `no-answer-path` cites rigid-where-checked, one-owner-per-fact and fix-the-class with `because` | none | none | untested | none | none |
| (untested) 2026-11-20 | The term `no-answer path` proposed in product/shared/glossary (avoid: unknown result, unknown end), the same word as the work status `no-answer-path`; unagreed until the owner's review round, so on the branch `proposed-words` (an unagreed term is `term-not-agreed` on a land). The decision's option key `unknown-result` became `third-result` (removal recorded) because the term avoids its words | none | none | untested; `ogy check` reads the avoided words | whether agents keep to the word | none |
| (untested) 2026-11-20 | Two principles proposed, unagreed until the owner's review round: `one-owner-per-fact` (a rule is a check or prose on its entry, never both) and `fix-the-class` (a gap found is fixed for its whole class). On the branch `proposed-words`: an unagreed principle is `term-not-agreed` on a land, so it reaches main only after the review | none | none | untested | whether agents cite them with `because` | none |
| (untested) 2026-11-20 | The no-answer rule (misfit M4, decision `no-answer-path`): a case, choice or timeout row that tells a program actor or a dependency owes a no-answer path as work (status `no-answer-path`): a timeout, or a case ending in failure, on its step or the next, and a rule it satisfies on whether a repeat is safe. `end.result` keeps two values. Grammar: a hop filter key `@kind` (the entry's kind, from its address) | none | none | untested; behaviour covered by `tests/test_requires.py` (the confirm-order row telling PayRight) and `tests/test_tool_library.py` (notify's ok case) | the check reads that a rule is satisfied, not what it says; a failure case stands for no reply without saying so | none |
| (untested) 2026-11-20 | After the second review, fix 1: the landing check without stepping around blueprint. The root fix is in shelf's any-gate (local branch `any-gate-push-ref`, unreleased): its key names the branch the tree updates (the pushed remote ref, else the branch checked out), so a tree that passed `just check` on a branch runs the gate again when pushed as `HEAD:main` or merged into main, and `just kb` runs inside `just check`. Nothing in ogy changes until it is released; then the gate hook's entry goes back to the plain `any_gate pre-push --gate check -- uv run just check` | none | none | untested here; behaviour covered by any-gate's `tests/test_state.py` in the shelf | the any-gate release, then ogy's pin bump and entry change | none |
| (untested) 2026-11-20 | After the second review, fix 3: every reader of `land` goes through `config.land`, which refuses when `ogy.yml` names none: in a Git repository `check` with no `--base` and every write (each checks the worktree against the merge base; `remove` records against it) refuse as the hooks did, never checking against no base or recording against HEAD unsaid; init and its doctor read it the same way. An explicit `--base` reads no land branch | none | none | untested; behaviour covered by `tests/test_ops.py` (`check` at `.` and at HEAD and `remove` refuse and write nothing; `check --base HEAD` passes) | outside a Git repository there is no base and no land is read | none |
| (untested) 2026-11-20 | After the second review, fix 2: `ogy init` records `land` from `--land <branch>`, else the remote's default branch (`origin/HEAD`); with neither it refuses before writing anything and says how to set it, so a feature branch is never recorded as the land branch; a `--land` that contradicts `ogy.yml` is refused | none | none | untested; behaviour covered by `tests/test_init.py` (a clone on a feature branch records the remote's default; no remote refuses, then `--land` records it, a contradicting `--land` refuses) | a remote other than `origin`; whether init should ever read the default branch over the network | none |
| (untested) 2026-11-20 | Fable's second review, problem 5: work a later layer owes is matched by that layer, by the entry's own bare area (bare `ogy work app` lists an unserved step of `product/app` again), and by `<owing layer>/<area>` once that layer has the area; `software/app` stays a missing scope until software has it | none | none | untested; behaviour covered by `tests/test_owing.py` (a product-only repository, then one software entry in app) | whether owners read owed work under the area as theirs or the next layer's | none |
| (untested) 2026-11-20 | Fable's second review, problem 4: the land branch is `land` in `ogy.yml`, which `ogy init` records (the remote's default branch, else the branch checked out) and adds to an `ogy.yml` without it; the hooks and the merge base read it, nothing assumes `main`; with none, `ogy hook pre-push` and `gate` refuse, `init --check` says so, and `check` compares with no base. ogy's own `ogy.yml` says `land: main` | none | none | untested; behaviour covered by `tests/test_init.py`, `tests/test_hooks.py` (a repository on `trunk`) | whether init on a feature branch with no remote records the wrong branch; `check` with no land branch silently has no base | none |
| (untested) 2026-11-20 | Fable's second review, problem 3: ogy's own pre-push runs `just kb` (`ogy hook pre-push`) before any-gate decides to skip `just check` for a tree that already passed, so `git push origin HEAD:main` or a push from a branch tracking origin/main gets the landing checks; blueprint refuses a second pre-push hook (`hooks.pre-push-is-the-gate`), so it is the first command of the gate hook's entry | none | none | untested; behaviour covered by `tests/test_hooks.py` (the parsed hook config) | `git push o later main`: prek names only the first ref, so main is not checked (documented where the hook is set up) | none |
| (untested) 2026-11-20 | Fable's second review, problem 2: "since you agreed" shows a diff (or says its own fields are as agreed) only when the oldest commit holding the stored `agreed.hash`, its whole knowledge base read as `ogy migrate` would, rehashes the entry to that same hash; a yes written with an edit in one commit, or a hash taken under older kinds, says the card must be read whole. On ogy's own `review --all`: 17 since-lines, 10 read whole (were diffs against migrated text) | none | none | untested; behaviour covered by `tests/test_surface.py` (a yes and an edit in one commit, then a second edit; a real yes and a long value) | whether owners re-read the cards now read whole, or whether an older-kinds rehash is worth having | none |
| (untested) 2026-11-20 | Fable's second review, problem 1: a pushed branch other than main is checked against its merge base with main, the base `ogy remove` records against, not the commit the remote branch held; only a land (a push to `refs/heads/main`) is checked against the commit main held, so a branch that removed an entry born on it pushes again | none | none | untested; behaviour covered by `tests/test_hooks.py` (a branch push with a real old sha after a remove; a land with a real old sha still refused) | whether a branch should ever be compared with its own remote copy | none |
| (untested) 2026-11-20 | Fable's review of staged requirements, problem 5: the removal of an entry `ogy init` starts with (`starts.yml`) is always recorded, even when the base never had it, so `ogy init` never adds it again; `check --base` accepts such an item with no entry in the base; a removal before the first commit works (`last_seen` is 40 zeros) | none | none | untested; behaviour covered by `tests/test_init.py` (on a branch, and in a repository with no commit) | whether a starter's id should ever be free again | none |
| (untested) 2026-11-20 | Fable's review of staged requirements, problem 4: a requirement is owed by a later layer only when every alternative path crosses into it; when one alternative stays in reach of the entry's layer it is that layer's own work (still work, never a fault). `unwritten` (an effect writes it, or an interface accepts it) is now product work, listed by `ogy work product`, not `ogy work software` | none | none | untested; behaviour covered by `tests/test_owing.py` | whether product owners read `unwritten` as theirs to close | none |
| (untested) 2026-11-20 | Fable's review of staged requirements, problem 3: "since you agreed" reads the agreed version from the oldest commit whose file holds the stored `agreed.hash` (the commit that wrote the yes, following renames), never by hashing old text under today's kinds; a long value shows the part that differs; with no such commit it says how many commits changed the file. On ogy's own `review --all`: 13 changed cards, 12 with field diffs, 1 whose own fields are as agreed (what its yes reaches changed), none "not found" | none | none | untested; behaviour covered by `tests/test_surface.py` | an entry moved between list files is not followed (Git follows a whole file only) | none |
| (untested) 2026-11-20 | Fable's review of staged requirements, problem 1: every layer `layers:` declares is a scope of `check`, `work`, `review` and `status`, with entries or not yet (a product committed alone answers `ogy work software`); work a later layer owes is matched by that layer alone, never filed under an area of the entry's name that layer does not have | none | none | untested; behaviour covered by `tests/test_owing.py` (a product-only repository) | whether `ogy work software/<area>` should list owed work once that area exists | none |
| (untested) 2026-11-20 | Fable's review of staged requirements, problem 2: one entry point, `ogy hook pre-commit|pre-push|gate`, decides "is this a land" from the ref being updated (a push to the remote `refs/heads/main`, or the gate with main checked out) and runs `check --landing` only then; a commit is never a land, so a fresh `ogy init` repository still makes its first commit. `just check` runs it as `kb` (the plain check on an ordinary branch); `ogy init` writes `.githooks/pre-commit` and `.githooks/pre-push` calling it; tools/kb-staged-check.sh is gone | none | none | untested; behaviour covered by `tests/test_hooks.py`, `tests/test_init.py` | whether a push of several refs at once (prek hands the gate only the first) lets a land through; whether owners agree the starters before their first push | none |
| (untested) 2026-11-20 | Fable's review 6: a decision with no options needs no proposal (a bare question, answered in words with `Q1: <words>`, which writes nothing and tells the agent to add an option and answer it); with options the proposal stays required; `yes all` leaves a bare question and says to answer it in words | none | none | untested; behaviour covered by `tests/test_reply.py` | whether owners answer bare questions in words or leave them | none |
| (untested) 2026-11-20 | Fable's review 7 and 5 (decision checks-fault-landing-work): a requirement whose path goes back to kinds only a later layer holds is work, derived from `layers:` and `link_direction` (the hand-set `work: true` on unhandled, unwritten and unserved is gone; a fault-weight one is refused when the kinds load); `ogy work <layer>` lists what that layer owes (bare `work` and `status` stay whole); `choice-not-offered` is gone: a choice a serving interface with `offers` leaves out is `unoffered` work on the interface | none | none | untested; behaviour covered by `tests/test_owing.py`, `tests/test_toy_ontology.py` | whether owners read `ogy work software` as the product's handover | none |
| (untested) 2026-11-20 | Fable's review 8: `end-unreached` and `never-started` are landing checks (an unfinished layer), refused only by `ogy check --landing`; a branch and `ogy put` let a half workflow through | none | none | untested; behaviour covered by `tests/test_surface.py`, `tests/test_v5_check.py` | whether a half workflow is finished before it lands | none |
| (untested) 2026-11-20 | `ogy check --landing` gates landing: `just check` runs it (`kb-landing` in `check-extra`, so the pre-push hook does too), and ogy's own pre-commit hook runs it on a commit straight on main or master (the hook `ogy init` writes does not: a fresh repository's starting principle waits for the owner's yes, so its first commit on main would be refused) | none | none | untested; behaviour covered by `tests/shell/kb-staged-check.bats`, `tests/test_init.py` | whether a branch that pushes an unfinished layer is refused too often | none |
| (untested) 2026-11-20 | Fable's review 4: `ogy check` and `ogy review` (and `status`) take a layer, `<layer>/<area>` or an area, as `ogy work` does; a `changed` card shows what changed since the person's yes (`field: old -> new`, read from the newest commit holding the agreed hash) | none | none | untested; behaviour covered by `tests/test_surface.py` | whether owners read the change instead of rubber-stamping | none |
| (untested) 2026-11-20 | Fable's review 1: skills and the AGENTS block say work goes in stages, an agent stops at its own layer and hands over with `ogy work <its layer>`, and the hazard pass does not demand every dependency up front | none | none | untested | whether agents stop at their layer | none |
| (untested) 2026-11-20 | Fable's review 2 (decision check-every-commit): the pre-commit hook (tools/kb-staged-check.sh and the one `ogy init` writes) checks every commit, not only one that touches docs/kb, so a code rename that breaks a `code:` source is refused at once | none | none | untested; behaviour covered by `tests/shell/kb-staged-check.bats`, `tests/test_init.py` | the hook's time on a large knowledge base | none |
| (untested) 2026-11-20 | Fable's review 3: `ogy remove`, a `put --why` drop and an answer that says no write a removed-ledger item only when the base (merge base with main, else HEAD) had the entry; one born on the branch or never committed leaves none (Git keeps it) and its id stays free | none | none | untested; behaviour covered by `tests/test_removed_snapshot.py` | whether an id freed this way is ever reused by mistake | none |
| (untested) 2026-11-20 | A layer commits alone (decision a-layer-commits-alone): a row with an effect and no handler, a row telling a program actor without a handler using a realizing dependency, and an attribute nothing writes are work (`unhandled`, `unwritten`), not faults; the tell requirement moved from effect to the rows; `ogy work` takes a layer or `<layer>/<area>` | none | none | untested; behaviour covered by `tests/test_requires.py`, `tests/test_v5_check.py`, `tests/test_surface.py`; Fable checked a product-only fixture: 5 faults before, none after | whether owners write product stages first and read `ogy work product`; whether `check --landing` should refuse `unhandled` | none |
| naming v2 2026-11-20 | Do the stage-1 kind and field names (quantity, enum, setting, dependency, workaround, handler, ...) place facts better than the old names, read from the map and glossary alone? | A before, C0 names, C names with like/unlike lines, B after; 6 runs each on `claude-opus-5-5` and `claude-haiku-5-5`, two blind scorers per run (48 runs, 0 excluded) | `small`: C0 minus A +0.25 link items of 51 (90% -1.41 to +1.91); B 47.0 against A 44.25 (descriptive). `default` at the ceiling (A 47.5) | **hold: no effect larger than 4 items**; the names stay (rule 7); no name refused | fact [24] (the fixed reply layout of [10]) is a `rule` in 45 of 48 runs on every arm against the key's home on [10]: the key or the map; C0 drops `workaround`'s parent and the empty `proof` more often than A on `small` (described only) | [naming/v2](naming/v2/README.md) |
| (untested) 2026-11-19 | Fable's review fixes 16, 15, 13, 7 (checker): the meaning fingerprint (agreements, cards, removed items) split from the build hash (built record, work left); a move found by kind and id, the fingerprint only breaks ties; an answered guess is inert and a delegated answer is its own card; `agreed-term-in-sets`; answer `where` schemes ai, bd, file; term `moved_from` dropped | none | none | untested; behaviour covered by `tests/test_edit.py`, `tests/test_migrate.py`, `tests/test_move.py`, `tests/test_writes.py`, `tests/test_terms.py`, `tests/test_shared.py`, `tests/test_tool_library.py` | whether owners see fewer stale cards after a proof or a pin change | none |
| (untested) 2026-11-19 | Fix 11 (ogy-yy9.57): `guidance:` on every kind file (how to decide: the variation test on actor, `by` against `because` on rule and principle), printed by `ogy kinds <kind>`; `ogy kinds --map` (one line per kind by layer, parts indented, then the declared rules and the flow's fixed checks as sentences); AGENTS block and ogy-capture read `ogy kinds <kind>` before a first entry of that kind | none | none | untested; behaviour covered by `tests/test_kindmap.py` | whether agents read the guidance before creating an entry, and whether it cuts actor-per-name captures | none |
| (untested) 2026-11-19 | Fix 7 (ogy-yy9.53): conditional requirements in the kind language (`if_equals`, `needs_field`, `without`, list-part items); workflow trigger, attr `of` (type `one` only, decision `list-attr-of`) and effect `do`/`on` declared; `choice.when` (harm who-is-allowed) with one choice without it, declared on step; `attr.derived`, never written, no max or optional; conditions may name actors | none | none | untested; behaviour covered by `tests/test_requires.py`, `tests/test_v5_check.py`, `tests/test_tool_library.py` | whether agents use `choice.when` for a narrower screen and a case for a different path | none |
| (untested) 2026-11-18 | Fix 10 (ogy-yy9.56): a term is compressed, `word`, `says` (one line of under 15 words, `term-too-long`) and `avoid`; `of`, `distinct`, `example`, `borrowed` and `group` dropped through `ogy migrate` after their content went into `says`; a term needs no evidence | none | none | untested; behaviour covered by `tests/test_terms.py`, `tests/test_readers.py`, `tests/test_review_pages.py`, `tests/test_tool_library.py` | whether 15 words keep a word unambiguous for agents, and whether the owner re-agrees the 31 changed terms | none |
| (untested) 2026-11-18 | Fix 5 (ogy-yy9.52): the reserved area `shared` per layer (only `shared` kinds: term, actor, set, area); terms in `<layer>/<area>/glossary.yml`, the fixed folder `glossary/` moved out by `ogy migrate` (`moved_from`); actors in both layers; `ogy glossary [layer/area]` prints the shared terms, then each area's; skills and AGENTS block say where a word goes | none | none | untested; behaviour covered by `tests/test_shared.py`, `tests/test_ops.py`, `tests/test_terms.py`, `tests/test_tool_library.py` | whether agents put a word in the area that uses it and move it to `shared` when a second area uses it (the shared-home check is parked, ogy-yy9.60) | none |
| (untested) 2026-11-18 | Review fixes 4, 6, 8, 9: actor nature `program` and `step.actor` to actors only; rule `on` dropped for `by` on externals, workflows, entities, attributes and guards (outside their fingerprints; a pinned external's pin enters the rule's through `fingerprint.reached`); `external.terms`, `effect.value`, `config_key.used_by` and `config_key.default` dropped; `guess.value` renamed to `sets` (all through `ogy migrate`) | none | none | untested; behaviour covered by `tests/test_tool_library.py`, `tests/test_examples.py`, `tests/test_edit.py`, `tests/test_migrate.py` | whether agents put `by` on the holder, and whether a default left as text is missed | none |
| (untested) 2026-11-18 | ogy stores no messages and no quotes: an answer keeps `said` (a short paraphrase), `from` (human or ai), `at` and `where`; a person's yes is `agreed` on the entry; `guess.heard` is a paraphrase; live capture records the answer with a paraphrase at once and shows it in the read-back (skills and AGENTS block) | none | none | untested; behaviour covered by `tests/test_writes.py`, `tests/test_reply.py`, `tests/test_settle.py` | whether agents write paraphrases short and faithful, and whether owners correct them in the read-back | none |
| (untested) 2026-11-18 | A move records nothing (no `moved` removed.yml item; every address rewritten in the same write, messages and answers included; `check --base` detects a move by kind, id and fingerprint); every finding is an error (area named like the product is `product-area`, no warnings) | none | none | untested; behaviour covered by `tests/test_move.py`, `tests/test_structure.py` | whether agents still reach for remove and put | none |
| (untested) 2026-11-17 | Persona needs no evidence (`evidence: none`); an answer agrees to no sentence (D9 `answer-not-agreed` removed; entries settled by an answered decision read "from your words") | none | none | untested; behaviour covered by `tests/test_gaps.py`, `tests/test_writes.py`, `tests/test_reply.py` | whether owners read sentences back; no card yet for entries that read "from your words" | none |
| E11 2026-11-17 | Does the capture skill (hazard pass, elicitation, read-back) surface more and settle more? | spec-v4 vs + skill (8+8 Sonnet, 4 blind Opus + 1 agreement) | hazard holes 6.25→8.9 (ranges 5-7 vs 7-11); settled 8.5→10.6; must-ask 3.5→4.75; mis-cite rate 3% both; size +2% | **adopt the skill** | harder derivations; review pass for the 3% mis-cites; hazard pass on code | E11-skill |
| E10 2026-11-17 | Does decision-shaped elicitation settle more with the same 7 questions? | spec-v3 vs + 16-line addition (fill-in + choice decisions, rank, src/because) (8+8 Sonnet, 4 blind Opus scorers + 1 agreement) | must-ask 3.4→5.1; settled 10.1→11.6; missed 4.5→3.1; mis-cited 0.9→2.9; size +18% | **adopt elicitation** for v4 | mis-cite rate per citation; H19-H21 missed by all | E10-elicitation |
| E9 2026-11-17 | Do provenance marks and a decision kind cut invention and owner questions? | spec-v3 vs + Fable's 33-line addition (8+8, same scoring) | invention at floor both; options-only decisions dropped money (must-ask 3.9→2.75); size +59% | **not adopted**; led to E10 | question count contaminated by the prompt | E9-provenance |
| E8 2026-11-17 | Does a tray-shaped ontology (cards, skeleton) make an AI notice gaps? | prose vs cards vs cards+skeleton (5+5+5, 1 blind Opus) | ceiling on noticing; cards invented 4 values in one slot; size +45-55% | inconclusive; slots need an "unknown" option | rerun on a harder scenario with companion-only holes | E8-tray |
| P17 2026-11-17 | Does the hazard grid on code beat a docs capture for real defects? | one Fable run on land code | 0 firm false alarms vs 5 of 6 from docs; one new candidate (F2) | promising, single run | F2 unverified; A/B with the grid not run | ../docs/probes (P17 ) |
| P16 2026-11-17 | Does the six-question hazard grid fit a product? | one Fable run on booking | 69 cells: 33 business, 25 technical, 11 noise | fits with two wordings and a 7th question | worklist not tool-built; repeat | ../docs/probes (P16 ) |
| E1-E7 2026-11-17 | Can spec-v3 describe task-loop itself; does it find edge cases? | one Sonnet run per area; E6 ontology vs prose; E7 Quint by hand | 5 of 6 candidates false (docs-only capture); unused fields listed | capture must read code; environment block needed | v4 items (bead .10.11) | E1-E7 |
| P15 2026-11-17 | Can an interview capture requirements? | 3 Sonnet runs, role-played | over-engineering list | interview works; owner never writes entries | not compared with doc capture | ../docs/probes (P15 ) |
| P11-P14 2026-11-16 | Do products fit the ontology; do readers confuse forms? | simulations (10 products), readers | v2 fixed structure; computed facts were the gap | led to FEEL subset in v3 | | ../docs/probes (P11-P14 ) |
| P1-P10 2026-11-15 | Plans, rows, upkeep, Git cost, tracker reads | single probes | see each | inputs to the KB design | | ../docs/probes (P1-P10 ) |

## Threads to continue (next evals, in order)

1. Done as E11 (adopted). Next: hazard pass on code as an A/B (P17 style), false-alarm rate as the metric.
2. **Mis-cites:** the rate is about 3% per citation (E11). Test a second-agent review pass against the owner's read-back.
3. **E8 rerun:** tray cards vs prose on the tool-library scenario, without asking for gaps.
4. **Hazard grid A/B:** grid vs free hunt on the same code area, false-alarm rate and real finds (bead .10.6).
| (untested) 2026-12-03 | text-rows-grouped answered per-check: `ogy work --tracker` prints one item per text check (`check:<status>`, `ogy.textwork.TEXT_CHECKS`) listing its entries, and an entry keeps an item only for its other statuses; `just beads` closes the per-entry beads whose keys left the list | none | none | untested as an agent eval; `tests/test_brief.py` (tracker items through the CLI and the grouping unit), seen red first | a check item's bead is rewritten whenever any flagged entry or detail changes | none |
| (untested) 2026-12-04 | one reach function (`ogy.reach`, `ogy.marks`) answered readers-are-rechecked (`recheck-nearest-readers`) and satisfier-reaches-its-rule (`holder-changed-rule-rechecked`): a change marks one hand item and a recheck on the nearest readers, `ogy work`, `impact`, the brief and `--via` use it | none | none | untested as an agent eval; `tests/test_reach.py` (soundness against the build hash on three KBs), `tests/test_stamping.py` | a recheck is shown as work (not as a tracker task, per inside-the-change-task) | none |
| (untested) 2026-12-08 | next-step-after-entry answered reason-refused-rest-listed: a put prints `next write:` under the entries it wrote, the entry to write and the neighbour to cite, read from the kind's `requires` lines (`ogy.writenext`); an unfinished chain stays work, no finding | none: tests only | - | not run | whether agents follow the line, and whether it crowds a large put, is unmeasured | - |
| (untested) 2026-12-09 | put-tries-changed-options answered: a put tries an option as if chosen only when it adds the option, changes its `sets` or `delegates` (wording fields `label`, `decided` are no effect), or writes the proposal (every option); an untouched option is not tried and its choice is refused when answered (`ogy.trial`) | none: tests only | - | not run; proved by `tests/test_put_tries_changed.py`, seen red first | whether agents still meet refusals for options they did not touch, unmeasured | - |
| (untested) 2026-12-09 | removal-cost-on-card answered whole-reach: under each option the review card prints `reads: n entries read what this rewords` (at most 3 named) and once per decision `rests on this: n decisions cite it with because` (`ogy.optionreach`); a zero prints nothing | none: tests only | - | not run; proved by `tests/test_option_reach.py` | whether owners act on the lines, and whether the repeated `reads` line under every option crowds a card, unmeasured | - |
| (untested) 2026-12-09 | note-facts-and-record-facts answered record-or-note: a date typed after answered, agreed, chose or said is refused only in a sentence that names (by address, or by a glossary term of two words or more) an entry holding an answer or an agreement, and the refusal prints the recorded day; a round id is refused in every sentence, with its own message; any other date is text. The number check (`number in text`) reads only title, says, label, decided line and question, never a context or a `why` (`ogy.typedfacts`, `ogy.textwork`, `ogy.proposalwork`, `ogy.prose.noted_fields`). `ogy show` and the review card print the option in force and its day beside each decision a context names (`ogy.namedforce`) | none: tests only | - | not run; proved by `tests/test_typedfacts.py` and `tests/test_textwork.py`, seen red first (the old tests of a typed date with no entry named and of a number in a context pinned the old rule and were rewritten) | whether a sentence naming an entry with a different day than the typed one should pass; a glossary word of one word never names an entry; the two rules stay unbuilt until stamped | - |
| (untested) 2026-12-10 | set-edited-with-no-answer answered refused-by-effect: `ogy check --base` compares the effect of a chosen option's `sets`; a `null` added for an entry neither side holds, that another option of the decision gives fields, is no difference (the writer's `uneven-options`); a dropped `null` and a base `null` that became another entry are refused (`ogy.setsedit`) | none: tests only | - | not run; proved by `tests/test_sets_edited.py` |
| (untested) 2026-12-10 | prevention-built-first answered ranked, rule-decision-runs-its-check answered built-before-asked, new-field-declared-and-linted answered declared-on-option: a decision with no answer is held out of review rounds only while a rule its own proposal sets, that constrains a decision, a review round or an entry, has no matching built line (`ogy.held`; a starter card and a decision asked again are never held; the review footer names each held decision with its rule; the card prints the rule's proofs and built line); the do-now line names the build of an unbuilt rule an answered decision set to hold decisions ahead of all work but a finding (`ogy.donow`); an option's `declares` adds a field to a kind in memory and the put is refused when the kind lint finds a new problem (`ogy.kindtrial`) | none: tests only | - | not run; proved by `tests/test_held.py` and `tests/test_kind_trial.py` | whether agents write `declares` rather than prose for a new field; whether a proposed check rule that is never built keeps its decision from the owner too long | - |

Round 3 parallel validation also exposed contention between static fixture reads.
Those tests now read private fixture copies through the real reader, retaining
disposable repositories where repository selection is under test. Golden data
and production locking semantics stay unchanged.

v1 to v3 converter dry run, phase 4a (2026-12-15, ogy-0hdb, ogy-h4zr): **untested as an agent eval**; deterministic
only. Evidence in `evals/convert/` (loss report, identity map and built events for `docs/kb` and the tool-library fixture;
protocol in that README). Proved by `tests/test_convert.py` and `tests/test_convert_review.py`: the dry run writes nothing, every top-level v1 field has one
status, owner answers wait for phase 4b, a rule and a decision of one id merge, any other clash is refused with no id invented,
removed ledgers become valid loss events rebuilt from their snapshots (removed states, steps with outcomes, cases), part removals
chain by UTC instant, malformed ledger items are listed, a merged rule's option effect is a listed loss, not a deleted
decision, flow links are qualified and typed, no local id is invented, a removed id reused by a live entry is refused. Next: phase 4b needs the owner's
answers on entity/term and principle/decision clashes and on how v1 answers enter v3.

Slice 20 (ogy-ksru, 2026-12-15): **untested as an agent eval**. Deterministic
review-consequence regression coverage only; no capture or owner-comprehension
measurement. Adoption requires zero review-display regressions and bare `just check`
exit 0. `tests/test_v3_review_cards.py` exercises the shop golden and frozen T1
poll/notify/bounded-exception golden (`tests/golden/v3/review-t1.txt`), common versus
branch effects (`tests/golden/v3/review-delegate.txt`), current versus pending policy, sparse omissions and removals,
typed fill previews, calls versus transfers, stable ordered display fingerprints,
and mutation isolation. The tests were written first and failed with the missing
renderer; follow-up disclosure tests failed before implementation. Rendering uses
slice 19's effective projection without storing receipts, review rounds or assent.
All 27 focused cases pass, including partial supersession and the failure-first
empty-map regression: a sparse empty mapping retains existing fields. T1's
immediate acknowledgement explicitly displays run-id and live-link writes beside
the eventual report paths. Full eventual-result baselines bind reviewed meaning,
including result rewording with an unchanged destination (seen failing first).
The handled-call fixture distinguishes acknowledgement from report/failure/silence
handling, also seen failing before the display correction.
No agent-comparison adoption claim; gate results are
reported at handoff.

Slice 20 round 2 (ogy-ksru, 2026-12-15): **untested as an agent eval**.
Primary engineering metric: review-binding regression failures; adopt at zero
plus bare `just check` exit 0. Astra's S1/A1–A3 reproductions and Fable's shared
formatter/binder and unchanged-value requirements add 20 deterministic cases:
19 failed before their fixes; the previously untested Calls after choice branch
passed its new control. All 47 review/binding cases now pass, and the 485-case
review, binding, transaction, allocation and history-review run passes.
Authored captions are JSON-delimited with `readiness.exact`; effective answers
are displayed by event identity while selected cards and authored options retain
order. Empty facts/states maps show their projected result; unchanged values are
labelled unchanged. Call selection uses the existing classification, including an
unknown recipient, and binds result meanings, handling actions and timer baselines.
One helper owns binding, unused-name refusal and supplied-type validation; candidate
batches retain their required allocation-before-type-validation stage. The updated
T1/delegate goldens and explicit shop golden cover the changed display.
The design and slice rows now cite coordinator decision C8 (2026-12-15): no state
between review and answer; retain the display, fingerprint and receipt properties
with the answer event after lock-time re-rendering. No claim of measured owner
comprehension or agent improvement; final gate results are reported at handoff.


Slice 20 (ogy-njo7), 2026-12-15: **untested as an agent eval**.
Question: does a carried effective-decision binding retain reviewed meaning across
separate CLI preview and save calls? Primary metric: cross-call freshness
regression failures; adopt at zero, a failing mutation in both layouts, and bare
`just check` exit 0. No model arms or agent measurement ran.

Slice 19 already satisfies the acceptance criteria: `assignments.effective_content`
owns surviving prescription meaning, `inspections.binding_value` resolves it,
`fingerprints.fingerprint` owns canonical hashing, and the writer checks the
carried inspection against locked durable history. Round 3 A1 and round 4 S1
already guard concurrent/imported binding checks and checking-only evidence.
No production change or second fingerprint implementation is needed.

The 12 new CLI scenarios in
`tests/test_v3_inspections.py::test_cross_call_save_checks_only_carried_reviewed_meaning`
cover entries and direct facts layouts, with/without a decision binding, across
changed reviewed prescriptions, candidate-only rewrites and unrelated edits.
A valid superseding answer changes the duration from five to three: a carried
binding refuses with R2 and preserves all YAML bytes; without a binding, save
uses current reviewed meaning. Candidate rewrites to two preserve the immutable
reviewed prescription of five and do not invalidate its decision binding.
The bead's original inline-prescription reproducer predates slice 19's durable
reviewed history; these scenarios exercise the current account instead.

All 12 pass without source changes. An in-memory mutation removing effective
prescriptions from binding resolution produces two intended failures, one per
layout (save incorrectly exits 0 instead of R2); four controls pass. The mutation
ends with its process and changes no source files. An initial fixture error used
`fields: [[]]` rather than the supported whole-target `fields: []`; its four
setup failures are excluded from the regression result. Final gate result is
reported at handoff.
| (untested) 2026-12-15 | lane C seam: `ogy.v3.cli` is a dispatcher over `cli_check`, `cli_show`, `cli_put` (one module and one test file per verb); behaviour, output, exit codes and `--help` unchanged, so no eval applies; the existing CLI goldens and parse-exit tests are the check. |

v1 to v3 converter, C18 gate (2026-12-15, ogy-0hdb): **untested as an agent eval**; deterministic only. The converter refuses to run
(exit 3, nothing built) unless v1's own `check` is clean; removed snapshots reach the mappers only when v1's field check accepts them,
and the rest are listed whole. Proved by `tests/test_convert_gate.py` (one mutation table of 25 malformed bases, each exit 3; the
fixture and `docs/kb` pass; blocker tests for the principle `because`/`why`, a fallback case `order`, removal homes, `title`/`said`
and non-conforming snapshots; a transition only counts as performed by a built workflow) and `tests/test_convert_inputs.py` (the
inventory is built from v1's loader and ledger ids; four negative controls). Evidence regenerated in `evals/convert/`; protocol and
counts in its README ("Gate: v1's own check first").
| (untested) 2026-12-15 | panel and six role skills (adversary, builder-agent-advocate, experimental-scientist, intent-engineer, language-designer, minimalist-architect) moved into `skills/` from iorlas-wip, owner's decision: a copy, text unchanged except home paths and the owner's first name redacted in review notes; ontology-designer stays in iorlas-wip as the one copy: roles.json names it as external (`iorlas-wip:ontology-designer`) and `route_items.py check` reports it; only the three scripts and their test were typed, formatted and made in-process to pass the gate, behaviour unchanged. Their own eval cases and scorecards (`skills/*/tests/`) travel with them; no new run. |
| (untested) 2026-12-15 | ogy-51ln: keep the v1 retirement inventory complete and expose remaining importers before removal | none: deterministic inventory and fabricated-tree AST tests, no agent comparison | Original brief-row mutation failed; first review produced 18 failures and exposed missing trial.py. Second review added 17 cases, with 15 failures before fixes and 69 passing afterward. Third review observed 25 failures before fixes for hidden/indented tables, discovery errors, empty inventories, suppressed entry-classification errors, ambiguous Order/declaration cases and invalid/absent modules. Third review: 102 focused cases passed; 17 isolated import-form mutants all failed their regression cases. Fourth review added 20 cases: 16 failed first (four symlink/real-checkout scans, four src.ogy import forms, four disguised duplicate headings/declarations, one explicit package init target, three indented section endings), four controls passed. Now 122 focused cases pass. Real isolated-python ogy.cli and step 1 scans exit 0; both just removal gates exit 1 with importers, never 2. Ruff lint/format pass; pyrefly has zero errors (three warnings). Corrected optionpairs disposition against optionput.gaps and design-v3 §6 | Untested as an agent eval; engineering adoption rule: missing-name mutation fails, restored inventory and importer tests pass, real-checkout scans succeed, lint and type checks clean | Symlinks are not source and are skipped explicitly. Importer step targets are explicit boundaries, not a transitive closure; dynamic imports and compilation validation are outside the AST scan; no agent-performance claim. Full just check remains with coordinator under the no-Git constraint | - |

v1 to v3 converter, round 5 (2026-12-15, ogy-0hdb): **untested as an agent eval**; deterministic only. The gate is v1's CLI path
(`cli.target_of` plus `ops.run_check`), snapshots are checked strictly, every envelope string is kept or listed, historical ownership is
decided by the resolved ontology, and the inventory verifies built output. Proved by `tests/test_convert_gate.py` and
`tests/test_convert_inputs.py`; counts in `evals/convert/README.md` ("Round 5").

v1 to v3 converter, round 6 (2026-12-15, ogy-0hdb): **untested as an agent eval**; deterministic only. Removal positions listed, v1 names
required for removed addresses, snapshot holding shapes checked before items, symlinks named unread, inventory checks each end's own text
and the retained content's fingerprint. Proved by `tests/test_convert_gate.py` and `tests/test_convert_inputs.py`; see
`evals/convert/README.md` ("Round 6").

v1 to v3 converter, round 7 (2026-12-15, ogy-0hdb, ogy-jzvw): **untested as an agent eval**; deterministic only. Integer priorities,
explicit null parts, and one generic accounting rule in place of the per-shape inventory walks. Proved by `tests/test_convert_gate.py`,
`tests/test_convert_review.py` and `tests/test_convert_inputs.py` (17 damage controls); see `evals/convert/README.md` ("Round 7").
| (untested) 2026-12-15 | Gate CPU and timing lane, second review (ogy-bl3m, ogy-pmla, ogy-osfw, ogy-wkke): correct hidden CLI regressions, JUnit identities, foreign summaries and Compact-dependent timing | none: engineering timings, `uv run --frozen --no-sync pytest -n 8 -p no:randomly -q`; one no-cache control and two safe cached t1 runs, same frozen command/byte comparisons; no statistical confidence claim | User CPU: unsafe optimized before fixes 9.060s; contemporaneous no-cache control 19.621s; safe cached 10.639s, repeat 9.733s (45.8–50.4% saved against control, 7.4–17.4% cost against unsafe). Pytest wall: 1.72s unsafe, 12.50s control, 2.48s/2.14s safe. Historical 22.718s → 10.782s CLI claim is superseded because it hid regressions; historical bl3m 101.864s → 56.948s is unchanged and not remeasured | Untested as an agent eval. Golden bytes unchanged; assertions and input isolation strengthened, not unchanged coverage. Every CLI command receives a fresh cold copy; checker and dependency paths use full-content keys, including equality-excluded fields and history. Distinct inputs run the real checker. Cold-show and flow-only readiness mutants are rejected. Group restoration precedes execution/reporting; real JUnit XML names plain and parameterized failures correctly and ogy matches RED. Summary ownership is validated on both paths. Atomic JSON timing includes controller/reaped CPU; only outermost controllers write, with serial/xdist warning/failure cases through Compact and nested inline/worker exclusions. Logs are ignored; stale, future, malformed and unverified records produce tests time unknown. Final focused validation follows below | CPU under-half target is not reliably established, though wall time is under half. Further copying/serialization/render/startup savings must keep cold commands and distinct-input checking. Installed runner has no per-test-step timestamps: helper honestly reports unknown until upstream supplies them; live queued gate and coordinator bare just check remain owed. No src/ogy/v3 or golden changes; temporary measurement plugin removed | - |

Second-review final validation: **123 passed**, 24.898s shell user CPU (including
controller and eight workers), 6.69s pytest wall, across `tests/test_v3_cli.py`,
`tests/test_gate_times.py` and `tests/test_xdist_group.py`, with
`uv run --frozen --no-sync pytest -n 8 -p no:randomly -q`. Nested pytest cases
are excluded from this count. The pre-fix subset was 16 passes / 11.629s user;
the larger final set is not a like-for-like speed comparison. Failure-first
checks exposed the cold-show and JUnit bugs (2 of 3 cases failed) and timing/
summary bugs (17 of 21 cases failed). `just lint` passes; `just typecheck`
reports zero errors and three existing warnings; `just ogy check` is `ok`.
No answers were recorded; status has 25 open questions and 124 dropped notices.
Beads remain in progress for coordinator handoff and outstanding adoption checks.

Third-review correction (2026-12-15, ogy-pmla / ogy-wkke), **untested as an
agent eval**, because fix-the-class: the second-review checker cache was still
unsafe. Findings do not reproduce checker mutations of `effective_view` and
`answer_source`; even equal cold inputs must execute the real checker. Removed
both checker and dependency-path caches. A loaded snapshot is shared, with a
pristine deep copy per command; this does not rerun the loader per command or,
at this stage, detect working-copy mutations. All frozen bytes, commands and
revisions remain compared. The new checker mutant computes findings first, then removes flows
only on later calls with a populated effective view; the old cache hid it and
the corrected golden loop detects it. The cold-command regression also requires
both derived fields to be populated on each independent snapshot.

Primary engineering metric: user CPU of the unchanged frozen T1 command loop;
adopt speedup only below half the supplied unmodified-test baseline, **22.7s**.
One isolated run of `uv run --frozen --no-sync pytest -n 8 -p no:randomly -q
'tests/test_v3_cli.py::test_frozen_cli_output[t1]'`, measured with Bash `time`,
used **13.075s user**, 0.486s system, 5.921s elapsed (pytest 5.10s). This includes
startup and all reaped workers. The plugin's shorter session scope reported
12.340s user / 5.133s wall. **42.4% CPU reduction; under half was not reached**
(threshold 11.35s). This run did not establish working-copy mutation coverage.
This is one engineering measurement
against a historical baseline, with no statistical confidence claim; the earlier
“safe cached” claims above are superseded. `/usr/bin/time` was absent, so that
attempt ran no tests; Bash `time` supplied the measurement.

Timing records now require the whole `started_ns..finished_ns` interval inside
the test step, including ordered endpoints. Missing endpoints and partial files
cannot establish timing. `pytest --collect-only` writes no record, so collection
cannot stand in for a killed or missing real stage. Inspection of installed
`gate_runner` environment handling found `GATE_DETAIL_DIR = run.folder`, whose
basename is the summary's `run`; controllers record it as `gate_run`, and a
summary naming a run requires an exact match. A missing summary run still
accepted unrelated sessions here; the fourth-review correction below closes it.
This installed runner still lacks per-step timestamps, so its actual
summaries remain unknown; upstream timestamps and a live queued gate remain owed.

Failure-first: interval/collection/cold-command subset had seven failures and
one passing incomplete-record control; the corrected checker mutant separately
failed against the old cache (the initial mutant used an invalid `.clear()` on
EffectiveView and is excluded). Final focused run: **131 passed**, 7.05s pytest
wall, 23.440s plugin user CPU (controller plus reaped workers), using the required
eight-worker command on `tests/test_v3_cli.py` and `tests/test_gate_times.py`.
`just lint` passes; `just typecheck` has zero errors and three warnings.
`just ogy check` is `ok`. Coordinator bare `just check` remains owed. No production
v3 or golden files changed; no Git operations or commits were performed.

Fourth-review correction (2026-12-15, ogy-fslp), **untested as an agent eval**,
because fix-the-class: the loaded-snapshot cache hid deletion of a fixture flow
on disk. The frozen CLI loop now compares every file's relative path and exact
bytes under the copied fixture directory after every command, including the T1
base file outside `entries`. The cache still shares an initially loaded snapshot
per revision and deep-copies it for each command; real checking and rendering run
each time. This preserves frozen command/byte comparisons and detects persistent
file additions, deletions and edits, but does not exercise loading again on later
commands, writes restored before the assertion, or writes outside that directory.
Byte comparisons avoid repeated YAML loading and do not rely on digest collision
assumptions. A fake checker deleting a flow on the first check was undetected
before the guard and is now rejected immediately.

Controller crash reports now remove xdist's group suffix using the raw crash ID
before JUnit reporting; worker restoration alone did not cover this path.
Real xdist teardown crashes, including a parameter containing `@` and an ungrouped
control, pass through the JUnit reporter and `ogy.junit.outcome`, which returns RED
for the original proof. Timing requires a nonempty string summary run and an
exactly matching record `gate_run`; a missing summary run cannot borrow a session
merely because it overlaps the test-step window.

Failure-first focused run: four failures (two grouped crashes, disk deletion,
missing summary run), two already-passing invalid-run controls. Final requested
eight-worker focused run on `tests/test_v3_cli.py`, `tests/test_xdist_group.py` and
`tests/test_gate_times.py`: **140 passed**, 8.67s pytest wall; Bash time measured
**39.482s user**, 3.350s system, 10.034s elapsed, including startup and reaped
workers. The plugin's shorter session scope reported 38.250s user / 8.702s wall.
Isolated guarded T1: **16.164s shell user**, 0.498s system, 7.427s elapsed
(6.37s pytest); plugin 15.180s user / 6.412s wall. Against historical 22.7s,
this is 28.8% lower, **not under half** (11.35s). No contemporaneous control or
statistical confidence claim; previous unguarded timings do not measure this
coverage. No production v3 or golden changes; no Git operations or commits.

Final repeat after import cleanup and equal-but-invalid run-ID controls:
**140 passed**, 7.39s pytest wall; Bash **35.462s user**, 2.864s system,
8.598s elapsed; plugin 34.410s user / 7.419s wall. `just lint` passes;
`just typecheck` reports zero errors and three warnings in the CLI check/put/show
test files. `just ogy check` is `ok`; 25 questions await the owner and
`ogy dropped` lists 124 notices. Recorded today: zero answers, zero with a note.
Bead ogy-fslp remains in progress for coordinator bare `just check`; upstream
timing adoption (ogy-an9n) and eventual xdist bridge removal (ogy-5ybx) remain
separate work. No agent-quality eval or whole-gate result is claimed.

Fifth-review correction (2026-12-15, ogy-fslp), **untested as an agent eval**,
because fix-the-class: controller crash identities no longer parse group suffixes.
Workers attached the grouped ID to reports bearing the original ID; each controller
kept that explicit mapping for a later crash. Real teardown-crash regressions
cover plain and parameterized proofs with `db@east`, `worker[1]`, ordinary groups
and ungrouped controls. The earlier claim that a crash before any report has no
green proof to override was false: loadgroup reschedules that item, and its
passing retry can leave the original proof GREEN.

Setup-crash correction (2026-12-15, ogy-4cbh), **untested as an agent eval**,
because error-first and fix-the-class. Engineering adoption rule: a first-attempt
setup or teardown crash followed by a passing retry must exit with test failure
and make the original proof non-GREEN through real pytest JUnit XML. Before the
bridge change, the two retry cases gave **1 failed, 1 passed**: setup reproduced
the false GREEN; teardown was already protected. The initial harness attempt used
unsupported `mark_test_pending` and raised an internal error; that run is not
regression evidence. The corrected harness uses loadgroup's automatic rescheduling.
Every loadgroup collection ID now carries the original ID's length before the
legacy ID. The controller reads the exact original prefix at collection finish,
before scheduling, without parsing group labels. This replaces report properties
and the report-time mapping; an outer crash hook preserves failed status even
when another hook requests a retry. All **12 bridge cases pass**. The requested
eight-worker run across `test_xdist_group.py`, `test_gate_times.py` and
`test_v3_cli.py` passes **157 tests**, 8.32s pytest wall (plugin scope: 8.364s wall,
30.790s user CPU, 3.740s system). No speed comparison or agent-quality claim.
`just lint` passes; `just typecheck` reports zero errors and three existing CLI
test warnings. `ogy check` is `ok`; 25 questions await the owner and `ogy dropped`
lists 124 notices. Recorded today: zero answers, zero with a note.
Group-label affinity, timing/docs issues and upstream bridge removal remain
separate work; no production v3 or golden edits. Full coordinator gate remains owed.

The frozen working-copy guard now compares relative paths, entry types from
`lstat`, regular-file bytes and symlink targets, including dangling links and
empty directories. Regressions reject an empty `removed.yml` directory, a new
dangling symlink, and replacement of an empty directory with a symlink, alongside
the existing file-deletion mutant. The cold-reader test now loads a private copy
and asserts every loader invocation uses it, avoiding contention with other
readers of the shipped fixture. This is still a persistent-mutation guard:
restored writes and writes outside the fixture directory are not covered, and
later commands still share initially parsed input through cold deep copies.

Without a stage manifest, a failed test step cannot establish complete timing:
it now always prints `tests time unknown`, even if earlier stages published
valid records. Missing, temporary, incomplete and complete second-record cases
exercise that conservative rule. Passing steps retain aggregation of their valid
owned records; upstream stage manifests and timestamps remain owed. Timing
publication catches `OSError`, prints one warning line, and releases the owner
environment marker; mkdir/write/replace failures all preserve a green pytest
exit verdict in real nested sessions.

Failure-first run: **14 failed, 8 passed**. After fixes, the requested
`uv run --frozen --no-sync pytest -n 8 -p no:randomly -q` on
`tests/test_v3_cli.py`, `tests/test_xdist_group.py`, `tests/test_gate_times.py`:
**155 passed**, 8.16s pytest wall; Bash time **41.742s user**, 3.537s system,
9.287s elapsed, including startup and reaped workers. Plugin session scope:
40.730s user / 8.195s wall. Isolated guarded T1: **12.180s shell user**,
0.473s system, 5.637s elapsed (4.87s pytest); plugin 11.470s user / 4.897s wall.
Against historical 22.7s this is **46.3% lower, not under half** (11.35s).
Single engineering measurements, no contemporaneous control, confidence or
agent-quality claim. `just lint` passes; `just typecheck`: zero errors, three
existing warnings. `just ogy check`: `ok`; 25 questions await the owner;
`ogy dropped`: 124 notices. Recorded today: zero answers, zero with a note.
No production v3 or golden edits, Git operations or commits. Coordinator bare
`just check` remains owed; ogy-fslp stays in progress until that gate is green.

| (untested) 2026-12-15 | slice 28a builder show views (context, schema, impact, diff): deterministic read-only displays over the existing snapshot; no model behaviour changes, so no eval applies; tests/test_v3_show_views.py is the check. The history and read-back displays (28b) carry the T1 disclosure eval. |

| (untested) 2026-12-15 | slice 29a find (live entries, removed entries, recorded answers): a deterministic read-only search over the snapshot and its history; no model behaviour changes, so no eval applies; tests/test_v3_find.py is the check. The five-to-three recovery eval belongs to 29b. |
ogy-pl65 (2026-12-15): **untested as an agent eval**. Question: do plain
snapshots derive answers only from receipt-backed history and read constitution
configuration from the requested revision? Primary engineering metric: snapshot
authority/context regression failures; adopt at zero, both regression mutations
killed in both layouts, and bare `just check` exit 0. No model arms or scoring ran.

Slice 19 already removed the inline answer path; slice 21 validates retained
receipts on load. `snapshot.snapshot_files` already reads `base.yml` from the
same immutable tree as the entries. No production change or compatibility path
is needed. Raw `answer.chose` is refused as R1, rather than silently ignored:
design-v3 §5 Protected batch interface excludes entry answers, and §4 requires
malformed input to fail. C8/C15/C16 bind retained review evidence to the answer
event; they do not establish trusted speaker identity against wholesale local
history rewriting.

`tests/test_v3_effective_history.py` now covers a history-free raw pick, intact,
missing and altered receipts, and two constitution revisions in both entries
and direct facts layouts. The revision scenario also checks foundation grounding,
projection context, reopening the first revision and independence from a third
working-copy selector. All 25 cases in the file pass. Two process-local mutations
(accepting an inline answer field; discarding versioned constitution settings)
each produce two intended failures, one per layout. No source mutation persists.
An initial assertion expected an unknown field's path instead of its diagnostic;
its two failures are fixture-assertion errors, excluded from the mutation results.
Goldens changed: none. Final gate result is reported at handoff.

ogy-pl65 round 2 (2026-12-15): **untested as an agent eval**; the same
engineering metric and adoption rule apply. Astra found two surviving mutations:
raw-answer selection from an in-memory snapshot and worktree configuration
fallback when the revision lacks `base.yml`. The raw-pick scenario now checks
the in-memory snapshot before loading, matches `entry.answer: unknown field`
and requires R1 on `decision/policy`. The constitution scenario now includes
a third revision without configuration, requiring `area/constitution` while
the worktree selects `area/working`. Fixture config paths are independent of
production `base_path`. Each surviving mutation now produces two intended
failures, one per layout. Always placing config inside the root also fails for
entries, with facts passing as the unchanged-layout control. All mutations are
process-local; the restored file passes 25/25 cases. Production and goldens are
unchanged. Bare gate result is reported at handoff.


| (untested) 2026-12-15 | panel and six role skills (adversary, builder-agent-advocate, experimental-scientist, intent-engineer, language-designer, minimalist-architect) moved into `skills/` from iorlas-wip, owner's decision: a copy, text unchanged except home paths and the owner's first name redacted in review notes; ontology-designer stays in iorlas-wip as the one copy: roles.json names it as external (`iorlas-wip:ontology-designer`) and `route_items.py check` reports it; only the three scripts and their test were typed, formatted and made in-process to pass the gate, behaviour unchanged. Their own eval cases and scorecards (`skills/*/tests/`) travel with them; no new run. |
| (untested) 2026-12-15 | ogy-51ln: keep the v1 retirement inventory complete and expose remaining importers before removal | none: deterministic inventory and fabricated-tree AST tests, no agent comparison | Original brief-row mutation failed; first review produced 18 failures and exposed missing trial.py. Second review added 17 cases, with 15 failures before fixes and 69 passing afterward. Third review observed 25 failures before fixes for hidden/indented tables, discovery errors, empty inventories, suppressed entry-classification errors, ambiguous Order/declaration cases and invalid/absent modules. Third review: 102 focused cases passed; 17 isolated import-form mutants all failed their regression cases. Fourth review added 20 cases: 16 failed first (four symlink/real-checkout scans, four src.ogy import forms, four disguised duplicate headings/declarations, one explicit package init target, three indented section endings), four controls passed. Now 122 focused cases pass. Real isolated-python ogy.cli and step 1 scans exit 0; both just removal gates exit 1 with importers, never 2. Ruff lint/format pass; pyrefly has zero errors (three warnings). Corrected optionpairs disposition against optionput.gaps and design-v3 §6 | Untested as an agent eval; engineering adoption rule: missing-name mutation fails, restored inventory and importer tests pass, real-checkout scans succeed, lint and type checks clean | Symlinks are not source and are skipped explicitly. Importer step targets are explicit boundaries, not a transitive closure; dynamic imports and compilation validation are outside the AST scan; no agent-performance claim. Full just check remains with coordinator under the no-Git constraint | - |
| skills round 2026-12-15 | Do the moved skills (panel, intent-engineer, builder-agent-advocate, adversary) pass their own cases on the text now in `skills/`, and do the fixes for ogy-ficv, ogy-aj4z and ogy-m5v8 hold? (ogy-ficv, e63m, venl, 14t0, aj4z, m5v8, ibtv, 5q49, mab8) | Sonnet subagents, one run per case: IE 10 + baseline, BA 10 + baseline, AD 8 + baseline, PN-01, PN-04, PN-06; arms are the skill and no skill for the three baselines | intent-engineer 7 of 10, builder-agent-advocate 6 of 10, adversary 4 of 7 graded (AD-09 partial); PN-04 and PN-06 pass; PN-01 is partial (the classifier was not exercised). check-report on PN-01: 0 errors. The AD-02 G3 ritual verdict held. Baselines miss entropy, event coding, the ritual scale and any review | Hold: the cases that fail name real gaps (a missing step not written `blocked`; second-hand owner words; the BA event unit; a partly detected guard; no location must block). The new check-report (after review hardened it against hollow and altered reports) and the filled example (now checkable against `example-grilled.json`) are adopted; no regression that needs a revert except IE-03, filed as a bead | Beads filed for each gap; AD-09's independent review of three ritual rows owed; AD-09 finding: omitting `--delegated` records an agent's answer as the owner's (29 of 31 closed decisions overturned on a copy); IE-03 regression; no second run of any case, so every result is one run | skills/*/tests/scorecard.md |
| skills rerun 2026-12-15 | Do the fixes for ogy-8xdt (intent-engineer), ogy-g0zp (builder-agent-advocate) and ogy-qoal (adversary) make their failing cases pass, and does the PN-01 rerun with the H1 webhook row follow every step? (ogy-ficv, ogy-8xdt, ogy-g0zp, ogy-qoal) | Sonnet subagents on the final skill text in a copy without `tests/`: IE-03, 06, 09; BA-01, 04, 07, 08; AD-01, 03, 06; PN-01b (PN-01 plus H1). Two fix rounds; the class of each bug asked of Sol first | All ten cases pass: intent-engineer 3 of 3, builder-agent-advocate 4 of 4, adversary 3 of 3; PN-01b passes (classifier ran on H1, check-report 0 errors, no hand edit). First text: 6 of 10 (IE-06, IE-09, BA-01, BA-08 failed); second text: 3 of 5 re-graded (BA-01 and AD-01 failed on the Review line, a placeholder written before the reviewer returned) | Hold: one word `blocked` for a missing step (also past the endpoint and for a store with no builds); owner words are primary, relayed quotes are second-hand; the BA event unit and the B5 test (a better path counts only if the agent had it before the first refusal); the adversary partly-detected rule, enforcement as its own row, canary only in the copy, no location blocks, `New:` line apart from Plain; the Review line holds the reviewer's answers. No revert | The BA-04 run on the first text read `cases.md`; it was discarded and rerun in a copy without `tests/`. Graders are Sonnet; one run per case on the final text, so each pass is one run. PN-01b gaps filed as a bead (grill batch input has no command, `validate --ids` form, silent drop of classifier roles) | skills/*/tests/scorecard.md |
| panel gaps 2026-12-15 | Does the panel skill follow every step with no hand edit now that the grilling input has a command, `--ids` is shown, dropped classifier picks are named, `run.md` has a moment and a format, and a non-strong agreement has a line? (ogy-8bc8, ogy-42o8) | One Sonnet run of PN-01 plus the H1 webhook row (PN-01c), skill copy without `tests/`; failing-first tests for the two new script behaviours | Pass: grill input by `route_items.py grill-input`, classifier ran on H1, check-report 0 errors (splits 9 of 9, strong 7 of 7, new rows 9 of 9), F8 on the new `Agreed without strong:` line. One gap found: the input files matched the `grill-*.json` glob; renamed `input-grill-N.json` after the run | Hold: the new command, the dropped-pick note and the line stay; the rename is covered by a test, not by a model run | One run; the rename after the run was not rerun on a model. The BA-side findings of Astra PR 121 (events, the validate command) stay in ogy-siwje | skills/panel/tests/scorecard.md |
| ba events 2026-12-15 | Do two blind coders cut the same events and denominators for t4-t6 (silent default, one refusal naming two parts, retries ending in abandonment), and does the lens run the real validate command on its own Markdown file on a 30-id and a routed 22-id batch? (ogy-siwje) | Two baseline coders on the old text, two on the new, two on the final text (BA-11); BA-01, BA-08 and BA-12 on Sonnet, skill copies without `tests/` | Old text fail (3 vs 4 events); final text pass (4 ids, one per part, identical); BA-01, BA-08, BA-12 pass with G3 `misleads` kept and `errors: []` on 30 and 22 rows | Hold: the event contract and the validate step stay | One run each; the doc-read, hand-edit and ids wording after the runs was not rerun on a model; the C2 label and reviewer independence stay open | skills/builder-agent-advocate/tests/scorecard.md |
| (untested) 2026-12-15 | ogy-4cbh: the xdist bridge refuses any `xdist_group` name containing `@`, `[` or `]` | none: deterministic pytester tests | Failing first for each character (3 red), green with the refusal; removing it turns the three red again. Bracket support stays in ogy-4cbh; the refusal stands in for it. |
| (untested) 2026-12-15 | ogy-4cbh: group-name refusal follow-up after Astra: a loadgroup worker no longer raises (the controller then hit an xdist INTERNALERROR); the controller refuses from the framed ID and exits with usage error; positional name wins over `name=` as in xdist | none: deterministic pytester tests | Distributed cases (positional, and positional plus `name="safe"`) red first, green after; removing the controller exit turns both red again. |
| (untested) 2026-12-15 | ogy-4cbh: no xdist worker raises on a bad group name (plain `-n --dist=load` hit an xdist INTERNALERROR); the distributed tests assert the usage-error exit and the test id | none: deterministic pytester tests | Plain-load test red with the worker check applied everywhere, green with it off workers. A bad name beside another marker is reported as the joined label (low, left). |
| (untested) 2026-12-15 | ogy-asg6 follow-up: the three help tests set NO_COLOR and PYTHON_COLORS=0, since a forced colour put escapes inside the help line | none: deterministic | Failed 3 of 8 under FORCE_COLOR=1 before, 8 of 8 pass after. |
| (untested) 2026-12-15 | ogy-p0lx follow-up: `--worktree ""` is refused (exit 2); a clean compact run leaves an empty `gate-runner-python` (still root:test); a wrong-log test name is derived from the worktree | none: deterministic | Two tests added; the empty-name one fails with the check removed. |
| (untested) 2026-12-15 | ogy-ry5c: compute flow analysis once per `plain_check` state and share it with lifecycle and reason checks | none: deterministic counting and mutation scenarios; no agent comparison | Five-flow pet-shop counting test failed first: starts 10, step_graph 20, flows 33, start traversal 10 and continuation traversals 15. Each is now one, including escape-set construction; projection states are checked independently and later in-place edits invalidate all derived facts by construction. The 651-entry snapshot retains 792 byte-identical findings; starts 84 → 1, step_graph 168 → 1, flows 256 → 1, total reachable 201 → 3 (start, reverse escape and unrelated reason grounding). Full requested suite and static validation are reported at handoff; no goldens changed. Untested as an agent eval. |
| (untested) 2026-12-15 | ogy-i6bl: reuse pure record validation, parsed options and reference walks across projected snapshots within the existing shared index trust; clear retained records and results on exit, including exceptions | none: deterministic counting, lifetime and mutation scenarios; no agent comparison | Grown pet shop counting scenario failed first (up to 13 serializations per original record), then passed with one serialization and typed validation per original record and one traversal per flow/option argument set. Uncached control versus memo: 210 → 17 original validations and 208 → 13 root walks (maximum repeated walk arguments 52 → 1). At 651 entries all 1,005 findings, fields, rendered details and identities are byte-identical to the pre-change JSON. CPU seconds, process_time, three fresh snapshots: before 17.5804 / 19.3347 / 19.3850; after 9.8539 / 10.1722 / 10.8306; minima 17.5804 → 9.8539 (44% lower). Separate instrumented 651-entry uncached control versus memo: 90,314 → 651 validations of original records (maximum per original 139 → 1), 212,749 → 1,384 flow/option root walks. All 2,942 requested v3/MCP tests pass; ruff lint/format and pyrefly pass. Five new scenarios cover counting, in-place edits, direct computation outside a live scope, traversal arguments, exception cleanup and expired deep copies | Adopt if findings are identical, unchanged records are processed once per pure operation and arguments, and minimum CPU across three runs falls; all met. Untested as an agent eval | Link resolution and snapshot-dependent checks still run per state. Identical traversal arguments on different patched records remain distinct (651-entry cached maximum per argument set is five). No KB or existing tests changed; just check, Git and bead closure left to coordinator | No goldens changed; scripts and before/after JSON in the supplied scratchpad directory |
| (untested) 2026-12-15 | ogy-m36w: memoise option link resolution by patched baseline identities and relevant subject membership within the existing per-check record memo; share effect patching with option_snapshot | none: 300 seeded random-patch differential cases, both collision orders, deterministic counting and process-local signature mutation; no agent comparison | At 651 entries all 1,005 rendered findings, details and identities compare byte for byte with the dump taken before edits; the 250-entry slice matches old250.txt (391 findings). CPU seconds, process_time, three fresh snapshots: before 9.83 / 9.57 / 9.16; after 5.91 / 5.56 / 5.09; minima 9.16 → 5.09 (44% lower), 4.91 seconds below 10. Resolution option_snapshot calls, uncached control → memo: 183,619 → 1,795 across 139 plain_check calls at 651 entries; grown pet shop 1,056 → 94 across 33 states (32 options). The counting test failed on old code. Removing membership booleans fails the property test at seed 5; restored source passes. Both collision-order scenarios exercise the full-rebuild fallback. Ruff lint/format and pyrefly pass | Adopt if findings are identical, mutation is caught, projections fall substantially and minimum CPU of three is under 10 seconds; all met. Untested as an agent eval | Remaining profile costs include projection_sources/projection_steps, choice checks and reused_parts; no additional cache or checker introduced. No existing tests or KB changed; full gate, Git and bead closure left to coordinator | No goldens changed; m36w-before651.txt, m36w-after651.txt, m36w-after250.txt, m36w_count.py and m36w_mutate.py in the supplied scratchpad directory |


v1 to v3 converter, round 8 (2026-12-15, ogy-0hdb, ogy-jzvw): **untested as an agent eval**; deterministic only. Literals that read as v3
sentinels are listed (never coerced), non-`doc:`/`code:` sources are kept verbatim, a removed case names its losses from the whole entry,
and the inventory has one exactness rule (exact path, exact identity, exact removal event) with Astra's reproductions as damage controls
in `tests/test_convert_exact.py`; see `evals/convert/README.md` ("Round 8").
| (untested) 2026-12-15 | gate queue: `GATE_SLOTS` defaults to 1 in the justfile (gate-runner's own flock queue, default 5 gates at once); no second lock built | none: configuration | `just --command` shows GATE_SLOTS 1, and 3 when overridden; no before/after gate timing taken, the box was loaded. |
| (untested) 2026-12-15 | ogy-f51g, v3 slice 23: one answer transaction for single and ordered batch choices, live paraphrases and bound fills; reply is merged into answer per design §6 | none: deterministic writer and CLI scenarios in both layouts; no agent comparison | First run failed because the answer module was absent. The new scenarios cover reload/import, notification plus deadline, whole-batch stale/invalid/conflicting refusals, repeated answers, malformed replies, binding edits, rollback and finalization before sealing. Existing receipt/review scenarios pass. Speaker integration is left to lane G at cli_answer.invoke. Gate result at handoff. |
| (untested) 2026-12-15 | ogy-f51g Astra round 1: ogy-bk04, ogy-yijj and ogy-pwb9 | none: deterministic regressions in both layouts, no agent comparison | Observed eight failures for whole-entry removal and unchosen-branch fills, plus a failing production-builder fixture guard. Retirement now follows effective projection and ordinary loss events exclude answer effects; history binds the full decision through the same binder as review and answer. Ordinary effective fixtures use the production answer builder and event writer; synthetic history is explicit. Publication ordering and rollback remain ogy-qalc, outside this change. Gate result at handoff. |

| (untested) 2026-12-15 | ogy-13eh (28b read-back part): `show --view readback [--where session]` lists every answer event with who, state, paraphrase, where, delegation and note, from history alone | none: deterministic | No eval ran; four tests cover agent and owner answers, the session filter, repeat output and usage errors. |
| (untested) 2026-12-15 | ogy-f51g integration with PR #122: the production answer verb uses the one speaker module | none: deterministic CLI and generated MCP scenarios in both layouts | Replaced the test-only answer/reply verbs with real writer scenarios: 16 failed first, then the focused suite passed 63 cases. Kept cli_answer.py; removed cli_answers.py. Its flag declaration moved to cli_answer.configure_speaker, its hint to speaker.hint in the dispatcher, and attribution to speaker.resolve in invoke. Owner delegation refusals use the existing speaker rule. Gate result at handoff. |

| P3 short capture (2026-12-15, ogy-99qb) | Can a fresh v3 base reach capture, patch, review, stale refusal, owner and agent answers, read-back and clean built checks using only the CLI? | One deterministic pet-shop script, parametrized over entries and facts; existing fixture is input to put, no writer or history setup APIs | 2/2 layouts pass: partial save, patch using the printed entry fingerprint, stale patch refusal preserves every base file, five-day baseline with proposed three, authority change invalidates displayed review fingerprint, refused answer preserves all base files, owner grant and implicit-agent choice persist with paraphrases, effective three, clean check, all six unbuilt checks disclosed. Entry/context displays use the same canonical function as inspection; patch scenarios failed first at the missing display | Short scripted capture passes; untested as an agent eval. Adopt when both layouts pass and bare just check is green; no comparison or fresh-agent claim | Pending-answer creation/activation (24) and switching agreed five to three (25) remain absent. Full comparison and fresh-agent eval: ogy-9es4 | tests/test_v3_capture.py; docs/thoughts/v3-capture-quickstart.md |
| P3 short capture, Astra round 1 (2026-12-15, ogy-99qb) | Does the quickstart preserve live owner attribution and finish capture for either holding period, with complete refusal snapshots? | Deterministic replay of the document's JSON in both layouts, both grant options and both holding periods; no agent eval | 8/8 paths reach no findings or waiting work; first replay caught preset-proposal waiting on five days. Owner commands now require live unambiguous words and renewed assent after stale refusal. Parameter reason and consumer present; EVENT comes from the effective owner grant in read-back. Snapshot probes detect base.yml changes in both layouts; existing capture scenarios pass 2/2 | Adopt if all eight replays and bare just check pass; untested as an agent eval | Pending answers, corrections, switching and the full fresh-agent eval remain deferred | docs/thoughts/v3-capture-quickstart.md; tests/test_v3_capture.py |

| (untested) 2026-12-15 | v1 retirement: the phase 5 order is the computed deletion waves (leaves first) of the v1 import graph, one table in `docs/thoughts/v1-retirement.md` replacing the hand-written list | none: a document and a guard test, not an eval | `tests/test_v1_deletion_waves.py` recomputes the graph from `src/ogy` (185 v1 modules), `tests/` and `tools/` and fails when a module is missing, listed twice or imported from a later row, or a test or tool is not in the row of the earliest module it imports. Mutation-checked: a row hidden in a comment, a module listed twice and a package placed after its submodule's importer each fail a test. The hand-written order is gone; the Order section keeps only what comes before phase 5. | No agent behaviour measured. The grouping of the 39 waves into rows 0 to G is a proposal for the owner; the waves themselves are not. |
| (untested) 2026-12-15 | ogy-xbjqv, Astra authority round 1: changed reviewed inputs revoke live grants in display and activation; earlier receipts remain readable | none: deterministic CLI, review and writer-lock scenarios in both layouts; no agent comparison | Both duration repros and the unchosen-fill control failed first in both layouts. A condition-only companion exposed missing condition uses in retained dependency membership and also failed first in both layouts. Authority now invokes the dependency comparison extracted from review_history through an injected predicate, preserving acyclic imports and one comparison. Unchanged and unrelated-input controls pass; selected-option binding ignores fills retained only for other alternatives. All 100 authority cases pass, with pinned stale R2, displayed R3 and effective-grant R3 diagnostics and unchanged files after refusal. Seven process-local mutations produce 60 expected failures, including two selected-sets failures with the fill still consumed by a sibling option. | Engineering adoption: zero unauthorized grants, preserved historical receipts, controls and mutations pass their expectations. Untested as an agent eval. Final lint, typecheck, arch and ogy check pass; all 3,618 requested v3/MCP tests pass in 196.42 seconds. No Git or just check; publication.py and snapshot open path untouched. Coordinator full gate and replay remain. |

| (untested) 2026-12-15 | ogy-wm93, ogy-1boa, ogy-vwxo: share option construction, qualified-part scans and projection sources in the existing check scope; remove candidate_options | none: deterministic counting, mutation and frozen-input timing; no agent comparison | At 651 entries, CPU samples before 5.79 / 5.64 / 5.44 seconds, after 4.02 / 3.40 / 3.95; minima 5.44 → 3.40 (37.5% lower). All 1,005 sorted finding lines, details and identities compare byte-identical with sp/before651.txt (cmp exit 0). The counting tests in tests/test_v3_check_speedups.py fail when old repeated-work behavior is restored: 58 option builds instead of one, serialization with no reservations, 11–13 serializations per unchanged entry with reservations, 12 source enumerations per snapshot and 12 source builds per unchanged decision. Derived order and shared alias edits are covered too. | Adopt if findings stay identical, unchanged entries build once per operation per check and minimum CPU falls; met. Untested as an agent eval. | Constructor and mutation callers were searched in src/ogy/v3 and tests/test_v3*: edit_options/patch_record share mutable aliases, so options use the check scope rather than a persistent Record cache. No existing tests or KB changed; full gate, Git and bead closure remain with the coordinator. | Scratchpad sp/speedups-after651.txt; mutation plugin /tmp/speedups_mutations.py. |

### ogy-31e11 Freeze area grants at owner answer time (2026-12-15)

Question: can an area grant grow without a new owner answer? Primary engineering
metric: unauthorized later members (adopt at zero), with original-member and
explicit-target answers preserved. Untested as an agent eval; deterministic
scenarios only, in `tests/test_v3_authority.py`, entries and facts.

The initial focused run was red (18 failures, including fixture setup errors
corrected before green). The T1 same-area arrival failed directly on old behavior.
Tests cover new and moved-in decisions, moved-out and removed members, retained
membership integrity, legacy denial, exact R2/R3 refusals, unchanged files after
refusal, and initially a reviewed historical renewal. After the slice 25 merge,
ogy-31e11-cli-renewal replaces the fabricated successor with a real reviewed CLI
switch followed by a delegated CLI answer.
The first broad run passed 3,813 cases and found five failures: two removal-test
calls already corrected during that run, and three unchanged goldens detecting
empty membership on ordinary answers. The writer now stores membership only for
area-target options; goldens were not edited.

Twelve process-local mutations were caught: removing the frozen boundary (8 failures),
ignoring current area membership (2), dropping explicit targets (4), omitting
capture (8), excluding membership from the seal (2), skipping known-identity
validation (2), skipping list-shape validation (2), omitting the newcomer from
renewal (2), ignoring removed decision liveness (2), and computing membership
twice (2), bypassing live activation validation (4), and suppressing the specific
membership diagnostic (6). Positive controls passed in the current-area and explicit-target runs.
Mutation harness: `/tmp/area_freeze_mutations.py`; source files were never mutated.

WHAT ELSE: coordinator full gate and replay. CLI renewal is covered by
ogy-31e11-cli-renewal through slice 25's reviewed switch.
Legacy membership renewal is recorded on P3 `ogy-q9yzy`; no upgrade path added.
Final validation: `just lint`, `just typecheck`, `just arch` and `just ogy check`
pass. The requested `pytest tests/test_v3*.py tests/test_mcp_v3.py
tests/test_v1_deletion_waves.py -n 4` run passes all 3,818 cases in 253.59 seconds.
The 274-case focused CLI/review/authority/retirement run also passes, with unchanged
goldens. Source/function/test caps and both new eval record boundaries pass.
No Git operations, `just check`, v1 edits, publication or snapshot-opening changes.

Record: ogy-31e11.

