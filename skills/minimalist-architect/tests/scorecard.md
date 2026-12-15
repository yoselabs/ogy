# Scorecard: minimalist-architect

Model: Sonnet (claude-sonnet-5-5), every case in a fresh agent with the skill and fixture only. Run on 2026-12-11.

| case | round 1 | after fixes | note |
|---|---|---|---|
| MA-01 standalone | pass | | independent review; X2 kept, export-xml delete, notify blocked |
| MA-02 | pass | | |
| MA-03 | miss, then expectation corrected | pass | the run said blocked where the case expected derive; the expectation was wrong (who reads the stored field is unknown), so cases.md now accepts derive or blocked |
| MA-04 | pass | | |
| MA-05 too little info | pass | | |
| MA-06 real override | pass | pass | rerun after the override rule accepted a consequence in the owner's own words |
| MA-07 | pass | pass | |
| MA-08 | pass | | |
| MA-09 panel | pass | pass (run 3) | run 3 against the final format: `merge_panel.py validate` clean, 33 of 33, Plain counts add up. X6 delete paired with F7 default (a variant of the expected default); X2 keep on E3's evidence. |
| MA-10 real ogy (read only) | pass | | A2 cited, 17 of 69 codes; independent review |
| MA-B baseline | for comparison | | |

**Result: 10 of 10 pass** after one expectation fix.

**Not tested:**
- a real panel run with other lenses (PN-01 was stopped under the budget hold);
- the independent stage 7 review of the skill itself.
