# Shared flock across writer versions (ogy-bcmm7)

Engineering regression, **untested as an agent eval**. No model or capture-flow
comparison is claimed; repeated model runs, blinding and scorer agreement do not
apply to these deterministic kernel-lock scenarios.

Question: can established-base readers overlap while excluding every writer
version? Primary metric: protected-work overlaps between a shared reader and an
old-protocol exclusive writer. Adopt only with zero such overlaps, overlapping
readers, no 32-reader cap, and unchanged recovery, registration and busy behavior.

The frozen scenario starts a spawned old-protocol writer using only public
`ProcessLock.acquire_exclusive` on the original `<digest>.lock`. Pipe handshakes
hold the first operation until the contender reports its outcome. Both orders
must refuse the contender. A second spawned scenario holds a reader while another
reader enters; normal exit and SIGKILL must release ownership. Nested reads open
65 descriptors and refuse a same-process nested writer. Layout variants apply to
base/recovery behavior; the old writer's primitive is layout-independent.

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
remains: read/write exclusion spans writer versions, but pruning requires every
contender to verify pathname identity. Shared readers verify the fd directly;
exclusive holders retain the nonce handshake. Shelf's public `probe` uses SH and
cannot detect shared holders, so dry-run uses a read-only EX probe in the same
small flock function. Both real and dry-run prune refuse shared holders without
changing holder bytes. No shelf or pin changes.

Required mutations: omit the shared flock and the old-writer scenario fails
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
