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
observed incorrect acknowledgements or loss of acknowledged data in that selection.
The first-round adoption verdict is superseded by Astra's four blockers and Round 2 below;
untested as an agent eval.
MCP/positionals/convert-answer: 160 passed; convert: 245 passed. T1 replay without
--write: 38 entries, four parameters, fourteen handling/timing findings. Frozen
counts unchanged: C4a 14, C4b 17, C5d 12, C5f 2, C6a 1, C8a 5. Ruff check and
format pass; pyrefly zero errors (459 configured suppressions); all eight import
contracts kept. KB check zero findings, 33 owner waits, 126 existing dropped
records unchanged. Recorded today: zero answers, zero with a note.
Net production delta -19 lines; net test delta -453, including 316 new lines.
The eval README lists every changed file and deleted mechanism-specific test.
The coordinator owns the full gate and integration; just check was not run.
First-round WHAT ELSE correction: ogy-aul1b closure was premature. Legacy refusal
closes its exact direct-parent reproduction; Round 2's ancestor rule closes the
history-only nested-put case that remained possible after Round 1.
ogy-0umun is already closed; its candidate byte limit is deleted. ogy-sqlcp stays
open for older inaccessible journals. Historical DIRECT revisions, including
diffs across them, are unreadable by this reader. PR1's fixture regression record
is preserved; this record covers the production simplification and replacement
regressions, not an agent-eval result.
Round 2: Astra found four blockers; the nested-base walk was inference again,
decoding unrelated sibling files and refusing sibling-base recovery, missing history-only
ancestors, and confusing the repository discovery directory with its boundary. The
first-round zero-error/adoption claim was limited to its regressions and did not establish
correctness. Replace the walk and `envelope_root` decoder with the reserved-name structural
rule: no `entries` directory strictly above or below R; inspect directories only within R,
without following links or opening files. The writer now shares the reader/answer/receipt
repository resolver; publication containment uses its discovered repository root.
Red: 12 failures, two controls passing before production changes. Focused replacement
storage/publication/single-layout run: 126 passed. Add mutations restoring the decoding
walk (`facts/config/base.yml`), dropping the ancestor rule (history-only nested put), and
passing the discovery directory as boundary (CLI/HTTP entries pin).
Legacy refusal closes aul1b's exact direct-parent reproduction; the ancestor rule closes
its history-only nested-put case. Its first-round closure claim was premature. Recursive
recovery cleanup is unchanged; coordinator-filed ogy-572cd owns the non-blocker. No full
gate or integration claim; untested as an agent eval. Full protocol and follow-up results
remain in evals/v3-single-layout/README.md.
Round 2 mutations detected and restored: content walk one failure, ancestor rule one,
repository boundary two failures/one control passing; post-acquisition recheck one.
Initial broad run: 4,291 passed/one storage-predicate guard failure; replace `is_dir`
with non-following metadata inspection. Guard plus storage/publication/single-layout:
127 passed; extra base-named document/history and facts/.locks recovery controls: three
passed. Separate process/registration/recovery: 23 passed. Eval records/scripts: 183
passed. Ruff/format, zero type errors and eight import contracts pass. T1 replay retains
38 entries/four parameters/14 call findings; frozen six counts unchanged. Round 2
production +28/-62 (net -34), tests +213/-192 (net +21), combined net -13 versus 9550c808.
Caps hold; snapshot.py remains 392 lines. No new KB answers; status has 28 unanswered
decisions and 126 dropped records (26 removals, 68 noted, 29 delegated, three clearances).
Final Round 2 requested broad selection: 4,294 passed in 244.91 seconds, private
TMPDIR, -n 4. Exact relative-file CLI reproduction is covered. WHAT ELSE: no unmatched
requested case; ogy-572cd remains unchanged for coordinator follow-up. ogy-psjy7 stays
in progress for the full gate and Astra re-review. No just-check/gate-green claim.
Astra round 2 found one more own-command brick: a base directory named like the parent's absent envelope (`put facts/base.yml`) after a history-only first save. Closed by refusing any ancestor named `base.yml` beside the `entries` rule; three tests fail without it.
Record: ogy-psjy7.
