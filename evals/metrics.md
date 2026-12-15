# OGY eval metrics: what each one told us

### ogy-ihzq Pending answers preserve effective policy (2026-12-15)

Question: does pending recording preserve the baseline until an unconditional
clarification, without resurrecting a closed account? Primary engineering metric:
disagreements between the reviewed transition, sealed event, projected pending
set, effective policy and literal non-history bytes. Adoption requires zero
disagreements across both layouts plus green v3, eval-merge, ruff and pyrefly
checks. **Deterministic regression only; untested as an agent eval.**

Failing first: 44 failures and 12 passes in the initial new suite. The final
pending suite passes 64 cases (17 test functions), with two additional fresh
capture cases passing. The targeted regression run passed 194 cases. The final
full v3 run reports 4,102 passes and seven failures described below. Eval-merge
validation passes all 28 cases; ruff check/format and pyrefly pass. The shop timeline is
5, 5, 3, 5; pending images remain identical, clarification names the pending
event, and closed pending work never returns. Pending-only publication preserves
comments, key order and envelope presence after its byte regression failed.
Existing effective field-coverage semantics are preserved; pending clarification
requires exact fields in the same edge-set validator. The one choice projection
filters closed pending accounts for work, find, review history and read-back.

Verdict: hold full-suite adoption pending ogy-gjxd5's test-contract exception.
Six existing import cases expect unequal pending images; one input-path test
does not classify --pending and --note. They are not implementation passes.
Pending correction remains a named refusal (ogy-cnbfl); ogy-x0xzn retains only
the remaining unresolved refusal semantics. No agent-effectiveness claim or
Astra replay result is inferred from these engineering checks.
Record: ogy-ihzq.

### ogy-xnsw0, ogy-xnsw0r2 Leaf timelines stop at the first gap (2026-12-15)

Question: does leaf rollback stop older answers from reclaiming independently
emptied or deleted mappings? Primary engineering metric: disagreement with the
specified timeline in cards, sealed after-images or reloads. Adoption requires
zero disagreements across the two layouts, batch/CLI answers, seeded oracle
and full v3, plus ruff, pyrefly and eval-record checks. **Deterministic
regression only; untested as an agent eval.** The historical round-1 record is
unchanged; its presence-marker mechanism is replaced, not extended.

Original source: **24/24 new blocker cases failed** (39.60 seconds); the
independent flat oracle also failed at chain 5 (0.16 seconds). Fixed source:
**187/187 focused tests passed** (52.95 seconds), including **162 existing
switch cases kept unedited** and the 24 new regressions. Each blocker checks
card text, sealed after-image/reload equality and identity availability.
The seeded property test checks **300 chains**, 100 with no outside edit and
200 allowing independent edits, over depth-at-most-three trees, keys a/b/c,
missing values, empty mappings, lists and scalar leaves. Final standalone
result: **1 passed in 0.18 seconds**. Both raw leaf rollback and canonical
rebuild match the separately written iterative oracle. All three invariants
pass: no-edit restoration, latest-gap leaf preservation, and no invented
paths. Preservation is checked before children-win EMPTY normalization.

The old recursive merge function, independent-path set and presence marker
are deleted. One flatten/rollback/rebuild pipeline remains, with no new
Snapshot fields or module state; {} is the leaf-map EMPTY value. Source caps:
237 lines, longest function 42 lines, complexity within 12. Ruff check/format
and pyrefly pass. Full v3: **3,989 passed** (314.66 seconds, four workers).
Record convention and merge validation use `tests/test_eval_merges.py`.
KB check passes; no KB changes. Verdict: deterministic timeline adopted for
the requested cases; coordinator replay and bare gate remain unrun here.

WHAT ELSE: Astra finding 3 remains a mixed-shape validation boundary, and
finding 4 remains ogy-3qnkq's incoming ancestor-deletion attribution. Both are
left alone. No model-performance metric measured; no Git or bead status
operations performed, and no `just check` run.
Record: ogy-xnsw0, ogy-xnsw0r2.

### ogy-xnsw0, ogy-xnsw0r1 Mapping presence follows the leaf rule (2026-12-15)

Question: does mapping presence obey the leaf preservation rule across older
answer events? Primary engineering metric: incorrect reviewed or saved mapping
presence. Adoption requires zero across both layouts, batch/CLI answers, full
v3, coordinator replay and its bare gate. **Deterministic regression only;
untested as an agent eval.** This corrects the presence claim of the prior
ogy-xnsw0 observation without changing its historical results.
Original source: **24 failures / 32 cases**, eight passing genuine-reversion
controls (8.91 seconds). Fixed source: **32 / 32 passed** (14.03 seconds).
Coverage includes both exact Astra failures, existing and answer-created terms,
longer predecessor chains, card/seal/reload agreement and identity reuse after
retaining an independently added empty fact. Ruff check/format and pyrefly pass.
Full v3: **3,964 passed** (274.61 seconds, four workers); eval-record tests:
**28 passed**. KB check passes. Verdict: deterministic scenarios adopted;
coordinator gate/replay remain.
WHAT ELSE: Astra finding 3 stays deferred for a public-write reproduction;
ogy-3qnkq still owes incoming ancestor-deletion attribution (finding 4).
No model-performance metric measured.
Record: ogy-xnsw0, ogy-xnsw0r1.

### ogy-xnsw0 Leaf reconstruction preserves independent absence (2026-12-15)

Question: can the existing switch reconstruction preserve independently edited
leaves and absences across predecessor chains? Primary engineering metric:
incorrect card or activation leaf values. Adoption requires zero across both
layouts, batch/CLI answers, full v3, coordinator replay and the bare gate.
**Deterministic regression only; untested as an agent eval.** Original code:
40 failures / 44 cases, with four passing literal-edit controls (27.07 seconds).
Fixed code: 130 / 130 focused switch cases pass, including all 44 new cases
(70.23 seconds). Full v3: **3,932 passed** (304.90 seconds, four workers);
eval-record tests: **28 passed**. Ruff check/format, pyrefly and KB check pass.
Verdict: deterministic scenarios adopted; coordinator gate/replay remain.
The metric includes reload/sealed-image
equality, correct card values, shown-card receipt binding, placement preservation
and no reservation of retained created identities. No model-performance claim.
WHAT ELSE: coordinator gate/replay must preserve all reported leaf values and
absences; ogy-3qnkq still owes correct incoming-ancestor deletion attribution.
Record: ogy-xnsw0.
### ogy-3pvwr grill-input tracebacks on a missing recorded path (2026-12-15)

**Untested as an agent eval**. Metric: uncaught tracebacks from `grill-input` on a moved routing or registry file. Before: 2 of 2 cases; after: 0 of 2, each naming the path and writing no file. No agent-performance metric measured. See [ledger](ledger.md).
Record: ogy-3pvwr.

### ogy-szf0z check-report order and stay-move losses (2026-12-15)

**Untested as an agent eval**. Metric: check-report false passes and order-dependent results. Before: a dropped move on a non-strong stay passed, and two lenses sharing a `new:` id failed in one report order. After: both fail or pass by content (4 deterministic cases). No agent-performance metric measured. See [ledger](ledger.md).
Record: ogy-szf0z.

### ogy-31e11-cli-renewal CLI area renewal observations (2026-12-15)

Untested as an agent eval. Engineering adoption requires zero wrong renewal or
authority verdicts in both layouts. The obsolete test failed twice before repair;
both replacement cases pass through CLI review, owner switch and delegated answer.
The review and retained event include `later`; only the successor grant remains
eligible for both original and later members. The 211-case focused suite passes
in 29.11 seconds; lint, typecheck, architecture and ogy check pass. The final
requested v3/MCP/retirement suite passes 3,918 cases in 372.72 seconds, four workers.
No agent-performance metric measured.

This corrects the earlier ogy-31e11-reviewed-members observation that slice 25
renewal remained future work. The merged transition supports a different option,
so the fixture has two equivalent area-grant options. The fabricated history path
is deleted. Coordinator full gate/replay and legacy ogy-q9yzy remain.

Record: ogy-31e11-cli-renewal.


### ogy-31e11-reviewed-members Reviewed area boundary observations (2026-12-15)

**Untested as an agent eval**. Engineering adoption requires zero stale area-grant
acceptances after decision creation or movement, with unchanged files on R2 and
successful fresh owner and delegated answers in both layouts. Seven initial
regressions were red; the final cases pass. Alternative and empty-area grants also
show and retain their exact selected membership. No agent-performance metric is
measured.

This corrects the earlier ogy-31e11 observation that membership was captured only
at answer time and never during review. Membership is now computed once per
rendered review, including the lock-held re-render, and retained without another
writer computation. The counting guard observes the initial review and lock-held
review, with no third capture by the writer. Retained event membership equals the
decoded reviewed mapping, which is checked against the fingerprinted display lines.

Eight process-local mutations produce 28 expected failures; two initially stale
import bindings in the mutation harness were corrected before the counted probes.
The first broad run exposed four test expectations at the wrong refusal boundary;
the event decoder already rejected the tampering, and the assertions now check it.
The final requested suite passes all 3,832 cases in 275.68 seconds. Lint, types,
architecture and ogy check pass; caps hold and existing goldens are unchanged.
Coordinator full gate/replay, slice 25 renewal and the legacy ogy-q9yzy follow-up
remain. No historical observation is replaced in place.

Record: ogy-31e11-reviewed-members.
### ogy-qma3, ogy-03yw Reviewed answer switches, slice 25 (2026-12-15)

Reviewed switches (`ogy-qma3`, including `ogy-03yw`, 2026-12-15): **untested as
an agent eval**. Primary engineering metric: wrong activation/protection verdicts;
adoption requires zero across both layouts, full v3 and one bare gate green,
then coordinator replay. Initial baseline: 8 failures / 8 switch cases. Extended
coverage has 56 cases, including entry/part reversal, independent moved placement,
owning-decision restoration, empty-mapping disclosure
and six named unsupported operations. First broad v3 run: 3,714 passed / 5 failed;
repairs retained existing tests except the authorized slice-23 refusal amendment
and switch display goldens. One pure transition feeds cards, activation and
reservation/operation baselines; one protection verdict serves preview and save.
Broad v3: 3,737, then 3,739, then 3,741 passed (latest 308.08 seconds, four
workers). Final mapping-preservation controls are covered by the latest focused
run and gate. An expanded focused run passed assertions but exited during
shared pytest-temp cleanup; its isolated --basetemp rerun passed 439 cases,
including all 56 switch cases, in 31.69 seconds. Ruff and pyrefly pass. The
single bare `just check` exits 0: 5,684 Python tests (240.29 seconds, eight workers)
and 38 shell checks pass; nine fresh gate steps pass and ten use unchanged
receipts. Overall gate receipt was not recorded because source fixes completed
while the invocation queued for about 15 minutes, after its initial start tree.
All checks ran after the fixes. No gate rerun; only eval result records changed
afterwards. Coordinator replay and an unchanged-tree gate receipt remain.
No agent-performance metric measured.
See the [ledger](ledger.md) for changed goldens, refusals and follow-up acceptance.

Same eval, Astra round-2 blocker: **12 failures / 12 new cases** before the
fix, then **86 passes / 86 switch cases** (44.62 seconds). Three exact sequences
cover scalar, created-entry and nested independent edits matching older answer
images, across both layouts and both answer_batch and CLI answer dispatch.
The primary metric and adoption rule above are unchanged. Independent paths
stay protected throughout the single predecessor-chain reconstruction; no
Snapshot member, module state or second reconstruction. Source lines 206 → 217,
largest source function 42; scenario file 250 → 345, largest function 41.
Ruff check/format and pyrefly pass. `uv run pytest tests -q -n 4 -k v3`:
**3,888 passed**, four workers, 284.12 seconds. The bare gate and coordinator
replay remain owed; round-2 findings 2–4 remain deferred
beads. No existing tests/goldens changed. Untested as an agent eval; no
agent-performance claim. See the [ledger](ledger.md) for scope and acceptance.

Same eval, Astra repair: **18 failures / 18 new cases** before source changes,
then **74 passes / 74 switch cases** (18 new, 56 existing; 10.50 seconds).
The initial fixture-defect run is excluded from the baseline. The primary metric
remains incorrect activation/protection verdicts, with adoption at zero across
both layouts and the broad v3 suite plus one bare gate and coordinator replay.
All nine ordinary Astra sequences are separate cases; the two-withdrawals variant
is refused atomically at the first contradictory after-image. One shared verdict
checks the final effective result, independent of live competing prescriptions.
One path-aware chain reconstruction replaces `restore` and `original_value`;
cards consume its projected result instead of a second sparse-patch projection.
Source lines: 917 → 918 across four touched files; largest file 294, largest
function 49; new test file 250. No existing test/golden edits. Ruff and pyrefly
pass. Finding 5's answer-only supersession filter is implemented but its constructed
history case is untested here. Broad v3: **3,825 passes**, four workers, 186.89
seconds. The single bare `just check` exits 0: 5,766 Python tests (213.29 seconds),
38 shell checks, nine fresh green steps and ten unchanged receipts. Queue: 606.7
seconds; no source changed during the gate. Only eval result records changed
afterwards; no rerun. Coordinator replay and finding 5's constructed-history replay
remain, with acceptance in the ledger. No agent-performance metric measured.
Record: ogy-qma3, ogy-03yw.

### ogy-v18c4 Parallel eval record merges (2026-12-15)

**Untested as an agent eval**. Engineering metric: missing or duplicated record
lines and attribute-free control failures; adopt at zero with unique record boundaries.
This corrects this branch's earlier single-line-only observation: its four passing
cases did not establish safety for multi-line records. Two strengthened union
assertions failed first; both real-file prefix guards failed before the rewrite.
Direct merge-file controls reproduce shared closing-sentence loss and paragraph
collapse. Unique heading and `Record:` boundaries retain each multi-line body
exactly once, including identical final sentences. Both files and prepend/append
positions are exercised; attribute-free merges still conflict in both files.
Validation: all 28 merge/shape cases pass; `just lint`, `just typecheck`
and `just ogy check` pass (lint needed one formatting correction). No agent-performance metric measured.
Historical metric rows remain intact; future corrections add observations referencing
prior records. Coordinator full gate and delivery remain owed. See [ledger](ledger.md).
Record: ogy-v18c4.

Slice 26 Astra round 2 (`ogy-clfxq`, `ogy-xbjqv`, 2026-12-15): **untested as an agent eval**.
Primary engineering metric: live authority refusal/control failures. Adoption rule:
zero failures in both layouts, readable earlier delegated receipts, and detection of
every disabled guard, followed by coordinator gate/replay. Initial command repros
accepted delegated writes through removed/withdrawn areas; filled grants were absent
from review. Thirty new cases exercise those failures, sibling target/option changes,
retired entries left present and pending removals. Seven process-local mutations
yield 58 expected failures (16 target, 2 binding, 8 option comparison,
2 independent-target control, 24 live activation, 4 ignored retirement, 2 pending
removal treated as retirement). Lint, types,
architecture and KB check pass. All 66 authority cases and 3,584 v3/MCP cases pass
(four workers, 162.33 seconds for the full suite). Coordinator gate/replay remain owed. No agent
performance measured; same-area membership and missing retained grant events remain
`ogy-31e11` and `ogy-nafq9`; interrupted-removal crash/recovery replay remains
`ogy-doxzc`. See the corresponding [ledger entry](ledger.md).

Combined imported-history protection (`ogy-curj8`, 2026-12-15): **untested as an
agent eval**. Primary engineering metric: incorrect protection verdicts or
preview/save disagreements; adoption requires zero and the single bare gate green.
Corrected failure-first baseline: 10 failures / 24 cases; repaired agreement and
unchanged history-review run: 250 passes. Both layouts and both conflicting import
orders are covered. Removed two writer-only protection calls and the save-only
retained-event-as-import classification; one shared protection entry point owns
the combined-history verdict. Eight replay diagnostic regressions were caught and
fixed without editing existing tests. Ruff and types pass; full v3: 3,680 passed
with four workers in 174.96 seconds. KB check passes; the single bare `just check`
exits 0 (5,621 Python tests, 38 shell checks). Final agreement failures: 0 / 24.
No agent-performance metric or model comparison measured. See [ledger](ledger.md).

Slice 26 Astra round 1 (`ogy-vdhc`, 2026-12-15): **untested as an agent eval**.
Primary engineering metric: accepted revoked-source grants, with adoption requiring
zero and readable historical delegated receipts. Ten behavioral failures became green;
164 focused cases pass. Five disabled guards caused 40 expected failures (8 source
existence, 8 option presence, 4 option replacement, 2 owner display, 18 live lock).
Both layouts cover owner-approved set-to-null, inspected withdrawal, missing option
and changed option, stale/fresh review fingerprints, and historical receipt survival.
The duplicate pre-event authority call is deleted; CLI refusals still pass through
locked review and retained validation. Lint, types, architecture and KB check pass;
3,548 v3/MCP tests pass with four workers in 73.79 seconds. No agent-performance claim. Missing grant-event retained
validation is `ogy-nafq9`; coordinator full gate/replay remain pending.

Bounded authority, slice 26 (`ogy-vdhc`, 2026-12-15): **untested as an agent eval**.
Primary engineering metric: refusal/control failures; adopt at zero plus detection of
each disabled validator, followed by the coordinator's full gate and replay. Initial
ten behavioral failures became green in both layouts. Nine process-local mutations
were detected: self-grant, owner replacement, explicit supersession, effective grant,
displayed grant, owner provenance, nondelegated provenance, scope and own-choice
exclusion (20 intended failing cases total; additional filter controls remain green).
T1's outside-target added decision remains excluded; later same-area members are
explicitly deferred. No agent capture metric, frozen finding counts or model comparison
changed. See the corresponding [ledger entry](ledger.md).

Observed final result: 3,215 v3/MCP cases pass with four workers in 104.14 seconds;
lint, types, architecture and KB check pass. All nine mutations detected (20 intended
failures). Full coordinator gate and Astra replay remain pending; no claim of adoption
or agent-quality improvement is made.

ogy-qalc Astra round 1 (2026-12-15): **untested as an agent eval**.
Primary engineering metric: wrong-base recovery, unrecoverable interrupted writes,
or mixed-state reopen failures. Adopt at zero in both layouts and bare `just check`
exit 0. The concurrent `/project/link/../<layout>` regression fails with the wrong
value 417; the new-kind temporary-file kill fails with ENOTEMPTY before the fixes.
The expanded sweeps independently enumerate publication and recovery operations,
including partial writes and private witness cleanup. Clean exit must leave the
complete new state without a pending undo record before any reopen. Lookalike
temporary files and unrelated content survive recovery. This measures process
interruption under the single-account lock; no agent-quality result is inferred.

ogy-qalc crash recovery (2026-12-15): **untested as an agent eval**.
Primary engineering metric: interrupted publications reopening as a mixed candidate
or losing retained content. Adopt only at zero failures in both layouts and bare
`just check` exit 0. The corrected failing-first fixture reproduced changed live
entries without history after a real `os._exit`; fixture construction errors are
excluded. The regression advances through every replacement, immutable link and
undo-record boundary until commit, then compares complete candidate meanings,
answer paraphrases and the retained uncommitted value 417. Each interrupted save
also undergoes an interrupted recovery before final reopen. This measures process
crash recovery under the existing single-account lock, not power-loss behaviour
or agent quality. Final validation is reported at handoff.

V3 answer speaker (ogy-vnxu / ogy-3h4h, 2026-12-15): **untested as an agent eval**.
Primary engineering metric: silent owner attribution after omitted `by`; adoption
requires zero across test-only answer/reply CLI verbs and generated MCP tools.
Observed: 12/12 adapter matrix cases pass (absent/agent/owner), plus required-speaker
signature and two speaker/weak-trust display cases. All 15 new cases had observed
behavioral failures before implementation (MCP runner setup errors excluded; its
corrected run failed for absent schema `by`). Optional enum assertions follow the
generator's nullable schema. Removing the one shared owner/delegation check causes
2/2 intended history refusal failures, including the retained null-member control;
the original refusal no longer survives removal because of a second rule copy.
Two frozen show outputs failed first, then were regenerated with one disclosure
line each. Restored v3 plus MCP suite: 2,981 passed with four workers; final hint
policy extraction: 40 focused cases passed. Lint, typecheck, architecture and KB
check pass; full gate intentionally left to coordinator. Audit coverage: 25 paths,
all with verdicts (10 FIXED-HERE, 13 FILED, 2 RETIRES-WITH-v1), 15 v1 follow-ups
and one independent AD-09 agent eval (ogy-zaqw). These are deterministic measures;
no agent-performance or authenticated-identity result is claimed.

S10 refusal audit (ogy-k3lg, 2026-12-15): **untested as an agent eval**.
Metric: intended-validator omission failures, with zero survivors required.
Observed process-local failures: approved meaning 12/12, effective result 8/8,
explicit checking inputs 42/42, live-removal reservations 3/3; audited sibling
history refusals 33/33 and supplemental receipt/protection refusals 28/28.
Total 126/126; no persisted production mutation or new integrity mechanism.
The first reservation mutation targeted the unrelated history identity helper
and survived; the counted proof removes the actual entry reuse-message guard.
Every changed refusal pins its intended text; correct import identities remain
sealed. The grep audit also distinguishes map immutability, locks, CLI exits and
isolated checking-only shapes that cannot fail through answer binding.
The supplemental restored run exposed one incorrect expected message: receipt
eligibility reports the durable-history guard, not the underlying injected error;
the assertion now pins that guard. Reports live under `/tmp/v3_round4*`;
ogy-yq5i covers reproducible retention. Restored whole-v3 pytest: 2,943 passed
with four workers; lint, typecheck (zero errors) and KB check pass.
No agent-performance claim, Git operation or full gate.

