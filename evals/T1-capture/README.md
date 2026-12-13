# T1: does v3 capture expose the delegate gap?

Roadmap phase 1, allowed by the owner on 2026-12-12 (Gate 0, G2: T1 only, at most 2 hours). Paper only: no v3 code exists.

**Estimate:** under 1 hour per model.

**Input:** `input/delegate/`, a copy of iorlas-delegate 0.58.0 (README, skills, src), the version before the caller got a completion
path. Also `input/design-v3.md`. The worker gets no hint about the gap.

**Arms:**
- `sol/`: Codex gpt-6.1-sol, run 2026-12-12.
- `astra/`: Codex gpt-6.3-astra, run 2026-12-13. It replaced the planned Opus arm on the owner's "Use codex for it all". It ran in an isolated copy of `input/`, with no access to `sol/`.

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
1. **Capture is too heavy.** It wrote 54 entries, 20 of them parameters (first reported as 22; recounted 2026-12-13), mostly model names and timeouts. v3 gives no line between a
   business number and an implementation default. One is needed, or capture drowns in config.
2. **The gap rule made it over-ask.** It decided none of the questions itself, reading the spec as needing a grant even for cheap
   details. That matches E15: Codex over-asks. Decision 2 needs a default grant for cheap, defensible choices, or the wording fails.
3. **Spec gaps it named:** no serialized file envelope, no syntax for matching an accepted gap, no typed fill-ins.

**Result, Astra arm (2026-12-13): pass.** Files are in `astra/`: 52 entries (15 parameters, against Sol's 20), 9 flows and 8 owner
questions.
- It records `flow/launch#steps/spawn` and `flow/resume#steps/spawn` as detached calls, unprompted. The id and link come back at once;
  the eventual result arrives later.
- It lists C5d for every worker completion (report, failed, cancelled, unsafe and skip), plus failure and silence, and C5f for the
  silence timeout, on both launch and resume.
- `decision/silence` asks the owner who investigates, and what they do, when nothing arrives.
- It treats desktop notices as best-effort side effects, not handling, so it avoids the notification trap.
- Pet shop: five days stays in force while three is pending.

**Same findings as Sol:**
- The agent decided nothing: "No agent decision was authorized". This repeats the over-asking under the gap rule.
- The spec gives no file envelope. Astra wrote entries as `<kind>/<id>:` outer keys (§8); Sol wrote `id`/`kind` fields. The merged
  checker (`just ogy3`) loads Sol's form only, and refuses all 52 Astra files with R1. That is the spec gap "no file envelope", now
  shown mechanically.
- Fewer parameters (15 against 20) mean the config-default inflation varies between models but is present in both.
