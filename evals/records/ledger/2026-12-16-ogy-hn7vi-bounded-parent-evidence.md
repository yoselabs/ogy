### ogy-hn7vi Bounded parent evidence (2026-12-16)

Question: preserve direct parent evidence without applying reader restrictions
to unrelated siblings. Primary metric: publication-layout scenario failures.
Adopt with zero failures, bounded sibling I/O, all three deletion mutations
detected, and requested explicit validation passing. Engineering regression;
untested as an agent eval, no model comparison. See
evals/v3-publication-layout/README.md for scenarios and harness corrections.
Control: recursive parent reader callbacks; treatment: names and directory
shape only, with shared reader kind/id validators and history constants.
Red: 15 failures, original 15 passing. Green after expanded controls: 38 passed.
Undo deletion: one named failure; history deletion: two named failures;
direct-document deletion: one named failure. All returned 0 instead of 3.
Mutations restored; 38 pass again. Every pytest run has a private TMPDIR.
Explicit gates pass: just lint, typecheck, arch (8 contracts), ogy check.
Two simultaneous publication/layout/journal/process runs: 246 passed each,
-n 4, independent private TMPDIRs, 89.03s and 89.96s (final implementation). Separate process run:
10 passed. Earlier concurrent publication-only runs: 236 passed each.
First broad selection: 4,805 passed, one static-contract failure banning path
predicates. Replaced DirEntry predicates with shared inspect_path and explicit
file modes; focused storage plus layout: 106 passed. Repeated all three
deletion mutations on that implementation: 1/2/1 named failures, restored.
Final broad v3/MCP/publication/process/layout/contracts/eval-merge selection:
4,816 passed with -n 4 in 290.61s, private TMPDIR. Adopt the bounded guard.
Caps: storage lock 368 lines,
publication 174, history 296, snapshot 397, path inspection 48, layout tests
428; longest function 51. test_v3_publication.py remains untouched (792 lines).
WHAT ELSE: existing ogy-sqlcp owns already-stranded journal reconciliation.
No recovery implementation changes; full gate and integration stay with coordinator.
Waiting terms: 0. Dropped: 126 existing records (26 plain removals, 29 delegated
answers, 68 notes, 3 cleared statements). Recorded 0 answers, 0 with a note.
No workspace Git operations, just check, credentials or account ogy-cache access.
Record: ogy-hn7vi.
