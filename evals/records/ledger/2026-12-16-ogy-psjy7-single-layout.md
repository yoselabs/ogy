### ogy-psjy7 Single entries layout (2026-12-16)

Question: can v3 use one entries document root for both directory spellings while
preserving acknowledged data and publication exclusion? Primary metric:
layout-dependent incorrect acknowledgements or loss of acknowledged data. Adopt
at zero, with the regression scenarios passing and five requested mutations
caught. Engineering regression; untested as an agent eval, no model arms or
statistical claims. Protocol and mutation targets: evals/v3-single-layout/README.md.
Control is PR1's entries fixtures on the dual-layout implementation. Treatment
selects R once at the directory boundary, always stores the envelope beside it,
and deletes layout prediction, sibling candidate decoding and its count/byte
budgets. Legacy refusal probes only fixed names through non-following metadata;
it names ambiguous kind children and ignores those siblings when R exists.
The exact old DIRECT undo identity refuses reads and publication, preserving the
journal for recovery by the previous binary. Existing entries journal identities
and history-only byte preservation remain required.
Red: 30 failures in the new single-layout scenarios; revision red: seven failures
and one passing control. Intermediate requested broad runs: 288 failed / 3,975
passed / seven errors, then four failed / 4,273 passed while callers and relative
repository resolution were corrected. Final requested broad: 4,279 passed in
268.40 seconds, private TMPDIR and -n 4. Focused safety/CLI/storage: 418 passed;
final answer/revision/lock/single-layout selection: 120 passed; single-layout
file: 36 passed, including opposite-alias history-only interruption/recovery.
All five independent mutations were caught: basename-root 1 failure, legacy
refusal removed 24, old DIRECT undo removed 3, boundary recheck removed 1,
unresolved alias digest 3. Treatment restored after each. Primary metric: zero
observed incorrect acknowledgements or loss of acknowledged data. Verdict: adopt
the engineering change; untested as an agent eval.
MCP/positionals/convert-answer: 160 passed; convert: 245 passed. T1 replay without
--write: 38 entries, four parameters, fourteen handling/timing findings. Frozen
counts unchanged: C4a 14, C4b 17, C5d 12, C5f 2, C6a 1, C8a 5. Ruff check and
format pass; pyrefly zero errors (459 configured suppressions); all eight import
contracts kept. KB check zero findings, 33 owner waits, 126 existing dropped
records unchanged. Recorded today: zero answers, zero with a note.
Net production delta -19 lines; net test delta -453, including 316 new lines.
The eval README lists every changed file and deleted mechanism-specific test.
The coordinator owns the full gate and integration; just check was not run.
WHAT ELSE: ogy-aul1b closes with history-only alias, interruption/recovery and
legacy-refusal coverage because no unmarked child registration remains.
ogy-0umun is already closed; its candidate byte limit is deleted. ogy-sqlcp stays
open for older inaccessible journals. Historical DIRECT revisions, including
diffs across them, are unreadable by this reader. PR1's fixture regression record
is preserved; this record covers the production simplification and replacement
regressions, not an agent-eval result.
Record: ogy-psjy7.
