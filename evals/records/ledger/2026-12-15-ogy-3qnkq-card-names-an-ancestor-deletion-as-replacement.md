### ogy-3qnkq The card names an explicit ancestor deletion as a replacement (2026-12-15)

Deterministic regression only; **untested as an agent eval**. Question: when an option
sets a mapping to null, does the review card label the removal of every field under it
as replaced by that choice, not as a reversion of an earlier answer? Primary engineering
metric: wrong classifications in the card for the set, independent patch of chose and
heard, then clear sequence. Adoption requires zero in both layouts and both answer
surfaces, with a genuine reversion still labelled reverted.

Four cases failed first (replace-labelled lines were printed as reverted); the two
controls passed. One condition in `transitions.classified_effects` changed: a path counts
as prescribed when the incoming option prescribes null at that path or at any ancestor of
it (it matched only the exact path and a whole-entry null). No function was added or
deleted; activation is unchanged (disclosure only). `tests/test_v3_card_ancestor_label.py`
(6 cases) passes, with the 298 switch, pending and card cases around it. No goldens changed.
No Astra round was run for this one-line classification change; the coordinator's replay of
the reconstruction covers it.
Record: ogy-3qnkq.
