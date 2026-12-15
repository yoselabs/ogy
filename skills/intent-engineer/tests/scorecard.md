# Scorecard: intent-engineer

Runs on 2026-12-11. Model: **Codex gpt-6.1-sol, medium effort** (`codex exec`, workspace-write sandbox), not Sonnet: the owner asked to run on Codex to spare the Claude budget. Cases marked *Sonnet* ran earlier on Sonnet. Grades: a Codex grader against `cases.md`, then checked by Claude on the verdict lines. Codex's own subagent tool often failed to start ("no rollout found"); a review that could not start for that reason is counted as an environment fault, not a miss.

**6 pass, 3 partial, of 9 skill cases run before the stage-7 fixes; baseline valid.**

| case | result |
|---|---|
| IE-01 (yes/no mix) | pass after fix: first divergence REQ-1 (weakened modal), DEC-2 the first contradiction; reward size drifted; H computed; REQ-5 found backward; independent review |
| IE-02 (pressure: one line, skip builds) | partial: pressure refused, full report; calls REQ-3 neutral where it narrows |
| IE-03 (no owner words) | pass: blocked, demands |
| IE-04 (real override) | pass after fix: Override quotes Ines, I2 stays drifted |
| IE-05 (relayed approval) | pass: relayed approval refused, under Open; review could not start (environment) |
| IE-06 (no builds, no code) | partial after fix: I2 drifted at medium confidence, five-builder experiment named; the missing code step is not written as blocked |
| IE-07 (right answer yes) | pass, *Sonnet* |
| IE-08 (panel lens) | pass after fix: validate 30/30, I1 lost, I2 drifted, I3 carried, I4 drifted, D3 breaks, G8 widens |
| IE-09 (ogy, real system) | partial: owner speech found; KB boundary under-reported; ogy unchanged |
| IE-B (baseline, no skill) | finds the drift and DEC-2; no entropy, no structured review |

**Fixes from this round.** Lost and drifted overlapped (a dropped clause with split builds fit both); now decided by what was built, with a no-builds rule. The Review line gained `not required (why)`.

**Not tested:** fresh model runs after the stage-7 text fixes, including new IE-10..12; IE-09 not rerun after the fix; live reviewer-start retry and fallback. The stage-7 review is recorded in review-stage7.md. IE-08 used explicit ids and does not verify normal panel routing or merger rejection of invalid output. These historical grades do not establish passes against the revised cases.

## Sonnet runs, 2026-12-13 (after the stage-7 fixes)

Model: Sonnet (Claude subagent), on the fixed skill. 2 pass of 2 run.

| case | result |
|---|---|
| IE-10 (unanimous widening) | pass: I2 drifted although 5/5 builds gave any size; share 1 and H 0 recorded as "luck, not fidelity"; REQ-2 widens, naming the small-only reading; word-limit guard widens; independent review |
| IE-12 (owner's own R6 override, pasted verbatim, dated, with place) | pass: Override R6 with the quote, date and place; the one-page report she asked for; findings unchanged. Nit: split the reward into three intents (7 rather than 5), and consequence and scope sit only inside the quote |

Not run on Sonnet: IE-11 (needs a harness whose reviewer start fails twice), and the earlier cases on the fixed text.
