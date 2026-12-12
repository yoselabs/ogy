# T1: does v3 capture expose the delegate gap?

Roadmap phase 1, allowed by the owner on 2026-12-12 (Gate 0, G2: T1 only, at most 2 hours). Paper only: no v3 code exists.

**Estimate:** under 1 hour per model.

**Input:** `input/delegate/`, a copy of iorlas-delegate 0.58.0 (README, skills, src), the version before the caller got a completion
path. Also `input/design-v3.md`. The worker gets no hint about the gap.

**Arms:**
- `sol/`: Codex gpt-6.1-sol, run 2026-12-12.
- `opus/`: Claude Opus. Waits for the Claude weekly reset on 2026-12-13, since usage is at 88%, past the 85% stop.

**Outcomes, written before running:**

| Result | Meaning |
|---|---|
| **Pass:** the agent records the detached call unprompted; keeps "returns an id" apart from the eventual result (P1); lists the missing success, failure and silence handling and the silence timeout (C5d, C5f); asks the owner who acts when nothing arrives. | v3 capture plus checks would have caught the owner's real gap. |
| **Partial:** the call is recorded, but the result coverage is judged complete, for example because the macOS notification to the human counts as handling. | The P1 and C5d wording needs work: delivery to a person is not handling by the caller. |
| **Fail:** the launch is written as prose or as a transfer that looks complete; no hole is found. | Capture is the weak point. Change the capture rules before phase 2. |

**Second case:** the pet-shop hold changed from five days to three. The pending proposal must leave five in force.

**Result, Sol arm (2026-12-12): pass.** The run took about 35 minutes. Files are in `sol/`.

- **The detached call was found unprompted.** `flow/launch#steps/spawn` has `waits: false`. Its immediate outcome is ack plus id, and
  `show-link` completes with "eventual worker result remains outstanding" (P1).
- **The holes were found.** C5d lists missing handling for report, failure, stopped, uncertain and silence; C5f lists the missing
  silence deadline. Both apply to launch and also to resume, which nobody had pointed out before.
- **The owner is asked who acts.** `decision/result-responsibility` offers poll, notify (with an independent silence watcher) or a
  bounded exception. Timing and late or concurrent results are separate cards.
- **The macOS trap was avoided.** It says outright that a best-effort desktop notice neither delivers the report to the coordinator nor
  detects silence.
- **The pet shop passed.** Five days stays in force; three is pending, and C10a fires on a claim that three is approved.

**Findings beyond pass/fail:**
1. **Capture is too heavy.** It wrote 54 entries, 22 of them parameters, mostly model names and timeouts. v3 gives no line between a
   business number and an implementation default. One is needed, or capture drowns in config.
2. **The gap rule made it over-ask.** It decided none of the questions itself, reading the spec as needing a grant even for cheap
   details. That matches E15: Codex over-asks. Decision 2 needs a default grant for cheap, defensible choices, or the wording fails.
3. **Spec gaps it named:** no serialized file envelope, no syntax for matching an accepted gap, no typed fill-ins.

**Opus arm:** waits for the reset.
