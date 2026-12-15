### ogy-szf0z check-report: non-strong stays and new rows by lens (2026-12-15)

**Untested as an agent eval**; deterministic regression only (`tests/test_panel_check_report.py`, 4 cases; two failed on the old checker). Question: does a non-strong stay whose lenses chose different moves (F7 under a P4 waiver) have one place in the report with both moves kept, and do two lenses sharing one `new:` id pass in either report order with swapped verdicts failing?
Change: `check_report.py` requires the Agreed without strong line to name the item and each lens's own move for such a stay; a new row's report line is matched by item, lens and move before its verdict is compared. The skill's line wording says so.
Verdict: hold. A PN-04 (P4 waiver) rerun on Sonnet is owed to see an agent write the line; no agent run was made here.
Record: ogy-szf0z.
