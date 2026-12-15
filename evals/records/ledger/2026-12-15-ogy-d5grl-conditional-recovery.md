### ogy-d5grl Conditional publication recovery (2026-12-15)

Question: can interrupted mutable publication preserve and report independent values,
retire resolved work and retry unreadable work without permanent conflict refusal?
Primary metric: all specified preservation/reporting scenarios across both layouts;
adopt only with green scenarios and seven detected seeded mutations. This is a
deterministic engineering regression, with no model arms or agent-performance claim.
Protocol and limits: evals/ogy-d5grl-recovery/README.md.

Stage 1's frozen red baseline is 0/2 independent merge preservation, 0/2 third-value
preservation and 4/4 before/after comparisons (the failing-first record is retained).
Stage 2 filters byte-identical mutable candidates after required inspection, preserves
permissions on live replacement, and journals history-only writes. One strictly decoded
versioned sequence format owns exact before-bytes, mode, full after digests and immutable
evidence. One restore rule is shared by live rollback and recovery. Before-images keep
metadata; third values survive with stdout/MCP notices and are retired; unreadable paths
retain unresolved evidence and refuse by path until the next successful read.

The initial broad run found six exact-rollback failures: owned content was retained
unnecessarily because an existing event referenced the restored live entry. The fix checks
whether a live entry satisfies the reference before preserving owned content. The 167-test
base-chain, mutation and journal run passes, including the merged-event retention case.
The persistent-read guarantee changes from immediate restoration despite failed comparison
to evidence preservation followed by self-healing after reads succeed; this explicitly
supersedes the earlier persistent-read observation in evals/ledger.md.

All seven mutations were applied independently, observed failing and restored: remove
filtering (1 failure); invert after comparison (4); silence report (4); absence as empty
bytes (2); skip required inspection (4); post-replacement chmod (1); delay journal retirement
until all paths succeed (1). The retirement test proves that kept paths cannot later replay
when another path remains unreadable. No mutation remains. The seven mutations were repeated on final source; the final
post-restoration regression and eval-record selection passed 102 tests (150 deselected).

Validation: the requested broad pytest selection passed 4593 tests in 325.72 seconds.
Its collection preceded the last readable-invalid-live guard; that final guard and the
base-chain/mutation/journal scenarios passed 169 tests in 7.88 seconds. Two simultaneous
publication suites, each with its own private TMPDIR, passed 100 tests each (42.61 and
42.68 seconds). just lint, just typecheck, just arch (8 contracts) and just ogy check
pass. Snapshot stays 397 lines; all touched files and functions meet the 400/80/800 caps.
No workspace Git operations, just check, credential reads or ~/.cache/ogy access were performed.
The coordinator retains the full-gate and integration steps; ogy-d5grl remains in progress.

WHAT ELSE: ogy-31086 tracks ownership witnesses for identical independent after-bytes;
ogy-sqlcp tracks inspected owner reconciliation of unresolved or old-format journals.
The accepted byte rule and upgrade boundary are documented in design-v3.md and the eval
README. No witnesses or reconciliation command were built. The old-reader boundary uses
a strict-shape test of its mapping guard, rather than retaining an old decoder.

Record: ogy-d5grl.
