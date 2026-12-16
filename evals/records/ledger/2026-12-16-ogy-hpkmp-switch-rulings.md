### ogy-hpkmp Four switch rows ruled or put to the owner (2026-12-16)

Question: are the four open rows of the switch plan (D-B3, D-B4, D-B14, D-B15) decided, or
written as a decision for the owner? Primary metric: each row marked decided or pending, with its
precondition named. Adoption rule: `just ogy check` ok and every named path exists.

Scenario: coordinator rulings for D-B3 and D-B15; D-B4 traced (`kindexample.py` is reached only
through `ops.run_kinds`, `commands.py:148`, not the board); D-B14 drafted as decision
`software/ontology/decision/v3-repeat-safety` (options port and drop, proposal port) written through
`just ogy put`. Its options set nothing: a rule entry cannot be written yet because a rule needs an
existing proof (put refuses an invented test), so the port option names the v3 check as the work.

Results: `just ogy check` ok; `docs/thoughts/switch-plan.md` marks two rows decided and two pending.

Verdict: adopt as a plan and a proposal; the owner has not answered the decision. Untested: the switch.
Record: ogy-hpkmp.
