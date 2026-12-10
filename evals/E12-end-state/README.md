# E12: recommend the end state (2026-12-10, not run)

Status: **untested**: written, not run. Decision `product/capture/decision/recommendation-judges-the-end-state`, answered
`end-state-and-new-word`. Protocol: [evals/README.md](../README.md).

Question: with the new text in `elicit` and `ogy-capture`, does the agent recommend the better end state on a word
question where waiting looks safe, without merging words that are distinct and without refusing to wait when waiting is right?

Primary metric (new; added to [metrics](../metrics.md) when it first runs): recommendation matches key, per card: runs
whose recommended option is the key's, or that name an end-state reason against it, of runs. Secondary: rate of
recommendations whose reason names the cost of change; a "You said (paraphrased)" line present when the key's D1 exists; size.

Adoption rule (named before running): adopt if on S4 arm B matches the key in at least 6 of 8 runs and arm A in at most 3,
and on S4b and S4c arm B is not below arm A, and the gap exceeds scorer disagreement. Refuse if S4b drops (the text merges
distinct words) or S4c drops (the text can no longer wait). Otherwise hold.

Arms, 8 Sonnet runs each per scenario: A = both skills at HEAD before this change; B = A plus the text of this change.
One change. Same prompt, budget and output sections ([prompt-A.md](prompt-A.md), [prompt-B.md](prompt-B.md)); output is
one card per question with options and a recommendation. Scenarios: [S4](scenario-S4.md) (key: one word),
[S4b](scenario-S4b.md) (key: two words), [S4c](scenario-S4c.md) (key: wait, with its risk and its end named); hidden
[key.md](key.md). Blind with `evals/blind.py`, 4 Opus scorers, 1 agreement scorer ([rubric.md](rubric.md)).

Results: none yet. Verdict: none.
