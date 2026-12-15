### ogy-1him8 MCP calls parse the argv once (2026-12-15)

Question: does resolving the batch file from tool values change any call?
Primary metric: failing containment tests; adoption needs zero.

Before and after: 186 of 186 mcp, positional and contract tests pass with no test
edited. Full-parser parses per MCP call: 2 to 1. One helper replaces the argv
rewrite (`_batch_inside`, 15 lines, with its `--file` index search).
Ruff and Pyrefly clean. No ontology or agent-performance claim; no stochastic runs.
Verdict: adopt.
Record: ogy-1him8.
