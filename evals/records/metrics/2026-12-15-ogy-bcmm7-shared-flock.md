### ogy-bcmm7 Mixed-version read/write exclusion (2026-12-15)

Engineering safety observation, **untested as an agent eval**. Question: does
shared flock on the original inode prevent overlap with old-protocol writers
while preserving reader concurrency? Metric: forbidden reader/writer overlaps
in the controlled spawned-child scenario. Adoption requires zero overlaps and
successful concurrent readers; counts describe deterministic cases, not a
production race probability or throughput estimate.

Baseline: one observed forbidden overlap when the reader enters first; the
reverse order already refuses the reader. Shared-flock arm: zero forbidden
overlaps in either order. Both layouts admit concurrent readers and release on
normal exit or SIGKILL. Both layouts admit 65 nested readers and refuse nested
writes. Before the change, both reject read 33. Empty and stale records preserve
the same exclusion. Identity/recovery/error coverage is in the final 113-test
lock/home pass (3.34 seconds); two simultaneous storage-lock runs pass 65 each
(4.76/4.67 seconds), using independent temp roots to avoid ogy-ujz27 cleanup noise.
The requested v3/MCP/contracts/deletion-wave selection passes 4,280 tests in
305.55 seconds with four workers. Lint, typecheck, architecture and ogy check
pass; eval-record format checks pass 81 tests.

Removing the shared flock fails the old-writer regression (one failure), and
using EX instead of SH fails both reader-overlap layouts (two failures). Restoring
the guards restores the final focused pass. These mutations discriminate both
safety and reader concurrency; no model-run/scoring uncertainty is claimed.

Verdict: adopt. Bounds: one account and common lock namespace; older writers are
excluded by kernel ownership, but pruning still requires identity-aware clients.
No real-account cleanup or long-running read throughput was measured. Follow-up
ogy-sjk4v includes the discovered requirement for an EX conflict probe: shelf's
SH probe cannot count active shared readers as busy. Full protocol and test
commands: [eval README](../../v3-shared-flock/README.md).
Record: ogy-bcmm7.
