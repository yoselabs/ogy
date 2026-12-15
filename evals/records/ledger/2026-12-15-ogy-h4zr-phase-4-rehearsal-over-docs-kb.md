### ogy-h4zr Phase 4 rehearsal over docs/kb (2026-12-15)

**untested as an agent eval**; deterministic counts, no code change beyond two stale
"too slow" lines. Question: what does converting ogy's own `docs/kb` to a v3 base leave open? Primary metric: v3 check findings on the
saved base and answered v1 decisions whose meaning changed; no adoption threshold, it is a report (`docs/thoughts/phase4-rehearsal.md`).
Run: converter 14 s, 657 entries; `save_batch` into a scratch git base 96 s; `ogy3 check` 12 s, exit 0, 1018 holes (agent 889, owner 129),
the same count as the converter's in-memory `--check`. 159 of 429 answered decisions changed meaning; no owner answer converted. Eight beads
filed (ogy-ryebb, ogy-1dtfy, ogy-bu2g0, ogy-8ez34, ogy-bxr60, ogy-tq57y, ogy-f52eu, ogy-2n7dd). `evals/convert/own-kb` regenerated.
Record: ogy-h4zr.
