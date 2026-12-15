### ogy-l4jn8, ogy-h6t9j panel grill-input and new-row hardening (2026-12-15)

**Untested as an agent eval**; deterministic regression only (`tests/test_panel_grill_input.py` 2 new cases, the precedence test now uses two items so sizes 1 and 5 give 2 and 1 batches; `tests/test_panel_check_report.py` 1 new case). Question: does `grill-input` refuse a truncated recorded routing or registry cleanly (path named, no traceback, no write), and is a `_new` pair of rows with the same item, lens and move refused instead of scored by report order? Both close Astra PR 141 findings.
Verdict: hold. No agent run was made.
Record: ogy-l4jn8, ogy-h6t9j.
