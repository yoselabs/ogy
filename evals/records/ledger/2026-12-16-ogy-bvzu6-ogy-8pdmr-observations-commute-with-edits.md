### ogy-bvzu6, ogy-8pdmr Observations commute with edits; a prescribed decision keeps its put evidence (2026-12-16)

Deterministic regression only; **agent eval untested**. Question: can an answer that only observes a target (before and after
the same, no base) merge with an independent edit of that target without a false fork, while identical independent edits
to a decision an option prescribes stay visible as a fork? Primary engineering metric: the pending-observation-plus-put
merge loads with no fork and the prescribed-decision merge reports a fork naming it, in both layouts. Adoption rule: both
pass, removing either history rule makes them fail, and the full v3 suite and `just check` pass.

Rules (only answer events can observe; a hand-made put with equal before and after still cannot order a competing change): `answerable` now returns `Answerable(named, wild)`: a decision entry is evidence when an option names it (the
earlier blanket exclusion of decisions made two sessions' identical edits to a prescribed decision vanish on a switch,
ogy-bvzu6); a whole-map fill covers every entry except decisions (an unrelated decision patch no longer writes a based put).
`validate_order` skips a pair of participants of one target when exactly one only observes it, and `validate_chains` no
longer demands that an observation follow the target's roots (ogy-8pdmr: a pending observation beside an independent
put made the whole snapshot unreadable). Two competing observations of one decision (two answers) stay a fork.
Verified by mutation: dropping the commute rule fails two tests, dropping the chain exemption fails the pending test.
Not covered: observation-only pairs where the edit side is a convert or loss (same code path, no separate test).
Record: ogy-bvzu6, ogy-8pdmr.
