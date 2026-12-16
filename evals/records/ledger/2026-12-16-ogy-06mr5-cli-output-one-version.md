### ogy-06mr5 v3 CLI output, batch reading and verb hooks have one version each (2026-12-16)

Question: do the seven finding-output lines, the three corrupt-base footers, the two batch readers
and the nine no-op verb hooks (D-A18, D-A32, D-A14) collapse to one each with byte-identical output?
Primary metric: the existing v3 CLI, help-frozen, findings, readiness, put, answer and MCP tests
unchanged and green. Adoption rule: no test edited, none weakened.

Scenario: new `src/ogy/v3/command_output.py` (`print_findings`, `read_batch`, `plain_value`);
`cli.hook` returns a verb's `normalize` or `static`, or a function answering `None`; six verbs lose
their empty hooks. In `check --ready` the integrity test is no longer computed twice.

Results: 4778 of the targeted v3, MCP and contract tests passed; the 26 errors and one failure of
that run came from machine pressure (the same files pass alone). Bare gate: see the PR.

Verdict: adopt.
Record: ogy-06mr5.
