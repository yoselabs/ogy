### ogy-fbnnc Readable forks and write guard (2026-12-16)

Question: Can merged histories remain inspectable without selecting competing answers or authorizing ordinary writes?
Primary metric: deterministic acceptance scenario pass rate. Adopt only at 100%, with the full v3 suite and static gates green.

Scenario: two sessions answer differently, independently establish identical roots, or extend a shared root; their histories are copied together.
Both entries and facts layouts exercise readable forks, one owner integrity finding per target, globally blocked readiness,
disabled answer receipts, suppression of connected effective and pending answers, competing creations, and preservation of unrelated answers.
Put, preview, move, withdraw, conversion, single answer, ordered reply, explicit history import and a stale baseline refuse without changing bytes.
Malformed events, dangling references, forged bases, invalid receipts, cycles, invalid predecessors, missing bases and retirement violations remain hard errors.

Deterministic regression: tests/test_v3_forks.py contains 40 passing cases in a 165-test run with eval-record regressions.
The earlier history, diagnostic and record-focused run passed 533 tests. The record-only run passed 125 tests.
Initial full v3 run: 4,689 passed, two failed (an obsolete fork-load assertion and a missing diagnostic occurrence); both are corrected and the focused rerun is green.
Final full-suite gate: 4,699 passed in 297.12 seconds. Verdict: adopt. Static lint and strict typing pass; import boundaries pass all eight contracts.
Disabling the locked writer guard in memory produced two expected failures, proving the preparation boundary is tested; no mutation remains.
The staging regression failed in both layouts before publication reload explicitly reused strict validate_history; both cases now pass.
Agent eval: untested. No agent arms, blind scoring or model-quality claim.

Test execution history (repeated executions, not unique tests):

| Run | Passed | Failed | Reading |
| --- | ---: | ---: | --- |
| Initial forks, base evidence and base sync | 52 | 6 | Owner responsibility needed correction |
| Same focused files | 52 | 6 | Disabled receipt rendering needed correction |
| Forks only | 8 | 0 | Initial cases green |
| Forks and all three base files | 122 | 2 | New test reused an entry id across kinds |
| Forks only | 28 | 0 | Expanded cases green |
| First full v3 suite | 4689 | 2 | Old fork-load assertion and diagnostic occurrence |
| Forks, history, findings and eval records | 533 | 0 | Corrections green |
| Writer guard disabled in memory | 0 | 2 | Expected mutation failures; serial pytest.main probe |
| Eval records only | 125 | 0 | Record format green |
| Staging before strict reload validation | 0 | 2 | Expected red regression |
| Forks and eval records after staging fix | 165 | 0 | All 40 fork cases green |
| Interim full v3 suite | 4697 | 0 | Collected before the two staging cases were added |
| Final full v3 suite | 4699 | 0 | Includes staging cases and final source |

All ordinary pytest runs used six workers and distinct /tmp/ogy-fbnnc-* basetemp directories.
Static gates: ruff check, ruff format, pyrefly check and lint-imports; all pass. Source files remain at most 400 lines and functions at most 80.

Changed files and final line counts (26 files):

| File | Lines |
| --- | ---: |
| src/ogy/v3/answers.py | 165 |
| src/ogy/v3/assignments.py | 389 |
| src/ogy/v3/candidates.py | 211 |
| src/ogy/v3/checks.py | 130 |
| src/ogy/v3/cli.py | 115 |
| src/ogy/v3/cli_check.py | 75 |
| src/ogy/v3/find.py | 151 |
| src/ogy/v3/forks.py | 48 |
| src/ogy/v3/history.py | 299 |
| src/ogy/v3/history_chain.py | 77 |
| src/ogy/v3/links.py | 399 |
| src/ogy/v3/publication.py | 176 |
| src/ogy/v3/receipts.py | 96 |
| src/ogy/v3/review_cards.py | 335 |
| src/ogy/v3/review_output.py | 40 |
| src/ogy/v3/rules.py | 126 |
| src/ogy/v3/snapshot.py | 398 |
| src/ogy/v3/transactions.py | 221 |
| src/ogy/v3/writer.py | 158 |
| tests/test_v3_base_chain.py | 269 |
| tests/test_v3_base_evidence.py | 325 |
| tests/test_v3_base_sync.py | 69 |
| tests/test_v3_forks.py | 344 |
| tests/test_v3_history.py | 791 |
| evals/records/ledger/2026-12-16-ogy-fbnnc-readable-forks-and-write-guard.md | 84 |
| evals/records/metrics/2026-12-16-ogy-fbnnc-readable-forks-and-write-guard.md | 11 |

Deviations and additions: the existing base-chain and history tests also needed their old load-error assertions updated.
Initial fork implementation preceded its new regression tests; the staging regression was run red before its fix.
An additional process-local mutation probe used serial pytest.main instead of the six-worker gate invocation; no source mutation remains.
The interim full suite overlapped the staging regression work and is not claimed as the final-tree validation.
No feature-scope deviation: only readable forks and write refusal were implemented. No Git mutations, beads writes, credential reads or delegation.

Write-path audit: CLI put (including move, withdraw and convert members) and explicit imports use save_batch then save_locked.
Single choices and ordered replies use answer_batch, reviewed_under_lock and save_locked. MCP dispatches these same CLI paths.
Publication staging retains strict history validation; the v1 converter is a dry run and uses strict validation.
The authoritative guard follows the locked reload, before preparation; preview and receipt validation reuse refuse_forks for matching diagnostics.

The resolve command is ogy-kpd6m and is not built. Until it exists, the owner must revert one conflicting side with Git.
Astra round 1: two readers fixed (the fork closure now includes agent answers resting on a forked grant, and a forked
decision's card shows no grants; two unit tests). Filed as beads, not built: a concurrent legitimate pending observation
beside an independent put still leaves the snapshot unreadable (ogy-8pdmr), spurious R1 on competing creations (ogy-weq0s),
diff hiding a fork (ogy-rxtvo), wording of forked pending records (ogy-dumv5).
Astra round 2 (the limit): the agent-credit fix compared the grant against addresses; it now compares the granting event id
(a unit test covers it, though it uses a hand-built snapshot, not a real grant receipt). Beads at the limit: ogy-nwgop
(a forked grant condition restoring displayed authority) and ogy-0jpo1 (hand-edited history accepted as a fork).
Record: ogy-fbnnc.
