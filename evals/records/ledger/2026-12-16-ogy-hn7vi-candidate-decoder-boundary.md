### ogy-hn7vi Candidate decoder boundary (2026-12-16)

Question: can unrelated malformed YAML crash first entries-layout publication?
Primary metric: layout regression failures; adopt only at zero failures with
the narrow-catch mutation caught, deterministic 64-candidate selection, no
oversized candidate opens and genuine evidence still refusing publication.
Engineering regression, untested as an agent eval. Before implementation:
11 failures, 10 passes among 21 added cases. KeyError and RecursionError escape
from flow, history/events and history/content candidates; syntax errors pass.
After implementation: all 110 layout cases pass. Narrowing only the broad
catch back to the previous exception list yields six crash failures and three
syntax-control passes; restoring it returns 110 passes.
One reader-decoder boundary handles ordinary Exception failures, explicitly
re-raising MemoryError; KeyboardInterrupt and SystemExit also propagate.
Sorted shallow discovery fixes the 64-candidate order. A stat-first 1 MiB
limit skips oversized files without opening them, still consuming the budget.
Eval: evals/v3-publication-layout/README.md. Large-YAML bead: ogy-0umun.
WHAT ELSE: history-only child bootstrap remains filed as ogy-aul1b;
evidence beyond the 64-candidate budget can still be missed, and shallow
metadata sorting scales with directory width. No recovery changes.
Validation: lint, typecheck, arch (8 contracts) and ogy check pass. Broad
v3/MCP/publication/process/layout/contracts/eval-merge: 4,897 passed, -n 4,
309.52 seconds. Simultaneous publication selections: 318 each, 49.09/48.90
seconds, separate private TMPDIRs and lock namespaces. The oversized-open
assertion was moved outside the decoder boundary after these selections;
the final 110-case layout rerun passes in 2.60 seconds, lint/types green.
ogy-0umun closed as requested; ogy-hn7vi remains in progress for coordinator
full gate/integration. No Git operations or just check. Caps: source 195/378,
layout tests 655; test_v3_publication.py untouched.
Record: ogy-hn7vi.
