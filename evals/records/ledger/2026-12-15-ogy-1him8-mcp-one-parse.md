### ogy-1him8 MCP calls parse the argv once (2026-12-15)

Question: can the v3 adapter contain a batch file without parsing the argv a
second time? Primary metric: batch-file containment cases unchanged.
Adoption rule: all existing containment, relative-name and pinned-directory tests
pass unmodified.

Scenario: [1] a batch file outside the repository, by path and by symlink.
[2] a relative name read against the repository, not the server's folder.
[3] an explicit repository as the base. [4] pinned directory spelled any way.
Key: the tool's own values already hold `file`, `repo` and `directory`; the old
adapter rebuilt the argv, parsed it with the full v3 parser to read them back,
then the CLI parsed it again.

Arms: original (parse to find `file`, rewrite the argv) versus resolving `file`
in the tool values before the argv is built. No CLI change.

Results: 186 mcp and contract tests pass unchanged; Ruff and Pyrefly clean; the
parse of every dispatched argument vector (D-A13 in docs/thoughts/one-version.md)
is gone, so each call is parsed once, by the CLI.

Verdict: adopt. Deterministic refactor, not a model-quality measurement.
Record: ogy-1him8.
