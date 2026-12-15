# Shared flock across writer versions (ogy-bcmm7)

Engineering regression, **untested as an agent eval**. No model or capture-flow
comparison is claimed; repeated model runs, blinding and scorer agreement do not
apply to these deterministic kernel-lock scenarios.

Question: can established-base readers overlap while excluding original-inode
exclusive writers? Primary metric: protected-work overlaps between a shared reader and an
old-protocol exclusive writer. Adopt only with zero such overlaps, overlapping
readers, no 32-reader cap, and unchanged recovery, registration and busy behavior.

The frozen scenario starts a spawned old-protocol writer using only public
`ProcessLock.acquire_exclusive` on the original `<digest>.lock`. Pipe handshakes
hold the first operation until the contender reports its outcome. Both orders
must refuse the contender. A second spawned scenario holds a reader while another
reader enters; normal exit and SIGKILL must release ownership. Nested reads open
65 descriptors and refuse a same-process nested writer. Layout variants apply to
base/recovery behavior; the old writer's primitive is layout-independent.

Upgrade boundary accepted by the coordinator: binaries from before this change,
which used reader slots (PR #156 only, merged 2026-12-15), must have exited before
a new binary writes; every later version excludes all other versions through one
kernel lock. V3 has no long-lived processes yet: it runs as short-lived CLI
commands, and MCP still serves v1. No compatibility shim or legacy slot probing is
introduced. The original-inode old-writer/new-reader tests remain; they do not
prove exclusion of #156 readers after those readers release the base lock.

Arms change reader admission only: baseline slot protocol versus shared flock on
the original writer inode. Before implementation, the old writer enters during a
reader (one failure), and both layouts reject read 33 (two failures). Reverse
exclusion already passes. After implementation these scenarios pass.

Shared admission uses `O_RDWR|O_CREAT`, `0o600`, PEP 446 non-inheritance and
nonblocking `LOCK_SH`. It writes no record and verifies fd/path device and inode
after locking, retrying changed identity at most eight times. Tests cover a
contender opened before prune, missing/replaced identities, fd cleanup on errors,
empty/stale holder records, and undo discovered after shared acquisition. Recovery
releases SH before attempting nonblocking EX, then reserves registration as before.
The exclusive writer still writes its record only after obtaining EX. Its registry
does not admit a write while another open description in the same process holds SH.

The checkout already contains ogy-jaewa (#163). Its older-binary pruning caveat
remains: within the upgrade boundary above, pruning requires every
contender to verify pathname identity. Shared readers verify the fd directly;
exclusive holders retain the nonce handshake. Shelf's public `probe` uses SH and
cannot detect shared holders, so dry-run uses a read-only EX probe in the same
small flock function. Both real and dry-run prune refuse shared holders without
changing holder bytes. No shelf or pin changes.

Astra round 1 correction: `acquire()` now converts every base/registration
`LockHeldError` to the same generic `BusyError`; all command paths retain exit 3.
The previous answer path exposed informational stale writer records, incorrectly
attributing a shared reader's lock to an inherited descriptor or unknown process.
Both prune modes now use the same read-only exclusive probe and compare its
opened descriptor against the ORIGINAL age sample's device/inode. A replacement
counts as changed, is not eligible and survives. Dry-run preserves bytes and mtime.
The probe takes a real exclusive lock for an instant, so it can transiently cause
busy results in other commands; help, design and ogy-sjk4v document this cost.

Round 1 red-green: the new six-case selection initially failed dry-run replacement
accounting and both answer record variants (3 failures, 3 passes). After the fix,
all six pass; the full lock/home selection passes 118 tests. Mutation: restoring
raw exception text fails all four answer/put variants; removing original-sample
identity comparison fails both prune modes (real prune deletes the replacement).
Both mutations are restored. Round 1 results are recorded separately in
`evals/records/{ledger,metrics}/2026-12-15-ogy-bcmm7-astra-round-1.md`, preserving
the earlier observations and correcting their overbroad upgrade claim.

Round 1 final validation: the requested v3/MCP/contracts/deletion-wave selection
passes all 4,285 tests with four workers in 222.43 seconds. The first broad run
passed 4,282 and failed three assertions: the changed help's frozen golden and
two receipt tests expecting raw dependency exceptions. The golden was regenerated
through `OGY_WRITE_GOLDENS`; receipt assertions now expect the normalized busy
error and retain writer exclusion. Two simultaneous storage-lock runs pass 65
each (4.36/4.31 seconds), using independent `PYTEST_DEBUG_TEMPROOT` roots.
`just lint`, `just typecheck`, `just arch` and `just ogy check` pass; eval-record
format tests pass 87. Source/test/function caps hold (largest 286/799/57 lines).
No Git operations, `just check`, shelf/pin changes or real account cache access.

Initial implementation validation (before Astra round 1): omit the shared flock and the old-writer scenario fails
(child reports writing); substitute EX and both reader-overlap layout scenarios
fail (second reader reports busy). Both mutations were restored. Final focused
lock/home suite: 113 passed. Two simultaneous storage-lock runs: 65 passed each,
4.76 and 4.67 seconds. The requested v3/MCP/contracts/deletion-wave selection
passes 4,280 tests in 305.55 seconds with four workers. Lint, typecheck,
architecture and ogy check pass; eval-record format checks pass 81 tests.
All use unique temporary roots and private inherited lock
namespaces; no sleep synchronization or real account cache access. An initial
non-isolated run lost its pytest temporary root to the tracked ogy-ujz27 race;
isolated runs complete without that failure.

Writer starvation is not a concern for short CLI reads; no priority queue is
introduced. WHAT ELSE: ogy-sjk4v tracks shared acquisition, fd identity and an
exclusive conflict probe in shelf; its bead now records the probe finding.
Coordinator review/full gate remains required. Results and adoption verdict are
recorded in the matching ledger and metric files under `evals/records/`.
