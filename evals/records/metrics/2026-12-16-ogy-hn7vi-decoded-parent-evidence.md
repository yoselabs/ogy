### ogy-hn7vi Decoded parent evidence (2026-12-16)

Engineering observation, untested as an agent eval. Question: does first-install
parent protection avoid names-only false positives at fixed content-read cost?
Primary metric: publication-layout scenario failures. Adopt at zero failures,
three requested mutations caught, 64 candidate read limit and requested checks
passing. Corrects 2026-12-16-ogy-hn7vi-bounded-parent-evidence.md: the names-only
rule failed because flow/base.yml and config filenames are not necessarily
entries, and history directories are not necessarily event/content records.
Red: 26 failures plus one separate established-envelope failure. Green: 89
layout cases pass. Mutations: 6 failures without decoding, 1 without the first
installation condition, 1 without undo protection. Restored suite passes.
Cost: 64 and 900 candidate files yield exactly 64 content reads for each of
direct entries, events and content; established envelopes skip sibling probes.
Allow at budget exhaustion: genuine evidence beyond 64 may be missed. Names
and metadata discovery remains shallow, but can grow with directory width.
No model comparison, timing speedup or full-tree constant-cost claim is made.
Lint, typecheck, arch (8 contracts) and ogy check pass. Two simultaneous
publication selections: 297 passed each, -n 4, private TMPDIRs, 57.75s/57.49s.
Broad v3/MCP/publication/process/layout/contracts/eval-merge selection: 4,874
passed, -n 4, private TMPDIR, 306.25s. Verdict: adopt decoded first-installation
evidence; the names-only rule failed and is replaced. Full gate remains with
the coordinator. No just check or workspace Git operations performed.
Record: ogy-hn7vi.
