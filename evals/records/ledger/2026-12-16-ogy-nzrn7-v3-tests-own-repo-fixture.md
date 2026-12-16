### ogy-nzrn7 v3 tests take a Git repository fixture of their own (2026-12-16)

Question: can the v3 tests (and the snapshot-template test) stop receiving `repo` and
`selected_repo` from the v1 plugin `tests/v1_fixtures.py`, so deleting that plugin with row A
breaks none of them? Primary metric: with `tests.v1_fixtures` removed from `pytest_plugins`, every
v3, MCP-v3, contract and template test passes; collected test ids identical before and after.
Adoption rule: ids identical, nothing weakened.

Scenario: `tests/conftest.py` gains `git_repo` (an initialised repository with one commit and no
ontology) and `selected_repo` (it plus a committed v3 constitution entry). Six test files
(`test_v3_git_reader`, `test_v3_cli`, `test_v3_snapshot`, `test_v3_answers`, `test_v3_storage_lock`,
`test_snapshot_templates`) take `git_repo` instead of the v1 `repo`; the v1 copy of `selected_repo`
is gone.

Results: 6,970 collected ids before and after, byte-identical; with the v1 plugin removed, 4,805 of
4,807 v3, MCP, contract and template tests passed and the 2 errors (`repo` in
`test_v3_storage_lock`) were fixed and rerun green. Bare gate: see the PR.

Verdict: adopt.
Record: ogy-nzrn7.
