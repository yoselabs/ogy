### ogy-oarel, ogy-nemga Private session lock metadata (2026-12-15)

**Untested as an agent eval**; deterministic storage regression. Question: can
independent pytest sessions avoid the real account lock namespace without changing
production identity or exclusion? Primary engineering metric: concurrent lock
sessions passing with isolated, inherited namespaces and complete teardown.
Adopt only if five concurrent pairs pass all existing lock scenarios, unset
account identity and directory protection remain covered, spawned children share
their parent's namespace, and session cleanup removes retained inodes and detects
unexpected leftovers. Because constitution/fix-the-class, isolate every test
worker through one session fixture rather than adding waits to individual tests.

`OGY_V3_LOCK_HOME` replaces the whole metadata root through `storage_lock.lock_home`.
All lock paths, reader slots, gates, undo and registration files derive from that
root. Unset, the account-home path and digest are unchanged; HOME, XDG and TMPDIR
remain irrelevant. Existing protection tests now exercise the actual environment
seam; account identity tests unset it only against synthetic account homes.
The autouse fixture gives each session/worker a private 0700 folder, inherited by
multiprocessing spawn, removes it at teardown, then checks the container is empty.
No test inspects or modifies the real account lock directory.

Red: the session-path regression fails against the old account-only resolver,
without opening a real lock file. Green: all 68 original lock scenarios plus five
new namespace, spawn, ownership and cleanup scenarios pass (73 total).
Five concurrent pairs of `uv run pytest tests/test_v3_storage_lock.py -n 4 -q`
all pass: 680/680 outcomes; per-run durations 8.35–12.31 seconds. Pairs also
overlapped other pairs and the broad suite. Both bounded registration setup waits
are removed; worker isolation makes them unnecessary. No existing scenario removed.

Three in-memory semantic mutations are detected by behavioral assertions:
ignoring the override, skipping owner validation, and skipping mode validation.
Mutation runs never change source files. An initial fixture import accidentally
registered the autouse fixture twice; correcting the import fixes the two new
namespace tests. The first broad run, started before that correction, reports
4133 passes and those two failures; this is not accepted as validation.
Final broad validation passes **4136 tests in 190.53 seconds**, four workers:
`uv run pytest tests/test_v3*.py tests/test_mcp_v3.py tests/test_v1_deletion_waves.py -n 4 -q`.
This is the prior 4131 cases plus five added cases. Lint, typecheck, architecture
and KB check pass; eval record checks pass 48 tests (the unrelated Git merge
scenario is deselected). Verdict: adopt private inherited session namespaces.
No Git operations or just check; coordinator owns the full gate.

Production deliberately retains released lock inodes. Delete-on-release and
unheld/age-only pruning can split exclusion when a contender already opened the
old inode. Test namespaces are safely removed only after scenario children exit.
Production reclamation is tracked with acceptance criteria in `ogy-jaewa`;
the real account's existing files remain for the coordinator to clear at quiescence.
`ogy-oarel` absorbs and supersedes `ogy-nemga`, which is closed as superseded.
Design and roadmap document this single seam and the remaining cleanup work.
WHAT ELSE: coordinator full gate and independent review; safe production
reclamation (`ogy-jaewa`). No throughput, fairness or agent-performance claim.
Record: ogy-oarel, ogy-nemga.
