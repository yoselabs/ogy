### ogy-3qnkq The card names an explicit ancestor deletion as a replacement (2026-12-15)

Question: does the card classify removals under an explicit null ancestor as replaced?
Primary engineering metric: misclassified lines. Adoption: zero across both layouts and
both answer surfaces, plus one control that a real reversion stays reverted.
**Deterministic regression only; untested as an agent eval.**

Failing first: 4 of 6 new cases; after the one-condition change in
`classified_effects` all 6 pass, with the 298 neighbouring switch, pending and card
cases. No golden changed; no agent-effectiveness claim.
Record: ogy-3qnkq.
