### ogy-bcmm7 Astra round 1 corrections (2026-12-15)

Deterministic engineering regression, **untested as an agent eval**. Question:
do all command writers report generic contention, and do both prune modes preserve
an inode replaced after the age sample? Primary metric: incorrect command or
replacement outcomes in six controlled cases. Adopt only with zero incorrect
outcomes, unchanged holder bytes/mtime in dry-run and old-writer tests retained.

Corrects [the earlier observation](2026-12-15-ogy-bcmm7-shared-flock.md): #156
slot readers release the original inode, so the kernel cannot exclude them from
a new writer. The coordinator accepted the one-time boundary: binaries from
before this change, which used reader slots (PR #156 only, merged 2026-12-15),
must have exited before a new binary writes; every later version excludes all
other versions through one kernel lock. V3 is short-lived CLI only; MCP serves
v1. No shim, probing of legacy slots or #156 compatibility code was added.

Baseline: 3 failures / 6 cases (both answer record variants and dry-run
replacement). Put and real prune already pass. Fixed: 6 / 6 pass. `acquire()` owns
the single generic busy mapping, consumed by readers, put and answer with exit 3.
Both prune modes use the read-only EX probe and compare its descriptor to the
original sampled identity, count replacement as changed and preserve it.

Mutations: raw lock exception text fails all four answer/put cases; deleting
the original-identity guard fails both prune cases and real prune deletes the
replacement. Both guards restored. Focused lock/home: 118 pass. Dry-run's real
exclusive probe can transiently make other commands busy; help/design document
this and ogy-sjk4v notes retain the promotion requirement.

Final requested broad selection: 4,285 pass in 222.43 seconds with four workers.
Its initial run passed 4,282 with three failures: two receipt assertions expected
the old raw exception; the frozen help golden needed regeneration for the new
probe text. Both were corrected. Two simultaneous storage-lock runs pass 65 each
(4.36/4.31 seconds). Lint, typecheck, arch and ogy check pass; eval-record checks
pass 87. Largest source/test/function: 286/799/57 lines. No Git operations,
just check, shelf/pin edits or real account cache access.

Verdict: adopt within the documented upgrade boundary. WHAT ELSE: promote the
single shared/exclusive identity-verified contract through ogy-sjk4v, then remove
the local adapter. Coordinator retains full gate, review and Git ownership.
Record: ogy-bcmm7.
