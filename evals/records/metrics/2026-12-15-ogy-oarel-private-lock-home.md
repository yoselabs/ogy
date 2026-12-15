### ogy-oarel, ogy-nemga Concurrent lock namespace isolation (2026-12-15)

**Untested as an agent eval**; engineering observation extending the ogy-lha9
shared-read-lock records. Question: does a private inherited namespace eliminate
cross-session lock interference while keeping the existing storage protocol?
Primary metric: passing concurrent lock scenarios. Adoption rule: five concurrent
pairs pass the unchanged 68-scenario lock suite, five new namespace/cleanup cases
pass, and production identity, aliasing and directory protection remain covered.

Observed: five concurrent pairs, four xdist workers per invocation, all pass
68/68 scenarios (680/680 total). Durations by pair in seconds:
9.17/9.02, 8.35/8.36, 11.10/10.90, 12.23/12.31, 11.56/11.69.
Some pairs overlap each other and broad validation; no LockHeldError failures.
Both setup-only bounded registration waits are removed. Collection retains all
68 original cases and adds five, for 73 lock/namespace cases. The combined
targeted run passes 73/73; final new-case-only run passes 5/5 in 0.26 seconds.

The original resolver fails the new isolation assertion. All three semantic
mutants (override ignored, owner check omitted, mode check omitted) fail their
matching behavioral assertions; no source files are modified during mutation.
Cleanup tests exercise both normal removal of retained files and rejection of an
unexpected sibling. Spawned child reports the same private directory as its parent.
An early direct fixture import registered it twice: the first broad run has
4133 passes and two new-case failures, before correction. Final requested broad
selection passes **4136/4136 in 190.53 seconds**, four workers: the prior 4131
cases plus five additions. Lint, typecheck, architecture and KB check pass;
48 eval-record checks pass, one unrelated Git merge scenario deselected.
This result makes no speedup claim; session scheduling and other workloads are
uncontrolled. Verdict: adopt the isolated namespace and teardown fixture.

`ogy-oarel` supersedes `ogy-nemga`. Production inode retention is intentional:
open contenders make unlink-on-release and age/unheld-only pruning unsafe.
Safe production reclamation remains `ogy-jaewa`; test metadata is removed at
session teardown and no test reads or writes the real account cache.
Record: ogy-oarel, ogy-nemga.
