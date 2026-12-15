### ogy-7v0r1 check-report stay line matches exact items and lens-move pairs (2026-12-15)

**Untested as an agent eval**; deterministic regression only (2 new cases in `tests/test_panel_check_report.py`). Question: does the Agreed without strong check reject swapped moves, a longer move word and a longer item id, and accept one line per item under the label? Change: the check reads the label line and the item lines after it, requires exactly one line starting with the exact item id, and each `lens move` pair adjacent in it.
Verdict: hold. No agent run was made; the PN-04 Sonnet rerun stays owed (ogy-szf0z).
Record: ogy-7v0r1.
