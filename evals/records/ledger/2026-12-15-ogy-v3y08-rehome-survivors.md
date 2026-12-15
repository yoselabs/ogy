### ogy-v3y08 Rehome survivors (2026-12-15)

Question: can the tracker runner and its tests retire by pure deletion while
the repository-wide parser guard survives and target tests lose their runner import?
This is a deterministic regression evaluation, not an agent-performance comparison;
the multi-run model, blinding and scorer protocol does not apply.
Primary metric: detected scratch violations / planted violations. Adopt only at
2/2 with the requested targeted tests and static checks green, unchanged parser
scan scope, no lost assertions and no v1 dependency in the surviving test file.

Scenario: [1] Keep exact flags across src/, tools/ and scripts/. [2] Keep the
present, absent, failed and option-like revision cases beside the retiring tip.
[3] Deleting the runner and its tests requires no edit to surviving tests.
Key: a wrong tip value and an abbreviation-enabled parser must fail; no new
requirement or owner answer is inferred. The existing guard and lookup cases
are the baseline; only their ownership changes.

The detector, source scan, detector cases and parser-tree traversal keep their
logic. The traversal has one home, shared by the surviving v3 test and the
retiring runner/v1 parser test. tip retains its exact fake, patches and assertions.
The static scan still includes tools/ without naming the runner explicitly.

Scratch results: wrong tip failed all four relocated cases; an ArgumentParser
without allow_abbrev=False in tools/ogy_v3y08_parser_probe.py failed the source
guard at line 2. The runner was restored byte for byte and the scratch file removed.
Validation: 131 targeted tests passed with four workers and a unique --basetemp
in 57.62 seconds; repository-wide ruff check/format, pyrefly (0 errors) and all
8 import contracts passed. test_target.py moved from deletion row A to C;
the new parser file needs no row. Verdict: adopt the relocation under the
requested targeted validation; the full gate remains unrun.
The initial run exposed the stale row and lost its shared pytest temporary
root mid-run (120 passed, 3 failed, 10 errors); the corrected table and private
temporary root produced the clean run. The matching metrics record has details.
Follow-up: coordinator runs the prohibited full gate and handles retirement;
the bead remains open, with no commit or push performed.
Record: ogy-v3y08.
