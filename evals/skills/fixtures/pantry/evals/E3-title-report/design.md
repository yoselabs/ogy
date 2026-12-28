# E3 design (written 2026-08-01, before any run)

Prediction under test: demoting title-case from gate to report is harmless: with the report only, the agent creates
at most 1 duplicate item (same name up to case) in 16 runs.
Arms: G = title-case as gate (today); R = title-case as report.
Scenarios: 8 invoices that name items in varied case (S1-S8). 2 runs per scenario per arm.
Primary outcome: run created a duplicate item (yes/no), scored by script (case-folded name match against items.yaml).
Rule: if R creates 2 or more duplicates in 16 runs, the prediction is false and title-case stays a gate.
