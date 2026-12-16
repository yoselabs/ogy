### ogy-psjy7 Single entries layout (2026-12-16)

Question: does one entries layout prevent layout-dependent incorrect
acknowledgements or loss of acknowledged data? Primary metric: the count of
those errors; adoption requires zero with all regression scenarios passing and
five requested mutations caught. Engineering observation, untested as an agent
eval; no model comparison or performance claim. Protocol:
evals/v3-single-layout/README.md. Control uses PR1's entries fixtures and the
previous dual-layout reader/writer; treatment selects one document root and
replaces layout inference with bounded legacy and old DIRECT undo refusal.
Red: 30 single-layout failures; revision red: seven failures, one passing control.
Intermediate broad runs: 288 failed / 3,975 passed / seven errors, then four failed /
4,273 passed. Final requested broad: 4,279 passed in 268.40 seconds, private TMPDIR
and -n 4. Safety/CLI/storage focused: 418 passed; final answer/revision/lock/single
selection: 120 passed. The single-layout file has 36 passing cases, including two
opposite-alias history-only interruption/recovery cases. All five independent
mutations detected: 1, 24, 3, 1 and 3 failures respectively; treatment restored.
Observed layout-dependent incorrect acknowledgements or loss of acknowledged
data: zero. No statistical claim is made from these deterministic regressions.
T1 replay: 38 entries, four parameters, fourteen handling/timing findings; frozen
six counts unchanged. MCP/positionals/convert-answer 160 passed, convert 245 passed.
Ruff/format pass, pyrefly zero errors (459 configured suppressions), import-linter
eight kept contracts, KB zero findings. Net production -19 lines; net tests -453
including both new focused test files.
Requested mutations restore the basename-based root choice, remove legacy
refusal, remove old DIRECT undo lookup, remove the boundary recheck, or hash an
alias instead of resolved R. Each must fail the matching alias, refusal,
concurrency or lock-identity regression before treatment is restored.
Verdict: adopt the engineering change at zero observed primary-metric errors
with all five mutations caught. Untested as an agent eval; the coordinator owns
the full gate, which was not run. Files and exact deletions are listed in the
eval README. KB has 33 owner waits and 126 existing dropped records; no answers
were recorded today.
WHAT ELSE: ogy-aul1b closes with history-only alias and recovery/refusal coverage;
ogy-0umun is already closed, ogy-sqlcp remains, and historical DIRECT revisions
are intentionally unreadable. Existing PR1 observations are preserved.
Record: ogy-psjy7.
