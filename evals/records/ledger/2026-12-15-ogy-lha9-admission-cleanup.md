### ogy-lha9 Shared-read integration and admission cleanup (2026-12-15)

**Untested as an agent eval**; deterministic regression correcting the earlier
[shared-read record](2026-12-15-ogy-lha9-shared-read-lock.md). Question: does a
reader admission failure release its slot when either writer-probe or gate
release raises OSError? Primary engineering metric: an immediate subsequent
writer succeeds in the same process. Adopt only if both failure paths satisfy
that rule and the requested concurrency and v3 regression selections pass.

Root cause: returning pop_all() inside admission handed ownership away before
probe and gate cleanup finished. Both injected-release cases were red because
the following writer found read-0 still held. The reader now breaks out of the
slot scan and transfers ownership only after both exits succeed. Both cases are
green. Reinstating the premature handoff in memory makes both cases fail again
at the subsequent writer assertion. A second mutant hands off after probe
cleanup but before gate cleanup: the probe case passes and the gate case fails
at the subsequent writer. Both semantic mutants are killed, with no source
mutation during the concurrent broader run.

Integration preserves main's lock_home() and validation unchanged. Writer, gate,
reader slots, registration and undo derive from that root. Private test folders
and invalid-override validation were already merged in ogy-oarel (#152), not
implemented by lha9. Namespace protection scenarios now have one home in
test_v3_lock_home.py; the redundant temporary-location assertion is covered by
the account-namespace scenario. The two direct registration setup waits are
removed because main's fixture isolates each worker and its spawned children.

Focused storage-lock and namespace suite: 83 passed in 16.45 seconds. Two
simultaneous background shells each ran the requested storage-lock file with
four workers: 66 passed in 8.76 seconds and 66 passed in 8.84 seconds. Lint,
typecheck, architecture and KB check passed. The requested v3/MCP/deletion-wave
selection passed 4145 tests in 261.14 seconds with four workers. Eval record
checks passed 52 tests (the separate Git merge scenario was deselected).
Verdict: the cleanup and regression adoption rule is met. Source is 201 lines; the storage
test file is 792 lines. No throughput, fairness or agent-performance claim.

WHAT ELSE: coordinator full gate and acceptance remain. Existing follow-ups
ogy-bcmm7 (pre-upgrade writer exclusion) and ogy-jqc5l (external override
ancestry) are intentionally unchanged and listed in the roadmap. Production
metadata reclamation remains ogy-jaewa; concurrent pytest temporary-directory
cleanup remains ogy-ujz27. No Git operations or just check.
Record: ogy-lha9.
