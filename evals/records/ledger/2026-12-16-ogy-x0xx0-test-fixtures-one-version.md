### ogy-x0xx0 Seven duplicated test fixtures made one each (2026-12-16)

Question: can the v3 suite keep one fixture each for the answer CLI call, history
persistence, frozen-fixture copy, nested remote-policy base, lock contender,
later description and single-answer choose, with no test lost? Primary metric:
collected tests and their ids. Adoption rule: ids identical, every test passes,
no assertion removed.

Scenario: D-A11 (ogy-x0xx0), D-A12 (ogy-rxul8), D-A15 (ogy-ntvfr), D-A16 (ogy-7hint), D-A17 (ogy-1e476), D-A19 (ogy-mr3hk), D-A21 (ogy-gekl1). Each row's duplicate sat in two to nine
test files; the shared helper lives in `tests/v3_records.py`, `tests/v3_protection.py`
or the file that already owned the better copy. D-A10 (fixture event builder versus
the production builder) is deliberately not merged: the fixture is an independent
oracle for the production code.

Arms: original versus shared helpers; tests only, no source file changed.

Results: 4,458 collected tests, identical ids, before and after; 4482 v3, mcp,
contract and deletion-wave tests pass; 23 test files, 182 lines added and 335
removed (net 153 fewer).

Verdict: adopt. Deterministic refactor, not a model-quality measurement.
Record: ogy-x0xx0.