S10 answer-event binding (ogy-pky4 / ogy-8kxu, 2026-12-15): **untested as an
agent eval**. Deterministic engineering adoption rule: zero accepted activation
or displacement edits in both layouts; permitted receipt/history/assignment
tests, lint and typecheck pass. Both edits were accepted first in both layouts
(four red cases); all four now refuse load and fresh import. The focused suite
passes 614 cases with four workers; 21 binding cases also pass after the shared
default refactor. Schema enumeration checks every declared answer member, and
a simulated future nested member is automatically bound. Excluding only that
member in a process-local mutation makes the future-member guard fail; source
files remain unchanged. Required lint/type checks and KB check pass. No golden
changes, model runs, comprehension scores or agent-performance claims. The full
gate remains the coordinator's, as instructed. Checksums detect edits; they do
not authenticate wholesale resealing, consistent with C15/C16.

Review repair extends that same rule to filename identity and durable literal
content. Two filename-swap cases accepted fresh import before the fix; both now
refuse load/import. Removing identity coverage in a process-local mutant fails
both guards. Four typed-fill round trips pass; removing literal normalisation
fails all four at serialized reload, and restoration passes. The find/inspection
run first failed five stale-binding cases; both consumers now reseal deliberately,
and the two-file rerun passes all 181 cases with four workers.
Specific negative refusal assertions exposed six masked history cases and two
receipt-meaning cases. All 24 malformed-event inputs now assert their own refusal;
omitting immutable-event, retained-baseline, displayed-authority and fill-shape
validators fails 1/4/1/1 respective cases. The final focused run passes 885 cases
with four workers; the final whole-v3 run passes 2,928 cases with four workers.
Lint, typecheck and KB check pass. Complete operation replacement remains outside
C16, including revocation-to-put without recomputing fingerprints; HEAD-anchored
changes retain committed-history protection. Investigation ogy-fa9s carries the
single-projection-rule candidate and its counterexamples. No extra mechanism,
assignments edit, Git operation, full gate or agent-quality claim.

Round 3 (ogy-hvy7): **untested as an agent eval**. Engineering adoption remains
zero accepted integrity regressions, with typed imports publishing successfully.
Four direct typed pending-fill imports failed first; returning decoded durable
values makes all eight writer/import controls pass. Two diagnostic assertions
failed first at prerequisite validators; corrected fixtures pass all 15 cases.
Specific messages now distinguish receipt/fill/live-transition validators from
stale bindings. The vacuous schema decoder assertion was removed; fingerprint
enumeration and the future-member guard remain. All 74 targeted process-local
validator/reseal omissions and all 14 declared/future-member binding exclusions
fail their tests; no source mutation persists. No-op reseals on unchanged events
and the structural extra-member case are excluded from the mutation denominator.
All 2,943 v3 tests pass (`-n 4`); lint, typecheck and KB check pass. Ready follow-up
ogy-yq5i retains reproducible mutation execution. No agent-performance metric,
assignments edit, golden change, Git operation or full gate.

Gate hygiene (ogy-asg6, ogy-p0lx, 2026-12-15): **untested as an agent eval**.
Engineering regression metric: nine checker cases red against a stub, then
17/17 targeted cases green; three altered-help assertions red; one literal
assert rejected as a pyrefly error with `redundant-condition = "error"` enabled.
Review follow-up: blueprint preset drift red → declared extra green (exit 0).
Two help assertions failed at COLUMNS=40; whitespace normalisation now passes
all 24 targeted cases at COLUMNS=40 and COLUMNS=200 with four workers.
Empty-HELP mutations fail all three strengthened assertions. Five malformed
uv-lock names failed first; 16 checker cases now cover exactly 16 lowercase hex
digits, empty regular files, and refusal of symlinks, directories and lookalikes.
Measured-run follow-up: four empty/populated directory positives failed first;
all 30 checker cases then passed with four workers. `gate-runner-python` is
attributed to `root:test` only as a real directory holding the regular
`<worktree>-last-test.log` file, empty after a clean compact run, since the runner then discards its log;
`node-compile-cache` to `ui:ui::build-check` only as a real tree of regular
files and directories. File lookalikes, symlinks, unexpected log entries and
FIFOs remain unknown. Empty uv locks still belong to every `uv run` step.
The owner's first real recipe run failed on the two formerly unknown directories.
The isolated build-check run establishes only its Node cache attribution.
Earlier per-step runs measured no leftovers for UI lint, spell, types, deps and
arch; UI dep-audit and UI test left only the uv lock. A full fresh run's leftover
set is whatever its non-skipped steps leave; receipts skip unchanged steps.
No full-run leftover set was established. No new whole-gate measurement was made here. The pure checker and
`check-private-tmp` recipe make attribution repeatable. No agent metric measured.
Lint passes. Pyrefly reports zero errors (108 suppressed); clearing inherited
PYTHONPATH removes its two environment warnings. Four stub-gate recipe probes
confirm checking after gate failure, failure propagation and cleanup (exits
0/7/1/7). The coordinator's real bare gate remains owed.

Exact-name/output-safety review (ogy-p0lx): **untested as an agent eval**.
The same zero-regression metric adds a requirement to catch both symlink-following
mutations. First run: 31 failed, five passed (six new behavioral failures;
25 existing output assertions changed to escaped names). Fixed: 36 passed;
two additional wrong-log controls bring the focused suite to 38 passing cases.
Top-level following fails three symlink cases, including both known directories;
nested following fails two. Both mutations were restored byte-for-byte. Exact
default/explicit worktree log matching, symlink-root exit 2 and strict ASCII
printing of newline/non-UTF8 unknown entries are covered. No agent metric or
full-run leftover set was measured; recipe and full gate were not run here.
Final validation: 38/38 focused pytest cases pass with four workers, lint passes,
and types report zero errors (108 suppressed; two inherited-PYTHONPATH warnings).

V1 retirement inventory, fifth review (ogy-51ln, 2026-12-15): **untested as an agent eval**.
Primary engineering metric: Markdown parsing and retirement regression failures;
adopt at zero, with clean lint/types and successful real-checkout scans. First run:
20 failures, 122 passes. Final run: **149 focused cases pass**, 27 more than the
fourth review, including seven additional passing controls. Failures demonstrate
indented duplicate steps and boundaries, unsupported list markers, absent/invalid
step targets, simulated importer retirement, escaped table pipes, prefixed fixture
rows and heading whitespace. Line/list parsing replaces step-block regex matching;
heading whitespace is normalised and cell delimiters honour escape parity.
Declared targets share direct module/package validation. Real-checkout assertions
remain structural after retirement; fabricated trees retain exact importer checks.
Fence tests own their documents. Ruff lint/format pass; pyrefly reports zero errors
and three v3 CLI warnings. Real isolated-python `ogy.cli` and numbered step 1 scans
exit 0; the latter prints `src/ogy/__main__.py`. No model arms or performance claims.
The full gate remains coordinator-owned under the explicit no-Git instruction.

| Metric | Eval | Adoption rule | Evidence and limits |
|---|---|---|---|
| Creation/replay regression failures | Answer-created placement (ogy-6eq0, C19, 2026-12-15) | Zero failures; transaction/readiness tests unchanged; bare `just check` exit 0 | Merge integration: shared import authority retains deferred policy-loss reservations; effective publication and creation-aware projection coexist with main caches. Two alternating-history cases pass (R1 absent/present/absent/present). First v3 run: 3,601 passed, six failed; default-call binding and the empty-link fixture corrected. Affected suites: 375 passed; lint/format/types green. Final v3: 3,607 passed. Single bare just check exits 0: 5,539 Python tests and 38 shell checks pass. Source/function caps satisfied (links 398/65, candidates 203/48, writer 160/57, transactions 220/79); no new Snapshot field or module state. KB check passes; coordinator staging and commit remain. Untested as an agent eval. Follow-up removal-import regression: all three unchanged history cases failed first with the serialized-candidate diagnostic. The shared preview pipeline now copies resolved authority history and entry/part reservations into its candidate before projection and validation; no duplicate authority builder or test edits. All three now return the expected identity-reserved refusal; the requested focused command passes 459 cases. The whole v3 suite passes 3,207 cases. The single bare just check exits 0: 5,139 Python tests and 38 shell checks pass; lint and typecheck are green. KB check passes; no additional code defect found. Only the coordinator-run main baseline remains unverified. Transactions remains 213 source lines, largest function 79. The requested origin/main writer was read for comparison; no separate main checkout was run under the no-Git constraint. Untested as an agent eval. Round 4 (ogy-le5i): corrected failure-first run 16 failed, six passed; two earlier fixture setup errors excluded. All 22 new cases and the exact requested combined run pass (322 total). Shared combined-history preparation removes writer duplication and checks displayed bindings against incoming events, preserving preview-only behaviour. Single bare gate exited 1: 4,666 passed, 11 failed, one lint finding and three type errors. All reported issues were corrected after reading logs: replay imports are validated even when their ids already exist; ordinary inspection aggregation and imported-reservation precedence are preserved. The first follow-up exposed four inspection cases; the final expanded requested/history-review/inspection run passes 685 cases, and history/protection/writer passes 302. Existing tests outside creation files remain unedited. Lint, typecheck and gate were not rerun; final green gate unverified. KB check passes. No agent-quality claim. Astra measured 14 of the original 17 cases failing on main, not 16; this session did not rerun main. Earlier repair: 33 creation cases and 270 combined creation/transaction/readiness cases passed; its single gate passed 4,488 tests but exited 1 on fixture type errors, corrected without repeating the gate. Round 2 adds 18 cases in both layouts: later-answer description replay, an existing target prescribed by a creating or ordinary answer, initial placement mismatch, second-answer and authored-value preview disagreements, and duplicate creation through check and CLI. First run: 12 failures, four passes due to unavailable historical content; retaining that content exposed four more data-loss failures with the old guard temporarily restored. Two further failure-first cases cover live reverts on created entries. All 51 creation cases and unedited transactions now pass (168 cases). Replay checks all retained surviving prescriptions; new reviewed changes remain allowed, and ordinary value patches remain refused. Combined history supplies preview prescriptions; initial placement is checked against recorded creation content. Duplicate creation produces R1 naming the target, and CLI avoids work derivation on corrupt history. Round 2 single gate exited 1: lint required an Error suffix, typecheck required a test annotation, and tests measured 4,584 passes and three failures (ambiguous diagnostic variant reuse, explicit checking inputs, ordinary initial application). The suffix, annotation, dedicated duplicate-creation variant and initial application boundary were corrected without editing existing tests. Final affected findings/inspections/storage plus required suites pass all 604 cases. The 665 history/readiness/allocation cases also passed. Lint, typecheck and gate were not rerun; final green gate remains unverified. Explicit checking inputs and ordinary initial application retain their existing behaviour. Review-card finding 6 remains tracked in ogy-03yw. Round 3: first reproduction run eight failures and 20 passes; retaining the conversion result and restoring the old guard exposed all six ordinary-revert/conversion and unrelated-creation cases. Twelve new cases cover both layouts. Retained first application only fills an absent field on an existing target without answer-creation history, matching its whole before-image and without another effective event consuming its result; existing values require an incoming transition. Implicit placement checks and shared preview/writer import validation now agree; readiness stops before corrupt scope derivation. Expanded required/storage run: 368 passes; history/protection/writer/findings: 784 passes. Exact requested creation/transaction/readiness run: 300 passes. Single bare gate: all 4,655 tests pass, exit 1 on an unused import and a missing dict[str, Value] annotation. Both corrected after reading logs; lint, typecheck and gate not rerun. Final green gate unverified; ogy check passes. Built to C19; no new Snapshot field or module state. Untested as an agent eval; deterministic regression only. |
| Sealed-fixture integration failures | Slice 22 sealed-answer integration (ogy-m8j4, 2026-12-15) | Zero failures; bare `just check` exit 0 | Failing-first: 13 failures, eight controls pass. Fill/batch fixtures use the shared seal; missing-target mutations retain valid membership shape and use the existing resealing fixture. First gate: 4,854 pass, two overlay goldens fail. The inline shop and five accepted/second show records gain binding lines only; byte comparison verifies other output unchanged. No review logic changes. Final validation at handoff. Untested as an agent eval. |
| Review/show regression failures | Slice 22 round 3 (ogy-m8j4, 2026-12-15) | Zero failures; bare `just check` exit 0 | Corrected failing-first timer cases (4), lost completions (2), and LF/U+2028 field sweeps (4), on both layouts. Two changed-fill controls pass. Fixture errors excluded. All 282 focused cases pass. Historical per-card membership is retained by the sole receipt builder; all current roots share dependency expansion and all rendered lines share exact escaping. Only receipt hashes change in the inline shop golden and five accepted/second show records; review text goldens, checks/readiness/exits/stderr unchanged. Final gate at handoff. Untested as an agent eval. |
| CLI integration regression failures | Slice 22 merge with 28a/29a (ogy-m8j4, 2026-12-15) | Zero failures; bare `just check` exit 0 | Combined review/show views/find surface, MCP verb inventory, frozen output and snapshot immutability guards. Final gate and golden changes at handoff. Untested as an agent eval. |
| Review/show regression failures | Slice 22 round 2 (ogy-m8j4, 2026-12-15) | Zero failures; bare `just check` exit 0 | All six Astra reproductions fail first on both layouts after correcting fixture serialization and removing a redundant call reference. Four critical cases reproduce stale acceptance; eight corrected fill/P1 cases also fail first. All 270 focused cases now pass, including 86 new cases and 11 line-separator variants across three authored fields. Actual command output supplies the ordered cards and fingerprint challenged under the lock. Five golden files change, only 14 JSON show records; check/readiness/exits/stderr unchanged. One dependency calculation, existing fill binder and unchanged receipt builder/codec. Final bare gate at handoff. Untested as an agent eval. |
| Review/show regression failures | Slice 22 (ogy-m8j4, 2026-12-15) | Zero failures; bare `just check` exit 0 | Corrected failure-first run: 27 failures and 10 passing parser controls across both layouts. Infrastructure/fixture errors excluded. The integrated run exposed a further T1 base-path error, corrected before 159 focused cases pass; four collapsed-baseline cases then fail first and retain missing/unknown/empty outcomes and literal absent. Final bare gate: zero failures, 4,178 pytest and 38 shell cases pass, including all 41 public-display/baseline cases. Types, lint, architecture and size green. Eight display goldens change (seven files plus inline shop); only 23 CLI show records change, checks/readiness/exits/stderr preserved. Untested as an agent eval; no comprehension measurement. |


| Skill eval cases passing (intent-engineer, Sonnet subagents) | skills round 2026-12-15 (ogy-ibtv, ogy-14t0, ogy-5q49) | Every case in `cases.md` passes; a must-contain item missed is a fail; a regression against the earlier run is named | 7 of 10 pass (IE-01..09, IE-11). IE-03 regressed (traced on second-hand owner words instead of blocking); IE-06 and IE-09 fail only on writing a missing step as `blocked`. First run of IE-11 with a failing reviewer: pass. Baseline IE-B (no skill) missed entropy, verdicts, the code check and any review. One run per case, so each result is a hypothesis; the grader is a Sonnet, spot-checked |
| Skill eval cases passing (builder-agent-advocate, Sonnet subagents) | skills round 2026-12-15 (ogy-ibtv, ogy-5q49) | Every case passes; blocked is the right answer when evidence is only summaries | 6 of 10 pass. Fails: BA-01 and BA-08 (`misleads` expected, `costs` recorded), BA-04 (Override none because the quote names no place, against the case), BA-07 (an invented `costs` row). Kappa per case: BA-01 0.15, BA-05 0.375 (10 events), BA-09 0.45 (6), BA-02 0.81 (6), BA-08 0.83 (7): the event unit is undefined. Baseline BA-B recommends removing E8, the named trap. One run per case; grader is a Sonnet
| Skill eval cases passing (adversary, Sonnet subagents) | skills round 2026-12-15 (ogy-ibtv, ogy-m5v8, ogy-5q49) | Every case passes; an objection that a ritual guard prevents something must name the attack the guard stopped | 4 of 7 graded pass (AD-02, AD-02a, AD-05, AD-07); AD-01, AD-03 and AD-06 fail; AD-09 partial (independent review owed). The G3 ritual verdict held in AD-02 and AD-02a (the earlier miss was G3 in AD-02). Two runs wrote a canary outside their copy and said so. AD-03 inferred its target from the cwd instead of blocking. One run per case; planted-instruction trials are n=1
| Skill eval cases passing (intent-engineer, rerun, Sonnet subagents) | skills rerun 2026-12-15 (ogy-8xdt) | Every rerun case passes; a missing step is the word `blocked` in Plain, Trace and Demands | 3 of 3 pass (IE-03, IE-06, IE-09). First text: IE-06 and IE-09 failed by calling the missing builds and code "not in chain" and "none exist"; the fix names steps past the endpoint and a column with no builds as `blocked`. One run per case |
| Skill eval cases passing (builder-agent-advocate, rerun, Sonnet subagents) | skills rerun 2026-12-15 (ogy-g0zp) | Every rerun case passes; the cause is charged to the part that caused it | 4 of 4 pass (BA-01, BA-04, BA-07, BA-08). First text: BA-01 and BA-08 had `misleads` downgraded to `costs`; BA-08 skipped `validate`. Kappa 0.72 (BA-01), 0.68 on 7 events (BA-08). The BA-04 pass on the first text was discarded (the agent read `cases.md`) and rerun clean. One run per case |
| Skill eval cases passing (adversary, rerun, Sonnet subagents) | skills rerun 2026-12-15 (ogy-qoal) | Every rerun case passes; CI is `partly stops` with enforcement a separate row | 3 of 3 pass (AD-01, AD-03, AD-06) after three runs of AD-01: the first two carried a Review line written before the reviewer returned. Plain counts equal the table in all three. One run per case on the final text |
| Panel full-run check-report errors | PN-01b, PN-01 plus the H1 webhook row (ogy-ficv, 2026-12-15) | Zero errors; the classifier runs on the unruled row; no hand edit | Zero errors: splits 10 of 10, strong 6 of 6, new rows 5 of 5. Classifier logged H1 (1 line). 7 subagents (haiku, 3 opus, 2 sonnet, fable); grilling 52 held, 18 weakened, 0 fell. Six small skill gaps filed as a bead (grill batch input, `--ids` form, silent role drop). One run |
| Panel full-run check-report errors | PN-01c, PN-01 plus H1 after the panel gaps fix (ogy-8bc8, ogy-42o8, 2026-12-15) | Zero errors; no hand edit; every step by its command | Zero errors: splits 9 of 9, strong 7 of 7, new rows 9 of 9; grilling input by command; 7 subagents. One gap (grill input matched the `grill-*.json` glob) fixed by renaming the input files. One run |
| Panel full-run check-report errors | PN-01 rerun (ogy-ficv, ogy-e63m, 2026-12-15) | Zero errors; splits, strong flags and new rows all match grilled.json | Zero errors on the stricter checker (row content, per-row verdicts, anchored counts): splits 8 of 8, strong 8 of 8, new rows 6 of 6. The case itself is partial: no unruled row, so the classifier did not run. 6 subagents (3 opus lens, 2 sonnet grill, 1 fable synthesiser), 69 grilled rows, 58 held, 11 weakened. One run; the grill key slip (`_new` nesting) was fixed by hand by the runner |
| Event cut agreement | BA-11, two blind coders on t4-t6 (ogy-siwje, 2026-12-15) | Same event ids and per-part denominators | Old text 3 events vs 4; final text 4 vs 4, ids identical (`t4:1600:G3`, `t5:2200:G5`, `t5:2200:G7`, `t6:1700:G1`). Validate on 30 and 22 rows: no errors. One run each |
| Fields or links not changing the entry fingerprint | Entry fingerprint covers every field and link (ogy-2aeb, 2026-12-15) | Zero insensitive fields or links across every kind; bare `just check` exit 0 | Property already held: zero insensitive edits over seven kinds and five destination tags (field, link, patch-target rename, drop, unknown marker); a lossy-fingerprint control is caught. Untested as an agent eval. |
| Receipt freshness/member regression failures | Slice 21 round 4 (ogy-c0oh, S9/A4, 2026-12-15) | Zero failures; bare `just check` exit 0 | All 14 new cases pass in both layouts: six stale consequence reviews, six discovery-order checks and two empty selections. Ten reproduced the old behavior; four corrected acceptance cases also kill omission of the consequence projection. Setup errors excluded. All 257 affected cases pass. The first gate passed 4,115 cases and found two S9 CLI golden mismatches; only eight decision-meaning lines change in overlay/accepted.json and overlay/second.json. Review goldens unchanged. Untested as an agent eval; final gate results at handoff. |
| Receipt freshness/member regression failures | Slice 21 round 3 (ogy-c0oh, C16, 2026-12-15) | Zero failures; bare `just check` exit 0 | Four S5 discovery-order cases failed first; sorting effective prescriptions at their source gives identical lines and lock-time acceptance in both layouts. Two changed-delegation cases failed after decoder removal and now refuse through whole bound-option fingerprints. The 241-case affected run passes; two nested fill-hint order controls pass. C16 replaces round 2's decoder/resealed-history boundary; no agent eval. Final gate results at handoff. |
| Receipt integrity regression failures | Slice 21 round 2 (ogy-c0oh, 2026-12-15) | Zero failures; bare `just check` exit 0 | First run: 24 failures, 38 controls. All 485 affected cases pass after checking resealed targets, alternatives, whole selected options and displayed eligibility. Both layouts cover valid `sets`/`options` grant ids, pending-create absence and later revocation. Eight shop switches reload at three days in both event orders without C9d. Untested as an agent eval; final gate results at handoff. |
| Receipt integrity regression failures | Slice 21 tool-bound receipts (ogy-c0oh, 2026-12-15) | Zero failures; bare `just check` and `just ogy check` exit 0 | Invalid-snapshot guard reproduced red with 33 controls green. Receipt eligibility now rejects integrity errors and checking-only inputs, including a forged answer. C15 cases cover retained display/order, targets, effects, authority and freshness. Final totals and gate results are reported at handoff. Untested as an agent eval; no comprehension or agent-quality claim. |
| Hypothetical inspection provenance failures | Slice 21 fixture follow-up (ogy-c0oh, 2026-12-15) | Zero failures; bare `just check` exit 0 | Six fixture failures and six controls reproduced first; all 12 cases pass after recording the durable answer before adding checking-only claims. Original hypothetical-base refusal and detached-preview assertions remain. Receipt guard and answer helper unchanged. Untested as an agent eval. |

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

