### ogy-d926g V3 fixture coverage (2026-12-15)

Question: can the v1 tool-library coverage guarantee survive row A's deletion using
only v3 declarations and fixtures? Primary metric: detection of unexercised schema
items and invalid exemptions. Adoption rule: all declared kinds, nested shapes and
fields must be exercised or explicitly exempted, and every planted violation must fail.

This is a deterministic repository guard eval, not a model comparison: no model arms,
sampling or scorer agreement applies. `ogy.v3.schema` owns COMMON, SHAPES, KINDS and
Reference declarations. The test validates fixture entries and traverses declared nested
list, map and direct shapes; absent, empty and unresolved content does not count.
Option patches do not substitute for concrete fixture entry fields.

The unchanged fixtures covered 91 of 119 fields. Seven new entries were created through
the real v3 `put` command with inspected absence assertions in a fresh temporary base,
then copied to `tests/fixtures/v3/tool-library`. They close 25 field gaps. Together the
fixtures exercise all 7 kinds, all 22 shapes and 116 of 119 fields. The remaining fields
are `area.because` (areas only group the examples), `pain.because` (root observations)
and `Source.revision` (working-copy documents). Their one-line reasons live in
UNEXERCISED. The new fixture's five findings and computed work are asserted and described
in its README: four owner holes, one waiting proposal, one hint, no agent repairs.

All six planted violations are detected: a new root field, nested reference and kind;
and missing, stale and nonexistent exemptions. Independent uncaught scratch runs exited
1 naming `parameter.dummy_field` and `Source.revision`. Mutations were process-local;
`git diff -- src` is empty. No existing fixture or v1 test changed. The deletion-wave
guard accepts the v3-only imports, so no retirement row change is needed.

Round-1 review adds three scratch probes: accepting whitespace-only strings
(three failures, scalar/list/map), counting an empty list (one failure), and
skipping every file named base.yml (two failures, flat and entries layouts).
Each probe exited 1 and its test file was restored byte-for-byte: 3/3 additional
mutations detected, 9/9 with the six earlier cases. The ordinary pain/base.yml
entry counts while the actual format marker is excluded using production
marked_root classification. One v3-safe fields_of helper returns independent
field maps for both coverage and fingerprint tests; their assertions are unchanged.

Validation: targeted coverage, deletion-wave, eval-merge and v3-check tests; whole-repo
ruff, pyrefly and lint-imports. The full gate is intentionally unrun under the worker's
scope. Verdict: adopt the v3 fixture coverage gate; AGENTS.md names both gates while v1
still exists. No further coverage gaps were found beyond the explicit exemptions.
The review's expanded four-worker fixture/fingerprint/contracts/retirement/eval-merge/
MCP suite passes 174 tests; declared-item coverage counts remain unchanged.
The new tool-library fixture also carries a frozen CLI golden for all nine cases at working copy and HEAD; a scratch stdout mutation fails.
Record: ogy-d926g.
