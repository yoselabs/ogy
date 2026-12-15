### ogy-jaewa Dry-run nonmutation and frozen six-tool contract (2026-12-15)

Engineering regression, **untested as an agent eval**. Corrects
[the prior observation](2026-12-15-ogy-jaewa-lock-reclamation.md): dry-run now
observes public process_lock.probe rather than acquiring and refreshing metadata.
Primary metric: zero holder-record or stat changes during the command dry-run;
the subsequent default prune finds and removes the same aged candidate. The test
checks record bytes plus mtime, ctime, inode and size. An acquisition mutant fails
the stat assertion; restoration passes. The unchanged origin/main contract fails
before removing the seventh stdio tool, then passes with six tools on each transport.

The focused contract/MCP/help/home selection passes 84 tests (4.44s).
Requested broad selection passes 4216 tests in 158.22s with four workers. Simultaneous storage-lock invocations pass 66 each (7.35s/7.30s).
An initial overlapping broad run is contaminated by shared temporary-root deletion
(84 passed, 4 failed, 4132 errors, 120.69s); the repeat uses private TMPDIR.
Record-format selection passes 68 tests in 0.17s. Lint, types, architecture and ogy check pass.

Verdict: adopt CLI-only maintenance and observational dry-run. All experiments use
private namespaces; no production cleanup, performance or model result is claimed.
Prior nonce/held-skip mutation observations remain unchanged, not repeated here.
Follow-ups and bounds: [eval README](../../v3-lock-reclamation/README.md),
ogy-ujz27, ogy-sjk4v, ogy-bcmm7 and ogy-3nfy0. Coordinator owns the full gate.
Record: ogy-jaewa.
