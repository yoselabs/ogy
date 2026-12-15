### ogy-oeuvl pytest keeps no temporary folders (2026-12-15)

**Untested as an agent eval**; deterministic regression only (`tests/test_pytest_retention.py` pins the two options; the leftovers proof is a whole gate under `just check-private-tmp`). Question: does a gate run leave files in `/tmp`? Cause: pytest's default keeps the last three basetemp folders (`/tmp/pytest-of-<user>/pytest-N`) with every test's `tmp_path`, 295k files across lanes at the peak. Change: `tmp_path_retention_count = 0` and `tmp_path_retention_policy = "failed"` (only a failed test keeps its folder).
Result: a 2-file test run left 3,190 entries before and 0 after (the numbered folder is removed at session end); the whole-gate count is in the metrics record.
Verdict: hold.
Record: ogy-oeuvl.
