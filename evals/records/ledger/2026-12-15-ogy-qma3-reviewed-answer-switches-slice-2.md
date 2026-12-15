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
