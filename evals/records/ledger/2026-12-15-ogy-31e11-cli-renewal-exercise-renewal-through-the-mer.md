### ogy-31e11-cli-renewal Exercise renewal through the merged CLI (2026-12-15)

Question: does a reviewed owner CLI switch renew an area grant for a later member?
Primary engineering metric: wrong renewal or authority verdicts; adopt at zero in
entries and facts. Untested as an agent eval; deterministic regression only.

The old test failed in both layouts after the slice 25 merge because it expected
the obsolete switching diagnostic. The replacement gives the fixture two options
granting the same area, answers the first, creates `later` with CLI put, and uses
CLI review and answer to switch to the second. The printed review lists `later`
and the displaced grant; the retained membership includes `later`, the new grant
covers both members, and the old event covers neither. A delegated CLI answer for
`later` succeeds. No fabricated renewal event, manual seal or history replacement
remains in this scenario. Same-option answers are refused by the existing transition.

Both renewal cases pass; the requested focused suite passes 211 cases in 29.11
seconds. Lint, typecheck, architecture and ogy check pass. The final requested
v3/MCP/retirement suite passes all 3,918 cases in 372.72 seconds (four workers).
Design and roadmap now describe the exposed CLI switch. This corrects the earlier
ogy-31e11 and ogy-31e11-reviewed-members claims that CLI renewal was unavailable.
No production code, authority rule, goldens or new test files changed.

WHAT ELSE: coordinator full gate/replay and existing legacy membership follow-up
ogy-q9yzy. No Git operations or just check; bead stays in progress for coordinator.

Record: ogy-31e11-cli-renewal.
