### ogy-jaewa Astra correction: CLI-only maintenance and observational dry-run (2026-12-15)

Engineering regression, **untested as an agent eval**. This corrects
[the initial reclamation record](2026-12-15-ogy-jaewa-lock-reclamation.md).
Question: can maintenance preserve the frozen MCP contract and observe eligible
metadata without changing a subsequent default prune? Primary metric: zero changes
to holder bytes, mtime, ctime, inode and size during dry-run. Adoption requires the
acquisition mutant to fail, the default prune to remove the same eligible file,
and the unchanged six-verb contract to pass on both transports.

The CLI command table owns snapshot/MCP eligibility. Maintenance is excluded before
MCP generation; no adapter tool-name special case remains. Both contract files are
byte-identical to origin/main. CLI help omits unsupported --repo/--rev, states the
older-binary prerequisite, and explains that --older-than 0 includes freshly used
files. Dry-run calls public process_lock.probe only, leaving an absent namespace
absent. Real prune retains verified acquisition. README and design reflect this.

Red-green: the restored contract initially fails two assertions (unexpected stdio
locks tool and snapshot mismatch); the corrected contract/home/help/MCP selection
passes 84 tests in 4.44s. Reintroducing verified acquisition into dry-run fails the
timestamp/size assertion in the command regression; restoring probe passes (0.04s).
No nonce or held-skip mutation was repeated; their earlier results remain recorded.

Validation: Requested broad selection passes 4216 tests in 158.22s with four workers. Two simultaneous requested storage-lock invocations each
pass 66 tests (7.35s and 7.30s). Lint, typecheck, architecture and ogy check pass.
The first broad run overlapped those invocations and lost shared pytest temporary
directories: 84 passed, 4 failed, 4132 errors (120.69s). FileNotFoundError identifies
ogy-ujz27; the broad repeat uses a private TMPDIR, without changing cleanup code.
Record-format checks: Record-format selection passes 68 tests in 0.17s. No real-account namespace was inspected.

WHAT ELSE: existing ogy-ujz27 owns pytest cleanup isolation; ogy-sjk4v owns shelf
promotion; ogy-bcmm7 owns mixed-version exclusion; ogy-3nfy0 owns concurrent-pruner
recreation. These were not implemented. Coordinator owns review, full gate and
first production prune after stopping older binaries. Bead remains in progress.
KB unchanged: 30 owner waits; dropped lists 26 plain removals, 68 noted answers,
29 delegated answers and three statement clearances. No owner answers recorded.
Record: ogy-jaewa.
