### ogy-xfe8s One file per eval record (2026-12-15)

**Untested as an agent eval**; deterministic regression only (`tests/test_eval_merges.py`). Question: do two PRs that each add an eval record merge on GitHub, which ignores merge drivers, without a conflict? Change: each record is its own file under `evals/records/ledger/` and `evals/records/metrics/`; `ledger.md` and `metrics.md` are frozen history; the union merge attribute is gone.
Proof nothing was lost: before, 11 ledger and 7 metrics records (`### ` headings with a `Record:` line); after, 11 and 7 files, and every moved non-blank line appears in exactly the record files (335 and 132 lines, none only on one side). The merge test adds one ledger and one metrics file in each of two branches and merges them with no attributes and no conflict.
Verdict: hold. Open PRs that still edit the two old files conflict once with main and move their record into a file.
Record: ogy-xfe8s.
