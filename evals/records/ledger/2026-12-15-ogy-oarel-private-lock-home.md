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
Writer lock, registration lock and undo files derive from that root.
Unset, the account-home path and digest are unchanged; HOME, XDG and TMPDIR
remain irrelevant. Existing protection tests now exercise the actual environment
seam; account identity tests unset it only against synthetic account homes.
The autouse fixture gives each session/worker a private 0700 folder, inherited by
multiprocessing spawn, removes it at teardown, then checks the container is empty.
No test inspects or modifies the real account lock directory.

Review found that relative overrides split identity across working directories.
`lock_home()` now refuses empty, relative and non-normalized values, including
`..`, before filesystem inspection; the error names `OGY_V3_LOCK_HOME`.
Acquisition validates the override before inspecting the base. Parent and spawned
child in different working directories both refuse the same relative value.
Absolute overrides, unset account identity and protection checks remain covered.

Red: all nine new invalid-identity cases fail against the original resolver.
Green: the focused selection passes 68/68 (54 unchanged storage cases and 14
namespace cases, including nine additions). Four in-memory semantic mutations
are killed: accepting relative paths, accepting `..`, skipping lexical
normalization, and inspecting the base before validating the override. Mutation
runs never change source files.

Five concurrent pairs of `uv run pytest tests/test_v3_storage_lock.py -n 4 -q`
all pass: 540/540 outcomes, 54 cases per invocation. Per-pair durations in seconds:
6.26/6.45, 6.39/6.21, 5.62/5.44, 6.32/6.43, 7.81/7.66. Both shells also overlap
the requested broad selection. These standalone observations replace the earlier
counts in this record. Both bounded registration setup waits remain removed;
worker isolation makes them unnecessary. No existing scenario is removed.
After preserving the original physical-base resolution order with an upfront
validation call, the final focused selection passes 68/68. A concurrency repeat
has five clean 54-case runs in one shell; the other finishes all 54 cases then
exits 1 in pytest's numbered-directory cleanup with ENOTEMPTY on a shared
`/tmp/pytest-of-iorlas/garbage-*` directory. No LockHeldError occurs. This repeat
does not count as five passing pairs. Follow-up `ogy-ujz27` owns the cleanup race.
A private pytest-root experiment is rejected by the sandbox because its cleanup
trap uses `rm -rf`; no workaround is attempted. Eval-record/namespace validation
passes 62 cases, with the Git merge scenario deselected under the Git restriction.
Lint initially rejects hardcoded temporary paths in new test data; synthetic
absolute paths fix that finding and lint passes. Typecheck, architecture and KB
check pass. Verdict: adopt private inherited, validated session namespaces.
The requested broad selection (`uv run pytest tests/test_v3*.py tests/test_mcp_v3.py
tests/test_v1_deletion_waves.py -n 4 -q`) passes 4130/4130 in 229.86 seconds;
the final-code repeat passes 4130/4130 in 216.44 seconds. Eval-record shape checks
pass 48 cases, with the Git merge scenario deselected.
No Git operations or just check; coordinator owns the full gate.

Production deliberately retains released lock inodes. Delete-on-release and
unheld/age-only pruning can split exclusion when a contender already opened the
old inode. Test namespaces are safely removed only after scenario children exit.
Production reclamation is tracked with acceptance criteria in `ogy-jaewa`;
the real account's existing files remain for the coordinator to clear at quiescence.
`ogy-oarel` absorbs and supersedes `ogy-nemga`, which is closed as superseded.
Design and roadmap document this single seam and the remaining cleanup work.
WHAT ELSE: coordinator full gate and independent review; safe production
reclamation (`ogy-jaewa`); pytest cleanup isolation (`ogy-ujz27`).
No throughput, fairness or agent-performance claim.
Record: ogy-oarel, ogy-nemga.
