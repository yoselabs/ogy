### ogy-d5grl Recovery failing-first regression (2026-12-15)

Question: does recovery preserve an independent put merged after durable undo and before any live write?
Primary metric: independent values retained across the two supported layouts. The owner's acceptance
rule requires 2/2, plus preservation and named reporting for third values during rollback and recovery.
This is a deterministic engineering regression, not an agent-performance comparison; there are no
model arms, scoring runs or adoption claim. The proposed repair remains unimplemented and untested.

Scenario: tests/test_v3_publication.py::test_recovery_keeps_independent_put_merged_after_undo
creates an established base through put, answers hold, copies B, switches A's answer and hard-exits
after retain_undo. B patches term/side through put; copying that entry into A represents the merge's
result without Git. A's show triggers recovery. Both layouts fail with Original instead of Independent.
The six image-comparison cases have four passes and two failures: third values are overwritten in
both live rollback and read recovery. Existing exhaustive publication/recovery boundary scenarios
pass in both layouts, covering creation, removal, partial writes and a second interrupted recovery.

Commands: uv run --frozen --no-sync pytest tests/test_v3_publication.py -k
'recovery_keeps_independent_put or restore_compares_live_image' -q (4 failed, 4 passed);
the same invocation with -k 'kill_at_every_publication_boundary or kill_at_every_recovery_boundary'
(4 passed). No source changes or full gate run. Follow-up: implement the byte-conditional shared
restore rule, reject unwitnessed old journals, extend mode/absence/reporting mutations, then run gates
when authorized. The bead stays in progress; Stage 1 leaves the regression red deliberately.

Record: ogy-d5grl.
