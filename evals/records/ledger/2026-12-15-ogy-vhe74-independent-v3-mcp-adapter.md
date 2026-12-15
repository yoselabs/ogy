### ogy-vhe74 Independent v3 MCP adapter (2026-12-15)

Untested as an agent eval; this is a behavior-preserving adapter extraction.
Engineering adoption requires identical sorted tool names, descriptions and input
schemas for both stdio and pinned servers, plus passing MCP and retirement guards.
The combined canonical JSON before and after has SHA-256
`8f2dadb5e27e2f75277e29a830f94c88bbe94b82ab6535d4f85ea8ee1ecb844c`.
The v3 adapter imports no v1 code; the v1 adapter imports its shared stream guard.
All 299 targeted MCP, transport, consumer, contract and retirement tests pass;
Ruff check/format, pyrefly and all eight import-linter contracts pass.
No agent-performance metric measured.

Record: ogy-vhe74.
