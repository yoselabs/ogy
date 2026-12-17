### ogy-4uvz MCP entry switch (2026-12-15)

Primary engineering metric: wrong MCP starter or tool-set verdicts; adopt at
zero, with successful v3 calls, bad-call recovery and preserved board behavior.
Untested as an agent eval; no agent arms, blinded scoring or general efficacy
claim. The initial starter regression failed on the original v1 wiring, and
the three focused starter/stdio/generated-init scenarios pass after the switch.

Board inventory found two required tools outside the six v3 verbs: `sketch`
and `spotlight`. Their existing HTTP tests and mount remain intact under the
requested fallback. The v3 board HTTP acceptance is not claimed as passing.

Result: zero mismatches in the requested 5,130-test selection (four workers,
338.48 seconds). A scratch old-starter mutation is detected by all three
launcher scenarios; restoration is byte-identical, and the restored scenarios
plus eval record tests pass 63 cases. Ruff check/format, pyrefly and all eight
import contracts pass. Verdict: adopt the stdio entry switch; hold the board
mount switch for its preserved sketch/spotlight jobs.

Record: ogy-4uvz.
