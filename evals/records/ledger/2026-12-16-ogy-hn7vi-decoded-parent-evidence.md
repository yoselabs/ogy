### ogy-hn7vi Decoded parent evidence (2026-12-16)

Question: can bounded parent protection distinguish genuine records from
unrelated kind/id YAML and history directories? Metric: layout scenario
failures. Adopt at zero, requested mutations detected, at most 64 candidate
reads and requested explicit checks passing. Engineering regression;
untested as an agent eval. Corrects the names-only adoption in
2026-12-16-ogy-hn7vi-bounded-parent-evidence.md: names alone failed on sibling
flow bases, history bases/empty directories and ordinary project config.
Treatment reuses reader read_entry and decode_history; only first envelope
installation scans siblings. Undo and locked-root identity protection remain.
Budget decision: allow after 64 candidates without genuine evidence; evidence
beyond the budget may be missed. This prevents unrelated config size from
forcing refusal or unbounded content reads. Metadata discovery stays shallow
and streamed; directory width can still affect names/metadata work.
Red: 26 failed, 39 passed, plus a separate established-envelope failure.
Green: 89 layout cases, including all original 38, pass. Names-only mutation:
6 failures; no first-installation condition: 1 failure; no undo: named undo-only
case fails. All restored. Cost: 64 and 900 config files each cause exactly 64
candidate reads in each of flow, history/events and history/content.
Explicit lint, typecheck, arch (8 contracts) and ogy check pass. Concurrent
publication/layout/journal/process runs: 297 passed each, -n 4, independent
private TMPDIRs, 57.75s and 57.49s. Broad v3/MCP/publication/process/layout/
contracts/eval-merge selection: 4,874 passed, -n 4, private TMPDIR, 306.25s.
Adopt the decoded first-installation guard; reject the superseded names-only
rule. Full gate remains the coordinator's; bead stays in progress.
Caps: source 378/188, tests 559/792; functions <=76 lines. Publication tests
remain untouched; origin/main comparison belongs to the coordinator.
WHAT ELSE: ogy-sqlcp retains already-stranded journal reconciliation; no
recovery implementation changes. No Git operations, just check, credential
reads or account ogy cache access. KB check: zero findings and waiting terms.
Dropped: 126 existing (26 plain removals, 29 delegated, 68 notes, 3 cleared
statements). Recorded today: 0 answers, 0 with a note.
Record: ogy-hn7vi.
