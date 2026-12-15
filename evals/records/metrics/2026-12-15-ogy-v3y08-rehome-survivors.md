### ogy-v3y08 Rehome survivors (2026-12-15)

Question: do the re-homed tests retain their ability to detect violations?
Primary metric: detected scratch violations / planted violations; adoption rule:
2/2, preserved assertions and scan scope, no surviving v1 dependency, and the
requested targeted tests, ruff, pyrefly and lint-imports green.

Observed: 2/2 mutations rejected. A wrong tip value failed present, absent,
failed-command and option-like revision cases (4/4). The unchanged source scan
rejected the scratch ArgumentParser in tools/ at line 2 (1/1).
Both mutations were restored exactly; the source scan still covers every Python
file under src/, tools/ and scripts/. The new test imports only v3 from ogy.
This is a deterministic relocation check; model runs, scorer agreement and
agent-performance metrics are untested and no such improvement is claimed.

Targeted validation: 131/131 tests passed in 57.62 seconds with pytest -n 4
across test_ogy_beads.py, test_target.py, test_parser_abbreviations.py,
test_v1_deletion_waves.py and test_eval_merges.py, using the private
--basetemp=/tmp/ogy-v3y08-rehome-validation. Repository-wide ruff check and
format passed (500 files already formatted); pyrefly reported 0 errors
(457 configured suppressions); lint-imports kept 8/8 contracts.
The initial run had 120 passes, 3 failures and 10 errors: the row guard caught
test_target.py moving from A to C, and the shared pytest root disappeared
mid-run, breaking temporary repositories and fixture setup. Correcting the row
and isolating the temporary root gave the clean result without test changes.
Full just check is deliberately unrun under the coordinator's task restriction.
Verdict: adopt for the requested scope; coordinator retains the full gate.
Record: ogy-v3y08.
