### ogy-31e11-reviewed-members Area grant review boundaries (2026-12-15)

**Untested as an agent eval**; deterministic regression only. Question: can an
area grant authorize a decision the owner did not see in the reviewed membership?
Primary engineering metric: stale-review acceptances; adopt at zero, with fresh
review authorization, sorted membership and explicit empty membership preserved
in both entries and facts layouts. This corrects the earlier ogy-31e11 boundary:
membership must be captured by review, not computed separately by the writer.

Seven initial regressions failed before the fix: creation and move accepted stale
fingerprints in both layouts, alternative/empty membership was invisible, and
resealed membership from another area loaded in both layouts. The review now
computes every option's area membership once, displays it, and retains the same
mapping on its receipt card. The lock-held re-render binds those lines to the
submitted fingerprint; the answer writer reads its selected mapping without
recomputation. History compares retained membership directly with the decoded
reviewed mapping; receipt decoding also checks that the mapping matches its lines.
The first tampering tests expected refusal at history loading; decoding already
refuses them, so those tests now assert that earlier boundary.

Eight process-local mutations yield 28 expected failures: omit displayed membership
(4), omit the newcomer (4), omit empty areas (4), recompute in the writer (2), skip
retained comparison (2), skip display/mapping comparison (4), omit unchosen options
(4), and select another option's membership (4). Initial alias-binding mistakes in
two mutation probes were corrected before counting these results. Harness:
`/tmp/review_area_mutations.py`; no worktree source was mutated. Fresh owner and
delegated newcomer answers, empty-area choices and both alternatives pass.

Final validation: `just lint`, `just typecheck`, `just arch`, `just ogy check` and
all 3,832 requested v3/MCP/retirement cases pass (275.68 seconds). The first broad
run had only the four already-corrected tampering assertions red; the final run
uses the corrected assertions. Changed files satisfy the source/function/test caps.
No goldens changed: existing frozen review cards have no area grants. No new test
file, v1-retirement row, authority rule, publication or snapshot-opening change;
no Git operation or `just check`.

WHAT ELSE: coordinator full gate/replay. CLI renewal now uses slice 25's reviewed switch
(see ogy-31e11-cli-renewal). Legacy
receipts without reviewed membership, including pre-fix sealed membership without
the new displayed mapping, remain on ogy-q9yzy; no upgrade path added. The optional
Astra retained-membership comparison is included, so no new bead is needed for it.

Record: ogy-31e11-reviewed-members.
