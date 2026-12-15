### ogy-bmds2 Converted-base import with history events: reviewed answers decoded once per snapshot (2026-12-16)

Question: why does `save_batch` of the converted KB with 169 history events take 402 s
(96 s without), and does decoding the reviewed history once per snapshot remove it?
Primary metric: seconds for lane D's rehearsal import and its findings. Adoption rule:
under 150 s with identical findings.

Scenario: `rehearsal/mat.py` (convert `docs/kb` with its Git history, `save_batch` into an
empty base). cProfile of main: 1458 s under the profiler; `reviewed_history` was called
65,221 times and re-decoded every answer event each time (`reviewed_answers`, 1096 s of the
1458 s), reached through `displaced_candidate` and `build_projection_sources`.

Arms: main versus `reviewed_history` memoised per snapshot with the existing check scope.

Results: 106.3 s, `can_save` true, 1017 findings (same as main). New call-count test
`test_reviewed_history_decodes_once_per_snapshot_per_check` fails on main (2 decodes) and passes.

Verdict: adopt. `validate_chains`/`head()` (ogy-2fmhl, ogy-ac1j4) were not the cause here.
Record: ogy-bmds2.
