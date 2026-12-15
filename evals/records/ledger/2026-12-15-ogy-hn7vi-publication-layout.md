### ogy-hn7vi Publication preserves the locked root (2026-12-15)

Question: can a format-file install change the locked physical base identity?
Primary metric: root-identity regression failures; adoption requires zero with
pre-mutation refusal, preserved reads and successful normal-layout controls.
Engineering regression, untested as an agent eval. The two real-command repros
failed before the fix with nested-base overlap and incomplete rollback exception
groups; four normal-layout controls passed. Eight scenarios pass with the shared
post-publication layout calculation. Removing the single pre-check call kills
both repros again (2/2 failures), then restoring it returns the guard.

Eval: `evals/v3-publication-layout/README.md`. Lint, typecheck, architecture (8
contracts) and ogy check pass. Four-worker v3/MCP/publication/contracts/eval-merge
selection: 4,610 passed in 320.62 seconds. Two simultaneous four-worker
publication runs: 110 passed each (48.02 and 47.98 seconds), independent private
TMPDIRs. All pytest runs used private TMPDIRs. Verdict: preventive guard meets
the requested engineering checks; full gate and integration remain with the
coordinator, bead in progress. No workspace Git operations, full gate or account
cache access. Follow-up: already damaged
bases require journal inspection/reconciliation under ogy-sqlcp (case added as a
bead comment); the guard prevents new damage. Recovery code is untouched.
Record: ogy-hn7vi.
