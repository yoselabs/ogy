### ogy-au81g Four duplicated test helpers made one each (2026-12-16)

Question: can the v3 suite keep one definition each of the layout
parametrization, the tree-bytes helper, the CLI registration test and the replay
setup, with no test lost? Primary metric: collected tests and their ids.
Adoption rule: the collected ids are identical before and after (the three
registration cases may take the verb as id), and every test passes.

Scenario: [1] D-A1 (ogy-au81g): `LAYOUTS` was defined three times and written inline
169 more; it is now one marker in `tests/v3_records.py`. [2] D-A36 (ogy-yr0tv): three
recursive file-to-bytes helpers became one (`files`). [3] D-A20 (ogy-j15gk): three
twelve-line registration tests became one parametrized test over check, put and
show. [4] D-A37 (ogy-g9hw2): thirteen replay-setup lines repeated in two tests are
one helper; each test keeps its own assertions, including exit 3.

Arms: original versus shared helpers; tests only, no source file changed.

Results: 4,458 collected tests before and after; all ids identical except the
three registration ids, which are `[check]`, `[put]`, `[show]`; 4482 v3, mcp,
contract and deletion-wave tests pass; net 38 fewer lines in 38 test files.

Verdict: adopt. Deterministic refactor, not a model-quality measurement.
Record: ogy-au81g.
