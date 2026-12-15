### ogy-d5grl Fault-safe recovery inspection (2026-12-15)

Question: can a transient history inspection failure cause recovery to delete
independently referenced content and retire its pending evidence? Primary metric:
shared-content/journal preservation on failure, followed by a successful retry and
unrelated put. Adopt only if all eight requested cases, expanded fault coverage,
and the glob mutation behave as specified. This deterministic engineering eval
uses no model arms, blinding or model-performance inference.

The original code failed all eight real-dispatcher cases (two layouts, EIO/EACCES,
live rollback/interrupted recovery) in 1.81 seconds. Exact failure:
`assert (root / "history/content" / f"{ref}.yml").exists()` -> `False`.
The hold=5 fingerprint was
`8d94ce420a80fe3fac95c83f5321b201f3a06dff8304f43c4a5e75a1fc993f8b`.
The fixed original eight passed in 2.09 seconds. Restoring glob then caused eight
failures in 2.39 seconds: missing content on read recovery and missing refusal
exception groups on live rollback. The safe implementation was restored.
The fixture was then tightened to compute B's answer after A's live publication,
matching the reported temporal sequence exactly. All 98 journal scenarios passed
(7.33 seconds). A process-local glob replacement on that final fixture again
detected all eight cases (3.71 seconds, four lost-content/four missing-refusal
failures); it changed no source files or concurrent workers.
A second process-local mutation made NotADirectoryError return absence again.
The rollback guard failed with `DID NOT RAISE ReloadRefusedError` (one failure,
0.09 seconds). Both mutation classes were detected; no mutation remains.

One strict listing helper replaces glob; one named byte-read helper serves
before-images, surviving events and the pending journal. Stat/lstat no longer
classifies NotADirectoryError as absence. Publication inspection now owns witness,
cleanup and destination error conversion. Boundary/preflight and private cleanup
errors are wrapped as ReloadRefusedError too. Resolved mutable work is still
retired durably; failed immutable inspection leaves the content and journal for
retry. The full before/after audit is in evals/ogy-d5grl-recovery/README.md.

Expanded faults cover directory opening and partial iteration, surviving event
bytes, live-reference bytes, journal bytes/stat, ownership lstat, preflight and
private cleanup. Initial broad testing corrected a test expectation for the
existing live exception-group contract; the production notice channel is untouched.
Early concurrent startup attempts collected no tests because of a syntax error
in the added recovery catch; this was corrected before the successful runs.
Two simultaneous publication runs with private TMPDIRs passed 202 tests each
in 45.42 and 45.35 seconds; a later six-case extension covers preflight/cleanup.
Repeating both simultaneous runs on the final fixture and six-case extension
passed 208 tests each (61.61 and 61.15 seconds). The first broad selection passed
4533 tests in 321.58 seconds; its collection preceded the final recovery envelope,
six-case extension and exact temporal-sequence fixture. A fresh broad run covers
the final source, tests and both new eval records.

Final requested selection: 4541 passed in 379.35 seconds, with `-n 4` and a
private TMPDIR. Command: `uv run --frozen --no-sync pytest tests/test_v3*.py
tests/test_publication_process.py tests/contracts tests/test_eval_merges.py -n 4
--tb=short`. This collection includes the final source, exact temporal sequence,
all 47 added fault scenarios and both new eval records. No source or test changes
followed collection. just lint, just typecheck, just arch (8 contracts) and
just ogy check pass. Caps: recovery 325 lines/max function 46; inspection 45/17;
publication scenarios 792/76; journal scenarios 570/50, all within 400/80/800.
Adopt this fix round on the specified engineering metric.

KB handoff: Recorded today: 0 answers, 0 with a note. Current status reports
27 open questions. ogy dropped lists 126 existing disclosures: 26 plain-word
removals, 68 noted answers, 29 delegated answers and 3 statements clearing proofs.

Limits: process interruption and injected OS errors, not sudden power loss or
concurrent uncooperative replacement. Byte equality is not authorship evidence
(ogy-31086); inspected journal reconciliation remains ogy-sqlcp. Notice transport
and truncated-journal diagnostics were explicitly excluded. The shelf catalog
inspection found atomic writes but no strict directory-inspection contract; the
potential promotion is recorded in the bead, with no shelf or dependency changes.
No Git operations, just check, credential reads or ~/.cache/ogy access.
The coordinator retains the full gate and integration; the bead stays in progress.

Record: ogy-d5grl.
