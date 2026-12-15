### ogy-vhe74 MCP extraction observations (2026-12-15)

Untested as an agent eval; no agent-performance metric measured. Engineering
adoption requires zero changed tool names, descriptions or input schemas in
both stdio and pinned configurations. Canonical before/after JSON is byte-identical:
SHA-256 `8f2dadb5e27e2f75277e29a830f94c88bbe94b82ab6535d4f85ea8ee1ecb844c`.
All 299 targeted tests pass, including the no-v1-import and deletion-row guards;
Ruff check/format, pyrefly and eight import-linter contracts pass. Adopt the extraction.

Record: ogy-vhe74.
