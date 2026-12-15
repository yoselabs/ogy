### ogy-lha9 Admission failure releases reader ownership (2026-12-15)

**Untested as an agent eval**. Correction to the earlier
[shared-reader observation](2026-12-15-ogy-lha9-shared-read-lock.md): its cleanup
claim did not cover release errors during reader admission. Question: after
either writer-probe or gate release raises OSError, can a writer immediately
enter in the same process? Primary metric: successful writer acquisition in both
cases. Adoption requires both plus the requested concurrency and v3 regressions.

Before: 0/2 subsequent writers enter, both blocked by a leaked read-0 slot.
After retaining cleanup ownership through both exits: 2/2 enter. An in-memory
premature-handoff mutant is detected by both cases. A second mutant transfers
after probe cleanup but before gate cleanup; only the gate case fails. Both
mutants fail at writer acquisition, not syntax or import. Focused suite: 83 passed in
16.45 seconds. Two simultaneous four-worker storage-lock runs: 66/66 passed in
8.76 seconds and 66/66 passed in 8.84 seconds. Lint, typecheck, architecture and
KB check pass.

Requested v3/MCP/deletion-wave selection: 4145 passed in 261.14 seconds with four
workers. Eval record checks: 52 passed, separate Git merge scenario deselected.
Verdict: both admission-release failure paths and the requested regressions meet
the adoption rule.

Namespace isolation and override validation belong to the already merged
ogy-oarel, not this change. The earlier record's bounded setup waits have been
removed; main's private fixture supplies isolation. No throughput, fairness or
agent-performance conclusion. Coordinator full gate and acceptance remain;
pre-upgrade writer exclusion and external override ancestry remain separate beads.
Record: ogy-lha9.
