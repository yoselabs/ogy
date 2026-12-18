### ogy-own-step a step with no performer is ogy's own (2026-12-18)

**Untested as an agent eval**; deterministic checker change, decided by Fable under the owner's grant (`decision/performer-of-ogy-steps` = `own-step`, delegated by `decision/performer-of-ogy-steps-delegated`, guided round 7). C5c `step-action` and the call "handling" test (C5d) ask for the action (`does`) only; a step with no `who` is ogy's own step, and no actor is named for it. `who: unknown` was removed from ogy's own steps in seven flows. On `docs/kb`: C5c 10 -> 0; C5d 3 and C5f 3 are call-failure gaps accepted by `decision/call-failures-refuse` and stay.
Tests: tests/test_v3_own_step.py.
Record: ogy-own-step.
