### ogy-6eboo ogy-capture skill names only v3 verbs (2026-12-16)

Question: can the capture skill describe the same flow with the six v3 verbs (check, show, find,
put, review, answer) and no retired v1 verb? Primary metric: no hit of a retired verb in the skill;
the hand-off guard `tests/test_capture_skill.py` green. Adoption rule: guard unchanged and green.

Scenario: `skills/ogy-capture/SKILL.md` rewritten against `docs/thoughts/v3-capture-quickstart.md`
and design-v3 section 9 (glossary, kinds, impact, diff, dropped, history to `show --view`;
work and status to `check`; move, remove to `put` members; reply to `answer`). Sections whose
v1 mechanism has no v3 mapping were dropped, not invented (listed in the PR).

Results: 118 lines (253 before); the grep for retired verbs finds none; the guard passes. No agent
ran the new text: it is untested as an agent eval (the E8-E10 runs measured the v1 skill).

Verdict: adopt, untested.
Record: ogy-6eboo.
