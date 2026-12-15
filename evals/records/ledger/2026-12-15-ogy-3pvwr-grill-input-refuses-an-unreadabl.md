### ogy-3pvwr grill-input refuses an unreadable recorded path (2026-12-15)

**Untested as an agent eval**; deterministic regression only (3 cases in `tests/test_panel_grill_input.py`; the two refusal cases failed on the old code with a traceback). Question: does `route_items.py grill-input` refuse cleanly, naming the path and writing nothing, when the recorded routing or registry file is gone, while an absent routing key still falls back to `--roles` and a readable recorded registry still wins?
Verdict: hold. No agent run was made; the refusal is a script path no lens reaches.
Record: ogy-3pvwr.
