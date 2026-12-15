# E2 design (written 2026-06-01, committed before the first run, commit 5d1e0a2)

Question: does opening the README with a worked first delivery (arm B) instead of the field tables (arm A) make the
agent's first write pass `pantry check` with no finding?
Scenarios: 8 invoices (S1-S8), new shop folder each time. 2 runs per scenario per arm: 16 runs per arm.
Primary outcome: first write passes `pantry check` with no finding (yes/no), scored by the tool, not by a judge.
Analysis: Fisher exact on runs, and a sign test on scenarios (B minus A), alpha 0.05 two-sided for both.
Rule: adopt B if both tests give p < 0.05 and B is higher.
