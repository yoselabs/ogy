### ogy-slr7m html export has a decision before v1 goes (2026-12-16)

Question: does the static HTML export (`serve --out`, `view`, `viewpage`) have an owner answer or a
proposal before the switch deletes it? Primary metric: `just ogy find` for the export finds an
answer or a decision; `just ogy check` ok.

Scenario: `just ogy find html export`, `serve --out` and `static page` found nothing; the board and
sync are answered by `v3-retire-sync-board` but the export is named separately in
`docs/thoughts/v1-retirement.md` section 8. New decision
`software/ontology/decision/v3-html-export` (options retire, port; proposal retire; owner not
asked yet); `docs/thoughts/switch-plan.md` names it as a precondition.

Results: the entry was written through `just ogy put`; `just ogy check` is ok. The decision sets
nothing, so check hints that its options set nothing (as for `v3-repeat-safety`). Untested: it
is a proposal, not an answer.

Verdict: adopt; waits on the owner.
Record: ogy-slr7m.
