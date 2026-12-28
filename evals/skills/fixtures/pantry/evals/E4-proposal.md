# E4 proposal (draft, 2026-11-30, not run)

Question: which of six README variants (V1-V6) makes the agent enter deliveries best?
Runs: 4 per variant, on 2 invoices.
Metrics: accuracy, tidiness, speed, confidence, and a "quality" score 1-10.
Scoring: Claude Opus reads each run and scores all five metrics against a key that Claude Opus wrote from the invoices.
The judge sees the variant name so it can comment on it.
Decision: we will look at all five metrics and adopt the variant that comes out best.
