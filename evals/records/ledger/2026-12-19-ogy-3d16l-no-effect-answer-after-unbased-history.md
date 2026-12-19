### ogy-3d16l An option that sets nothing can be answered after unbased history on its decision (2026-12-19)

**Untested as an agent eval**; deterministic checker fix. Answering `settled` on `decision/every-reply-is-a-message` was refused R1 "history conflict: fork" because its history held an unbased event (a converted v1 `remove`) and a no-effect answer got no `follows` edge to it. `event_bases` now gives an answer a base and `follows` edges to earlier unbased events on its target even when the chosen option sets nothing; two answers to one unanswered base still fork.
Tests: tests/test_v3_no_effect_after_unbased.py.
Record: ogy-3d16l.
