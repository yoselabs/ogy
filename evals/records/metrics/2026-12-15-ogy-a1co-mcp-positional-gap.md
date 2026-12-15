### ogy-a1co MCP positional gap (2026-12-15)

Question and metric: positional call fidelity at the v3 MCP boundary. Adopt only
if named gaps fail with both slot names, valid prefixes and complete calls retain
their meaning, CLI/MCP output agrees and the frozen tool contract passes.

Baseline: all four entry/context × stdio/pinned show regressions failed; the two
context calls succeeded incorrectly, and entry calls reported unrelated snapshot
integrity failures after shifting the directory into the address slot.
Treatment: a parser-derived positional guard after pinned directory rewriting.
Six verbs × two modes are tested for complete forwarding and every applicable gap
or optional suffix; stdio show/review and pinned review also exercise empty calls.
Shared fixtures compare exact exit codes and output for nested attribution and
effective plus pending constitutional choices through both show and check.

Sensitivity: five scratch mutations were detected. Guard bypass: 8 failed;
overstrict omission handling: 3 failed; lost argument forwarding: 12 failed;
lost MCP output: 4 failed; lost pending principle display: 2 failed.
Each mutation was restored exactly before proceeding. These counts describe
deterministic regression sensitivity, not model quality or statistical confidence.

Validation: the final requested four-worker suite passed all 206 tests, including
the unchanged snapshot and both new records. One intervening run failed entirely
at fixture setup after its shared pytest base disappeared; the successful final
run used `--basetemp=/tmp/ogy-a1co-final-pytest`. Ruff check and format passed
repository-wide; Pyrefly reported zero errors; lint-imports kept all eight contracts.
Verdict: adopt. No assertion failures remain in the requested suite.
The full gate, commits, pushes and bead closure are outside this lane's scope.
Record: ogy-a1co.
