### ogy-lha9 Shared-reader exclusion (2026-12-15)

Historical observation before the merged ogy-oarel namespace isolation. See
[the integration observation](2026-12-15-ogy-lha9-admission-cleanup.md) for current
branch results; isolation and override validation belong to oarel, not lha9.

**Untested as an agent eval**. Question: do established-base readers overlap while
conflicting writes remain excluded? Primary engineering metric: shared-read
admission with preserved exclusion; adoption requires success in both layouts,
bounded capacity and release on failure or process death. The original code
refuses the second spawned reader. The changed protocol passes 68 lock scenarios,
including concurrent check/show and put refusal while a CLI read is held.

Observed capacity is 32 concurrent nested reads; reader 33 receives BusyError.
Independent-process readers overlap in both layouts and normal exit or SIGKILL
releases the slot. Unmarked and retained-undo reads remain exclusive and reserve
registration; established reads allow unrelated registration. A waiting writer
excludes new reads, and gate acquisition waits briefly or returns busy.

11/11 semantic mutants are detected by behavioral failures (syntax-error runs are
excluded). The first broad run has 4129 passes and two registration setup races;
bounding the existing direct setup acquisitions to 20 seconds fixes those races,
then 68/68 lock scenarios pass with four workers in 17.64 seconds.
Requested broad v3/MCP/deletion-wave selection: **4131 passed in 532.92 seconds**
with four workers. Eval record format: **47 passed**. Verdict: adopt; admission and
exclusion meet the stated rule. Lint, typecheck, architecture and KB check pass.
No throughput or fairness measurement; no agent-performance conclusion.
Coordinator full gate and independent review remain.
Record: ogy-lha9.
