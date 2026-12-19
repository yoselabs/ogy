### ogy-question-meaning-ignores-because Question meaning leaves out `because` (2026-12-19)

**Untested as an agent eval**; deterministic review change. Adding `because` links to about 130 answered decisions through `ogy put` (PRs 261 and 262; no `says`, option or answer touched) reopened 110 cards with "question meaning differs from <answer>", because `answer_changes` compared every decision field except `proposal` against the body recorded at the answer. A reason is not the question: no KB decision says a changed reason reopens an answer.

Change. `review_history.NOT_THE_QUESTION` is `{proposal, because}`; the question-meaning comparison skips both. `says`, `area`, `src`, `applies_to`, `uses`, `verify` and the options still reopen as before. Old answers need no rewrite: the comparison reads the stored before-body, not a stored hash.

Tests: tests/test_v3_question_meaning.py.
Record: ogy-question-meaning-ignores-because.
