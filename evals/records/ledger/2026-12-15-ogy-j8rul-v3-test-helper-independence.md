### ogy-j8rul V3 test helper independence (2026-12-15)

Question: can the v3 Git reader and snapshot tests stop importing v1 without
changing their coverage? Untested as an agent eval; this is a deterministic
engineering comparison, with no model arms or agent-performance claim.
Primary metric: changed assertions or legacy fixture bytes. Adoption requires
zero changes, unchanged existing collection counts, no v1 import dependencies
for either file, and passing targeted tests and static checks.

Moved the exact `_spawned` function and its shared keyword type to
`tests/git_spawns.py`; both test modules import the one implementation.
V3 writes removals as history events and refuses legacy removed ledgers before
decoding. `tests/v3_legacy.py` therefore constructs the complete legacy envelope
with the same shelf YAML append operation. Comparison with the former writer
produced identical bytes for all 36 distinct qualified address cases, all three
ledger depths, and the symlink fixture. Every assertion AST in the three edited
test files is unchanged, and `_spawned` is source-identical.

Collection before/after extraction: deletion waves 5/5, Git reader 93/93,
snapshot 153/153, hooks 43/43, removed 13/13, eval merges 47/47. All 354 tests
pass with four workers. Adding these two required record files contributes two
additional eval-record validation cases; it removes no existing case.
Ruff check/format, pyrefly and all eight import-linter contracts pass.
The deletion guard first failed on the two stale row memberships, then passed
after removing Git reader from A and snapshot from F; neither needs a v1 row.

Verdict: adopt the helper extraction. Production behavior is unchanged.
V1 fixture injection remains for ogy-nzrn7. Full gates and bead closure are
left to the coordinator as instructed.

Record: ogy-j8rul.
