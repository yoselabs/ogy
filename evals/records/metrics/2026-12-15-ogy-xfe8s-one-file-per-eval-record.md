### ogy-xfe8s Eval record merge conflicts (2026-12-15)

**Untested as an agent eval**. Metric: conflicts when two PRs each add an eval record, and records lost by the move. Before: every merge left each open PR conflicting on `evals/ledger.md` and `evals/metrics.md` (one full gate per PR per merge). After: 0 conflicts in the two-branch test, and 0 records lost (11 of 11 ledger, 7 of 7 metrics). No agent-performance metric measured. See [ledger](../ledger/).
Record: ogy-xfe8s.