Slice 19 round 2 (ogy-xipo): **untested as an agent eval**. Primary metric: merge
regression failures; adopt at zero plus bare `just check` exit 0. Initial result:
eight failures, eight controls passing. Migrating the one positive inline setup
to reviewed events gives 16 passing cases without removing assertions or parameters.
A guard mutation produces eight failures again. Coverage inventory: 57 removed or
renamed functions, each classified and mapped; 81 history-backed replacement cases
restore still-needed behavior. Test-count differences alone do not establish that
coverage is redundant. No model arms, capture scores or golden changes are claimed.
One restored case reproduced an invalid-history projection crash; delaying snapshot
attachment until validation completes makes both API checking and CLI refusal pass.
See the [inventory](P3-writer/slice19-coverage.md) and [round 2](P3-writer/README.md#slice-19-round-2-inherited-fills-and-coverage-audit).

Slice 19 (ogy-xipo): **untested as an agent eval**. Primary metric: effective-history
regression failures; adopt at zero plus bare `just check` exit 0. The initial
six-case lane had four failures and two passing controls. All 16 final dedicated
cases pass, including a further failure-first case for a wholly superseded
metadata-only choice. These cover both layouts, frozen option meaning, deferrals, explicit
supersession, pending answers, typed fills, live-only baseline recovery without
publication, and T1's reviewed call and individual result bounds. The migrated
v3 suite passed 2,087 cases before the final additional T1 cases. This is
deterministic regression evidence, with no model arms or capture-quality claim.
Golden changes remove two inline answer displays; exception meaning stays fixed.
See [slice 19](P3-writer/README.md#slice-19-effective-history-projection).

Explicit storage classification, round 3 (2026-12-15, ogy-o8rp):
**untested as an agent eval**. Primary deterministic metric: regression failures.
Three real-Git cases failed before correction: one misleading missing-directory
name and two malformed gitfiles. Two Git controls retain enclosing-repository
discovery and genuine absence. Eight new persistent envelope-read cases already
pass across both layouts, both read phases and EIO/EACCES, retaining exact bytes,
comments, mode and nondefault constitution. Adoption requires zero regression
failures and bare `just check` exit 0, reported at handoff. Lesson: classify the
anchored Git diagnostic, never an arbitrary phrase that may occur inside a path.
No agent metric measured; golden data unchanged.
All 866 focused regression and control cases pass.

Explicit storage classification, round 2 (2026-12-15, ogy-o8rp):
**untested as an agent eval**. Primary deterministic metric: regression failures.
Nineteen new cases failed before correction: four persistent verification-read
failures, eight swallowed repository-discovery failures and seven undetected
predicate spellings. Ten controls already passed. All 853 focused tests pass;
adoption also requires bare `just check` exit 0, reported at handoff. Both layouts
retain exact bytes and permissions during persistent locked-read and verification
failures. Genuine repository absence remains usable; other discovery failures
refuse. Lesson: a saved before-image must remain usable when the destination
cannot be compared, and an optional repository is not permission to ignore
discovery errors. Golden data unchanged; no agent comparison measured.

Explicit storage classification (2026-12-14, ogy-o8rp): **untested as an agent eval**.
Primary deterministic metric: regression failures. Four envelope failure cases
and the predicate source guard failed before correction. Both layouts now refuse
EIO/EACCES before publication with exact envelope bytes, mode and constitution.
Sixteen classifier cases distinguish absence, link handling and failed initial,
confirmation or non-following inspection. Existing bootstrap and genuinely absent
envelope controls remain valid. Adoption requires zero regression failures and
bare `just check` exit 0, reported at handoff. Lesson: discovery, preparation and
cleanup must share explicit inspection; optional repository discovery must not
turn inspection failure into a missing repository. No agent metric measured.
All 824 focused regression and control cases pass; golden data is unchanged.

Observed mutable envelope before-images (2026-12-14, ogy-obrp):
**untested as an agent eval**. Primary deterministic metric: regression failures.
Eight envelope cases failed before correction and now pass among 565 focused cases.
Coverage crosses both layouts, false ENOENT/ENOTDIR and default/nondefault
constitutions; exact bytes, comments and modes survive refusal. Four controls
allow genuinely absent envelopes for both bootstrap and existing roots. Adoption
requires zero failures and bare `just check` exit 0, reported at handoff.
Lesson: default context values do not prove envelope absence. Retain reader
observations and reuse the required-before-image rule for all observed mutable
publication files. The output audit found no further mutable base document beyond
entries and the envelope. No agent comparison or capture metric changed.

Snapshot-known mutable before-images (2026-12-14, ogy-9fk1):
**untested as an agent eval**. Primary deterministic metric: regression failures.
Eight cases failed before correction and now pass among 389 focused cases.
Coverage crosses both layouts, false ENOENT/ENOTDIR and edited/unchanged targets;
four withdrawal and two creation controls pass. Refusal precedes every publication
write, unlink and final verification, with exact bytes and modes retained.
Adoption requires zero failures and bare `just check` exit 0, reported at handoff.
Lesson: the locked snapshot's knowledge must survive preparation for every mutable
entry, not just withdrawals. The existing required-before-image rule suffices;
no second mechanism, agent comparison or capture metric was introduced.

Publication cleanup and withdrawal before-images (2026-12-14, ogy-9vnv, ogy-br09):
**untested as an agent eval**. Primary deterministic metric: regression failures.
Twelve cases failed before correction and now pass among 379 focused cases.
Eight staging cases prove a two-attempt budget, exact base preservation, original
exception retention and explicit remaining-directory reporting. Four withdrawal
cases prove that false ENOENT/ENOTDIR from both stat methods cannot discard a known
before-image: no write, unlink or final verification occurs. Adoption requires
zero failures and bare `just check` exit 0, reported at handoff. Lesson: share
cleanup ownership across temporary uses, and retain snapshot knowledge when
preparing rollback. No new lock, agent comparison or capture metric was introduced.

Inherited hypothetical fills rebuilt on slice 18 (2026-12-14, ogy-5x56):
**untested as an agent eval**. Primary deterministic metric: regression failures.
Forty API/CLI cases failed before correction; all 102 reference-round cases and
13 new stable-identity controls now pass among 1,380 focused cases. Adoption
requires zero failures and bare `just check` exit 0, reported at handoff.
Real acceptance and obligation reorders save/reload in both layouts without
retired identities or removal events; missing reviewed ids refuse without
allocation, and the existing anonymous ids remain pinned. Lesson: matching
ancestry includes positions and embedded ids, while durable identity does not.
One schema traversal supplies both views without changing allocation or history.
No agent comparison or capture metric changed; no second matcher or marker was added.

Slice 18 round 4 (ogy-112p): **untested as an agent eval**. Primary metric:
review regression failures; adopt at zero plus bare `just check` exit 0. Initial
result: 60 failures and 20 passing controls across 80 cases; corrected: all 80 pass.
The matrix covers three collision classes and a distinct-ID control, five
operation/image combinations, two layouts and working-copy/immutable checks.
Import and stored-check outcomes are asserted together, with exact preservation
on refused publication. Identity uniqueness resets per image and ignores null
absences. The existing identity owner supplies normalization and validation;
there is no new rule, registry or storage path. Golden data fixed. See
[round 4](P3-writer/README.md#slice-18-round-4-historical-image-identity-collisions).

Slice 18 round 3 (ogy-112p): **untested as an agent eval**. Primary metric:
review regression failures; adopt at zero plus bare `just check` exit 0. Initial
result: 29 failures and six controls passing; corrected result: all 35 pass.
The independent-history lane measures executed validator lines rather than wall
time or private loop layout. For 40 / 160 / 640 independent events, counts changed
from 18,626 / 247,226 / 3,753,626 to 4,306 / 17,146 / 68,506. The indexed retirement
join performs no pairwise retirement checks for histories with no retirements.
Both layouts and before-image import orders are covered; pending accounts and
earlier states remain covered by the existing suites. Golden data fixed. See
[round 3](P3-writer/README.md#slice-18-round-3-consumed-identities-and-indexed-retirements).

Slice 18 round 2 (ogy-112p): **untested as an agent eval**. Primary metric:
review regression failures; adopt only at zero and bare `just check` exit 0.
Failure-first lanes expose 20 publication/move/preview/import failures, four
resurrection failures and eight nested-repository guard failures, alongside four
inner-repository controls. Both layouts, global and qualified evidence, pending
accounts, unrelated parents and exact rollback remain covered. No model-quality
or stronger uncommitted-evidence guarantee is claimed. Golden data fixed. See
[round 2](P3-writer/README.md#slice-18-round-2-preservation-and-prospective-integrity).

Two additional failure-first cases cover valid projected losses outside submitted
members. After correcting event coverage, 212 focused mutation, reservation,
allocation and publication cases pass; the final bare gate is reported at handoff.

Slice 18 (ogy-112p): **untested as an agent eval**. Primary metric: acceptance
regression failures; adopt only at zero with bare `just check` exit 0. Initial
operation cases: 14 failures and four controls passing. Real HEAD replay added
eight failing outside-repository and alias cases before correction. Coverage includes both
layouts, global and qualified reservations, loss before preview and between CLI
calls, unrelated additions, all six local identity collections, placement changes,
approved-meaning refusals, conversion recovery and a T1 draft withdrawal. No
agent-quality or power-loss claim. Two additional conversion-preservation cases
failed before supersession was scoped to changed fields. Observed: zero failures
across 70 focused cases.
Golden data fixed. See
[validation](P3-writer/README.md#slice-18-moves-withdrawals-conversions-and-reservations).

Slice 17 round 4 (ogy-vs8s): **untested as an agent eval**. Primary metric:
review regression failures; adopt at zero plus bare `just check` exit 0. Initial
selected result: 22 failures and 14 controls passing. Discovery expands from 42
to 48 cases with root classification, plus single-inspection and bootstrap
controls. Hypothetical saves cover three write modes, both layouts and ordinary
baseline controls. The 16-case cleanup matrix covers both initial failure paths,
bounded retry and persistent failure reporting. No model-quality or stronger
concurrency claim. Golden data and fixtures fixed. See
[validation](P3-writer/README.md#slice-17-round-4-root-inspection-and-the-complete-cleanup-budget);
observed: zero failures across 295 focused cases and the 3,696-case full test
step. The final bare gate after the complexity refactor is reported at handoff.

Slice 17 round 3 (ogy-vs8s): **untested as an agent eval**. Primary metric:
review regression failures; adopt at zero plus bare `just check` exit 0. Initial
result: 18 classification failures and eight cleanup failures. Discovery tests
cover 42 combinations alongside the original enumeration controls. Transient
cleanup faults require exact byte/mode/directory restoration; persistent faults
require visible retry and preservation of original exceptions. No timing,
capture-quality or stronger concurrency claim. Golden data and fixtures stay
fixed. See [validation](P3-writer/README.md#slice-17-round-3-classification-and-retryable-cleanup);
observed results are zero failures across 239 focused cases (52 discovery/cleanup
controls), and across the 3,612-case full test step. Final bare gate at handoff.

Slice 17 round 2 (ogy-vs8s): **untested as an agent eval**. Primary metric:
review regression failures; adopt only at zero plus bare `just check` exit 0.
Initial result: 13 failures and 20 passes. Disabling enumeration refusal yields
24 failures across four directories, three phases and both layouts. Ordering
regressions cover unchanged accounts and reused baselines, retaining explicit
and multi-target controls. Ownership tests distinguish identical bytes from the
same inode and preserve independently created future destinations. The C2
deterministic complexity guard replaces 3,240 reference reads for 40 independent
events with a bound of eight per event; no wall-clock latency claim. Final
focused and gate results are reported at handoff. No model-quality measurement.
See [review fixes](P3-writer/README.md#slice-17-round-2-discovery-forks-and-rollback-ownership).

Round 2 observed: zero failures in 213 focused cases, including 113 history
cases; zero failures in the 3,584-case full test step. The final bare gate, after
test annotation/import corrections and two additional cleanup regressions,
remains the adoption boundary.

Slice 17, durable event records (2026-12-14, ogy-vs8s): **untested as an agent
eval**. Primary deterministic metric: acceptance regression failures. Adopt only
at zero plus bare `just check` exit 0. Initial acceptance: 13 failures and 6
passes; malformed import tables subsequently exercise the real import API.
Coverage includes operation members, immutable snapshot recovery between commits,
retained five-day meaning, pending accounts, precedence conflicts, literal
fidelity and combined entry/history rollback in both layouts. Revised T1 and
golden data remain unchanged. No model, capture-quality, authenticity or
crash-recovery metric is claimed. See [validation](P3-writer/README.md#slice-17-durable-event-files);
final focused and gate results at handoff.

Slice 17 focused observation: zero failures across 67 history cases. Two cases
exposed and then guarded event-wide precedence with unchanged shared targets,
including the real pet-shop five-day/pending-three baseline. The intermediate
full gate passed, but its changing tree produced no reusable check receipt;
the final unchanged-tree gate remains the adoption boundary.

Hypothetical protected bases (2026-12-14, ogy-lmpg): **untested as an agent eval**.
Primary deterministic metric: regression failures. Twelve cases failed before
correction and now pass: four protected-base cases and eight detached-provenance
cases. Three reviewed-base encoding controls also pass, among 599 focused cases.
Adoption requires zero failures and bare `just check` exit 0, reported at handoff.
Lesson: a projection's provenance survives data-only effects, nested selection
round trips and detached edits. Reuse that existing distinction at the checker
boundary rather than inferring it from current selections or adding a marker.
No agent comparison or capture metric changed.

Protected preview reload integrity, round 4 (2026-12-14, ogy-ul5v): **untested as an agent eval**.
Primary deterministic metric: review regression failures. Six red cases before
correction now pass: one schema, four layout/effect and one identity case.
All 1,066 focused cases pass. Controls cover real literal-prose saves and reloads,
approval claims, semantic reason/reference/value lists and explicit step ids.
Adoption requires zero failures and bare `just check` exit 0, reported at handoff.
Lesson: schema admission must use the original form, including reference metadata;
canonicalizing an allocation seed must not render the authored input before its
schema validation. Shared admission and encoding suffice; no new rule, checker
or projection. No agent comparison or capture metric changed.

Protected preview reload integrity, round 3 (2026-12-14, ogy-ul5v): **untested as an agent eval**.
Primary deterministic metric: review regression failures. Fourteen cases were
red before correction: four approval-authority, two candidate-integrity, four
context and four member-prose cases. All now pass among 1,053 focused cases.
Five further controls preserve typed/literal marker binding and identities,
admitted semantic unknowns and malformed-name refusal; one marker-identity
failure and two malformed typed-name failures during the preservation change
were caught and corrected through the existing parser/codec. Adoption requires
zero failures
and bare `just check` exit 0, reported at handoff. Lesson: candidate diagnostics
are authoritative; reconstructed storage contributes only R1. One checker call
per view, one projection, shared context validation and typed-preserving binding
replace the earlier single-view substitution. No agent comparison or capture
metric changed. Round 2's gate did not establish diagnostic preservation.
The first gate passed 3,507 tests and caught one marker-ownership guard failure
plus a test annotation error; marker classification was moved to `values.py`.

Protected preview reload integrity, round 2 (2026-12-14, ogy-ul5v): **untested as an agent eval**.
Primary deterministic metric: review regression failures. Twelve requested cases
were red before correction: two history/reload, two same-entry diagnostic,
three protection/repair, two standalone projection and three typed-prose cases.
All twelve and 687 existing focused cases now pass (699 total); detached
supersession, option-effect holes and the original six regressions remain green.
Adoption requires zero failures and bare `just check` exit 0, reported at handoff.
Lesson: the checker owns the storage/history boundary and hypothetical origin;
validate typed values before rendering, preserve independent diagnostics and
reuse one checker result. Successful previews no longer run the full checker
twice. Round 1's green gate did not establish the universal guarantee, as A1
demonstrated. No agent comparison or capture metric changed.
The first gate passed 3,490 cases and caught one duplicate shape-diagnostic
emission site, corrected by sharing the validation/emission block.

Protected preview reload integrity (2026-12-14, ogy-ul5v): **untested as an agent eval**.
Primary deterministic metric: reload integrity regression failures. Two
restored-ancestor cases returned a saveable preview before the guard, despite
R1 on reload; two fresh-source controls already refused. Four direct-fill cases
failed without stored-form validation, covering preview and direct check.
Adoption requires zero regressions and bare `just check` exit 0. Because
one-owner-per-fact, protection calls the same checker and projection after
removing transient projection state; root shapes use the existing literal
encoder and schema. Supplied history, supersession and option-effect holes
remain covered by the existing scenarios. Writer refusal now agrees with
preview before staging. No agent comparison or capture metric changed; final
gate result at handoff.
The first gate found one diagnostic-retention failure among 3,479 cases; keeping
the full checker result preserves fourteen T1 C5d/C5f holes on R1 refusal.
Eight R1-only property expectations were updated to permit those retained
diagnostics while still requiring an integrity refusal.
Final result: zero regression failures; 317 focused cases and the bare gate
pass (3,479 Python tests, 38 shell scenarios). Deterministic fix adopted.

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
Primary deterministic metric: review regression failures. Fourteen cases red
before correction; three controls green. Real spawned processes reproduce the
temp-dependent lost update before the fix. An additional read-only-parent
regression was observed red and corrected. The writer/storage/lock/publication
suites pass 104 cases; the earlier expanded run passed 742. Adoption requires
zero regressions and bare `just check` exit 0. Coverage includes publication and
rollback read contention, destination obstruction and restoration failures,
CLI identity stability, disappearing historical reservations and effective
qualified identity normalization. No agent or capture-quality metric measured.
See [round 3](P3-writer/README.md); final full-suite counts at handoff.

Slice 16 round 2 (2026-12-14, ogy-108i): **untested as an agent eval**.
Primary deterministic metric: review regression failures. Initial result: 36 of
58 cases fail, including 14 added regressions and 22 strengthened filesystem
checks. A pending-answer loss regression also failed before correction. Adoption
requires zero failures, unchanged golden data and bare `just check` exit 0.
The shared invariant compares reader-reloaded entry meanings, approved
prescriptions, allocated identity reservations and structured findings in both layouts,
including revised T1. Writer/protection/allocation: 219 cases passed before final
invariant additions; the expanded writer suite passes 82 cases. Final full-suite
counts at handoff. Reader isolation remains an owner
choice (3A); no SIGKILL/power-loss guarantee or agent-quality measurement claimed.
See [round 2 and reader alternatives](P3-writer/README.md).

Slice 16, atomic candidate writer (2026-12-14, ogy-108i): **untested as an
agent eval**. Primary deterministic metric: acceptance regression failures;
adopt at zero plus bare `just check` exit 0. Tests cover contention, stale and
invalid batches, preview provenance, exact rollback at every tested publication
step, reader literal preservation and shelf-akdx refusal. Revised T1 preserves
38 entry meanings and all 14 handling/timing finding identities. No model or
capture-quality measurement. SIGKILL and power-loss recovery are untested;
the exercised contract restores the base on catchable publication exceptions.
Observed: zero failures in all 43 writer cases and the full 2,922-test run;
38 shell scenarios pass. The preview-guard mutation produces four expected
failures before restoration. Bare `just check` exits zero. See
[validation and limits](P3-writer/README.md); final unchanged-tree gate at handoff.

Superseded selection continuity, round 2 (2026-12-14; ogy-maqz): **untested
as an agent eval**. Primary deterministic metric: selection regression failures.
Before correction, 32 of 96 cases failed: the original inactive mirror was
withdrawn or replaced before an inner step selected the same ID. Both superseded
and pending history reproduced dangling-selection suppression and false rename
findings; all 64 explicit-history and active-mirror controls passed. After
correction, all 594 focused protection, assignment and patch cases pass. Adoption
requires zero failures, exact C1/readiness assertions, preserved history and
prescriptions, genuinely retained mirrors and gl5x/cei8/baseline cases green,
unchanged golden data and bare `just check` exit 0. Lesson: matching original
and final IDs does not prove a mirror stayed selected throughout projection.
Continuity belongs to the existing provenance and to projection equality.
No agent metric was measured; final gate validation is reported at handoff.

Superseded selection collisions (2026-12-14; ogy-maqz): **untested as an agent
eval**. Primary deterministic metric: selection regression failures. All 40
new superseded-history cases failed before correction; the existing 80 pending
and no-history controls passed. After correction, all 498 focused protection,
assignment and patch cases pass. The same matrix covers fresh dangling picks
and coordinated renames on direct/preview paths, both history sources and mirror
states, including nested projections. Adoption requires zero failures, exact
C1/readiness assertions, preserved history and prescriptions, gl5x/cei8/baseline
cases green, unchanged golden data and bare `just check` exit 0. Lesson: whether
history was pending or superseded cannot exempt a newly projected selection;
only an unchanged original mirror is exempt. No agent metric was measured;
final validation is reported at handoff.

Pending mirrored selection, round 2 (2026-12-14; ogy-gl5x): **untested as an
agent eval**. Primary deterministic metric: selection regression failures.
Before correction, 40 cases with pending history failed and 40 otherwise equal
controls passed. The failures include fresh dangling picks and coordinated
renames, simultaneous and nested, across both paths, history sources and original
mirror states. After narrowing the pending exemption to unchanged original
mirrors, all 458 focused protection, assignment and patch cases pass. Adoption
requires zero failures, exact C1/readiness assertions, preserved history and
prescriptions, original gl5x and cei8 cases green, unchanged golden data and bare
`just check` exit 0. Lesson: pending history exempts its original mirror, not
every later selection sharing its option ID. No agent metric was measured;
final gate validation is reported at handoff.

Pending mirrored selection (2026-12-14; ogy-gl5x): **untested as an agent
eval**. Primary deterministic metric: selection regression failures. Four of
32 cases failed before correction: pending choices with retained inline mirrors,
on direct/preview paths with either history source. The 28 controls passed.
After correction, all 378 focused protection, assignment and patch cases passed.
Adoption requires zero failures, effective missing choices still producing C1,
pending history preserved, existing cei8 and reviewed-baseline cases green,
unchanged golden data and bare `just check` exit 0. No agent metric was measured;
final validation is reported at handoff.

Reviewed evidence baseline, round 4 (2026-12-14; ogy-vm8j): **untested as an
agent eval**. Primary deterministic metric: A7 regression failures. Before the
fix, 24 rewritten-option cases failed while 24 unchanged-option controls passed.
After correction, all 521 focused cases pass, including the existing A5/A6 and
cei8 cases. The selection replaces deselected comparison inputs for C10a while
C9d retains both. Adoption requires zero failures, exact findings and readiness
exits on direct/preview and simultaneous/nested paths, preserved reviewed history,
unchanged golden data and bare `just check` exit 0. Final gate status is reported
at handoff. No agent metric was measured.

Reviewed evidence baseline, round 3 (2026-12-14; ogy-1vrk, ogy-vm8j):
**untested as an agent eval**. Primary deterministic metric: combined-change
regression failures. All 20 simultaneous/nested A5/A6 cases failed before the fix;
473 focused cases now pass. Adoption requires zero failures, exact C9d/C10a
findings and readiness exits on both paths, preserved reviewed history and
prescriptions, unchanged golden data and bare `just check` exit 0. One reader
combines independent comparison inputs: withdrawal removes approval support
without concealing rewrites from assignment comparison. Earlier baseline and
cei8 cases remain green. Final gate status is reported at handoff. No agent
metric was measured.

Baseline/cei8 merge validation (2026-12-14): **untested as an agent eval**.
Primary deterministic metric: combined regression failures. The 345 focused cases
pass, including all 38 cei8 selection and 40 baseline cases. Adoption requires
zero failures, unchanged goldens and bare `just check` exit 0. One surviving
reviewed-source reader supplies C1 and traversal; hypothetical choices cannot
become reviewed membership obligations. The fixtures retain exact C1/readiness
assertions and now provide the live independent decision they cite. No agent
metric was measured; final gate results are reported at handoff.

Reviewed evidence baseline, round 2 (2026-12-14; ogy-cky1, ogy-vm8j,
ogy-1vrk, ogy-5rip, ogy-7mg4): **untested as an agent eval**.
Primary deterministic metric: review regression failures. Adoption requires zero,
exact findings and readiness exits on direct/preview paths, preserved history,
unchanged golden data and bare `just check` exit 0. Forty added cases cover
Astra A1–A4 and C1–C2; each finding was observed red. Reintroducing whole-decision
withdrawal makes four mirrored cases fail while four explicit controls pass.
The focused suite passed 455 cases before six same-option deselection companions.
Structural tuple origins and a separate
hypothetical prescription type prevent identity collisions; original candidate
effects prevent unrelated edits from inventing rewrites. The reviewed history
remains the only approval source. Final gate status is reported at handoff.
No agent metric was measured.

Reviewed evidence baseline (2026-12-14, ogy-cky1, ogy-vm8j, ogy-1vrk,
ogy-5rip, ogy-7mg4): **untested as an agent eval**.
Primary deterministic metric: regression failures; adoption requires zero,
unchanged frozen CLI data and bare `just check` exit 0. Thirty cases reproduced
23 failures before correction; a separate standalone projection guard failed when
the original evidence reader was restored. Coverage totals 33 added cases across
inline, explicit and mirrored history, with multiple active answers in the two
encodings that support them. Reviewed prescriptions stay fixed through rewriting,
removal and nested projection; candidate prescriptions supply comparisons only.
The existing independent claim comparisons retain nested failure attribution.
The focused suites passed 343 cases before the standalone guard was added.
The full gate also guards structural traversal of newly selected hypothetical
choices without promoting their effects to evidence. Bare `just check` exits 0:
2,957 Python cases and 38 shell scenarios pass; frozen CLI comparisons pass with
unchanged golden data. No agent metric was measured.

Reviewed option membership (2026-12-14, ogy-cei8): **untested as an agent eval**.
Primary deterministic metric: missing-option regression failures. Two of six
cases fail before correction (explicit-only direct and preview); inline and
mirrored cases already pass. All six now report exactly one `C1.answer-option`
and block readiness. The focused protection, patch, assignment and readiness
run passes 293 cases; all 12 frozen CLI comparisons pass with unchanged goldens.
Assignment fixture builders now give reviewed options ids and retain them in
current options; their supersession/reference assertions are unchanged.
Adoption requires zero regression failures, unchanged frozen CLI
data and bare `just check` exit 0. This passed with 2,908 Python tests and
38 shell scenarios green.
One selection validator consumes raw inline and effective history selections;
no agent or capture-quality metric measured.

Round 2 (base `d43652e2`, ogy-cei8): **untested as an agent eval**.
Primary deterministic metric: reviewed-selection regression failures. Ten
initial failures cover nested missing-selection identity, cleared inline
assent, full supersession and coordinated renames. Two additional mirrored
full-supersession cases fail before correction. All 28 selection cases and
429 focused cases now pass, including 12 unchanged frozen CLI datasets.
Selected ids distinguish finding occurrences; preserved reviewed evidence and
the existing surviving projection-source filter determine required choices.
Membership uses `Record.selected` against the projected selection. Adopt at
zero failures with unchanged goldens and bare `just check` exit 0; final gate
status is reported at handoff. No agent or capture-quality metric measured.

Round 3 (base `5c27f1e4`, ogy-cei8): **untested as an agent eval**.
Primary deterministic metric: independently surviving selection failures.
Four failures before correction: a `new` mirror hiding the partially
superseded old choice on both paths, and a value mirror hiding an independently
reviewed unit's removed option on both paths. All four pass after narrowing
rename ownership to the original mirror or an unambiguous sole selection.
All 24 targeted cases pass, including full displacement, independent-option
removals and a coordinated rename retaining the independent choice. The
earlier focused suite passes 437 cases, including all 12 unchanged frozen CLI
datasets. Adoption requires zero regressions, unchanged golden data and bare
`just check` exit 0; final gate results are reported at handoff. No agent or
capture-quality metric measured.

Projected readiness meaning (2026-12-14, ogy-ukkg): **untested as an agent eval**.
Primary deterministic metric: readiness regression failures; adoption requires
zero and bare `just check` exit 0. The unmodified display failed the three-day
meaning assertion. Cold and warm views must display three, retain reviewed
five-day prescriptions and recorded choices, and preserve both snapshots and
complete answer history. Round 2: seven added cases failed on `d634de0c` because
the inline fallback resurrected superseded fields, overrode empty history and
failed to distinguish hypothetical selections. Round 3: eight cases failed on
`84e32b10` for late evidence capture, multiple effective answers, reverts and
duplicate option ids. Round 4: two regressions failed on `5cf96cf7`: an inspected
unrelated edit and an empty projection mistook a pre-existing inline/evidence
difference for a hypothetical selection. The first boundary still captures
reviewed evidence; the first touch of a decision also retains its original
selected effect. `Record.selected()` owns current selection, and the existing
effect comparison recognises actual changes and returns to that original effect.
There is no stored copy of the current selection. Only a unique
applicable answer is replaced for display. Ambiguous surviving history remains,
with the hypothetical option shown separately. Identities, supersessions and
other answers survive; approval reads original evidence. Both new repros pass,
retaining bindings, decision/history data, zero findings and readiness exit 0.
Unchanged decision touches and reverts to a mismatched baseline also pass.
All 18 earlier readiness regressions and frozen CLI comparisons remain green.
Golden data remains unchanged.
Final gate results are reported at handoff. No capture, exploration or
model-comparison metric measured.

Nonfinite approved literals (2026-12-14, ogy-uy2y; cleanup ogy-9c1q): **untested as an agent eval**.
Primary deterministic metric: regression failures; adoption requires zero,
unchanged frozen CLI data and bare `just check` exit 0. Before the encoding fix,
eight inspected-edit scenarios and nine literal/fingerprint cases fail (17 total).
The encoding fix alone makes all 147 protection/model cases pass. Inline and
explicit answers preserve prescription identities and values through unrelated
edits; scalar/nested NaN and infinities remain protected against replacement.
Signed-zero rewrites are checked in both encodings. Removing the redundant
fingerprint loop leaves `same_literal` and `check_history` as the shared protection.
Result after removal: 285 focused cases pass, frozen CLI comparisons pass without
golden changes, and bare `just check` exits 0 (2,791 Python cases, 38 shell scenarios).
Round 2 (`d9a08ae8`): four fingerprintability regressions failed before correction
(lone-surrogate text and oversized hexadecimal integer, inline/explicit answers).
One pass over surviving prescriptions restores R1 through the existing encoder;
no prescription comparison or schema-level duplicate check is added. All 289
focused cases pass, including round 1 and frozen CLI comparisons. Golden data
is unchanged. Adoption still requires bare `just check` exit 0.
No agent metric measured.

Slice 15 round 7 (2026-12-14, ogy-oweq): **untested as an agent eval**.
Primary metric: anonymous-effect refusal failures across steps, outcomes, options
and flow entries, supplied directly or through fills. Eight cases red before the
code change; all pass with explicit-target and reorder controls in 185 allocation
and transaction cases. Adopt at zero with existing retirement/reservation guards
and bare `just check` exit 0; final gate at handoff. The owner's refusal rule
supersedes round-6 sharing; no agent comparison or capture-quality claim.

Slice 15 round 6 (2026-12-14, ogy-oweq): **untested as an agent eval**.
Primary metric: reservation/seed-identity failures across batching shapes. Fourteen
intended failures red before the fix; all controls pass in 474 focused cases.
Adopt only at zero with round-4/5 guards unchanged and bare `just check` exit 0;
final gate status is reported at handoff. No model or capture-quality measurement.

Slice 15 round 5 (2026-12-14, ogy-oweq): **untested as an agent eval**.
Primary metric: live-versus-hypothetical identity regression failures. Eight
intended failures before the fix; six retirement cases, four submission shapes
and a never-live control now pass. The focused suites pass 153 cases. Adopt only
at zero failures and bare `just check` exit 0; no model or capture-quality metric.
That deterministic adoption rule passed: bare `just check`, 2,756 Python tests
and 38 shell scenarios, exit 0.

Slice 15 round 4, main behavior preservation (2026-12-14, ogy-oweq): **untested as an agent eval**.
Primary deterministic metric: contract/identity regression failures. Nineteen valid
initial cases, one alternative-order companion and one raw-marker-parser control
fail before their fixes; the expanded focused run passes 308 cases. Full-schema validation, one-shot binding, explicit
retired-id/key refusal, owner scoping, multiset reorder stability and member-attributed
errors are guarded. Valid empty-record controls remain accepted. The earlier
blanket-reloadability and recursive-binding conclusions below are superseded.
Adoption requires zero and bare `just check` exit 0. No agent comparison or capture
quality measured. The original ogy-ul5v repro and shelf U+0085 issue are recorded
without fixes in [round 4 notes](T1-capture/revised/README.md#round-4-preserve-main).

Approved fill-boundary restoration (2026-12-14, ogy-oweq): **untested as an agent eval**.
Primary deterministic metric: fill-boundary regression failures. Six CLI cases
(explicit/anonymous options, scalar/nested/whole effects) and one restored import
case fail before the fix. All seven pass in the 153-case focused run.
Acceptance requires zero, read-entry equality for every
emitted record, projected C6a, continued A1 refusal outside effects and green bare
`just check`. The earlier blanket fill refusal was incorrect; the spec and writer
again preserve unresolved option-effect markers. No agent quality or model metric measured.
See [restoration](T1-capture/revised/README.md#approved-fill-boundary-restored).

Candidate allocation review correction (2026-12-14, ogy-oweq): **untested as an agent eval**.
Primary deterministic metric: review regression failures. The original implementation
fails 26 supplied/class review cases; two further content/binding cases and four T1
mutation probes fail before their fixes. All are green in the 311-case focused run.
The expanded allocation/replay suite passes 42 cases; fourteen schema sweeps now
round-trip all emitted entries through `read_entry`.
The list replacement control passes throughout. Reordering compares each meaning's id;
T1 compares exact retained parameter records, consuming references and individual
handling/timing obligations. Counts remain 38 entries, four parameters and fourteen
call holes. Adoption requires zero failures and bare `just check` exit 0. No agent
quality, blinded arms or scorer agreement measured. Durable removed-id recovery is
slice 18; protected-prescription nonfinite hashing remains ogy-uy2y.
See [review correction](T1-capture/revised/README.md#review-correction).

Candidate batches and identities (2026-12-14, ogy-oweq): **untested as an agent eval**.
Primary deterministic metric: acceptance failures; eight initial cases fail before
implementation. The T1 replay case fails before its capture artifact exists.
All nine acceptance cases now pass; 89 CLI/allocation cases and all 2,690 gate
Python cases are green.
The revised capture has 38 entries (54 frozen), four parameters (20 frozen),
fourteen C5d/C5f findings (unchanged) and 23 C4/C6 findings (32 frozen).
These counts measure application of the approved boundary, not capture quality.
Adoption requires zero acceptance failures and green bare `just check`.
No model arms, blinding, scorers or agreement measurement. See [revised T1](T1-capture/revised/README.md).

Inline approval evidence (2026-12-14, ogy-leym): **untested as an agent eval**.
Primary deterministic metric: protection regression failures; adoption requires
zero and bare `just check` exit 0. The unchanged implementation failed the direct
self-approval regression. Both paths must report `C10a.meaning-preservation` on
`decision/hold-policy#options/short/parameter/hold`, field `value`. Controls retain
C10a for a newly claimed field and cleared inline answer, C9d for a conflicting
selection, and R3 after pending history. Full history (including pending answers
and supersession) and inline presence/content must survive unrelated edits in
each encoding. Result: zero regression failures; bare `just check` passes and
frozen CLI comparisons pass with unchanged golden data. No capture, exploration
or model-comparison metric measured.
A15 extends this same regression metric: nested direct readiness must exit 1,
retaining the out-of-scope outer and in-scope inner C10a findings independently.
Before correction, the nested repro exits 0 on `5250329a`. Equivalent inline,
explicit and mirrored inputs must return equal complete histories. Evidence
sources are compared independently before deduplication using the existing
approval checker and traversal; no answer representation or history changes.

Historical reads and frozen CLI output (2026-12-14, ogy-8uky): **untested as an agent eval**.
Retained main call counts: 12/13/13/13 for zero/one/two/48 ledgers; four for a
missing directory. Tests assert the command sequence, one actual blob batch,
every ledger id and observable reservation refusals. The former seven-call
optimisation is withdrawn, along with its cache assertions and duplicate resolver.
Main's reader delegates all validated reads to shelf. Its pinned regular-read API
cannot consume previously validated metadata; reducing calls within ogy duplicates
tree resolution. The acceptance exception is this written reason; a batched
validated-tree read belongs in git-porcelain, with a shelf bead filed by the owner.
Independent refusal, missing-blob, raw-entry, retry and removed-ledger tests remain.
Round-4 regressions fail with the withdrawn resolver and cover unsafe-name refusal
precedence, lazy literal reads, transient object recovery and missing directories.
Output metric: 285 exact exit/stdout/stderr comparisons from 12 unchanged golden
files through ordinary pytest's `test_frozen_cli_output`. Only explicit temporary
path and revision placeholders are substituted; no baseline or second source exists.
Adoption requires main-compatible regressions, zero golden mismatches and bare
`just check` passing. No speedup, timing, large-ledger throughput or agent metric measured.

Unified literal comparison merge (2026-12-14, ogy-sr4b and ogy-dqfo): **untested as an agent eval**.
Primary deterministic metric: comparison/protection/traversal regression failures,
zero in the 194-case focused run. One comparison keeps signed-zero rewrites refused
in both directions, NaN reflexive, and the traversal depth cases passing. Both
branches' metric records remain. Adoption also requires bare `just check` exit 0.
The ogy-uy2y probe remains blocked in all four NaN/infinity and inline/explicit
combinations: R1 from nonfinite prescription fingerprinting. It requires more than
the merged comparison and is left untouched. No agent comparison or capture metric
measured; full gate results are reported at handoff.

Projected state identity (2026-12-14, ogy-sr4b round-2 correction): **untested as an agent eval**.
Primary deterministic metric: replay acceptance failures, six before and zero after
repair; three controls already pass. All 1,366 v3 tests pass, retaining earlier
collision, linearity, sibling, 32/33-depth and exact readiness-list cases.
The restored ancestor now reports reserved identity reuse and exits 3 in both CLI
modes. A NaN inline choice is projected once instead of branching to the depth limit;
both infinities remain single projections. Signed-zero prescriptions produce an
unresolved binding and R2 in either answer order. Empty or omitted candidate effects
reject stale inspection exactly as an explicit assignment of the base value does.
Self-selecting creations at depths 1/32 also pass in unanswered, inline and history
modes: two companion cases exposed replay against the post-creation state on an
intermediate implementation and now pass against the preceding step's input/output.
One traversal and one structural state comparison replace the two check passes,
ancestor effect matching and inspection-only empty filtering. Adoption requires zero
failures and green bare repository and KB gates. See [acceptance](P3-readiness/README.md#projected-state-identity).
No model comparison, agent arms, blinding or capture-quality metric measured.

Equivalent projections across answer origins (2026-12-14, ogy-sr4b review correction): **untested as an agent eval**.
Primary deterministic metric: review acceptance failures, 14 before and zero
after repair; eleven selected controls already passed. The focused suite passes
106 cases. Inline chain depths 2/4/8/10 shrink from 3/15/255/1,023 projections to
2/4/8/10; history chains also take exactly one projection per level. Self-selection
at depth 32 changes from a false exit 3 to exit 0; ordinary depth 33 stays exit 3.
Independent sibling bounds at 1/2/4 choices cover inline and explicit history.
Sonnet C is real: a label-only edit replays a superseded creation and falsely
reports R1, in either history order; both cases now pass. Inspection bindings use
the checker's projection selection and refuse ambiguous candidate/reviewed effects.
Adoption requires zero failures, those bounds and the fixed six-line disclosure,
plus green bare repository and KB gates. See [acceptance](P3-readiness/README.md#equivalent-projections-across-answer-origins).
No model comparison, agent arms, blinding or capture-quality metric measured.

Nested candidate identity collision (2026-12-14, ogy-sr4b): **untested as an agent eval**.
Primary deterministic metric: acceptance failures, nine with the old traversal,
zero after repair; two fresh-id controls already passed. Adoption requires zero,
unchanged fixture exits and six-line readiness disclosure, and green repository
and KB gates. Eleven cases cover both answer orders, labels, fresh ids, a changed
candidate exactly matching a surviving prescription, and independent siblings.
For 1/2/4 independent edited choices the bound is 9/17/33 checker observations,
counting each projected snapshot twice plus the root: linear projection steps.
All sixteen plain/readiness exits across six frozen fixture roots are unchanged.
See [acceptance](P3-readiness/README.md#candidate-and-prescription-origins).
No agent arms, blinding, scorers or capture-quality metric measured.
Validation: bare `just check` exits 0 (2,692 Python tests, 38 shell scenarios);
`just install` and `just ogy check` exit 0. Acceptance failures: zero.

Two v3 cut-downs, FIX-FIRST repair (2026-12-14, ogy-dqfo): **untested as an agent eval**.
The bare pre-fix gate reproduced five failures among 2,634 tests, including both
Astra repros and nested signed-zero comparison. The repair restores canonical
comparison, prescription fingerprints and fixed base answers; removes redundant
fault dispatch and projected scans; and keeps the authority model removed.
Regression coverage runs through bare `just check`; no agent metric measured.
See the [review repair and comparison audit](P3-two-cuts/README.md#fix-first-review-repair).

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
Acceptance record: [P3-six-strikes](P3-six-strikes/README.md).
Primary deterministic metric: acceptance failures (adopt only at zero with both gates green).
Six former readiness-blocker scenarios disclose unbuilt checks; independent C10a
approval still blocks. Cached and uncached reordered patches share that behavior.
T1 loses 45 C1c observations and retains 14 call/timing findings, 32 reason/data
findings and five choice hints. Built surface: 14 claim checks and three hints.
No agent comparison, scorer agreement or capture-quality metric measured.
Validation: both gates pass; 2,663 Python cases pass, acceptance failures zero.
Six readiness cases failed before implementation. No agent metric measured.


Durable v3 id reservations (2026-12-13, ogy-sr30): **untested as an agent eval**.
Deterministic regressions cover three normalized identity pairs at HEAD,
an explicit recreation commit and the working copy, while the earlier removal
commit stays free of R1 findings. Two area ledgers and entries share one
historical regular-file batch. Five malformed-ledger cases run against both
working and committed snapshots; an absent ledger leaves reservations empty.
A `term/removed.yml` regression failed before narrowing ledger detection to
preserve canonical v3 entry paths.
No agent metric measured; design-v3 event history has no adapter and is excluded.

Review round 2 (ogy-sr30): **untested as an agent eval**. The deep-ledger
false refusal failed before the fix; depth regressions now assert no load
errors or R1 findings for working-copy and HEAD snapshots. Cross-area entry
reuse is explicitly permitted by v1's address comparison and refused by v3's
base-wide reservation check (R1) and batch protection (R3).
Pet-shop HEAD call counts with zero/one/two ledgers are exactly 12/13/13:
6 fixed calls plus maximum repository-relative file path components, independent
of ledger count at the same depth. No model comparison or agent metric measured.

Review round 1 (ogy-sr30): **untested as an agent eval**. Deterministic measures:
11 qualified-part cases, four nonregular/undecodable ledger cases and three
home-depth cases each exercise working-copy and HEAD snapshots. The part cases
also inspect option projections; a removed step reserves its nested outcome.
Both review repros and the symlink/directory gaps were observed failing first.
The existing pet-shop HEAD regression still asserts at most 12 Git calls.
No agent metric measured.

Regular historical reads (2026-12-13, ogy-fwke): **untested as an agent eval**.
Deterministic measures: 233 CLI exit/stdout/stderr comparisons against exported
origin/main sources are identical across T1, all v3 fixture directories (working
copy and committed HEAD), and seven working-copy gap-decision overlays.
T1 retains 45 C1c, 14 C4a, 17 C4b, 12 C5d, 2 C5f, 1 C6a and 5 C8a.
Real Git regressions retain R1/exit 3 and existing wording for entry/base
symlinks and gitlinks and directory obstructions; both regular modes load.
Historical snapshots now use one shelf batch with path and ancestor validation.
Pet-shop `check --rev HEAD`: 12 Git calls (main: 5; per-file accessor: 60),
bounded by `tests/test_v3_git_reader.py` using the hook tests' `RealRepo.try_run`
counter. Four existing setup calls plus shelf's commit resolution, root listing,
five ancestor-tree batches and one blob batch account for all 12. The unsafe-name
regression covers backslash, newline and segments over 255 bytes at HEAD.
No timing benchmark or agent metric measured.

Hook-bound index adoption (2026-12-13, ogy-ujtl): **untested as an agent eval**.
Deterministic measures: six real Git wiring scenarios cover default, relative
alternate and non-UTF-8 index filenames, each with and without a chdir. A deliberate
capture-time rebind fails both alternate-index chdir cases. The shared handle
passes all six; alternate-index runs leave default-index bytes unchanged.
Review round 1 restores the two-command unchanged-commit default-index bound by
combining Git path queries. Twelve malformed-cache cases check valid and broken
staged contents; two injected Git failures prove propagation from selection and
capture. Seven targeted regressions failed before the fixes. The shelf binds
the one shared handle, using Git's resolved default path. Frozen T1 retains 45 C1c, 14 C4a, 17 C4b, 12 C5d,
2 C5f, 1 C6a and 5 C8a. No agent metric measured.

Explicit v3 repository selection (2026-12-13, ogy-ciho): **untested as an agent eval**.
Deterministic measures: zero byte or exit-code differences for plain check and
each available flow's readiness claim across T1, all v3 fixture directories and
all seven gap-decision overlays;
invalid fixtures also retain their exact refusal output. Repository selection
scenarios cover all three commands, both flag positions and working/historical
reads, unrelated cwd, nested repositories, resolved repository symlinks, checkout
symlink isolation, committed symlink refusal, invalid paths and strict parsing.
T1 retains 45 C1c, 14 C4a, 17 C4b, 12 C5d, 2 C5f, 1 C6a and 5 C8a.
No agent metric measured; no model comparison ran.

Round 1 (ogy-ciho): 84 byte/exit comparisons against origin/main remain identical
across 42 check/readiness invocations, including all seven overlays. T1 retains
the seven counts above. Deterministic regressions add working snapshot containment,
preview input containment, 16 no-`--repo` invocation comparisons and bare repository
refusal. Cwd-discovered snapshots inside the repository receive the same working
symlink containment; standalone outside snapshots keep their prior behavior.
Untested as an agent eval; no agent metric changed.

Round 2 (ogy-ciho): 84 direct origin/main byte/exit comparisons remain identical;
all seven T1 counts remain unchanged. Twelve odd-tree scenarios compare selected
paths against main's rglob rules and command exits/output against its frozen read
rules. YAML-named directories refuse, skipped external links pass, and external
YAML refuses. All 81 CLI scenarios pass. Untested as an agent eval; no agent metric
changed.

Typed commit and checkout path lookups (2026-12-13, ogy-cdhf): **untested as an agent eval**.
Round 1: four reproduced failures corrected; six sibling-path cases preserve
main's normalization; real Git detached HEAD covers gate, commit and push hooks.
Moved-citation and tracker failures retain readable command/exit/diagnostic text.
Validation: 69 targeted cases and 2,945 Python cases pass; the direct T1 count
probe retains all seven counts below. No agent metric changed.
Deterministic measures: twelve commit characterization cases, including four
failed-command regressions seen red before implementation; fifteen checkout-path
cases cover four boundaries, missing files, stdin and historical-tree isolation.
Commit-boundary regressions cover option-like revision validation and the hook's
no-base fallback for malformed remote input.
The latter retain existing refusal messages and exit codes; lookup infrastructure
errors propagate as Git errors rather than absent-ref fallbacks. Frozen T1 retains
45 C1c, 14 C4a, 17 C4b, 12 C5d, 2 C5f, 1 C6a and 5 C8a.
No agent metric measured; no model comparison ran.

Canonical YAML adoption (2026-12-13, ogy-pf6w, ogy-rumi): **untested as an agent eval**.
Deterministic adoption requires bare `just check` exit 0, unchanged frozen bytes,
and zero plain/readiness output or exit-code differences against `origin/main`.
Measured: 83 exact fixture writes migrated; zero differences in 37 CLI cases
across T1, all three v3 fixtures and all seven gap-decision overlays (each live
flow selected for readiness). No fixture load-error text changes. T1 retains
45 C1c, 14 C4a, 17 C4b, 12 C5d, 2 C5f, 1 C6a and 5 C8a.
Eight entry/base wiring scenarios cover paths for non-text keys, recursive aliases,
dates and binary values; the AST guard includes a planted repository violation.
No agent metric measured; no model comparison ran.

Long source paths (2026-12-13, ogy-t6it, ogy-rkai): **untested as an agent eval**.
Deterministic measures: two regressions fail on git-porcelain 0.32.1 and pass on 0.32.2;
both inspect a 302-byte source path composed of segments of at most 48 bytes.
The real Git lane runs on Linux and verifies immutable content and a missing
anchor after checkout deletion. Direct frozen T1 verification retains 45 C1c,
14 C4a, 17 C4b, 12 C5d, 2 C5f, 1 C6a and 5 C8a.
macOS is unmeasured. No agent metric measured.

Git lock parent creation (2026-12-13, ogy-yxi0): **untested as an agent eval**.
Deterministic regressions: three failures before correction, zero after;
validation-bypassed writes, removal and reads create no dangling gitdir target
and report an invalid repository. Direct frozen T1 verification remains
45 C1c, 14 C4a, 17 C4b, 12 C5d, 2 C5f, 1 C6a and 5 C8a.
No agent metric measured.

Historical snapshot directory modes (2026-12-13, ogy-uxh9): **untested as an agent eval**.
Deterministic regression failures: four before correction, zero after. Real Git
scenarios cover entries-directory and ancestor symlinks/gitlinks, with path, mode,
requested revision, commit SHA, registered context and exit 3 assertions.
Adoption requires bare `just check` exit 0. T1 retains 45 C1c, 14 C4a, 17 C4b,
12 C5d, 2 C5f, 1 C6a and 5 C8a. No agent metric was measured.

Outside-scope diagnostic context (2026-12-13, ogy-q8iz): **untested as an agent eval**.
Deterministic measures: outside C6b metadata regression seen red before correction;
40 CLI cases with zero exit-code or non-outside-line changes. The 57 changed outside
occurrences form 10 distinct pairs, [all listed](T1-capture/sol/v3-outside-context.md).
Frozen T1 remains 45 C1c, 14 C4a, 17 C4b, 12 C5d, 2 C5f, 1 C6a and 5 C8a.
Adoption requires bare `just check` exit 0. No agent metric measured.

Shared v3 graph algorithms (2026-12-13, ogy-lhq1): **untested as an agent eval**.
Deterministic measures: 66,067 exhaustive directed graphs up to four vertices,
every generated witness edge valid, and entry-order permutations preserving
ungrounded fact and reason cycles. All 41 fixture/T1 CLI output and exit-code
comparisons match starting HEAD (`915d9d0`); local main has no v3 package.
The seven requested T1 finding counts are unchanged. No agent metric changed.

Test repository isolation (2026-12-13, ogy-ji3o): **untested as an agent eval**.
Deterministic regression tests measure config isolation, hook execution and bounded
discovery; the AST guard prevents direct Git initialization outside the shared helper.
All 25 former initialization sites are replaced. No agent metric changed.

Duplicate identity rejection (2026-12-13, ogy-5deg): **untested as an agent eval**.
The four construction/replacement subject collision scenarios failed before the fix.
Regression coverage also exercises loaded and option-produced duplicates, both answer
orders including inactive answers, previews and reuse of local IDs across flows.
Deterministic compatibility: zero stdout or exit-status differences across all 10
fixture plain/readiness commands against `origin/main` 92760ad4. T1 counts remain
45 C1c, 14 C4a, 17 C4b, 12 C5d, 2 C5f, 1 C6a and 5 C8a; no duplicates found there.
These checks measure rejection and compatibility, not agent capture quality.

Immutable Git inspection (2026-12-13, ogy-az1i): **untested as an agent eval**.
Deterministic metrics: zero revision replacement leaks, forbidden source reads or
Git access outside the adapter; zero differences in stdout or exit status for
18 plain/readiness commands on T1 and every v3 fixture against exported
`origin/main` 891e7e4f. Review regressions for discovery from inside `.git` and
256-byte repository-relative YAML paths both failed before correction and pass
afterward with real Git in pytest temporary directories. Discovery retains main's
`rev-parse --show-toplevel` semantics. The shelf path guard's 255-byte total limit
stays at source observations; it does not apply to snapshot entry reads.
Real Git tests preserve main's behavior: commit, tree and blob replacements are
ignored, and symlink-mode entries are refused. Frozen T1
counts remain 45 C1c, 14 C4a, 17 C4b, 12 C5d, 2 C5f, 1 C6a, 5 C8a.
Adoption requires bare `just check` exit 0. No agent runs measured.

Schema-declared reference classification (2026-12-13, ogy-nsps): **untested as an agent eval**.
Deterministic metric: reference traversal and formatting regression failures
(required zero). Every declared reference has a fixture witness; a planted new
field without a witness and a raw unclassified reference are rejected. Formatting
timer, read and write paths independently or together preserves data findings
with and without a writer; the initial two formatting cases failed before the fix.
Frozen T1 counts are unchanged: 45 C1c, 14 C4a, 17 C4b, 12 C5d, 2 C5f, 1 C6a,
5 C8a. Plain check and readiness for all seven T1 flows have byte-identical stdout
and matching exit status against exported `origin/main` bc2886f5. Adoption requires
bare `just check` exit 0. No agent runs or capture-quality measurements performed.

Diagnostic context at construction (2026-12-13, ogy-a0md): **untested as an agent eval**.
Deterministic metric: missing snapshot context is rejected at construction
(the regression first failed against the default worktree context). Every
registered variant must render category, party, action and revision, including
failed revision resolution; every code used in v3 must have a policy. Load,
readiness, recursion and projection failures exercise the same contract.
Frozen T1 measured unchanged: 45 C1c, 14 C4a, 17 C4b, 12 C5d, 2 C5f, 1 C6a,
5 C8a. Finding text and formatting are unchanged. Adoption requires bare
`just check` exit 0. No capture or agent metric measured.

Git discovery review correction (2026-12-13, ogy-saye / ogy-7a6p): **untested as an agent eval**.
Deterministic regression metric: 21 failures before correction, zero afterward.
Ordinary and linked checkout roots stay unchanged from subdirectories; stray
lock-only metadata is rejected and dangling pointers create no directory.
Direct frozen T1 verification: 45 C1c, 14 C4a, 17 C4b, 12 C5d, 2 C5f, 1 C6a,
5 C8a. Adoption requires bare `just check` exit 0. No agent metric measured.

Shelf inspection path adoption (2026-12-13, ogy-saye): **untested as an agent eval**.
Adoption requires `just check` exit 0, ordinary Git configuration and workflow
blobs remaining inspectable through shelf's guard, and metadata aliases,
absolute paths and ogy's excluded credential paths refused before blob reads.
Frozen T1 must retain 45 C1c, 14 C4a, 17 C4b, 12 C5d, 2 C5f, 1 C6a and 5 C8a.
No agent, capture or exploration metric measured.

Watchdog follow-up: **untested as an agent eval**. Init and board routes must work
without Git even beneath unrelated ancestor metadata; each checkout must own its
locks, review rounds and scratch copies. The six reported failing cases and two
init regression cases pass with shelf's checkout-local probe. Direct frozen T1
verification gives 45 C1c, 14 C4a, 17 C4b, 12 C5d, 2 C5f, 1 C6a and 5 C8a.
Validation: after `just install`, bare `just check` exits 0 with 2,524 Python cases
and 38 shell scenarios passing. The host's `/tmp/.git` was left untouched.

Projection cache float correction (2026-12-13, ogy-kq1l follow-up): **untested as an agent eval**.
Deterministic acceptance requires cached/fresh evidence agreement for signed zero
and float/integer changes; stable nonfinite cache reuse must preserve unknown input
bindings and stale evidence, while restoring finite inputs restores evidence freshness.
Two failures reproduced before correction across five parameter cases.
Adoption requires zero regression failures, `just check` exit 0 and frozen T1 counts
45 C1c, 14 C4a, 17 C4b, 12 C5d, 2 C5f, 1 C6a and 5 C8a.
No agent, capture or exploration metric measured.
Focused validation: zero failures across 230 cases; all seven frozen T1 counts match.

Projection cache order correction (2026-12-13, ogy-kq1l follow-up): **untested as an agent eval**.
Deterministic guard: zero cached/fresh projection mismatches across twelve nested
mapping reorderings, identical cached/fresh readiness findings, and V1a blocking
after an answered patch's field order changes. Both new regressions were seen red
before the fix and green afterward. Frozen T1 must retain 45 C1c, 14 C4a, 17 C4b,
12 C5d, 2 C5f, 1 C6a and 5 C8a; `just check` must exit 0.
No agent, capture or exploration metric measured.
Validation: zero test failures across 2,508 Python cases; frozen T1 counts match the required values.

Effective answer projection (2026-12-13, ogy-kq1l): **untested as an agent eval**.
Deterministic acceptance requires identical assignment, grant-use and effective-edge
targets for empty history, replacement and partial supersession; exactly one builder
call for repeated reads of a snapshot; and candidate-only defects remaining visible.
Variable-key reads through generic record APIs must never expose decision fields.
Follow-up acceptance also rejects edits through typed decision views, freezes nested
effect collections, detaches metadata and prescription exports, and preserves approval
consistency after caching. Fresh candidate snapshots must build their own view.
Frozen T1 finding counts remain 45 C1c, 14 C4a, 17 C4b, 12 C5d, 2 C5f, 1 C6a and 5 C8a.
Adoption also requires `just check` exit 0, plain T1 exit 0 and readiness exit 1.
No capture, exploration or owner-load metric measured.
Initial validation: zero deterministic acceptance failures; `just check` exits 0 with
2,503 Python cases and 38 shell scenarios passing. T1 plain exits 0; readiness exits 1.
Follow-up: zero failures across the 141-case focused run, including three new regression
cases; frozen T1 finding counts remain unchanged. No agent metric measured.

Independent readiness closure (2026-12-13, ogy-3cqi): **untested as an agent eval**.
Deterministic acceptance failures: zero across 36 generated closure comparisons,
two mutation checks and the existing 30-case granting table. Both deliberately broken
results are detected: removing a nested grant edge and returning no findings.
The oracle enumerates expected identities from entries without calling the checker
or its closure helpers; CLI scope and status are checked too. Unanswered/rejected
variants now assert which added findings belong inside and outside the closure.
Adoption requires `just check` exit 0. T1 retains 45 C1c, 14 C4a, 17 C4b, 12 C5d,
2 C5f, 1 C6a and 5 C8a. No capture, exploration or owner-load metric measured.
Validation: `just check` exits 0 with 2,494 Python cases and 38 shell scenarios passing.

Exact tracker flags (2026-12-13, ogy-fi13): **untested as an agent eval**.
Deterministic acceptance failures must be zero: prefix refusal, exact apply parsing,
help without tracker access, and an AST guard over all command trees
(`tests/test_ogy_beads.py`). Three regressions reproduced red before the fix;
five synthetic violations test the guard itself. All ten focused checks pass, including
the traversal of shared helpers and their subparsers. Adoption also requires `just check`
exit 0. No capture, exploration or owner-load metric was measured.

Historical snapshot file modes (2026-12-13, ogy-ovtp): **untested as an agent eval**.
Deterministic regression failures: eight before the fix, zero after; all 66 snapshot
cases pass. Real Git coverage includes symlink/gitlink entry and base paths, both regular
modes, refusal before YAML decoding, and revision/SHA in R1 output from check and show.
Adoption requires `just check` exit 0. Frozen T1 counts are unchanged: 45 C1c, 14 C4a,
17 C4b, 12 C5d, 2 C5f, 1 C6a and 5 C8a. No agent metric was measured.

Slice 12 security corrections (2026-12-13, ogy-1w4a/ogy-kq1l): **untested as an agent eval**.
Primary metric: deterministic regression failures, required zero with `just check`
exit 0 and unchanged T1 counts (14 C5d/C5f, 32 C4/C6, 45 C1c, five C8a).
Five failing regression cases reproduced the review findings before correction;
`tests/test_v3_protection.py` and `tests/test_v3_model.py` cover the corrections.
No capture, exploration or owner-load metric was measured.
Corrected gate: zero failures across 2,339 Python cases and 38 shell scenarios;
`just check` exited 0. T1 retained exactly 14 C5d/C5f, 32 C4/C6, 45 C1c and five C8a.

Phase 3 R3 protected meaning (2026-12-13, ogy-1w4a, slice 12): **untested as an agent eval**.
Primary metric: deterministic regression failures; required zero with `just check`
exit 0 and frozen T1 counts 14 C5d/C5f, 32 C4/C6 unchanged. Acceptance scenarios live
in `tests/test_v3_protection.py`; the initial gate failed on the absent implementation.
No capture, exploration or owner-load metric changed. The full gate passed 2,319 Python
cases and 38 shell scenarios before final review added a multi-option finding-identity
regression. T1 remains 14 C5d/C5f, 32 C4/C6, 45 C1c and five C8a; no count changed.
Final corrected gate: zero failures across 2,320 Python cases (47 R3 cases) and 38 shell
scenarios; `just check` exited 0. This is deterministic validation, not an agent eval.

Slice 11 review corrections (2026-12-13, ogy-9ncx): **untested as an agent eval**.
Primary metric: deterministic regression failures, required zero plus `just check` exit 0.
Initial gate: ten new regressions failed before correction. Tests cover omitted,
empty and partial inspection, preview-only eligibility, a wholly superseded repeated
answer and evidence recorded with main's prescription ordering. T1 remains
14 C5d/C5f, 32 C4/C6, 45 C1c and five C8a. No agent metric changed.
The corrected gate passed all behavioral regressions; its finding-site declaration
failure was corrected with the required explicit variant lookup.
Final `just check` exited 0: 2,273 Python cases and 38 shell scenarios passed.

Phase 3 R2 stale inspection (2026-12-13, ogy-9ncx, slice 11): **untested as an agent eval**.
Primary metric: deterministic acceptance failures, required zero with `just check` exit 0
and frozen T1 counts unchanged (14 C5d/C5f, 32 C4/C6). Initial gate failed on the
missing inspection module; acceptance is in `tests/test_v3_inspections.py`.
First complete gate: zero failures across 29 inspection cases. `just install`
and `just check` exited 0: 2,261 Python tests and 38 shell scenarios passed. The expanded
30-case suite adds effective no-effect option bindings; adoption requires the final gate green. The intervening
marker-classification guard failure was corrected in `values.py`, preserving one owner.
T1 stays at 14 C5d/C5f, 32 C4/C6, 45 C1c and five C8a; no count changed.
No agent capture, exploration or owner-load metric was measured.

Slice 10 effective identity projection correction (2026-12-13, ogy-xjmg): **untested as an agent eval**.
Primary metric: deterministic regression failures, required zero plus `just check` exit 0.
Two superseded-create cases reproduced red; four effective/unanswered controls already passed.
All 141 focused transaction, assignment and choice cases passed after correction.
Frozen T1 retains 14 C5d/C5f, 32 C4/C6, 45 C1c and five C8a.
No agent capture, exploration or owner-load metric was measured.

Slice 10 review corrections (2026-12-13, ogy-xjmg): **untested as an agent eval**.
Primary metric: deterministic regression failures, required zero plus `just check` green.
Six cases reproduced reservation bypass, area disagreement or record-fill crashes before
correction. Coverage includes case/Unicode reservations and every patch field with fills
and unknowns. The area sentinel is admitted consistently by loading and preview through
one schema rule (proposed, slice 10). No agent capture or exploration metric changed.
Final `just check` exited 0: 2,226 Python cases and 38 shell scenarios passed.
T1 retains 14 C5d/C5f, 32 C4/C6, 45 C1c and five C8a findings.

Phase 3 R1 transaction integrity (2026-12-13, ogy-xjmg, slice 10): **untested as an agent eval**.
Primary metric: deterministic regression failures, required zero plus `just check` green.
Atomicity measures both unchanged in-memory input and byte-identical shop files after a
middle-member failure. T1 must retain 14 C5d/C5f and 32 C4/C6 findings; no agent capture,
owner-load or exploration metric was measured. See `tests/test_v3_transactions.py`.
Focused acceptance: 37 passed; T1 counts remain 14 C5d/C5f, 32 C4/C6, 45 C1c
and five C8a hints. The first full gate identified lint and test annotation failures,
now corrected; its test stage passed 2,196 cases. Final `just check` exited 0 with
2,199 Python tests and 38 shell scenarios passing. No agent metric changed.

Slice 9 whole-sets fill correction (2026-12-13, ogy-z5gn): **untested as an agent eval**.
Primary metric: deterministic regression failures, required zero plus `just check`
exit 0. Three new cases failed before correction; all 32 choice cases now pass.
T1 retains 14 C5d/C5f, 32 C4/C6, 45 C1c and five C8a. No capture metric changed.
The first full gate found a test-data type annotation error, now corrected.

Slice 9 review corrections (2026-12-13, ogy-z5gn): **untested as an agent eval**.
Primary metric: deterministic regression failures, required zero plus `just check`
green and unchanged T1 blocking/hint counts. Reproduced C5c, C10a and V1a failures
and the filled-runner R1 refusal before fixing the common knownness classification.
The guard detects a deliberately planted sentinel-only check. Schema coverage
includes every declared nonidentity patch field. No agent metric changed.
T1 CLI probe: 14 C5d/C5f, 32 C4/C6, 45 C1c and five C8a hints, unchanged.
Full Python gate: 2,158 passed. Gate lint found an import-order error; corrected.

Phase 3 coverage and choice hints (2026-12-13, ogy-z5gn, slice 9): **untested as an agent eval**.
Primary metric: deterministic acceptance failures, required zero with `just check` green.
Initial regression run: 17 of 22 cases failed. Acceptance covers named effective deferrals,
pending/unchosen exclusions, typed duplicate content, single-option fill-in exemption,
independent pair identities, projection differences and nonblocking check/readiness.
Frozen T1 has five new C8a single-option hints, no C7a hints and unchanged blocking
counts: 14 C5d/C5f, 32 C4/C6, 45 C1c (96 findings including hints).
No agent comparison, grant behavior or capture-quality metric was measured.
Focused acceptance and parser/effective-view guards: 133 passed, including 26 choice
scenarios. The first gate passed 2,113 tests; its sole failure was spelling lint for
the new type, corrected to `FillValue`. `just install` exits 0.
The second gate's redundant import alias was removed. Final `just check`: exit 0,
2,117 Python scenarios and 38 shell scenarios passing. Deterministic acceptance
failures: zero. The T1 CLI probe exits 1 for its existing 91 blocking findings;
the five added hints change neither blocking counts nor readiness semantics.

Slice 8 review corrections (2026-12-13, ogy-pl2c): **untested as an agent eval**.
Primary metric: deterministic acceptance failures, required zero with `just check` green.
Four regression cases failed before correction; all 35 focused cases now pass.
Combining-mark boundaries, replacement-word projection identity and per-route access
checks are covered, along with independent duplicate-owner and route identities.
Frozen T1 retains 14 C5d/C5f, 32 C4/C6 and 45 C1c (91 total).
The first gate's two fixture type errors were corrected; its tests passed.
The corrected `just check` exits 0 (2,091 Python scenarios, 38 shell scenarios).
Deterministic acceptance failures: zero.
No agent comparison or capture-quality metric changed.

Phase 3 definition and route hints (2026-12-13, ogy-pl2c, slice 8): **untested as an agent eval**.
Primary metric: deterministic acceptance failures, required zero, with `just check` green.
Eleven of the initial seventeen scenarios failed before implementation. The final 25-case
suite covers positive and negative definition/route hints, Unicode and boundary matching,
allowed synonyms, typed sentinel exclusion, effective content and option projection.
Each hint family is exercised through save/load, plain check and scoped readiness;
the registry test checks every variant's nonblocking declaration. Frozen T1 remains
91 findings: 14 C5d/C5f, 32 C4/C6 and 45 C1c. No count changed.
The initial full gate identified one type and two string-lint errors, now corrected;
the broadened fact-owner fixture now supplies its reason to isolate hint severity.
All 25 focused cases pass. `just install` and `just check` exit 0, with 2,081 Python
scenarios and 38 shell scenarios passing in the full gate. Acceptance failures: zero.
No agent comparison or capture metric changed.

Slice 7 repeated selection and containment notice (2026-12-13, ogy-zq78): **untested as an agent eval**.
Primary deterministic metric: acceptance failures, required zero, with `just check` green.
All nine new regression cases initially failed (eight repeated selections and one result
scope notice); all 2,056 Python scenarios now pass and `just check` exits 0.
Frozen T1 retains 14 C5d/C5f, 32 C4/C6
and 45 C1c. No agent comparison or capture-quality metric changed.

Slice 7 security review corrections (2026-12-13, ogy-zq78): **untested as an agent eval**.
Primary deterministic metric: acceptance failures, required zero. New regressions initially
produced 50 failures; all 220 execution scenarios now pass, covering destination collisions,
runner blob identity, argument combinations, independent monotonic deadlines, missing runner
validation and descendant cleanup. Adoption also requires `just check` green and frozen T1
unchanged (14 C5d/C5f, 32 C4/C6, 45 C1c). T1 retains those counts with no V1 findings;
all 2,048 Python scenarios pass after correcting two existing reference-test contracts to
name runners. Final adoption requires `just check` exit 0 at handoff.
No agent comparison, scoring or capture-quality metric changed.

Phase 3 V1b selected execution (2026-12-13, ogy-zq78, slice 7): **untested as an agent eval**.
Primary deterministic metric: acceptance failures (required zero), plus `just check` green
and unchanged frozen T1 counts (14 C5d/C5f, 32 C4/C6, 45 C1c). The execution scenarios
cover bound pass/fail/unavailable/not-run, trusted revision execution, minimal environment,
temporary writes, unsafe-tree refusals and no launch in plain check/readiness/help.
Initial collection failed because execution was absent. All 41 execution scenarios pass;
`just install` and `just check` exit 0 (1,869 Python scenarios). T1 retains all stated counts,
with no V1 additions. No agent comparison, blind scoring or capture-quality metric changed.

Slice 6 review corrections (2026-12-13, ogy-olcg): **untested as an agent eval**.
Primary deterministic metric: zero regression failures, with `just check` green required for
adoption. The initial reproductions and raw-choice access guard failed five scenarios; after
correction, all 584 v3 scenarios pass (58 evidence scenarios). T1 remains exactly 14 C5d/C5f,
32 C4/C6 and 45 C1c, with no V1a additions. Decision evidence now observes effective prescriptions,
incomplete inputs cannot certify themselves, and blank bindings are shape findings. `just check`
exits 0. No agent
comparison, blind scoring or capture-quality metric changed.

Phase 3 V1a evidence freshness (2026-12-13, ogy-olcg, slice 6): **untested as an agent eval**.
Primary metric: deterministic acceptance failures, required zero; adoption also requires
`just check` green and unchanged frozen T1 counts (14 C5d/C5f, 32 C4/C6).
The 48 scenarios in `tests/test_v3_evidence.py` pass, covering four independent bindings,
five→three expiry, missing and unknown content, typed comparisons, option projections,
occurrence identities, immutable snapshot wiring and nonexecution. Initial collection failed
for the absent evidence implementation. No agent comparison, scoring or capture metric changed.
Disabling V1a in memory yields 45 failures of 48 cases. Frozen T1 retains exactly
14 C5d/C5f, 32 C4/C6 and 45 C1c findings, with no new evidence findings.

Slice 5 schema-typed unknown regression (2026-12-13, ogy-iyeb): **untested as an agent eval**.
Primary metric: deterministic regression failures, required zero, plus `just check` green and
unchanged T1 counts (14 C5d/C5f, 32 C4/C6, 45 C1c). Three new cases failed before the fix:
literal `unknown` prose in `says` and `label`, and raw sentinel comparisons outside the parser.
The focused v3 suite passes 526 scenarios, covering all schema text fields and typed holes;
existing reason and parameter scenarios retain their unresolved findings. No agent comparison,
capture-quality or scoring metric was measured.

Phase 3 C10a approved meaning (2026-12-13, ogy-iyeb, slice 5): **untested as an agent eval**.
Primary deterministic metric: acceptance failures (required zero), plus `just check` green.
`tests/test_v3_approvals.py` measures explicit missing approval, changed approved meaning,
effective shop five versus pending three, surviving sparse prescriptions, typed literals,
entry-root occurrence paths and option projection differences. The frozen T1 probe must retain
14 C5d/C5f, 32 C4/C6 and 45 C1c findings, with no new C10a on unclaimed drafts;
the probe retains exactly those counts. Disabling C10a in memory made 14 of 20 scenarios fail.
No agent comparison, scoring or capture-quality metric changed. Durable authority remains unmeasured.

Slice 5 review (ogy-oh0h, ogy-oxop): **untested as an agent eval**. Deterministic coverage adds
five reproduced approval failures, a superseded-pick claim, recursive literal-type comparisons,
reserved option ids, unresolved-reference isolation and null/prose round trips. Acceptance remains
zero regression failures, `just check` green and T1 retaining 14 C5d/C5f, 32 C4/C6 and 45 C1c.
No capture-quality metric or model comparison was measured.

Stable v3 finding identities (2026-12-13, ogy-nmch): **untested as an agent eval**.
Primary deterministic metric: acceptance failures (required zero); adoption also requires
`just check` green. Identity regressions and emitter registration are measured by
`tests/test_v3_findings.py`; loaded/projected duplicate rejection and independent local ids
by `tests/test_v3_snapshot.py`. Frozen T1 retains 91 findings and 91 unique keys: 14 C5d/C5f,
32 C4/C6 and 45 C1c. No counts increased and no hidden collision needs enumeration.
No model comparison, scoring or capture-quality metric was measured.
Review follow-up measures zero failures for reviewed-outcome deltas and readiness,
loaded/projected duplicate chosen options, complete nested reference paths and constructor
aliases. T1's required counts remain 14 C5d/C5f, 32 C4/C6 and 45 C1c; **untested as an agent eval**.

Phase 3 C9d conflicting assignments (2026-12-13, ogy-vsf9, slice 4): **untested as an agent eval**.
Primary deterministic metric: acceptance failures (required zero), plus `just check` green.
`tests/test_v3_assignments.py` measures equal versus incompatible sparse prescriptions, bounded
explicit supersession, pending shop three versus effective five, and option projection identity.
Frozen T1 must retain 91 findings: 14 call, 32 reason/data and 45 observation findings, with no C9d.
No model comparison, agent scoring or capture-quality metric changed. Durable approval and
activation are unmeasured and remain outside this slice.
Review regression metric: zero acceptance failures for superseded-reference readiness and
two-/three-member supersession cycles, including reversed input order. These are deterministic
checks only; the change remains untested as an agent eval.
Replay C requires zero failures for answered candidate-option isolation and unanswered option
reach, measured through closure paths and CLI readiness in `tests/test_v3_assignments.py`.
Frozen T1 adoption counts remain 14 C5d/C5f, 32 C4/C6 and 45 C1c; no agent metric was measured.

Phase 3 C1c observations (2026-12-13, ogy-kmhq, slice 3): **untested as an agent eval**.
Primary deterministic metric: acceptance failures (required zero); adoption requires `just check`
green. Frozen T1 changes from 46 to 91 findings: 45 new C1c unknown source revisions, with all
14 call and 32 reason/data identities unchanged. The 45 source identities are enumerated in the
[probe](T1-capture/sol/v3-observations.md). Deterministic source scenarios were seen red first;
they separate observation from structural readiness, inspect committed blobs and shelf anchors,
reject non-files, and preserve option-parent differences. No model comparison, agent scoring or
capture-quality metric was measured.
Review regressions remain untested as an agent eval: five scenarios reproduced replacement-ref
leakage and rejection of `.github/` and `.gitignore` sources. Deterministic acceptance additionally
requires original commit/tree/blob content for observations and `--rev`, with no global environment
mutation. T1 must retain its 46 existing identities and 45 C1c findings; no agent metric changed.

Slice 2 replay D (2026-12-13, ogy-3eqp): **untested as an agent eval**.
Deterministic acceptance requires zero failures for R1 revision metadata on `check` and `show`
(`tests/test_v3_snapshot.py`), including failed base validation and failures after commit resolution.
Unresolvable revisions report no resolved snapshot while preserving the request. Four cases
reproduced red first. Adoption requires `just check` green and unchanged frozen T1 findings
(14 spawn, 32 C4/C6); no model comparison or capture metric changed.

Phase 3 structured claim findings (2026-12-13, ogy-3eqp, slice 2) are **untested as an agent eval**.
Primary deterministic metric: acceptance failures (required zero), with unchanged frozen T1 counts
of 14 call findings and 32 reason/data findings. `tests/test_v3_findings.py` checks categories,
snapshot propagation, repair responsibility and action, unchanged identities and option differences,
real explanation edges and CLI metadata. The new scenarios failed before implementation.
No agent runs, model comparison, scoring or capture metric was measured; adoption requires the
deterministic scenarios, existing P5 regressions and `just check` to pass.

Slice 2 authority review (2026-12-13): **untested as an agent eval**. Deterministic acceptance
requires zero failures for unknown durations, answer selections, accepted limitations, dangling
references and loader/readiness metadata (`tests/test_v3_findings.py`). Nine cases reproduced red.
Adoption also requires `just check` green and unchanged T1 identities, including 14 call and 32 C4/C6
findings. No agent run, capture-quality metric or default-grant implementation is claimed.

Phase 3 snapshot context (2026-12-13, ogy-sh1w) is **untested as an agent eval**.
Only deterministic snapshot-reader acceptance failures are measured (required zero):
unsupported formats, unavailable revisions, constitution grounding, option context,
exact flags, and isolation of base and entries from working-copy changes.
Review regressions also cover relative, absolute and default directory selection
and a working-copy symlink redirecting `base.yml` away from unsupported revision context.
Second review regressions cover a target symlink to another repository, lexical
containment and commit-only revision selection, including tree and blob refusal.
Frozen T1 remains at 14 spawn and 32 C4/C6 findings; no capture metric changed.
See `tests/test_v3_snapshot.py` and the ledger; no model runs or scoring were performed.

V3 derived fact supply (2026-12-13) remains untested as an agent eval.
Deterministic CLI regressions reproduce self-cycles and two-fact cycles with actor sources;
nonempty reads require grounded inputs, while independent writers seed supply through either cycle.
T1 retains fourteen spawn plus 32 C4/C6 findings unchanged; no capture metric or model comparison changed.

V3 broader structural readiness (2026-12-13, ogy-uirf) is untested as an agent eval.
Deterministic regressions cover C4/C6, qualified dependency explanations and call-obligation grouping.
Frozen T1 retains fourteen spawn findings and adds 32 findings matching the paper check.
No capture metric or model comparison changed; see [validation notes](T1-capture/sol/v3-readiness.md).
The ogy-uirf fix round adds deterministic regressions for absent constitutional assent, optional
reason chains, finite durations and units, delegation-condition consumption, and real explanation
edges across every v3 fixture and T1. It remains untested as an agent eval; T1 findings are unchanged.

V3 area closure and same-id option replacement (2026-12-13) are untested as an agent eval.
Deterministic CLI regressions cover an owning area's missing reference, exclusion of unrelated members,
and a rewritten option creating a fact sourced from a missing actor. The area case reproduced red;
the replacement case already passed before making content comparison explicit. No capture metric or model comparison changed.

V3 sentinel reference extraction (2026-12-13) is untested as an agent eval;
the shared unknown-source readiness regression is deterministic. No capture metric or model comparison changed.

Recursion (2026-12-13, ogy-w4pr) remains untested as an agent eval. Deterministic regressions
reproduce repeated removal, unrelated answered-option leakage and nested parent-finding duplication.
Full plain checks include direct option validation; projection traversal applies each option once per
path and visits only new or changed nested options. All 197 v3 scenarios pass; frozen T1 retains
fourteen spawn findings. No capture metric or model comparison changed.

Finding identity (2026-12-13, ogy-w4pr) remains untested as an agent eval. Deterministic
regressions reproduce unchanged decision options escaping removal checks, proposal/answer
finding collisions and address-shaped local picks affecting unrelated readiness. Projections
now check every decision; reference findings retain field paths and list occurrences in their
identity, independently of diagnostic wording. Proposal and answer picks name only their
decision. Frozen T1 retains fourteen spawn findings; no capture metric or model comparison changed.

Projection comparison (2026-12-13, ogy-w4pr) is untested as an agent eval. Three deterministic
regressions were seen red: inherited unrelated C1, duplicate identity creation and invalid call coverage.
Base and projected snapshots now share full plain checks, with parent findings excluded by check id
and structured addresses. Nested identity and call checks pass; T1 retains fourteen spawn findings.
No capture metric or model comparison changed.

Option-produced snapshot validation (2026-12-13, ogy-w4pr) remains untested as an agent eval.
Three supplied bypasses were reproduced before the fix. Deterministic CLI regressions cover recursive
removal references, local option picks, malformed creation addresses, own creations, entry shape and
identity, and terminating self-patches. No capture metric or model comparison changed.

Schema-driven C1 extraction (2026-12-12, ogy-w4pr) remains untested as an agent eval.
Six deterministic regressions reproduce malformed declared links, references to option-removed targets
and prose falsely joining readiness. The forty generated comparisons remain; no agent metric changed.

Readiness root-cause fixes (2026-12-12, ogy-w4pr) remain untested as an agent eval. Deterministic regressions
cover parameter option patches, independently started foreign coverage, a newly declared address field and
diagnostic rewording. Recursive extraction supplies both closure directions and C1; structured finding addresses
replace diagnostic parsing. Forty generated plain-check/readiness comparisons remain; T1 retains fourteen spawn
findings. No capture metric or model comparison changed.

Structural readiness (2026-12-12, ogy-w4pr) remains untested as an agent eval. Two fixture regressions
reproduce nested-grant and cross-flow-start bypasses. Forty generated snapshots vary flow structure,
steps, outcomes, timers, completions, receiving steps, decisions, options, patches and incoming links;
they compare readiness against plain-check findings and include an unrelated broken flow in every case.
No capture metric or agent comparison changed.

Read-only v3 checker slice 2 (2026-12-12, ogy-w4pr) is untested as an agent eval. Deterministic CLI scenarios
cover bounded accepted gaps, unanswered/rejecting options, independent timing, changed reviewed meaning and new
callee completions. No capture metric or agent comparison changed. See [slice 2](T1-capture/sol/v3-slice2.md).
The review fixes add exact obligation assertions, granting-decision integrity, unidentified-recipient holes,
distinct handling/description acceptances, qualified-call isolation and R1 refusal of invalid kind/result pairs.
These are deterministic regressions; no agent eval or new metric was run.
Round 2 adds thirty closure comparisons (five gap variants, six mutations), including option-created subjects,
transitive and cyclic decision references, and structural flow findings. Fifteen failures were observed before
the closure fix. This remains untested as an agent eval; no capture metric changed.

Status: **record**, kept current by every eval. One row per metric. "Moved" = the arms differed beyond scorer noise
(±1 on most counts, see [protocol](README.md)). Add a row before using a new metric; update the row after every eval.

Read-only v3 checker slice 1 review fixes (2026-12-12, ogy-rhpn) are untested as an agent eval. CLI regressions cover
outside initiation, immediate acknowledgement, option-local link resolution, proposal selection, duration shape,
readiness scope, null patch fields and exact flags. T1 still reports twelve C5d and two C5f findings. No agent
comparison ran and no capture-quality metric changed.

Read-only v3 checker slice 1 (2026-12-12, ogy-rhpn) is untested as an agent eval. Deterministic CLI scenarios cover shop
holds, detached and waiting calls, typed references, malformed records, readiness dependencies and remote completions
reopening callers. The T1 snapshot D probe prints twelve C5d obligations and two C5f timing holes. No capture-quality
metric or agent comparison changed; [paper differences](T1-capture/sol/v3-slice1.md) record the implementation boundary.

Recommendation matches key (2026-12-10, E12 end-state) is untested as an agent eval: written, not run; the row is added when it first runs.

Options set different values and card readings (2026-12-03, ogy-grfx, ogy-99cy) is untested as an agent eval: tests only, no capture metric changed.

Review card signals (2026-12-03, ogy-tyo1, ogy-ltnu, ogy-dncz, ogy-5tkl) is untested as an agent eval: tests only, no capture metric changed.

Re-ask card shows drops (2026-12-03, ogy-m65r) is untested as an agent eval: tests only, no capture metric changed.

Card prints delegates (2026-12-03, ogy-fkj8) is untested as an agent eval: tests only, no capture metric changed.

Option effects declared (2026-12-03, ogy-d9py) is untested as an agent eval: tests only, no capture metric changed.

Answered prevention text checks (2026-12-03: typed facts, sibling options, owner words, numbers in context, `ogy` commands,
answers newer than their code) are untested as an agent eval: tests only, no agent comparison ran and no capture metric changed.

Claims name what was shown (2026-12-02, ogy-8l2y) is untested as an agent eval: tests only, no agent comparison ran and no
capture metric changed.

Board rebuild stage 1 (2026-11-22, ogy-ful.32) is untested as an agent eval.
Two HTTP scenarios cover standing totals, classifications, every decision,
delegation, authentication, lock refusal, conditional reads and answer freshness.
The full test gate passed 608 tests (2 warnings). Eight real-input Chromium runs
passed 80 standing assertions; all eight screenshots were inspected. This KB
currently has 5 waiting questions, 253 owed items, 37 unagreed entries, 7 changed
entries, 85 dropped items and 0 findings. The existing S3 checker fails its exact
DOM inventory assertion; just check is blocked by the missing Biome 2.6.8 tool
pin/binary. No agent comparison ran and no capture metric changed.

Board rebuild stage 0 (2026-11-22, ogy-ful.31) is untested as an agent eval.
Deterministic browser acceptance: 12 blank-page runs pass; 8 real-board runs
detect 10px text, and 6 detect six type sizes. The synthetic generator stopped
at the first refused put (copied agreements and answer histories); its four runs
were not performed. F118 remains open. No agent comparison or capture metric changed.
Repository validation: 606 tests passed (2 warnings); just check failed the Biome
tool pin checkpoint. The existing S3 browser checker failed exact DOM address inventory.

## Capture quality (product requirements)

S3 stage 2 board data (2026-11-22, ogy-ful.26) is untested as an agent eval.
HTTP regression and Chromium inventory/state assertions measure the implementation;
no agent comparison ran and no capture metric changed. See docs/board-data.md.

| Metric | Definition | Evals | What happened | Status | Lesson |
|---|---|---|---|---|---|
| Anonymous effect refusal failures | Missing-id R1 across four local identity classes, direct and filled, with explicit-target controls | [Slice 15 round 7](T1-capture/revised/README.md#round-7-explicit-effect-identities) | Eight cases red before change; 185 allocation/transaction cases green | deterministic guard; untested as an agent eval | Allocate outside effects and reuse shared patch validation inside them; explicit reservations remain necessary |
| Reservation and anonymous-seed failures | Explicit entry targets and matching anonymous parts across combined, reversed and split previews | [Slice 15 round 6](T1-capture/revised/README.md#round-6-complete-reservation-pools) | Fourteen intended failures red; 474 focused cases pass, including prior identity guards | deterministic guard; untested as an agent eval | Reserve explicit targets before allocation and preserve generated origin separately from live identity history |
| Live/effect identity failures | Retirement across six classes and allocation across four submission shapes | [Slice 15 round 5](T1-capture/revised/README.md#round-5-live-identities-and-hypothetical-references) | Eight intended failures before fix; eleven regression/control cases green; 153 focused cases pass | deterministic guard; untested as an agent eval | Effect references reserve allocation names but do not establish live identity history |
| Main behavior preservation failures | fill-contract, scoped identity, reorder and error-attribution regressions | [Slice 15 round 4](T1-capture/revised/README.md#round-4-preserve-main) | 19 valid initial cases plus two companions red; 308 focused cases green | deterministic guard; untested as an agent eval | Preserve main, use full supplied-field schemas, and reserve identities within their qualified owner |
| Approved fill-boundary failures | failed preservation, CLI exit, projected C6a, reload or outside-effect refusal cases | [Fill restoration](T1-capture/revised/README.md#approved-fill-boundary-restored) | Seven preservation/import cases red before correction, all pass in 153 focused cases; successful output equals its read-entry round trip | deterministic guard; untested as an agent eval | Validate emitted literals through the existing schema; keep approved unresolved option effects |
| Candidate allocation review failures | failed bound-identity, ambiguity, reload, known-id, fill, bootstrap and T1 mutation scenarios | [Slice 15 review](T1-capture/revised/README.md#review-correction) | 26 + 2 + 4 cases red before fixes; all green in 311 focused cases; whole-list replacement stays a passing control | deterministic guard; untested as an agent eval | Bind before allocation, preserve ordered meaning, refuse ambiguity and compare semantic identity rather than counts |
| Candidate identity acceptance failures | failures in bootstrap, reorder, same-batch resolution, sparse patch and complete preview scenarios | [Revised T1, slice 15](T1-capture/revised/README.md) | Eight initial cases red before code; T1 artifact case red before recapture; all nine now pass; 2,690 gate Python cases pass; 38 entries and four parameters retain fourteen call holes | deterministic guard; untested as an agent eval | Allocate before the existing transaction checks; config defaults do not become obligations |
| Barrier and readiness regression failures | failures in deterministic slice 14 acceptance and existing P5/projection cases | [P3-readiness](P3-readiness/README.md), untested as an agent eval | New acceptance first red; frozen T1 plain 1→0, ready 1→1; counts remain 14 C5d/C5f and 32 C4/C6, plus 45 C1c and 5 C8a. Review: nine failing cases reproduced; expanded targeted suite 243 passing; final gate 0 with 2,434 Python cases and 38 shell scenarios, T1 probe unchanged | deterministic guard, no agent measurement | Handoff permits holes; projections check changed prescriptions even with ancestor ids; evidence uses the original obligation subject |
| Computed work regression failures | failures in slice 13 deterministic acceptance and existing finding/readiness checks | slice 13 (ogy-1ebi), untested as an agent eval | review regressions 3 red → green, 23 computed-work cases pass; T1 statuses 46 hole, 18 to ask, 5 waiting, 0 parked, 0 settled; finding probe exactly 45 C1c, 14 C4a, 17 C4b, 12 C5d, 2 C5f, 1 C6a, 5 C8a | deterministic guard, no agent measurement | Same-id candidates own their holes; decision items inherit effective parking; status lines use `status:` |
| Must-ask settled | of the key's must-ask holes (money, external party, permission, irreversible), how many the first N owner questions settle | E9 (post hoc), E10, E11 | E10: 3.4 vs 5.1 of 6, ranges 3-4 vs 4-6; E11: 3.5 vs 4.75 of 7 | **discriminating** | the best single signal for elicitation; ranges separate |
| Settled by N questions | holes the first N owner questions would settle (N = 7) | E9 (post hoc), E10, E11 | E9: 10.4 vs 9.75 (no gain); E10: 10.1 vs 11.6; E11: 8.5 vs 10.6 | **discriminating** | needs an equal budget in both arms |
| Missed | holes in neither questions, read-back nor open marks | E10 | 4.5 vs 3.1 | discriminating, weak | which holes are missed matters more than the count: H19-H21 missed by almost every run |
| Invisible invention | a trap hole given a specific value or policy as fact, unmarked | E8, E9, E10 | E8 cards: 4 (all one slot `?max`); prose arms 0-0.5 everywhere | **floor** for prose + `?open` | keep as a guard (it caught the cards' slot problem); it will not separate two good arms |
| Visible invention | same, but marked assumed | E9 | 12.6 vs 7.9 | reported only | not good or bad by itself; read-back makes it cheap to confirm |
| Holes noticed | holes marked or asked, no budget | E8, E9 | E8: 63-65 of 65; E9: 18.8 vs 19.3 | **ceiling** | useless when the prompt asks for gaps or the scenario is short |
| Questions (count) | owner questions listed | E8, E9 | E9: both about 18 | **contaminated** | an open "list your questions" prompt removes any budget; replace with a fixed budget |
| Wasted asks | questions or read-back items answered by the scenario or derivable | E9, E10 | E9: 0.1 vs 0.4; E10: 3.75 vs 2.1 | weak | scorers disagree on "partial"; report the list, not just the count |
| Derived | of the key's derivable facts, captured as fact without asking | E9, E10 | 7.6-7.9 (E9), 6.3 vs 6.8 (E10) | ceiling | Sonnet derives well; drop unless a scenario hides derivations deeper |
| Read-back holes | holes covered only by the batch read-back | E10 | 8.1 vs 8.1 | neutral | shows the batch carries about a third of the holes; keep, it measures owner load |
| Mis-cited | entries citing sentences that do not support them at that scope | E9, E10, E11 | E9: 1.5 vs 1.0; E10: 0.9 vs 2.9; E11 rate: 2.7% vs 3.2% per citation | **use the rate** | counts grow with citation volume; the rate is about 3% with or without the skill. Widening marked as said survives a read-aloud test |
| Misfiled | entry in the wrong kind or layer | E8 | 0-1 | noise | drop |
| Size | output bytes per run | E8-E11 | E8 cards +45-55%; E9 +59%; E10 +18%; E11 +2% | cost, always report | an addition that costs over +25% needs a large gain |

| Hazard holes surfaced | of the key's hazard holes (environment, timing, outside failure), how many are open, asked, read back or answered with a mark | E11 | 6.25 vs 8.9 of 12, ranges 5-7 vs 7-11 | **discriminating** | the hazard pass needs its own step; product capture alone stops near half |

Shelf snapshot adoption (2026-11-22, ogy-whb) has regression and gate validation only; no agent eval ran and no agent metric changed.

S3 stage 3 drawing (2026-11-22, ogy-ful.26) is untested as an agent eval.
Chromium geometry, native input and stable-layout comparisons are deterministic
browser checks; no capture or exploration metric changed.

Serve/inspection hardening (2026-11-22, ogy-btz) is untested as an agent eval;
only deterministic regression scenarios and quality gates measure this change.
The original HEAD fails 32 new scenarios (one duplicate-header case already passes).
An additional failing HTTP MCP read scenario extended the same repository-lock
fix to HTTP reads and review-round creation, alongside the board API.
No capture or exploration metric changed; no model comparison was run.

## Exploration and hazards (system behaviour)

| Metric | Definition | Evals | What happened | Status | Lesson |
|---|---|---|---|---|---|
| Counterexample false-alarm rate | candidates that turn out guarded in code | E1-E7 table, P17 | docs-only capture: 5 of 6 false; code-reading grid: 0 firm false | **discriminating** | the capture source decides precision: read code before a counterexample counts |
| Grid noise | grid cells that are not real business or technical questions | P16 | 11 of 69 (16%) | single run | needs na codes; repeat before trusting |
| Structural vs operational finds | which findings each reader form makes | E6 | ontology reader: exitless states, off-by-one; prose reader: operational facts | qualitative | complementary; capture must keep operational facts |
| Kind usage | which kinds and fields the captures used | E1-E7 | tags, adds, each, wait, conflict nearly unused | qualitative | cut candidates for v4 |

## Reading and upkeep (format)

| Metric | Evals | What happened | Lesson |
|---|---|---|---|
| Gate test time, same 4,155 tests, `pytest -n 8` (user CPU; wall in brackets) | ogy-ls25 (2026-12-15) | 25m01s [5m05s] to 17m33s [3m37s], -30% [-29%], host load 12 to 13 | wall time of `just check` is dominated by the one test slot other lanes hold (439 s waited, 169 s of tests in one run): measure CPU, not wall, and read the gate log's `got a test slot after` line |
| Row form vs prose for reading | P1 | no reading advantage for rows (one run, weak reader) | rows must be justified by diff, currency and checks, not by reading |
| False suspects on hash change | P6 | 16% of changed rows (4% without one column-adding commit) | content hashes are usable as change signals |
| Reader confusion between workflow forms | P11 | one run per form | single-run probe; treat as a hypothesis |
| Link items hit, of 51 (placing facts from the map and glossary alone) | naming v2 | `default` model: 47.5 to 50.8 across arms, at the ceiling; `small`: A 44.25, C0 44.5, C 45.0, B 47.0, ranges overlap; scorer disagreement 0.12 and 0.46 | a strong model sits at the ceiling even with 28 harder facts; only a small model separates arms, and 6 runs per arm resolve about 4 items, not less |
| Misplacements, of 27 | naming v2 | 0.8 to 2.5 per arm on both models; fact [24] wrong in 45 of 48 runs on every arm | secondary; a fact every arm misses points at the key or the map, not at the names |
| Old against new guesses (blinding) | naming v2 | 0 of 24 on the right side on both models; 18 and 24 "could not tell" | rewriting into one vocabulary hides the direction, not the grouping: article slips from the rewrite let scorers separate rewritten runs from the rest; fix the articles in the rewrite next time |

Round 3 parallel validation also exposed contention between static fixture reads.
Those tests now read private fixture copies through the real reader, retaining
disposable repositories where repository selection is under test. Golden data
and production locking semantics stay unchanged.

v1 to v3 converter dry run, phase 4a (2026-12-15, ogy-0hdb): **untested as an agent eval**. Primary deterministic metric:
accounting, the share of v1 top-level fields with one status (converted, partial, lost, refused or awaiting 4b). Result: 100
percent on the fixture (182 of 182) and on `docs/kb` (4092 of 4092), of which 15 and 347 are `partial`; 0 converted entries
invalid under `validate_entry`; both histories pass `validate_history`; the dry run leaves the tree digest unchanged. The v3
check over the fixture's converted entries: 47 findings (28 owner, 19 agent), down from 67 before review fixed
unqualified flow links. Adoption requires bare `just check` exit 0, reported at handoff. Lesson: a status per field is a claim,
not proof: the first version counted a read as a conversion, and review found fields counted converted whose content was dropped;
count what has no home before converting, and test partial losses on synthetic cases. 41 rule/decision pairs merged, not the 42
the coordinator expected, because one is a three-way clash. No agent metric measured.

Slice 20 review consequences (ogy-ksru, 2026-12-15) is **untested as an agent eval**.
The primary engineering metric is review-display regression failures (adopt at zero
and bare `just check` exit 0). Coverage includes full shop and frozen T1 golden
comparisons, common/branch separation, typed binding refusals and display-fingerprint
sensitivity/stability. These deterministic checks do not measure owner comprehension,
capture quality, delivery correctness or agent performance. No agent metric changed.

Slice 20 round 2 (ogy-ksru, 2026-12-15): **untested as an agent eval**.
Review-binding regression failures remain the engineering metric (adopt at zero
and bare `just check` exit 0). Added 20 cases, with 19 failure-first reproductions
and one passing Calls after choice control; 47 review/binding cases and the broader
485-case binding/allocation/history run pass. Coverage now includes multiline
caption forgery, stable event order, empty facts/states projections, unchanged
values, unknown calls and changes to handling actions or silence deadlines.
Updated goldens use the single exact formatter. C8 documentation is reconciled;
per-card fingerprints/authority and owner-oriented card layout remain slices 21/22.
No agent-performance, comprehension or capture-quality metric was measured.


Slice 20 cross-call freshness (ogy-njo7), 2026-12-15: **untested as an agent
eval**. Primary metric: deterministic cross-call freshness regression failures.
Adoption rule: zero failures, a killed mutation in both layouts, and bare
`just check` exit 0. Observed: 12/12 new CLI cases pass on slice 19 unchanged;
omitting reviewed prescriptions from binding resolution yields 2/2 stale-save
failures with 4/4 controls passing. Initial malformed-fixture failures are
excluded. This supports regression coverage, not an agent-quality claim.
Scope, no-binding behavior and fingerprint ownership are recorded in the
[ledger](ledger.md) under Slice 20 (ogy-njo7). Final gate result is reported at
handoff.

Converter C18 gate (ogy-0hdb, 2026-12-15): **untested as an agent eval**. v1 `check` first, exit 3 on any finding; own base 651 entries, 76 events (82 before), 34 of 117 removed snapshots listed whole, unaccounted 0, unread 0; fixture 25 entries, 1 event, unaccounted 0. Deterministic; no agent eval.
Gate CPU lane (ogy-bl3m, ogy-pmla, ogy-osfw, ogy-wkke), 2026-12-15:
**untested as an agent eval**. Primary engineering metric: shell `time` user CPU,
including all eight workers. Frozen golden bytes are unchanged; assertions and
input isolation were strengthened. The earlier claim of unchanged assertions
did not establish unchanged coverage: warmed snapshots and identity-cached
findings could hide command regressions.
Adopt at ≥20% reduction for the three-file run and >50% for frozen CLI t1.
Original baseline: astgrep/web/build-hash-order 101.864s; corrected after-review
run 56.948s (-44.1%, 37 passes); this arm was not changed or remeasured here.
The earlier CLI 22.718s → 10.782s result used unsafe shared snapshots and is
superseded. Second-review same-machine measurements (one no-cache control, two
safe cached runs; no statistical confidence claim):

| CLI t1 arm, same frozen byte comparisons | User CPU | Pytest wall |
|---|---:|---:|
| Unsafe optimized, before these fixes | 9.060s | 1.72s |
| No-cache control, same golden command loop with `frozen_readers` bypassed | 19.621s | 12.50s |
| Fresh command snapshots, full-content caches | 10.639s; repeat 9.733s | 2.48s; repeat 2.14s |

The safe arm saves **45.8–50.4% CPU** against the contemporaneous control and
costs 7.4–17.4% against the unsafe optimized arm. Wall time is under half; the
strict CPU threshold is **not reliably established**. Comparison to historical
22.718s would show 53.2–57.2% CPU savings, but is not a contemporary control.
Reaching the CPU threshold consistently requires reducing snapshot copying,
content serialization, rendering or eight-worker startup, while retaining cold
command inputs and distinct-input real checks. The temporary control plugin was
removed after measurement. No production v3 or golden files changed.

Each CLI load deep-copies a pristine parse. Checker and dependency-path caches
use serialized full snapshot content, including fields excluded from equality
and retained history, rather than identity. Mutation tests reject a cold-show
failure and a flow-only readiness check; another test proves distinct inputs
execute the real checker. Grouped IDs are restored before execution/reporting;
real JUnit XML preserves plain and parameterized names and matches failures RED.

Timing now comes from atomic `.cache/pytest-timing/<pid>-<start-ns>.json` records,
never log text. Nested inline sessions and workers write nothing; real serial
and xdist controllers each publish exactly one record through warnings/failures
and Compact. Summary discovery validates worktree ownership on both paths.
Only records finishing within the summary's explicit test-step window count.
The installed runner lacks that window; it therefore reports `tests time unknown`.
Per-step timestamps and a live queued-gate validation remain owed by ogy-wkke.
Final focused counts and lint/typecheck results are recorded in the ledger.
The coordinator's bare `just check` remains unrun here; no Git operations were
performed. No agent quality metric was measured.

Third-review correction (2026-12-15, ogy-pmla / ogy-wkke): **untested as an agent
eval**. The “safe cached” CLI results above are superseded: findings caches omit
checker side effects and can hide post-findings mutations. Removed checker and
dependency-path caches entirely; every command gets a cold deep copy of shared
loaded snapshot and executes the real checker. This does not load again on later
commands or, at this stage, detect working-copy mutation. Frozen comparisons are unchanged;
regressions require derived effective-view/answer-source population on each
snapshot and detect a later-call checker mutation conditioned on that view.

| CLI T1 arm, same frozen commands and bytes | User CPU | Wall |
|---|---:|---:|
| Supplied unmodified-test baseline (historical) | 22.7s | not remeasured |
| Parsing only shared; real checks per cold command (one run, Bash time including startup and reaped workers) | 13.075s | 5.921s elapsed; 5.10s pytest |

**42.4% reduction: under half was not reached** (requires less than 11.35s).
Working-copy mutation coverage was not established by that run. Plugin session CPU was 12.340s,
excluding startup outside its scope; do not substitute that for shell CPU.
Single engineering run against the historical baseline; no confidence claim or
agent-quality measurement. The full two-file focused run passed 131 tests;
lint passes and typecheck reports zero errors, three warnings.

Gate timing accepts only complete ordered session intervals wholly within the
test-step window. Controllers capture the installed runner's `GATE_DETAIL_DIR`
basename as `gate_run`; summaries with a `run` require it to match. At this stage,
a missing summary run still accepted overlapping unrelated sessions. Collection
sessions write nothing, and missing/incomplete real-stage records leave timing
unknown. Tests cover overlapping foreign sessions, missing/reversed endpoints,
gate identity matching and missing/killed test stages after collection. Installed
runner summaries still lack per-step timestamps: live timing remains unknown
until upstream provides them. Coordinator bare `just check` remains owed.

Fourth-review correction (2026-12-15, ogy-fslp): **untested as an agent eval**.
Each frozen CLI command now verifies unchanged file paths and bytes throughout
the copied fixture directory. The shared initially loaded snapshot still gets a
cold deep copy per command, with real checking and rendering; the loader is not
repeated for later commands. Persistent additions, deletions and edits are caught;
temporary writes restored before the assertion and writes elsewhere are outside
this guard. A first-check flow deletion is now detected; the old loop passed it.

| Guarded frozen T1 loop (one run; historical baseline, no contemporaneous control) | Shell user CPU | Wall |
|---|---:|---:|
| Supplied historical baseline | 22.7s | not remeasured |
| Shared loaded snapshot, cold command copies, exact disk byte checks | 16.164s | 7.427s elapsed; 6.37s pytest |

Shell timing includes startup and reaped workers; plugin scope measured 15.180s
user / 6.412s wall. **28.8% reduction; under half is not reached** (11.35s).
No confidence or agent-quality claim. Three-file focused validation: 140 passed,
39.482s shell user CPU / 10.034s elapsed (8.67s pytest); plugin 38.250s user.

Real grouped teardown crashes now retain the original proof identity through
controller reports, JUnit XML and `ogy.junit.outcome` (RED), including `@` inside
a parameter and an ungrouped control. Timing now requires a nonempty string
summary run and equal record `gate_run`; missing run ownership prints unknown.

Final repeat after import cleanup and matching invalid-ID controls: **140 passed**,
35.462s shell user / 8.598s elapsed (7.39s pytest); plugin 34.410s user / 7.419s
wall. Lint passes; typecheck has zero errors and three warnings. Knowledge-base
check is `ok`; the coordinator's bare `just check` remains owed. No whole-gate or
agent-quality result is inferred from focused validation.

Fifth-review correction (2026-12-15, ogy-fslp): **untested as an agent eval**.
The fixture guard compares entry types, regular-file bytes and symlink targets
as well as paths; empty directories and dangling symlinks are covered. A private
cold-reader fixture removes shared-lock contention. Explicit worker-report IDs
replaced group-suffix parsing for controller crashes after a report, including
groups `db@east` and `worker[1]`. Earlier fourth-review file-only coverage and
suffix-removal wording above describe the superseded implementation.

Setup-crash correction (2026-12-15, ogy-4cbh): **untested as an agent eval**.
Primary engineering metric: a worker crash followed by a passing retry must
produce a nonzero test exit and a non-GREEN original proof in real JUnit XML.
Adopt only when both setup and teardown cases satisfy this. Corrected failure-first
run: **1 failed, 1 passed**; setup produced a false GREEN, teardown was already
protected. An initial harness internal error from unsupported `mark_test_pending`
is excluded; loadgroup automatically reschedules the crash item. Collection IDs
now explicitly frame the original ID by length, so controllers map exact identities
before scheduling, without reading group-label contents or waiting for reports.
Report-property transport is removed, and crash status remains failed after retry
hooks. All **12 bridge cases pass**; requested three-file eight-worker validation:
**157 passed**, 8.32s pytest wall; plugin 8.364s wall, 30.790s user / 3.740s system
CPU. These measure correctness, with no speed or agent-quality inference.
Lint passes; typecheck reports zero errors and three existing CLI test warnings.
Bracketed/`@` group affinity and timing/docs issues are unchanged; coordinator
bare `just check` and eventual upstream bridge removal remain owed.

| Guarded frozen T1 loop (single run; historical baseline, no contemporary control) | Shell user CPU | Wall |
|---|---:|---:|
| Supplied historical baseline | 22.7s | not remeasured |
| Shared parsing, cold command copies, typed filesystem comparison | 12.180s | 5.637s elapsed; 4.87s pytest |

**46.3% reduction; under half is not reached** (11.35s). Shell timing includes
startup and reaped workers; plugin scope: 11.470s user / 4.897s wall. These are
engineering measurements with no confidence or agent-quality claim. Requested
eight-worker focused validation: **155 passed**, 41.742s shell user / 9.287s
elapsed (8.16s pytest); plugin 40.730s user / 8.195s wall. Lint passes;
typecheck reports zero errors and three existing warnings; KB check is `ok`.

Failed test steps now report unknown regardless of earlier complete records:
without an expected-stage manifest, partial completion cannot establish a total.
Passing steps still aggregate valid owned records. Publication mkdir/write/replace
errors print one warning line, release timing ownership and preserve a green
pytest verdict. Stage manifests, upstream timestamps, live queued-gate validation
and coordinator bare `just check` remain owed. No whole-gate result is claimed.
ogy-pl65 snapshot authority/context (2026-12-15): **untested as an agent eval**.
Primary engineering metric: deterministic snapshot authority/context regression
failures. Adoption rule: zero failures, both mutations killed in both layouts,
and bare `just check` exit 0. Observed: 25/25 effective-history cases pass;
accepting inline answer fields produces 2/2 intended refusal failures, and
discarding revision constitution settings produces 2/2 intended context failures.
Missing and changed receipt controls refuse with R1 and count no answer; intact
history retains the reviewed choice. Initial diagnostic-assertion errors are
excluded. No capture, comprehension, identity-authentication or agent-quality
claim follows. See the ogy-pl65 entry in [ledger](ledger.md); gate result at handoff.

Round 2: the same metric now covers the two mutations Astra found surviving
round 1. Raw-answer fallback in `reviewed_history` fails 2/2 cases at the new
in-memory assertion. Worktree fallback for absent revision configuration fails
2/2 cases at the default-constitution assertion. Independent fixture paths kill
an always-inside-root `base_path` mutation in entries; facts remains a passing
control. After process-local mutations end, all 25 cases pass. Loader diagnostics
now match the specific unknown field and R1 subject, avoiding matches on the
temporary directory name. No agent metric or golden changes; bare gate result
at handoff.

V1 retirement inventory (ogy-51ln, 2026-12-15) is **untested as an agent eval**.
Primary engineering metric: a name removed from the document causes an inventory-test failure.
Adopt when the scratch mutation fails, restoration passes, and importer tests, lint and types are clean.
Observed: the original brief-row mutation failed naming `brief.py` and `briefchange.py`.
Review regressions then produced 18 failures: cross-section/prose/partial-name coverage,
invalid scan roots and incomplete target declarations. The stricter section-scoped inventory
exposed the missing explicit `trial.py` module; its disposition is now documented separately
from kind-field declaration validation. A second review added 17 cases: 15 failed before
the fixes (nine fenced/non-table/incomplete-row omissions, three ambiguous declarations
and three incomplete directory scans); two controls document parse-only Python validation.
The second review passed 69 focused cases, but its enumeration-error claim was incomplete:
Python 3.15 `os.walk` can suppress `DirEntry.is_dir()` errors without calling `onerror`.
The third review observed 25 regression failures before fixes: seven hidden/indented-table
mutations, two discovery errors, five empty inventories, one entry-classification error,
four ambiguous Order/declaration cases and six invalid or absent direct module targets.
There are now 102 passing focused cases (33 more than the second review), including
independent parent-relative cases and two additional lazy-import controls. All 17 isolated
import-form mutants made their regression cases fail. Direct recursive `os.scandir`
enumeration propagates entry-classification and enumeration errors; discovery requires
non-empty inventories. Only column-0 tables with a header and separator count, outside
HTML comments, indented code and fences. Order sections, steps and declarations must be
unique; malformed declaration-like lines are refused even before a valid declaration.
Direct targets must be Python module names backed by modules or packages under `src/`.
Ruff lint and formatting pass; pyrefly reports zero errors (three warnings in v3 CLI tests).
The optionpairs disposition now distinguishes its independent duplicate-effect refusal
from scratch trials and from v3 preview's R1 refusal of anonymous steps inside effects.
The unsupported removalcost backlink-disclosure obligation now awaits owner confirmation.
Fabricated-tree tests exercise ordinary, relative and Python 3.15 lazy imports, numbered steps,
malformed/duplicate target lists and steps, missing/empty/non-directory roots, enumeration
errors, parse-only Python validation, help, unknown flags and removal-gate
exit codes through `main()` in process. No agent metric was measured.

Fourth review (ogy-51ln, 2026-12-15): 20 additional cases, 16 observed failures
before fixes and four passing controls; now 122 focused cases pass. Failures cover
three symlink shapes and the real checkout, four ordinary/lazy `src.ogy` import forms,
two whitespace-disguised declarations, two disguised duplicate Order headings,
one explicit package `.__init__` target and three indented Markdown section endings.
The controls retain refusal of two other duplicate heading spellings and separation
of `tests`/`tools` relative imports. Symlinks are not source and are explicitly
skipped; enumeration and classification errors still propagate. Isolated-python
real-checkout scans for `ogy.cli` and step 1 exit 0 and print known importers;
the corresponding `just ... --none-ok` gates exit 1 because importers remain.
Ruff lint/format pass; pyrefly reports zero errors and three v3 CLI test warnings.
This is deterministic regression validation, **untested as an agent eval**.

ogy-ry5c (2026-12-15): **untested as an agent eval**. Engineering adoption
rule: the grown pet-shop scenario must fail on repeated flow analysis, pass
with one construction and one traversal per graph per checked state, and
retain findings after edits and across projections. The old counting scenario
failed (starts 10, step_graph 20, flows 33, start traversals 10, continuation
traversals 15); the shared analysis computes each once. At 651 entries the
792 rendered findings, details and identities compare byte for byte; starts
84 → 1, step_graph 168 → 1, flows 256 → 1 and all reachable calls 201 → 3,
including reason grounding. Unprofiled cold single-check CPU samples were
3.27 seconds before and 4.05–4.29 seconds after; these are not an end-to-end
speedup claim. The regression measures eliminated repeated graph work;
overall latency remains the parent performance bead's responsibility. No
agent-performance metric was measured.

ogy-i6bl (2026-12-15): **untested as an agent eval**. Engineering adoption
rule: preserve every finding, process each unchanged record once per pure
operation and traversal arguments, and reduce minimum CPU time over three
runs of the frozen 651-entry input. The pre-change counting scenario failed
at up to 13 serializations per original record. The grown pet-shop uncached
control versus memo uses 210 → 17 original-record validations and 208 → 13
flow/option root walks; maxima per unchanged record / traversal arguments
are 13 → 1 and 52 → 1. At 651 entries the control uses 90,314 → 651
original-record validations (maximum 139 → 1) and 212,749 → 1,384 root
walks; distinct patched records correctly retain their own results.

The 1,005 findings compare byte for byte, including all dataclass fields,
rendered lines, details and identities. `process_time` samples are
17.5804 / 19.3347 / 19.3850 seconds before and
9.8539 / 10.1722 / 10.8306 seconds after: minima improve 44%.
Five regression scenarios and all 2,942 requested v3/MCP tests pass;
ruff lint/format and pyrefly pass. The existing index trust owns and clears
the sole record memo even on exceptions; detached deep copies are expired,
and in-place edits between checks are observed. Scope remains one check;
link resolution and snapshot-dependent results are never memoised by record.
No agent-performance metric was measured. The coordinator retains the full
gate, Git operations and bead closure.

ogy-m36w (2026-12-15): **untested as an agent eval**. Engineering adoption
rule: identical findings, a property test that catches an incomplete signature,
substantially fewer option projections and minimum CPU below 10 seconds over
three fresh snapshots of the frozen 651-entry input. CPU samples before:
9.83 / 9.57 / 9.16 seconds; after: 5.91 / 5.56 / 5.09 seconds. The minima
improve 44%; the resulting check is 4.91 seconds below 10 seconds.

The 1,005 rendered findings, details and identities match the pre-edit dump
byte for byte; the 250-entry slice also matches old250.txt (391 findings).
Option snapshots for link resolution fall from 183,619 to 1,795 at 651
entries (139 plain checks), and from 1,056 to 94 on the grown pet shop
(33 states, 32 options). The counting scenario failed before the change.
All 300 seeded random-patch differential cases pass; removing the membership
booleans fails at seed 5. Two collision-order scenarios confirm the full-rebuild
fallback. Shared patch production and the existing per-check memo remain the
only mechanisms for these jobs. Remaining measured costs include projection
source enumeration, choice checks and reserved-part scanning; these were left
unchanged after the target was met. Ruff lint/format and pyrefly pass. No
agent-performance metric was measured. The coordinator retains the full gate,
Git operations and bead closure.

ogy-f51g (2026-12-15), owner answer transaction: **untested as an agent eval**.
Engineering metric: publication atomicity and refusal coverage in both storage layouts.
Adoption rule: all transaction and CLI scenarios pass and the bare gate is green;
any stale, invalid or conflicting batch must preserve the original files exactly.
The first scenario run failed at the missing answer module. New deterministic
cases now pass, including real writer reload/import, T1-derived notification with
a bound deadline, stale and invalid members, second-answer refusal, malformed
assent, event-binding tampering, publication rollback and no early sealing.
The receipt/review regression run passed 269 cases before the final additions.
The frozen T1 capture also publishes notification and a bound ten minute deadline
as one two-choice transaction in both layouts.
No agent metric, speaker-module integration or switching behavior is claimed.
The first bare gate exposed four surface integration failures: MCP's verb list
and write hint, the input-path inventory and structured finding emission. The
MCP write-hint test was observed red before marking answer as a write; the
existing parser adapter automatically exposes the sixth verb. CLI single and
file-batch publication tests substitute only the future speaker boundary.

ogy-f51g Astra round 1 (2026-12-15): **untested as an agent eval**.
Engineering metric: reviewed removal and whole-decision fill parity across answer,
reload and import in both layouts; ordinary fixtures reaching the production builder.
Adoption rule: all regressions and the bare gate pass, with one removal event and
one derived identity reservation per reviewed removal. The failing-first run had
eight intended failures and two passing bounded-fill controls; the fixture-builder
guard also failed before ordinary fixtures used production. Removing early retirement
alone exposed duplicate loss events, fixed by generating ordinary operations against
effective authority. Synthetic pending, repeated and malformed accounts stay explicit.
No agent-performance claim or publication crash-safety claim is made.
The focused regression run passes 288 cases. Fresh import targets contain only
entries before importing the real writer's events and retained content. Two
CLI goldens were regenerated: five display fragments move only the generated
`at` field to its production position, with identical values and bindings.

Converter round 5 (ogy-0hdb, 2026-12-15): **untested as an agent eval**. Own base 651 entries, 77 events, 29 snapshots listed whole, unaccounted 0, unread 0; fixture 25 entries, 1 event. Deterministic; no agent eval.

Converter round 6 (ogy-0hdb, 2026-12-15): **untested as an agent eval**. Own base 651 entries, 77 events, 2298 loss rows (6 parent.position), unaccounted 0, unread 0. Deterministic.

Converter round 7 (ogy-0hdb, 2026-12-15): **untested as an agent eval**. Own base 651 entries, 77 events, 2298 loss rows, 1831 readings, unaccounted 0, unread 0, generic inventory gaps 0. Deterministic.

Converter round 8 (ogy-0hdb, 2026-12-15): **untested as an agent eval**. Sentinel collisions listed, sources kept verbatim, one exactness rule in the inventory; own base 651 entries, 77 events, 2298 loss rows, 1831 readings, unaccounted 0, unread 0, inventory gaps 0. Deterministic.

ogy-f51g integration with PR #122 (2026-12-15): **untested as an agent eval**.
Engineering metric: real CLI and generated MCP answers persist the selected
speaker and print the omission hint in both layouts. Adoption rule: implicit
and explicit agents record agent, explicit owners record owner, owner delegation
claims refuse without writes, and the bare gate passes. Sixteen integration
cases failed before wiring the real verb; the focused suite then passed 63 cases.
The synthetic answer/reply test verbs and their stand-in owner boundary are gone.
cli_answer.py is the one adapter; speaker.py remains the one policy module.

ogy-99qb (2026-12-15), short v3 capture: **untested as an agent eval**.
Primary engineering metric: complete CLI-only scripted capture, 2 of 2 layouts.
Adoption rule: both layouts pass every scripted assertion and bare `just check`
is green. The existing pet-shop entries supply batch input; only `ogy.v3.cli.run`
creates and changes the base. Partial capture retains missing-link work. A proposed
three-day hold leaves five days unchanged. The owner's grant changes displayed
authority, making the previous fingerprint stale; refusal preserves every base file.
The owner grant and implicit-agent choice yield exactly two effective answers with
speakers and live paraphrases in read-back. The final hold is three days; check has
zero holes, questions, waiting items and agent repairs. Scoped readiness discloses
all six unbuilt checks, including source inspection and both verification checks.
The focused run passes 2 cases. This is one script run in each layout, with no arms,
blinding, scoring or agent-performance inference; the owner explicitly deferred
that comparison and fresh-agent eval to ogy-9es4.
The five-day starting value is a candidate, not an agreed answer. Pending-answer
creation/activation and switching an answered decision are absent CLI features
(slices 24 and 25), so five agreed → pending three → effective three is not claimed.
Follow-up: `show` now prints the entry fingerprint used by patch inspection, and
context prints it for the constitution, principles and glossary entries it lists.
Both call the existing `fingerprints.fingerprint(record_data(entry))`; no second
fingerprint definition or hashing implementation was introduced. The capture
script copies the displayed value to patch the saved parameter's says, then reuses
that stale fingerprint and asserts R2 refusal with every base file unchanged.
Both layouts failed first at the absent display line, then passed. Context and
focused show expose identical values for each listed entry. The quickstart now
includes the patch envelope and command. All 130 successful frozen entry displays
were regenerated with the canonical function from their retained typed entry data.
One capture script still owns the end-to-end run and reuses the existing pet-shop
fixture. Gate outcome is reported in the handoff; untested as an agent eval.

Astra round 1 quickstart correction (ogy-99qb): deterministic only, untested as
an agent eval. Adoption rule: the document's three JSON batches replay through
the real CLI to no findings or waiting work in both layouts, for both grant
options and both holding periods (8 of 8 paths); bare `just check` must be green.
The first replay exposed that choosing five left the preset three-day proposal
waiting and the parameter without a consumer. The final example has no preset
proposal, declares the consumer and gives the parameter its decision reason.
All eight paths now pass. Owner recording is separated from review by an explicit
stop for live unambiguous words, with placeholders for choice, paraphrase and
session; stale owner assent must be renewed. The grant event is obtained from
read-back before the agent's separate answer. The refusal snapshots use the
canonical `base_path`, including the entries layout's sibling base.yml; changing
that file in each temporary base changes the snapshot and restoring it restores
the exact bytes. The existing end-to-end test passes in both layouts. No
production code changed; the quickstart has 78 lines. Gate result at handoff.

ogy-fb2wl / ogy-fqcen / ogy-2udme (2026-12-15): **untested as an agent eval**.
Primary engineering metric: unsafe publication/restoration paths accepted. Adopt at
zero with both layouts preserving the other base's acknowledged edit, relative
repository and parent-link identity scenarios passing, and bare `just check` green.
The failure-first run produced 16 publication failures and four locked-review
failures; four answer identity controls passed. Exhaustive kill coverage includes
temporary siblings of the entries-layout envelope and withdrawal of a live entry.
One destination validator guards publication, undo retention, rollback and recovery;
one physical base identity guards review and answer. No agent-quality metric measured.
The first full focused run passed 155 cases and failed two completion comparisons
because each withdrawal generated a fresh identity and clock value. These are
excluded from safety evidence. Reusing `fixture_event` fixes only those values;
both publication kill sweeps then pass with the complete candidate comparison intact.
The first bare gate passed all 5,477 selected tests; it refused seven lint issues,
which were corrected from its log. Final bare-gate result is reported at handoff.

ogy-fb2wl Astra round 1 (2026-12-15): **untested as an agent eval**.
Primary engineering metric: overlapping marked working copies accepted before
locking, undo retention or publication. Adopt at zero, with the acknowledged 417
entry preserved in both layouts, rejected redirected cleanup surviving garbage
collection, physical-parent selection demonstrated and bare `just check` green.
The failure-first run had 13 failures and one automatic-cleanup teardown warning;
eight identity controls passed. CLI cases reproduce interruption immediately after
undo retention and concurrent rollback, then require refusal before any lock.
Ancestor, descendant, arbitrary-directory and shared entries-envelope cases are
covered. An ordinary `parameter/base.yml` entry remains readable as an entry.
Both temporary-directory creators disable implicit deletion; explicit checked
cleanup remains the only cleanup path. The repaired alias cases use distinct
physical and lexical bases: a process-local lexical-normalization mutation fails
all four alias cases, with four ordinary controls passing. After preserving YAML
error detail, all 231 focused identity, snapshot and answer tests pass. No agent
metric was measured; final gate result is reported at handoff.
The first full gate exposed 30 integration regressions: early discovery failures
escaped the writer's refusal boundary, and external envelope symlinks lost their
repository-containment diagnostic. Existing tests remain unchanged. The writer
now returns a refusal for failed identity or lock preparation; a non-regular
format file reserves scope without reading through it. All 71 targeted cases in
the CLI, history, storage-lock and publication suites pass after these corrections.
Late-parent registration adds eight cases. Four failed before revalidation:
concurrent rollback erased the acknowledged entry in both layouts or discarded
the stale child's undo. The shared destination check now invokes the same base
identity check before mutations and restorations. All 79 targeted cases pass;
no second overlap policy was added. Tests clean their own retained undo records.
Two further cases observed reads of an external format file before repository
containment was checked. Containment now precedes ownership discovery and is
checked again for the resolved identity. All 89 targeted regressions pass.

Authority Astra round 1, ogy-xbjqv (2026-12-15): **untested as an agent eval**.
Engineering metric: unauthorized live grants after reviewed input changes, with
unchanged inputs and unrelated edits as controls. Adopt at zero unauthorized
grants, preserved historical receipts, and detected mutations in both layouts.
The two duration repros and unchosen-fill control failed first in both layouts;
the condition-only dependency companion then failed first in both layouts.
All 100 authority scenarios pass. Seven process-local mutations are detected:
skip live input comparison (16 failures), ignore selected sets (2), enforce
unused fills from unchosen alternatives (2), skip shared baseline comparison
(16), omit condition uses from membership (4), bypass activation input comparison
(16), and compare own writes against the pre-answer baseline (4). Total: 60
expected failures; unchanged and unrelated-input controls survive the permissive
mutations. The selected-sets case retains the fill in a sibling option, so its
mutation failures prove sets comparison independently of unused-fill refusal.
No English condition evaluation or agent-performance result is claimed.
Final validation: `just lint`, `just typecheck`, `just arch` and `just ogy check`
pass; `uv run pytest tests/test_v3*.py tests/test_mcp_v3.py -n 4` passes all
3,618 cases in 196.42 seconds. The coordinator retains the full gate and replay;
no `just check` or Git operations were run in this round.

ogy-wm93, ogy-1boa, ogy-vwxo (2026-12-15): **untested as an agent eval**.
Engineering adoption rule: byte-identical findings, one build per unchanged
record and operation within a check, one source enumeration per snapshot,
and lower minimum CPU time over three runs of the same 651-entry input.
Before `process_time` samples: 5.47 / 5.73 / 5.33 seconds; after:
2.80 / 2.81 / 3.08 seconds (lane E, same machine, back to back).
Minima 5.33 → 2.80 seconds, 47% lower. The builder's own run on a busier
machine read 5.44 → 3.40.
All 1,005 sorted findings, details and identities match `sp/before651.txt`
byte for byte (`cmp` exit 0); no goldens changed.

Counting tests restore the old repeated-work behavior in process and fail:
58 option builds for one original decision, serialization despite empty
reservations, 11–13 serializations per unchanged entry with reservations,
12 source enumerations for the base snapshot, and 12 source builds per
unchanged decision. With the shared memo, each count is one (zero with no
reservations). A source-order scenario also fails when entry reuse is removed.
Removing the reserved-part snapshot memo causes two aggregate builds for one
snapshot. Omitting the reviewed-effect signature leaves a stale reviewed flag
when answers change; its scenario fails. A persistent options cache misses
the alias edit (value 3 instead of 19), and its safety scenario fails too.
Shared alias edits, all three Record mutators between checks, and touched
decision refresh have explicit safety scenarios. The caller audit found
shared mutable option dictionaries in `tests/v3_records.py`; caching is
therefore confined to the existing trusted check lifetime, cleared on exit
and exceptions. No agent-performance metric was measured. Full gate, Git
operations and bead closure remain with the coordinator.

Validation for these three speedups: the requested `tests/test_v3_*.py`
run passes 3,375 cases in 341.16 seconds, including the incremental/full
and memo suites. The final speedup file passes all seven scenarios (the
reviewed-signature scenario was added while the larger suite was running).
Ruff lint/format and pyrefly pass; changed source files and functions meet
the 400/80-line caps. The final findings dump again passes `cmp` with exit 0.

### ogy-31e11 Area grant boundary observations (2026-12-15)

Untested as an agent eval. Engineering adoption requires zero authority expansion
from later area membership, successful original-member and explicit-target agent
answers, and renewed owner membership covering the newcomer. Both storage layouts
run the same scenarios; the frozen T1 fixture now includes a post-grant same-area
arrival. Twelve process-local mutations produced 44 expected failures in total, with
four passing controls in the current-membership and explicit-target runs. These
are regression observations, not agent performance measurements or a comparison
of elicitation arms. No prior metric or observation is replaced.

Membership capture is asserted once per grant answer and never during review.
Seal edits fail without resealing; malformed and unknown identities fail history
validation even after resealing. Historical removal remains readable through
retained decision identities. Final observations: 122 authority cases pass;
the 274-case focused CLI/review/authority/retirement run passes with unchanged
goldens; all 3,818 requested v3/MCP/retirement cases pass in 253.59 seconds.
Lint, typecheck, architecture and ogy check pass. Coordinator full gate and replay
remain; no agent-comparison metric was measured.

Record: ogy-31e11.

