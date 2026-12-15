### ogy-lha9 Shared working-copy reads (2026-12-15)

Historical observation from the implementation before ogy-oarel merged. Current
branch validation and the admission-cleanup correction are recorded in
[the integration record](2026-12-15-ogy-lha9-admission-cleanup.md).

**Untested as an agent eval**; deterministic storage regression. Question: can two
established-base readers overlap without weakening writer, recovery or registration
exclusion? Primary engineering metric: overlapping readers admitted while all
conflicting mutations are refused or queued as before. Adopt only if both layouts
allow independent readers and overlapping CLI check/show, every exclusion remains,
capacity is bounded, and errors or process death release ownership.

The original exclusive-read implementation fails the spawned-reader overlap
scenario with BusyError while the first reader is still inside. The replacement
uses only pinned ProcessLock.acquire_exclusive: the original lock path is the
writer lock, with a brief gate and 32 fixed reader slots derived from that path.
Readers take gate, writer probe and one slot, then release probe and gate. Writers
take writer, gate and all slots, release slots and gate, and retain writer through
mutation. Gate waits are bounded at one second; other base-lock acquisitions are
nonblocking. Readers never wait on writer, breaking the opposing-order wait cycle.
Kernel descriptor release handles process death; ExitStack unwinds partial failure.

Under gate and writer ownership, unmarked or undo-bearing reads retain exclusive
ownership because snapshot loading can recover files. They retain the existing
queued account registration lock and boundary recheck. Established-base readers
remain concurrent with unrelated registration. Nested reads occupy separate slots;
nested writes remain refused. Busy messages retain the original base-lock path.

Green: 68 lock scenarios cover both layouts, overlapping independent processes,
normal and killed-reader release, nested readers, 33rd-reader refusal, error cleanup,
writer exclusion, registration, overlapping CLI commands and busy put while show
is held. All 11 semantic mutants fail matching behavioral assertions: exclusive
reads, omitted writer slot scan, omitted reader writer probe, early slot release,
overflow admission, omitted undo exclusion, omitted unmarked exclusion, omitted
registration, bypassed gate, zero gate wait and reentrant writer. The initial
mutation harness produced syntax errors; those runs do not count. The corrected
harness preserves indentation and restores the exact source after every mutant.
The first broad run reports 4129 passes and two setup failures: existing tests
take the account-wide registration primitive nonblocking between queued setup
steps, racing other workers. Both direct setup acquisitions now wait at most
20 seconds; their exclusion assertions are unchanged. All 68 lock scenarios then
pass with four workers (17.64 seconds).

Validation: lint, typecheck, architecture and KB check pass. The requested complete
v3/MCP/deletion-wave selection passes **4131 tests in 532.92 seconds**, with four
workers. Eval record format checks pass **47 tests**. Verdict: adopt the shared
reader protocol; all admission, exclusion, capacity and cleanup scenarios pass.
Existing test file extended (797 lines); v1, KB entries, pins and
shelf unchanged. No Git operations and no just check. WHAT ELSE: coordinator full
gate, independent review and decision-entry record remain with the coordinator.
At that point ogy-nemga proposed isolating parent/spawned test metadata; the
subsequently merged ogy-oarel (#152) supplies that isolation and supersedes it.
The current branch removes the setup waits and uses oarel's existing seam and
fixture; neither is lha9 work. The counts above describe the earlier run only.
This evidence makes no throughput, fairness or agent-performance claim.
Record: ogy-lha9.
