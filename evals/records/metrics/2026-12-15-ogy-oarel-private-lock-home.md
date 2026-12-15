### ogy-oarel, ogy-nemga Concurrent lock namespace isolation (2026-12-15)

**Untested as an agent eval**; standalone engineering observation.
Question: does a private inherited namespace eliminate
cross-session lock interference while keeping the existing storage protocol?
Primary metric: passing concurrent lock scenarios. Adoption rule: five concurrent
pairs pass the unchanged storage lock suite, namespace/cleanup cases
pass, and production identity, aliasing and directory protection remain covered.

Observed: five concurrent pairs, four xdist workers per invocation, all pass
54/54 scenarios (540/540 total). Durations by pair in seconds:
6.26/6.45, 6.39/6.21, 5.62/5.44, 6.32/6.43, 7.81/7.66.
Both shells overlap broad validation; no LockHeldError failures.
Both setup-only bounded registration waits remain removed. Collection retains all
54 existing storage cases. The focused selection passes 68/68: 54 storage cases
and 14 namespace cases, nine of them new invalid-identity cases. These standalone
observations replace the earlier counts in this record. Writer lock, registration
lock and undo metadata all derive from the validated root.

A final-code concurrency repeat has five clean 54-case runs in one shell:
7.00, 5.30, 5.78, 6.01 and 5.65 seconds. The other shell finishes all 54 cases,
then exits 1 during pytest numbered-directory cleanup (ENOTEMPTY on a shared
`/tmp/pytest-of-iorlas/garbage-*` directory); this is not a passing pair and not
a lock failure. `ogy-ujz27` tracks the cleanup race. A private-root experiment
is denied by the sandbox because of its `rm -rf` cleanup trap; no workaround.
The final focused selection passes 68/68; namespace/eval-record checks pass
62 cases with one Git merge scenario deselected under the Git restriction.

All nine new cases fail against the original resolver. Empty, relative, `..`,
dot-component, repeated-separator and trailing-separator overrides are refused;
a spawned child in a different working directory refuses the parent's relative
override too. Four semantic mutants fail behavioral assertions: accepting
relative paths, accepting `..`, omitting normalization, and inspecting the base
before validating the override. No source file changes during mutation.
Existing absolute, unset, ownership and mode scenarios remain green.
Cleanup tests exercise both normal removal of retained files and rejection of an
unexpected sibling. Spawned child reports the same private directory as its parent.
Lint, typecheck, architecture and KB check pass.
The requested broad selection passes 4130/4130 in 229.86 seconds, then the
final-code repeat passes 4130/4130 in 216.44 seconds (four workers each).
Final eval-record shape checks pass 48 cases, one Git merge scenario deselected.
This result makes no speedup claim; session scheduling and other workloads are
uncontrolled. Verdict: adopt the isolated namespace and teardown fixture.

`ogy-oarel` supersedes `ogy-nemga`. Production inode retention is intentional:
open contenders make unlink-on-release and age/unheld-only pruning unsafe.
Safe production reclamation remains `ogy-jaewa`; test metadata is removed at
session teardown and no test reads or writes the real account cache.
Record: ogy-oarel, ogy-nemga.
