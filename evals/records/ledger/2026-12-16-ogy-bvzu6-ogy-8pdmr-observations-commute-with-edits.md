### ogy-bvzu6, ogy-8pdmr Observations commute with edits; a prescribed decision keeps its put evidence (2026-12-16)

Deterministic regression only; **agent eval untested**. Question: can an answer that only observes a target (before and after
the same, no base) merge with an independent edit of that target without a false fork, while identical independent edits
to a decision an option prescribes stay visible as a fork? Primary engineering metric: the pending-observation-plus-put
merge loads with no fork and the prescribed-decision merge reports a fork naming it, in both layouts. Adoption rule: both
pass, removing either history rule makes them fail, and the full v3 suite and `just check` pass.

Rules: an ANSWER whose before and after of a target are equal and that carries no base for it only observes that target.
`validate_order` skips a pair of participants of one target when exactly one of them observes it and neither is an answer
of that target's own decision (a hand-made put with equal images still cannot order a competing change; two answers of one
decision always need an order, even when only one carries a base). `validate_chains` no longer demands that an observer
follow the target's roots (ogy-8pdmr: a pending observation beside an independent put made the whole snapshot unreadable).
Because observations commute, `answerable` no longer excludes decision entries: a decision is evidence like any entry, a
whole-map fill covers it, and a retained answer's targets stay covered except its own decision, which it only observes (ogy-bvzu6). Astra
round 1 found four blockers in the first version that excluded unnamed decisions; this version removes the exclusion.
Verified by mutation: dropping the commute rule fails two tests, dropping the chain exemption fails the pending test,
dropping the same-decision guard fails the two-answers test. Round 2 corrected the guard from any to all (an answer and an edit of its own decision commute); a confirmation of a based decision still forks with an independent edit (ogy-bvzu6 follow-up bead).
Not covered: observation-only pairs where the edit side is a convert or loss (same code path, no separate test).
Record: ogy-bvzu6, ogy-8pdmr.
