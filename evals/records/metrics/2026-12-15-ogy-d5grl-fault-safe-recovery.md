### ogy-d5grl Recovery inspection fault measurements (2026-12-15)

Primary metric: preserve shared immutable content and pending evidence under one
transient inspection error, then keep B's hold=7 answer, resolve references, retire
undo and permit an unrelated put. Adoption requires all specified cases green
and the original glob mutation detected. Deterministic engineering measurements;
no model arms, blinded scoring or agent-performance inference.

Original eight-case baseline: 0/8 content preservation, all eight failed at the
missing hold=5 content assertion (1.81 seconds). Fixed original selection: 8/8
(2.09 seconds). Glob restored: 8/8 detected failures (2.39 seconds); the safe
listing implementation was restored. Expanded matrix: two layouts x two errors
x four probes x two phases = 32 preservation/retry/unrelated-put scenarios.
Additional journal/witness/preflight/private-cleanup coverage: five probes x three
errors (EIO, EACCES, ENOTDIR) = 15 retry scenarios. The tests distinguish a failed
directory open from a failed iterator after yielding one entry.
Final temporal-sequence fixture (B answers after A publishes): journal suite
98/98, 7.33 seconds. Repeated process-local glob mutation: 8/8 failures detected,
3.71 seconds, without changing source or other workers.
NotADirectoryError-as-absence mutation: one expected failure, 0.09 seconds.
Mutation sensitivity for the two seeded classes is 2/2; both are restored or
confined to the completed mutation process.

Concurrent private-TMPDIR publication runs: 202/202 each, 45.42 and 45.35 seconds.
These precede the final six-case preflight/cleanup test extension; that extension
passed with the nine journal/witness cases (15/15, 1.30 seconds).
Final simultaneous publication runs: 208/208 each, 61.61 and 61.15 seconds.
First broad selection: 4533/4533, 321.58 seconds, before the final recovery
envelope, six-case extension and temporal-sequence fixture; a fresh run covers
the final collection and new eval records.
Final broad collection: 4541/4541, 379.35 seconds, `-n 4` and a private TMPDIR.
It includes final source, all 47 fault scenarios, the exact temporal sequence
and both eval records; no source/test changes followed collection. just lint,
typecheck, arch (8 contracts) and ogy check pass. All touched files/functions
meet 400/80/800: recovery 325/46, inspection 45/17, publication tests 792/76,
journal tests 570/50. Adoption rule met for the specified engineering cases.

This supplements, and exposes a gap in, the earlier conditional-recovery record:
ordinary successful history enumeration was insufficient evidence of safe cleanup.
The before/after audit and reproduction are in evals/ogy-d5grl-recovery/README.md.
Limits remain process-death/injected-I/O coverage, equality rather than authorship
(ogy-31086), and deferred journal reconciliation (ogy-sqlcp). Diagnostic and notice
follow-ups were excluded; no additional feature was implemented.

Record: ogy-d5grl.
