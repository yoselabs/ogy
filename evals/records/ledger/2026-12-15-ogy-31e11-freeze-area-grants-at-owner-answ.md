### ogy-31e11 Freeze area grants at owner answer time (2026-12-15)

Question: can an area grant grow without a new owner answer? Primary engineering
metric: unauthorized later members (adopt at zero), with original-member and
explicit-target answers preserved. Untested as an agent eval; deterministic
scenarios only, in `tests/test_v3_authority.py`, entries and facts.

The initial focused run was red (18 failures, including fixture setup errors
corrected before green). The T1 same-area arrival failed directly on old behavior.
Tests cover new and moved-in decisions, moved-out and removed members, retained
membership integrity, legacy denial, exact R2/R3 refusals, unchanged files after
refusal, and initially a reviewed historical renewal. After the slice 25 merge,
ogy-31e11-cli-renewal replaces the fabricated successor with a real reviewed CLI
switch followed by a delegated CLI answer.
The first broad run passed 3,813 cases and found five failures: two removal-test
calls already corrected during that run, and three unchanged goldens detecting
empty membership on ordinary answers. The writer now stores membership only for
area-target options; goldens were not edited.

Twelve process-local mutations were caught: removing the frozen boundary (8 failures),
ignoring current area membership (2), dropping explicit targets (4), omitting
capture (8), excluding membership from the seal (2), skipping known-identity
validation (2), skipping list-shape validation (2), omitting the newcomer from
renewal (2), ignoring removed decision liveness (2), and computing membership
twice (2), bypassing live activation validation (4), and suppressing the specific
membership diagnostic (6). Positive controls passed in the current-area and explicit-target runs.
Mutation harness: `/tmp/area_freeze_mutations.py`; source files were never mutated.

WHAT ELSE: coordinator full gate and replay. CLI renewal is covered by
ogy-31e11-cli-renewal through slice 25's reviewed switch.
Legacy membership renewal is recorded on P3 `ogy-q9yzy`; no upgrade path added.
Final validation: `just lint`, `just typecheck`, `just arch` and `just ogy check`
pass. The requested `pytest tests/test_v3*.py tests/test_mcp_v3.py
tests/test_v1_deletion_waves.py -n 4` run passes all 3,818 cases in 253.59 seconds.
The 274-case focused CLI/review/authority/retirement run also passes, with unchanged
goldens. Source/function/test caps and both new eval record boundaries pass.
No Git operations, `just check`, v1 edits, publication or snapshot-opening changes.

Record: ogy-31e11.
