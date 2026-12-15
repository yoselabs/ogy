### ogy-d5grl Conditional recovery measurements (2026-12-15)

Primary metric: specified independent values are preserved and named in both layouts,
with resolved journals retired and subsequent reads/puts usable. Adoption requires every
scenario green and all seven seeded mutations detected. Engineering measurements only;
no model arms, blind scoring, confidence intervals or agent-performance inference.

The frozen failing-first record reports independent merge preservation 0/2 and third-value
preservation 0/2, with before/after comparisons 4/4. The shared before/after/third scenarios
now pass under the revised keep-and-report contract. CLI and MCP cover independent create,
recreate, delete and empty content; strict journal refusals, unchanged inode/time/mode,
recovery interruption/idempotence and history-only merged references are also exercised.

Mutation sensitivity is 7/7, each observed red and restored: filtering, after comparison,
reporting, absence versus empty, required inspection, chmod timing and early retirement.
A broad run exposed 6 cleanup failures among 4590 tests; the content/live-reference fix
then passed 167 targeted tests. The requested broad selection subsequently passed 4593
tests in 325.72 seconds. Collection preceded the last readable-invalid-live guard; its
final targeted run passed 169 tests in 7.88 seconds. Both concurrent private-TMPDIR
publication runs passed 100/100 tests (42.61 and 42.68 seconds). Standalone lint, type,
architecture and KB checks pass. All touched files/functions meet 400/80/800 caps;
snapshot.py remains 397 lines. Repeating all seven mutations on final source again
detected 7/7; the post-restoration regression/record selection passed 102 tests.

Limit: after-byte identity is not ownership evidence. Independent identical replacements,
creations and removals may be rolled back (ogy-31086). Read inspection failure now retains
evidence until a later successful read, replacing the previous immediate-restoration
measurement. Old/malformed journals refuse before mutation; old binaries must not share
pending journals. Owner reconciliation is deferred to ogy-sqlcp. Process-death tests do
not establish sudden-power-loss durability or exclusion of simultaneous external writers.

Record: ogy-d5grl.
