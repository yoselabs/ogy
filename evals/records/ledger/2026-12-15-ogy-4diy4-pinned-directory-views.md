### ogy-4diy4 Pinned directory views (2026-12-15)

Question: can pinned MCP show calls explain that directory-only views need the
directory argument without changing unpinned positional behavior or tool schemas?
Primary metric: actionable pinned refusals across the three directory-only views.
Adoption rule: all pinned address calls name directory as the correction; corrected
calls succeed; unpinned calls retain the CLI convention and rejection.

Scenario: [1] Show context of kb using address. [2] Read back kb using address.
[3] Compare kb against HEAD using address. Repeat with directory also supplied,
over pinned and unpinned servers, on temporary Git repositories containing the
pet-shop fixture. Key: pinned injection creates two positionals; the CLI alone
owns the directory-only classification. No parser metadata declares that class.

Arms: original adapter versus translating the CLI's own directory-only rejection
at the pinned boundary. No view table, target rewriting, CLI edits or schema
changes. The actionable error is: usage error: view <v> takes a directory, not an
address; pass directory. This follows error-first and one-owner-per-fact.

Results: 12 regression cases pass. Before the fix, six pinned cases fail the
message assertion and six unpinned cases pass. Disabling only the translation in
a scratch mutation reproduces exactly those six failures; the adapter was then
restored byte-for-byte. All corrected directory calls succeed. The requested
targeted suite passes, including contracts and eval record validation; Ruff
check/format, Pyrefly and all eight import contracts pass.

Verdict: adopt the narrow pinned error translation. These are deterministic
regressions, not model-quality measurements. Full just check remains unrun by
instruction and is owed by the coordinator; bead closure and Git changes remain
outside this lane. No additional implementation follow-up found within scope.
Record: ogy-4diy4.
