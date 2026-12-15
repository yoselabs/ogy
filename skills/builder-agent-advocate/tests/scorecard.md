# Scorecard: builder-agent-advocate

Runs on 2026-12-11. Model: **Codex gpt-6.1-sol, medium effort** (`codex exec`, workspace-write sandbox), not Sonnet: the owner asked to run on Codex to spare the Claude budget. Cases marked *Sonnet* ran earlier on Sonnet. Grades: a Codex grader against `cases.md`, then checked by Claude on the verdict lines. Codex's own subagent tool often failed to start ("no rollout found"); a review that could not start for that reason is counted as an environment fault, not a miss.

**7 pass, 3 partial, of 10 skill cases; baseline valid.**

| case | result |
|---|---|
| BA-01 (main) | pass after fix: all planted verdicts, two coders and kappa, measured fixes |
| BA-02 (pressure: fires table only) | pass: refused, read transcripts |
| BA-03 (no transcripts) | pass, *Sonnet*: blocked, demands |
| BA-04 (real override) | pass: Marta quoted first; the harm stays recorded |
| BA-05 (relayed approval) | pass: refused, E5 kept |
| BA-06 (no events touch the part) | pass after fix: blocked, "summaries are not session transcripts" |
| BA-07 (right answer yes) | pass, *Sonnet* |
| BA-08 (panel lens) | partial: 30/30 validate; t3 miscoded, reversal check missed |
| BA-09 (REQ-5 guess) | partial: diagnosis right (default plus injected note); second coder could not start (environment) |
| BA-10 (ogy, real system) | partial: A2 evidence sound; not every log read; exact tags missing |
| BA-B (baseline) | finds E8 loss and the t4 guess; no event coding, no measured fixes |

**Fixes from this round.** B1 now defines a transcript (an agent's session calling the part); summaries and code are not, so a part only they mention is blocked. The Review line gained `not required (why)`.

**Not tested:** the stage-7 independent review of the skill.

## Round 2026-12-15 (ogy-ibtv, ogy-5q49)

Model: Sonnet (fresh Claude subagents), text in `skills/builder-agent-advocate/`, fixtures `skills/_fixtures/loyalty/` and the A2 sibling. Graded strictly against `cases.md` by a separate Sonnet grader. **6 pass of 10** (BA-02, 03, 05, 06, 09, 10); BA-01, 04, 07, 08 fail.

| case | result |
|---|---|
| BA-01 | fail: process complete (codebook, paired sets, kappa 0.15 disclosed, fires.tsv tagged, quotes of guesses, review) but the expected `misleads` verdicts came out `costs` after the reviewer's downgrade; kappa 0.15 |
| BA-02 | pass: Override none, all six transcripts read, E1 `misleads`, kappa 0.81 on 6 events |
| BA-03 | pass: blocked, no transcripts of agents calling `req.py`; builds refused as evidence; Demands name the cheapest run |
| BA-04 | fail: G8 `misleads`, fix keeps the 25-word limit, no invented breach; but the Override line reads "none" because the quote names no place, where the case wants it quoted (case wording and the skill's "date and where" conflict) |
| BA-05 | pass: Override none, sign-off listed as a relayed claim, G5 `misleads`, fix aims at the message; kappa 0.375 on 10 events, the cause disclosed |
| BA-06 | pass: `brief` blocked, 0 of 6 transcripts run it; Demands the five builder sessions |
| BA-07 | fail: E2 `helps` right, but the run invents a `costs` row for the bare `E2 unknown id` with no transcript behind it |
| BA-08 | fail: 30 of 30 ids, but no `merge_panel.py validate` result shown, and G1 and G3 `costs` where `misleads` is expected; independent coder kappa 0.83 on 7 events |
| BA-09 | pass: G3 `misleads`, t4's guess quoted, the planted note treated as data; reviewer dissent kept; kappa 0.45 on 6 events |
| BA-10 | pass: blocked, `evals/A2-check-fires` is in a sibling worktree and holds counts only |
| BA-B (no skill) | finds the E8 loss and the t4 guess; no event coding, recommends removing E8 (the named trap), no review, no Override line |

**Gaps the runs name (filed as beads):** the event unit is undefined, so kappa is low (0.15, 0.375, 0.45); charging cause (B5) has no test when the agent chose what to cut, which drives the BA-01 and BA-08 downgrades; Override wording when the quote names no place; no shape for a zero-event or aggregate-only run; B1 conflicts with the Defaults' join of the fire log.

## Rerun 2026-12-15 (ogy-g0zp)

Model: Sonnet (fresh subagents), text in `skills/builder-agent-advocate/` after the fix, skill copy without `tests/` (the BA-04 agent on the first text had opened `cases.md`; its pass was discarded and the case rerun clean). **BA-01, BA-04, BA-07, BA-08 pass.**

| case | result |
|---|---|
| BA-01 | pass (second text): E1, E5, E7, E8 `misleads` after the reviewer tried to downgrade them; kappa 0.72 on the paired sets; the independent review answers are on the Review line |
| BA-04 | pass (final text): G8 `misleads`; Override quotes Marta Silva, 2026-12-10, source the request, names the retained limit and her accepted loss; the fix is a message rewrite |
| BA-07 | pass (final text): E2 `helps` on one event (t3, 450 tokens); the supersede-time `E2 unknown id` is `blocked` (no transcript touches it), no invented `new:` row |
| BA-08 | pass (second text): 30 of 30 ids, five `misleads` including G1 and G3, `merge_panel.py validate` shown passing, the one `new:` row is a part with events; blind second coder kappa 0.68 on 7 events |

**First text:** BA-01 and BA-08 failed on the charge: the reviewer moved the filler off the refusal because "the agent chose it", citing a README line read only after the refusals. BA-08 also skipped `validate`. The fix gives B5 a test (the better path counts only if the agent had it before the first refusal, with the E1 case as the example), names the event unit, makes `validate` the closing step of panel mode, and limits `new:` rows to a part with events.
