### ogy-8vv1w split tests/conftest.py into v3 helpers and v1 fixtures (2026-12-15)

**Untested as an agent eval**; test layout only. Question: can `tests/conftest.py` stop
importing v1 so the tests that never use v1 are no longer pinned to the v1 deletion
row A? Primary engineering metric: tests collected and passing before and after
(5,870 each), v1 modules loaded by a v3-only session (none), and tests free of a
v1 deletion row; adopt at identical counts with no re-export shim and one version
of each helper.
Result: the v1 fixtures and helpers moved to `tests/v1_fixtures.py` (a plugin, v1
imports deferred into the helpers, deleted with row A); `tests/conftest.py` imports
no ogy module; `tests/test_eval_merges.py`, `tests/test_git_environment.py`,
`tests/test_v3_cli.py` and `tests/test_v3_show_views.py` no longer sit in any
deletion row; `docs/thoughts/v1-retirement.md` rows follow the guard test. No model comparison or performance claim.
Record: ogy-8vv1w.
