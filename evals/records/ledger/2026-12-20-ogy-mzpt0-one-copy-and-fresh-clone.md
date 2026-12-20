### ogy-mzpt0 Guards: one copy of the base, a fresh clone opens ready (2026-12-20)

**Untested as an agent eval**; deterministic guards, owner answers `both` on `decision/one-copy-of-the-base` and `decision/project-opens-ready`. An import-linter contract keeps the adapters off the storage modules; a parity test runs `check` and two `show` views through CLI and MCP before and after a write; a stray-file scan covers `docs/kb` and the fixture bases; a test limits `base.yml` literals to the storage modules; a test checks `.mcp.json` is tracked and that its command answers the tool list from a copy of the tracked files.

Gap left: `ogy check` itself does not report a stray file or a missing `.mcp.json` entry (the decisions' init-check part); only tests do.

Tests: tests/test_base_guards.py, tests/test_fresh_clone.py.
Record: ogy-mzpt0.
