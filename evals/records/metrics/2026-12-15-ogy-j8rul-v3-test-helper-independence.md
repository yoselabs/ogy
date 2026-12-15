### ogy-j8rul V3 test helper independence observations (2026-12-15)

Untested as an agent eval; no agent-performance metric measured. Question:
does removing the v1 helper dependency preserve the existing tests' strength?
Primary engineering metric: changed assertions or fixture bytes; adopt only at
zero, with unchanged existing collection and passing targeted/static checks.

Observed zero changed assertion ASTs in the three edited test modules and an
identical `_spawned` source body. The independent legacy writer matches the
former writer byte for byte across 36 distinct qualified addresses, three
ledger depths, and the symlink fixture. The reader still rejects these complete
legacy ledgers in working-copy and committed snapshots, as each test requires.

All 354 pre-existing cases pass with four workers; collection before/after
extraction is 5/5 deletion guard, 93/93 Git reader, 153/153 snapshot, 43/43 hooks,
13/13 removed, 47/47 eval merges. The required ledger and metrics files add two
record-validation parameters after that comparison. Ruff check/format, pyrefly
and eight import-linter contracts pass. Both v3 test files now have no v1
implementation dependency according to the deletion guard. Adopt; this proves
engineering equivalence only, without statistical agent-run evidence.

Record: ogy-j8rul.
