### ogy-q5osl Pinned usage errors (2026-12-15)

Question: does the MCP adapter report the CLI's own usage error where it used to
report a repository path as an address, a bare gap, or advice matched from text?
Primary metric: show calls over stdio and HTTP whose error names the real cause.
Adoption rule: no pinned call fills an omitted address slot, a refused gap also
names the CLI's error for the call as named, and pinned advice follows from the
call, never from words in the error text.

Scenario: [1] show with only a view over both servers. [2] show view=diff,
schema or entry with directory and no address. [3] a pinned address whose text
reads like the old rejection. [4] directory-only views given an address, pinned.
Key: the CLI's normalize decides; the adapter only compares the call with and
without the repository it pins. No view table, no text matching, no CLI edits.

Arms: original adapter versus one comparison of the CLI's reading of the call as
the caller named it, as pinning shifts it, and as the adapter forwards it.

Results: 14 regression cases fail on the original adapter and pass now (the
directory-view cases changed wording on purpose: the message is the CLI's
rejection plus "pass directory instead of address"); 172 mcp and contract tests
pass; Ruff, Pyrefly clean. show view=schema directory=pain stays refused, now with
the CLI's reason ("needs a kind or all"); it was accepted by accident before.

Verdict: adopt. Deterministic regressions, not model-quality measurements.
Record: ogy-q5osl.
