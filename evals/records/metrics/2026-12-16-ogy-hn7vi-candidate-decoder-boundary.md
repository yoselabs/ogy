### ogy-hn7vi Candidate decoder boundary metric (2026-12-16)

Question: does speculative sibling decoding tolerate all ordinary decoder
failures while retaining genuine evidence and process/resource failures?
Primary metric: publication-layout regression failures. Adoption rule: zero
failures, narrow-catch mutation detected, deterministic selection and zero
opens for oversized candidates. Engineering observation, untested as an agent
eval; no model comparison or throughput claim. New scenarios: 11 red and 10
passing before implementation; complete layout suite: 110 passing afterward.
Mutation restoring the old exception list: six crash repros fail, three syntax
controls pass; restored implementation: 110 passing. Sparse files of 1 MiB + 1
byte are never opened; 64 such files consume the complete candidate budget.
Genuine small entries still refuse child publication. Explicit injected tests
cover KeyError, RecursionError, TypeError, ValueError, YAMLError, UnicodeError
and OSError; MemoryError, KeyboardInterrupt and SystemExit propagate.
This extends the decoded-parent-evidence observation with a byte bound and
complete ordinary-exception boundary. Sorting bounds neither directory width
nor metadata work. A file growing after stat is outside this probe's guarantee.
Eval: evals/v3-publication-layout/README.md; byte-cost follow-up: ogy-0umun.
Requested checks pass: lint, typecheck, arch8, ogy check. Broad selection:
4,897 passed (-n 4), 309.52 seconds. Concurrent publication selections:
318 passed each, 49.09/48.90 seconds; all private TMPDIRs/lock namespaces.
After these selections, the no-open assertion was strengthened to run outside
the decoder's broad catch; the complete layout rerun passes 110 cases in 2.60
seconds, lint/types green. Verdict: adopt; full gate remains the coordinator's.
Record: ogy-hn7vi.
