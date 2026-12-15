### ogy-lmh64 Switches project one stored independent base and surviving prescriptions (2026-12-15)

Question: does the stored independent base resolve every operation-oracle loss? Primary engineering metric: formerly
strict-xfail reproductions that pass without marks. Adoption rule: 10/10, all existing v3 cases green, Ruff and Pyrefly green.
**Deterministic regression only; untested as an agent eval.**

Baseline: 36 passes and 10 strict xfails in the oracle/order files. Result: all 46 pass normally, including put-and-revert,
three two-decision orders, and equal instants. The new base-chain file adds 46 passing cases; combined run: 92 passes in
54.27 seconds, six workers. Full v3 suite: 4,316 passed in 241.93 seconds. Ruff check/format and strict Pyrefly passed. No agent-effectiveness claim.
Record: ogy-lmh64.
