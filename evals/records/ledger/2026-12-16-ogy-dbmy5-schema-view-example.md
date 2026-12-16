### ogy-dbmy5 v3 schema view ends with one reference entry (2026-12-16)

Question: can `show --view schema <kind>` end with an entry of the kind from the one fixture
store, packaged, with no second copy? Primary metric: per kind, the example equals the fixture
file (trimmed to 30 lines) and ships in a built wheel. Adoption rule: all seven kinds pass; `all`
shows none.

Scenario: coordinator ruling (D-B4): agents write better entries when they can see one.
`src/ogy/v3/kind_example.py` reads `ogy/reference/tool-library-v3`, a link to
`tests/fixtures/v3/tool-library` (the base `test_v3_fixture_coverage` proves covers every kind).
`kindexample.py` (v1) goes at the switch with nothing to replace.

Results: seven parametrized tests pass (area, term, pain, decision, parameter, actor, flow); a
built wheel contains the fixture entries under `ogy/reference/tool-library-v3` (link resolved
into files). Whether agents write better entries is not measured here.

Verdict: adopt. Behaviour beyond the view unchanged, so no Astra round.
Record: ogy-dbmy5.
