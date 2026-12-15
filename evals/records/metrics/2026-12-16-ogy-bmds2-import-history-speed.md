### ogy-bmds2 Converted-base import with history events: reviewed answers decoded once per snapshot (2026-12-16)

Question: does decoding the reviewed history once per snapshot bring the converted-base
import under 150 s with the same findings? Primary metric: seconds and finding count.

Before: 402 s (lane D, 169 events), 96 s without events. After: 106.3 s, can_save true,
1017 findings, the same count as main. One run each, single machine, deterministic code
path; no stochastic claim. `reviewed_answers` calls fall from 65,221 per import to one per
snapshot check. Test: 1 new call-count test; fails before, passes after.
Verdict: adopt.
Record: ogy-bmds2.
