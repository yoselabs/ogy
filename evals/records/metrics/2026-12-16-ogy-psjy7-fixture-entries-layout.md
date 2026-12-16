### ogy-psjy7 Fixtures use the entries layout (2026-12-16)

Question: do fixture consumers retain behaviour after the kind directories move
under entries? Primary metric: deterministic regression failures. Adopt at zero
failures with byte-identical goldens, preserved direct-layout coverage and the
six frozen T1 counts unchanged. Engineering observation, untested as an agent
eval; no model comparison or speed claim.
Red: 38 failures and 174 passes in the initial CLI/capture/fixture-coverage/
Git-reader selection. Focused green: 466 passed. The T1 replay produces 38
entries, four parameters and fourteen handling/timing findings. Frozen T1
counts: C4a 14, C4b 17, C5d 12, C5f 2, C6a 1, C8a 5.
The extra entries tree costs exactly one Git call: 13 without history and
13 + bool(homes) with zero, one, two or 48 area homes; one deduplicated blob
batch remains required. Historical tests use isolated committed fixtures,
independent of the integration checkout's HEAD. No golden bytes changed;
the invalid gap-decisions fixture retains seven failures and 84 @FIXTURE@
normalisations. Entries/facts matrices and direct-copy regressions remain.
Additional green: 801 T1/writer/answer/history/reservation/receipt/eval cases,
157 eval-record checks, and 1,767 cases outside the requested broad selection.
Every pytest invocation uses -n 4 and a private TMPDIR. Lint, formatting,
whitespace and KB checks pass. An intermediate broad run before the remaining
consumer fixes reported 159 failed and 5,021 passed; the final result supersedes it.
Final requested broad selection: 5,184 passed in 417.13 seconds. With the
1,767-test complementary selection, all 6,951 tests pass. Verdict: adopt the
fixture-consumer updates; no production or golden changes were needed.
WHAT ELSE: PR2 deletes the direct layout; markerless fixtures keep their
defaults. Full gate and integration remain with the coordinator.
Record: ogy-psjy7.
