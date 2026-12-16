### ogy-hpkmp Switch plan: every v1 row that goes at the switch, with exact files (2026-12-16)

Question: can the switch (ogy-slr7m) be one mechanical pull request? Primary metric: every one
of the thirteen rows has its exact files, shared edits, v3 keeper and deletion wave written
down, and each named path exists. Adoption rule: no named path missing; waves match
`docs/thoughts/v1-retirement.md`.

Scenario: D-A34, D-B1 to D-B4, D-B7 to D-B9, D-B13 to D-B17 from `docs/thoughts/one-version.md`.
Plan only: nothing deleted, no source or test changed.

Results: `docs/thoughts/switch-plan.md`; a script checked that every backticked path exists
(the one glob names the v3 MCP tests) and that module waves agree with the deletion-wave table.
Four rows need a decision first (D-B14, D-B15, D-B4, D-B3) and are listed.

Verdict: adopt as a plan. Untested: the switch itself.
Record: ogy-hpkmp.
