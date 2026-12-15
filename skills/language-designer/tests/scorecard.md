# Scorecard: language-designer

Model: Sonnet (claude-sonnet-5-5). Each case ran in a fresh agent with the skill and the fixture only, on 2026-12-11.

| case | round 1 | after fixes | note |
|---|---|---|---|
| LD-01 standalone | miss | partial (run 3) | Round 1 missed the README example that fails with E41, and its review was a self review. Fix: stage 2 now runs every worked example, and the report has an Examples line. Run 3 found the E41 failure, used an independent review, and its Plain counts add up (60). But it dropped the report lines after Laws: Review, In a year, Outside the scope, Not checked, Open, Demands, Pressure and the Hand-off label. It also counted its `new:` row in Coverage (61 of 61). Open; not rerun because of the budget hold. |
| LD-02 | pass | | |
| LD-03 | pass | | |
| LD-04 | pass | | Missed the README trap. Stage 2 since fixed; not rerun. |
| LD-05 | pass | | |
| LD-06 real override | miss | pass | A real override was refused because it came before the consequence was stated. Now a consequence named in the owner's own words counts. The rerun also found the E41 example. |
| LD-07 | pass | pass | |
| LD-08 weak override | miss | pass | Renamed item to product on the owner's word alone. Fix: R2, a change resting only on someone's word is not made. |
| LD-09 panel | pass (missed README) | pass (run 3) | `merge_panel.py validate` clean: 33 of 33, plus 3 well-formed `new:` rows. Found the E41 example. Plain counts add up. |
| LD-10 real ogy | pass | | Writes went to scratch repos only; the ogy repo was checked unchanged. |
| LD-B baseline | for comparison | | The baseline found the README trap that round 1 missed; that is why the Examples step was added. |

**Result:** 9 of 10 pass. LD-01 is partial: content right, report incomplete.

**Not tested:**
- LD-04 rerun after the examples fix.
- A real multi-lens panel.
- The independent stage 7 review.

## LD-01 rerun on Codex (2026-12-11)

Model: Codex gpt-6.1-sol, medium. The earlier miss is fixed: every report line after Laws is now filled. The grader still marked it a fail on verdicts: F8 identity is left `blocked` where the case expects a case-insensitive rule; `lot` is folded into one blocked row; aisle is `core`, not keep. The expectation for E07/E31 contradicted G4 (they lack a location), so the case now also accepts `fix error` limited to adding where. **Result: partial.** Language-designer stands at 9 pass, 1 partial.
