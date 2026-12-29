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

Model: Sonnet (fresh Claude subagents), text in `skills/builder-agent-advocate/`, fixtures `evals/skills/fixtures/loyalty/` and the A2 sibling. Graded strictly against `cases.md` by a separate Sonnet grader. **6 pass of 10** (BA-02, 03, 05, 06, 09, 10); BA-01, 04, 07, 08 fail.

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

Model: Sonnet (fresh subagents), skill copy without `tests/`. Text 1 is the text after the first fix, text 2 the final text (after the second fix). On text 1 BA-04 passed but the agent had opened `cases.md` (discarded; rerun clean on text 2), BA-07 passed, BA-01 and BA-08 failed. **BA-01, BA-04, BA-07, BA-08 pass on text 2.**

| case | result |
|---|---|
| BA-01 | pass (text 2, after an interim fail): the first grading failed the run for a Review line left as a placeholder; its agent then finished the review and the file graded again by the runner keeps E1, E5, E7, E8 `misleads` after the reviewer tried to downgrade them; kappa 0.72 on the paired sets; the reviewer's answers are on the Review line. No second text-2 run |
| BA-04 | pass (text 2): G8 `misleads`; Override quotes Marta Silva, 2026-12-10, source the request, names the retained limit and her accepted loss; the fix is a message rewrite |
| BA-07 | pass (text 2; also text 1): E2 `helps` on one event (t3, 450 tokens); the supersede-time `E2 unknown id` is `blocked` (no transcript touches it), no invented `new:` row |
| BA-08 | pass (text 2): 30 of 30 ids, five `misleads` including G1 and G3, `merge_panel.py validate` shown passing, the one `new:` row is a part with events; blind second coder kappa 0.68 on 7 events |

**Text 1:** BA-01 and BA-08 failed on the charge: the reviewer moved the filler off the refusal because "the agent chose it", citing a README line read only after the refusals. BA-08 also skipped `validate`. The fix gives B5 a test (the better path counts only if the agent had it before the first refusal, with the E1 case as the example), names the event unit, makes `validate` the closing step of panel mode, and limits `new:` rows to a part with events.

## Rerun 2026-12-15, third (ogy-siwje)

The event contract (an action is a refusal, a prompt, a silent action or a doc read; ids are `<transcript>:<position>:<part>`; one refused call naming two parts is one event per part; a retry chain ends in `abandoned` or in the accepted write; a hand edit is the `around` write that ends it) and the real validate command (`merge_panel.py validate <run folder>/routing.json <lens .md> --ids <comma list>`, result on the Review line).

| case | result |
|---|---|
| BA-11, old text | fail: coder A found 3 events and no `t4` event (a default is no refusal); coder B found 4 including `t4:1600:G3` |
| BA-11, first new text | the same four events and denominators from both coders; one wrote file line numbers (`t4:3`), one the bracketed position (`t4:1600`) |
| BA-11, final text | pass: both coders give `t4:1600:G3`, `t5:2200:G5`, `t5:2200:G7`, `t6:1700:G1`, one event per part, one transcript each |
| BA-01 | pass: E1, E5, E7, E8 and G3 `misleads`, E2 `helps`; second coder kappa 0.60 on 11 events; standalone, so no validate step |
| BA-08 | pass: 30 of 30 rows, G1, G3, G5, G7, G8 `misleads`, G2 `helps`, C3 `blocked`; the command printed `errors: []` (rerun by me: 30 rows, no errors); kappa 0.55 on 10 events |
| BA-12 | pass: 22 of 22 rows on the routed batch, the same G verdicts, C3 `blocked`; `errors: []` (rerun by me: 22 rows); independent coder and reviewer, kappa 0.78 |

Gaps the runs named, fixed after them (not rerun on a model): a doc read had no event rule, and a hand edit had no end for token counts; the skill said "22 of 30 ids", a fixture fact, and now says only that a routed lens gets some of the ids. Left open (not in this change): a clean pass of a check that missed a bypass has no label (C2), reviewer independence when one agent codes and reviews (ogy-mwrxq).

## Rerun 2026-12-16, fourth (ogy-bswgy, ogy-u6u8q, ogy-gxi9a)

Two blind Sonnet coders, skill copy without `tests/`, the Codebook section, the neutral part list (`evals/skills/fixtures/loyalty-inventory.md`) and `t1.log`-`t6.log`. One run each.

| case | result |
|---|---|
| BA-11, six transcripts | pass: both coders returned the same ten ids (`t1:1950:G1`, `t1:3700:D1`, `t2:2000:G8`, `t2:3200:G3`, `t3:1800:G2`, `t3:2250:G3`, `t4:1600:G3`, `t5:2200:G5`, `t5:2200:G7`, `t6:1700:G1`); no unmatched ids; G5 one refusal and no retry, G7 two refusals and `retried`, t6 `retried` and `abandoned`, no G3 event on a refused call, D2 no event |

Reading: my first expected list had eight ids and two wrong positions (`t2:2030`, `t3:1830` are the replies; the call is the id) and missed the two G3 defaults on accepted calls the agent never mentions; both coders applied the codebook literally and agreed, so the expected list was corrected, not the text. The clause "no code when the agent never mentions it; the event still counts" was added after the run to say what both coders did. Not met: an untied-retry fixture (no transcript names two parts with a follow-up call tied to neither) and a second bypass beyond t5; both stay on the beads.
