### ogy-bcmm7 Contention and replacement outcomes (2026-12-15)

Deterministic safety observation, **untested as an agent eval**. Corrects the
upgrade scope of [the earlier observation](2026-12-15-ogy-bcmm7-shared-flock.md).
Question: do command contention and prune replacement behave consistently?
Metric: incorrect outcomes among four CLI command/holder-record combinations
and two prune modes. Adoption requires zero errors and untouched dry-run bytes
and mtime. Model repetitions, blind scoring and throughput estimates do not apply.

Baseline: 3 incorrect / 6 outcomes, consisting of answer with empty/stale record
and dry-run replacement. Fixed: 0 incorrect / 6. All writer commands retain exit
3 and generic busy text, without PID/inherited-descriptor/unknown-process claims.
Both prune modes count replacements as changed=1, eligible=0, removed=0.
Dry-run replacement bytes and nanosecond mtime remain unchanged.

Mutation discrimination: raw contention text produces 4 failures / 4 command
cases; omitting original-sample identity comparison produces 2 failures / 2
prune modes. Both guards restored; focused lock/home passes 118 tests.

Final validation: requested broad selection 4,285 pass / 0 fail, 222.43 seconds,
four workers. First broad run 4,282 pass / 3 fail due to outdated receipt
exception assertions and the frozen help golden; corrected and regenerated.
Simultaneous storage-lock runs: 65 pass each, 4.36/4.31 seconds. Lint, typecheck,
arch and ogy check pass; eval-record checks pass 87. Independent temporary roots
avoid known ogy-ujz27 cleanup interference. No real account cache was accessed.

Verdict: adopt. Boundary: #156 slot-reader binaries must exit before a new binary
writes; subsequent versions share one kernel lock. Coordinator accepted because
v3 has no long-lived processes and MCP serves v1. Old original-inode writers
remain covered in both acquisition orders. Dry-run briefly owns real EX and can
transiently cause busy results; no zero-interference claim is made. Follow-up
ogy-sjk4v owns promotion and removal of the local adapter.
Record: ogy-bcmm7.
