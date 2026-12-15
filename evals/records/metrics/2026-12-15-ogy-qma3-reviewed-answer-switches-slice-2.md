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
See the [ledger](../ledger/) for changed goldens, refusals and follow-up acceptance.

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
agent-performance claim. See the [ledger](../ledger/) for scope and acceptance.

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
