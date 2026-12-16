### ogy-hn7vi Bounded parent evidence (2026-12-16)

Engineering observation, untested as an agent eval. Question: does parent
protection preserve legitimate sibling publications with bounded I/O?
Adopt at zero scenario failures and no recursive sibling scans/content opens.
Before source changes: 15 new failures, original 15 passing. After: 38 passing.
Two cost arms add 900 YAML files under an unrelated tree: unknown kind adds zero
directory scans and zero opens; valid kind adds one immediate-child scan and
zero opens. No deeper scan. Equality is measured around the dispatcher put,
including staging and publication. This is a deterministic bound, not a timing
claim. All three evidence-deletion mutations fail their named scenarios (1/2/1),
restored to 38 passing. Explicit lint/typecheck/arch/ogy checks pass.
Concurrent publication/layout/journal/process runs pass 246 cases each in
89.03s and 89.96s (-n 4, final implementation), with independent private TMPDIRs. Separate process
selection passes 10 cases. First broad run: 4,805 passed and one storage
predicate-contract failure. Final implementation uses shared inspect_path with
explicit file modes; storage plus layout passes 106 cases, with repeated
1/2/1 mutation failures, all restored. Final broad v3/MCP/publication/process/
layout/contracts/eval-merge run: 4,816 passed (-n 4) in 290.61s, private TMPDIR.
Adopt: zero remaining regression failures and the bounded I/O assertions pass.
See evals/v3-publication-layout/README.md for harness corrections and frozen cases.
Record: ogy-hn7vi.
