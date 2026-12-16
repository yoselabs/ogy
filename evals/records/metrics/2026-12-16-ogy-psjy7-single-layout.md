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
First-round verdict (superseded by Astra's four blockers and Round 2 below):
proposed adoption at zero errors in that selection with five mutations caught.
Untested as an agent eval; the coordinator owns
the full gate, which was not run. Files and exact deletions are listed in the
eval README. KB has 33 owner waits and 126 existing dropped records; no answers
were recorded today.
First-round WHAT ELSE correction: ogy-aul1b closure was premature. Legacy refusal
closes its exact direct-parent reproduction; Round 2's ancestor rule closes the
history-only nested-put case that remained possible after Round 1.
ogy-0umun is already closed, ogy-sqlcp remains, and historical DIRECT revisions
are intentionally unreadable. Existing PR1 observations are preserved.
Round 2: Astra found four blockers, invalidating the general first-round zero-error and
adoption claims. The nested-base walk was inference again: sibling file decoding and
sibling-base recovery refusal, missed history-only ancestors, plus a discovery-directory
write boundary. Replace decoding with the reserved-name structural rule over directory
names strictly above/below R, never contents or neighbouring subtrees. Use the same
discovered repository boundary resolver for readers, put, answers, receipts and publication.
Red: 12 failed, two controls passed before production edits; focused replacement run:
126 passed. Add mutations restoring content decoding (guarded facts/config/base.yml),
dropping the ancestor entries rule (history-only nested put), and passing the discovery
directory as boundary (CLI/HTTP entries pins). The exact aul1b direct-parent reproduction
is closed by legacy refusal; the history-only nested-put case by the ancestor rule.
First-round closure was premature. Recursive recovery cleanup remains unchanged for
coordinator-filed ogy-572cd. No full-gate claim; untested as an agent eval. Round 2 results
and protocol are in evals/v3-single-layout/README.md; first-round observations stay above.
Round 2 mutations caught: decoding walk one failure, ancestor rule one, repository
boundary two/one control passing, post-acquisition recheck one; all restored. Initial
broad: 4,291 passed/one storage-predicate guard failure, corrected with non-following
metadata inspection. Guard plus focused storage/publication/single-layout: 127 passed;
additional document/history base-name and facts/.locks recovery: three passed; separate
process/registration/recovery: 23 passed; eval records/scripts: 183 passed. Static checks
pass (ruff/format, zero type errors, eight import contracts). T1 replay: 38 entries,
four parameters, 14 call findings, frozen six counts unchanged. Production net -34
(+28/-62), tests net +21 (+213/-192) versus 9550c808; combined net -13. Caps hold,
snapshot.py unchanged at 392. Recorded today: zero answers, zero with a note. Current
status: 28 unanswered decisions, 126 unchanged dropped records.
Final Round 2 requested broad selection: 4,294 passed in 244.91 seconds, private
TMPDIR and -n 4. Exact relative-file CLI reproduction is covered. WHAT ELSE: no
unmatched requested case; ogy-572cd remains the coordinator's unchanged follow-up.
ogy-psjy7 stays in progress for the full gate and Astra re-review; no gate-green claim.
Astra round 2 found one more own-command brick: a base directory named like the parent's absent envelope (`put facts/base.yml`) after a history-only first save. Closed by refusing any ancestor named `base.yml` beside the `entries` rule; three tests fail without it.
Record: ogy-psjy7.
