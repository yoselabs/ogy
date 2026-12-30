# Merge-test performance, 2026-12-30

Task: `ogy-pqdin`. Compare the existing reader reuse and disabled Git housekeeping with the additional changes in this worktree. No case, seed, skip condition or existing assertion was removed.

## Repeated file timings

Each sample used `just test tests/events/test_v3_<name>.py -n 2 --durations=15`. Two fresh pytest runs per file, before and after. Times below are the recipe’s `ogy-test-time` test wall time, excluding gate queueing and orchestration. CPU is user plus system time summed across the test processes. Other jobs ran on the machine; final measurements also overlapped related verification, within six test workers total. Ranges and CPU work are more useful here than a single best wall time.

| File (`test_v3_…py`) | Before wall, s | After wall, s | Mean wall change | Before CPU, s | After CPU, s |
|---|---:|---:|---:|---:|---:|
| `resolve` | 6.23–6.59 | 5.75–6.22 | -6.6% | 11.42–11.99 | 10.02–10.14 |
| `resolve_cases` | 51.95–52.16 | 55.94–56.40 | +7.9% | 101.78–102.02 | 100.98–104.55 |
| `resolve_merge` | 20.82–47.73 | 22.55–23.19 | -33.3% | 41.57–43.24 | 43.14–45.03 |
| `whole_entry_merge` | 144.23–195.83 | 92.49–100.44 | -43.3% | 221.99–231.65 | 172.13–184.74 |
| `merge_property` | 84.36–122.62 | 77.03–92.24 | -18.2% | 161.82–164.89 | 151.38–166.85 |

The sum of the five file times changed from 359.55–372.98 seconds to 255.34–276.92 seconds; mean reduction 27.3%. Each run retained 16, 67, 57, 67 and 116 passes respectively; the whole-entry file retained its 26 existing Git-text-conflict skips.

The clear wall-time improvement is concentrated in whole-entry merge tests. Resolve-case timings are slightly slower; the other files do not establish a consistent improvement. The baseline spread and concurrent machine load limit claims about small differences.

## Profiles and Git starts

A scratch pytest plugin used `cProfile` around each selected test protocol and a Python audit hook for actual `subprocess.Popen` Git starts. Every test still ran through `just test … -n 0 -p merge_profile`. These are instrumented diagnostic timings, not substitutes for the repeated two-worker file timings. Whole-entry profiles run after an earlier whole-entry case have a warm prepared base; file timings include the cold base construction once per worker.

| Case | Snapshot loads | History validations | History decodes | `cat-file` | `rev-parse` | `ls-tree` | All Git starts |
|---|---:|---:|---:|---:|---:|---:|---:|
| resolve: command from file | 38 → 38 | 32 → 31 | 24 → 23 | 0 → 0 | 128 → 128 | 0 → 0 | 129 → 129 |
| whole entry: withdrawal plus older branch | 475 → 436 | 489 → 396 | 383 → 296 | 1176 → 948 | 2796 → 2491 | 588 → 474 | 4836 → 4150 |
| whole entry: two creators | 113 → 112 | 107 → 93 | 75 → 61 | 204 → 156 | 643 → 615 | 102 → 78 | 1036 → 936 |
| property: two branches, seed 0 | 55 → 53 | 49 → 45 | 39 → 35 | 48 → 40 | 321 → 304 | 41 → 32 | 462 → 428 |
| resolve cases: confirmation plus field | 35 → 35 | 28 → 27 | 19 → 18 | 24 → 20 | 204 → 202 | 12 → 10 | 298 → 290 |
| resolve merge: disputed field | 16 → 16 | 15 → 14 | 12 → 11 | 40 → 40 | 107 → 107 | 20 → 20 | 203 → 203 |

The expensive withdrawal case originally spent 29.584 s in 475 snapshot loads, including 11.923 s in history validation, 3.775 s in history decoding and 11.165 s in snapshot file acquisition (nested cumulative timings overlap). Afterward, 436 loads took 25.815 s, validation took 11.045 s, decoding took 3.365 s and file acquisition took 9.430 s. Its total profiled time changed from 53.800 s to 49.099 s; Python function calls fell from 144.0 million to 129.1 million. The Git transport itself fell from 4,758 calls / 9.388 s to 4,073 calls / 7.139 s. This is both less Git work and less Python work, with substantial work still remaining.

## Changes and behavior

- The existing immutable-object cache now stores successfully read bytes per resolved commit and path, rather than per exact ordered batch. Overlapping batches and subsets reuse bytes. The same shelf regular-file reader still validates every uncached path; failed reads are retried. Cache dictionaries remain inside `reading_objects()` and respect repository/environment separation.
- Snapshot history processing uses the existing `one_scope()` record-computation scope. It ends when the load ends; mutable snapshots do not acquire a persistent computation cache.
- Settlement staging returns its verified snapshot. The final reload still reacquires files, HEAD history and context; only an exact byte/context match reuses the already validated parse, as ordinary writes already do.
- Answer test helpers pass their reviewed snapshot through the existing `known=` input and keep immutable Git reads in one review/answer action. The locked reread still checks the current files. Settlement helpers forward an already observed clash fingerprint rather than inspecting the identical copied repository again.
- Existing `PreparedRepositories` images prepare the shared whole-entry base and repeated fork setups. Every case gets independent directories, bytes, refs, modes and links. Branch writes, merge orders, seeds, settlement paths and assertions still execute.
- Type annotations added along these paths reduced existing diagnostics. `.config/rule-floor.json` was regenerated downward; no checker rule was relaxed.

## Verification

The overlapping-batch regression failed before the change (three blob batches rather than one), then passed. Existing tests also move HEAD inside the same read scope and between operations, keep the old immutable reader usable, and retry a failed object read. New staged-publication tests inject changed entry/event bytes through the external file store: settlement refuses, rolls back newly published history, and preserves an external edit to an otherwise unchanged entry.

All 144 original assertions in the four changed merge-test/helper files were retained verbatim at the AST level. The existing repository-image isolation tests cover bytes, refs, file modes, symlinks, setup input changes, failed builds and eviction.

`just test tests/events tests/storage tests/write tests/repo/test_repository_images.py -n 3` passed: 2,231 tests and 26 existing skips in 337.57 s. Focused snapshot tests passed (153), as did the history/Git-reader regressions (93) and publication/switch/preview regressions (62). `env -u PYTHONPATH just preflight` passed; the ambient delegate PYTHONPATH was removed for the type checker. No `just check` was run, per the task instruction.

## Remaining cost

The shelf regular-file reader repeatedly resolves an already resolved commit and traverses immutable directory objects before reading blobs. History paths still need multiple `cat-file --batch` processes per uncached read. Inspection confirmed `RealRepo.commit` starts `rev-parse` for the same ref again; mutable ref results were deliberately not cached here. The expensive case still starts Git thousands of times and spends 11.045 profiled seconds validating history.

Deferred follow-up `ogy-1kqei` captures operation-safe traversal/ref reuse in `git-porcelain`, retaining malformed-tree, unsafe-path, missing-object and refusal-order guarantees. Coordinator-owned shelf work and release are required. No Git mutation of this checkout or shelf was performed.
