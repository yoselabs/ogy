### ogy-tad58 `ogy review` computes the whole-base facts once (2026-12-17)

**Untested as an agent eval**; deterministic and output-preserving. On the converted own base (676 entries, 179 effective answers) `ogy review docs/kb` ran 25+ minutes: every decision recomputed the work list and the effective snapshot, every projection re-indexed all entries, and every projection re-fingerprinted live entries and re-parsed all event references. Now the facts are built once per snapshot (`review_base`), review runs inside the trusted index so a projection indexes only what it changes, and `History` parses event references once and skips references that stored content already holds.
Result: `ogy review docs/kb` 25+ minutes (killed) to about 28 s; the full output is byte-identical between two runs after the last change, and eight cards (reopened ones included) are byte-identical to the unchanged code.
Tests: tests/test_v3_review_scaling.py.
Record: ogy-tad58.
