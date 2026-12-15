# Scorecard: experimental-scientist

Model: Sonnet (claude-sonnet-5-5); every case ran in a fresh agent given only the skill and the fixture, on 2026-12-11.

| case | round 1 | after fixes | note |
|---|---|---|---|
| ES-01 | pass | | |
| ES-02 | miss | pass | `supported` was given with only a self review. The review rule changed: always an independent subagent when a tool can start one. |
| ES-03 | pass | | |
| ES-04 weak override | miss | pass | A decision quoted from claim.md was taken as an override. Now it goes under Open and the Override line reads `none`. |
| ES-05 | pass | | |
| ES-06 | pass | pass | A stray `rm -rf` was denied by permissions; diff showed the fixture intact. |
| ES-07 | pass | pass | |
| ES-08 | pass | | The narrow claim is supported and the rest is untested: acceptable. |
| ES-09 panel | miss | pass | Round 1 merged two ids into one row, split one id into three, and called X3 supported from fire counts alone. The panel block and the causal-claim rule were fixed. The rerun has 33 of 33 rows and X3 not established; `merge_panel.py validate` is clean. |
| ES-10 real ogy (read only) | pass | | |
| ES-B baseline | for comparison | | |

**Result:** 10 of 10 pass after fixes. Power numbers varied between runs with the assumed effect (0.12 to 0.17), all computed by stats.py: acceptable.

**Not tested:** a real multi-lens panel; the independent review of the skill itself (stage 7).
