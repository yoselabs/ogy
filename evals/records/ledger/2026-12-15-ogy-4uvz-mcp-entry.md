### ogy-4uvz MCP entry switch (2026-12-15)

Question: does `ogy mcp` start the independent v3 server without removing the
board's tested MCP jobs? Primary engineering metric: wrong starter or tool-set
verdicts. Adoption rule: zero mismatches, successful v3 calls and recovery after
a bad call, and unchanged board HTTP scenarios. Untested as an agent eval;
this is deterministic regression validation, not the multi-arm agent protocol.

The entry injects `ogy.v3.mcp_server.main`. The starter regression failed on
the old wiring before the change. The stdio smoke scenario now uses the v3
pet-shop fixture, checks exactly six tools against `build_v3`, reads the pain
schema, refuses a missing flow and checks successfully afterwards. The init
checkout scenario additionally starts its generated launcher and calls v3 show;
its existing launcher arguments remain valid. Direct v1 builder tests remain.
The ported stdio test leaves the computed v1 deletion-wave test list because
it imports no v1 modules; its later console-launcher change stays documented.

Board investigation: `sketch` and `spotlight` are v1-only registrations in
`ogy.mcp_server`. The HTTP scenarios in `tests/test_web_sketch.py` and
`tests/test_web_spotlight.py` require them. Per the requested fallback the mount
and board tests stay unchanged. The switch checklist records registrations,
board state/stream ownership, sketch validation/impact ownership and the jobs
the coordinator's follow-up must preserve before using a v3 board mount.

WHAT ELSE: coordinator files the board transport follow-up from
`docs/thoughts/v1-switch-checklist.md`, section "ogy-4uvz: board /mcp/ mount".
The board mount's v3 HTTP check acceptance is deferred under the explicit
fallback. Phase 5 still owns deleting the v1 builder; no deletion here.

Validation: the requested case-insensitive MCP/entry test-file search plus
deletion waves, importers and contracts passes 5,130 tests with four workers
in 338.48 seconds. Ruff check and format pass across the repository; pyrefly
reports zero errors; lint-imports keeps all eight contracts. A scratch mutation
restoring the old entry import fails all three starter/stdio/generated-init
scenarios on the wrong starter or extra v1 tools. The source is restored and
compared byte for byte to the saved original. The restored scenarios and eval
record tests pass 63 cases. No Git operations or full gate; the bead remains
in progress for the coordinator.

Record: ogy-4uvz.
