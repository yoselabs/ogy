### ogy-5188b Concurrent acknowledgement survival (2026-12-15)

**Untested as an agent eval**. Question: does one composed acquisition prevent
overlapping first publication or recovery from erasing an acknowledged 417?
Primary engineering metric: acknowledged-entry losses; adoption requires zero
across both layouts and both orderings, with same-base busy results and established
unrelated-base concurrency preserved. Final observation: **0 losses across 8 race
cases**; omitting registration makes all eight exclusion/order assertions fail.
The marked interrupted-first-save control also fails when undo reservation is
omitted. **11/11 semantic mutants detected**, and **54/54 lock scenarios pass**
with four workers. Missing, unrelated and same-scope holder records all queue
without deciding lock ownership from informational metadata.

Requested v3/MCP/retirement run: **3898 passed**, 334.01 seconds; lint, typecheck,
architecture and KB check pass. Account-wide queueing is limited to unmarked
working copies and retained-undo recovery; established unrelated bases without
undo remain concurrent. This is correctness evidence, not a throughput benchmark
or an agent-performance measurement. Coordinator full gate/review remain.
Record: ogy-5188b.
