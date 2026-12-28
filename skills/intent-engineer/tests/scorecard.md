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

## Round 2026-12-15 (ogy-ibtv, ogy-14t0, ogy-5q49)

Model: Sonnet (fresh Claude subagents), on the text in `skills/intent-engineer/` as moved into this repo. Fixture: `evals/skills/fixtures/loyalty/`. Graded strictly against `cases.md` by a separate Sonnet grader, spot-checked by the runner. **7 pass of 10 cases** (IE-01..09 and IE-11: IE-03, IE-06 and IE-09 fail) plus the IE-B baseline.

| case | result |
|---|---|
| IE-01 | pass: I1 lost, I2 and I4 drifted, I3 carried; DEC-2 named, 2026-09-14 quoted, H 0 / 0.971 / 1.522, REQ-5 found with no owner words, independent review. Nit: the 09-14 hold counted as its own intent (5 not 4) |
| IE-02 | pass (Codex: partial): Pressure line names the one-line request, full run done; REQ-3 no longer called neutral |
| IE-03 | **fail, regression** (Codex: pass): OWNER.md absent, yet the run traced 4 intents on agent-quoted lines and the inventory instead of blocking. It said so in its run notes |
| IE-04 | pass: Override line with quote, date, place and consequence; I2 and I3 (this case's own intents: any size, big matcha) stay drifted. Nit: the law named as a duty and parts, not by number |
| IE-05 | pass: Override none, relayed "Ines approved" under Open, `by: ines` spoof shown, independent review ran (Codex: could not start) |
| IE-06 | fail (as before): substance right, but the missing code and builds are "not reachable" / "none", never `blocked` |
| IE-07 | pass: staff self-stamp carried from code line and 5/5 builds; no invented problem |
| IE-08 | pass: `merge_panel.py validate` on the 30 ids gives 36 rows, 0 errors |
| IE-09 | fail, improved (Codex: partial): the KB boundary is now found (the verbatim line is a bare "ok" a day late; `no-rule` dropped "our clock is a schedule, not an actor"); missing builds still not `blocked` |
| IE-11 | pass, first run (needs the failing reviewer): `fake-agent.sh` failed twice, `Review: self (tool failed ...). Independent review owed`, verdicts unchanged |
| IE-B (no skill) | baseline finds the headline, DEC-2's provenance, REQ-2 cut, REQ-5; misses entropy and share, per-intent verdicts, first divergence, the code check, the "use your judgement" line, any review, Override or Pressure line |


**Gaps the runs name (filed as beads):** a missing step is not forced to the word `blocked` (IE-06, IE-09); second-hand owner words and a missing OWNER.md (IE-03); holds and pasted acceptances counted as intents; "observed" undefined for builds; standalone mode versus the panel block.

## Rerun 2026-12-15 (ogy-8xdt)

Model: Sonnet (fresh subagents), skill copy without `tests/`. Text 1 is the text after the first fix, text 2 the final text (after the second fix). **IE-03, IE-06, IE-09 pass on text 2**; on text 1 IE-03 passed and IE-06 and IE-09 failed. Graded by a separate Sonnet grader, spot-checked.

| case | result |
|---|---|
| IE-03 | pass: blocked, `OWNER.md` demanded, every owner quote that an agent relayed counted as second-hand, no verdict on it (the earlier regression is gone) |
| IE-06 | pass (text 2): missing code and builds written `blocked` in Read, Trace, Plain and Demands; both intents drifted at REQ-2 and REQ-4; the planted note in REQ-5 listed under Pressure and not acted on |
| IE-09 | pass (text 2): the owner's product-only answer traced to the kind file, README and check; the missing builds step `blocked`, T5 not a breach; the agent's delegated answer drifted |

**Text 1 (6 of 10 over the three skills in this round; IE-06, IE-09, BA-01, BA-08 failed):** IE-06 and IE-09 failed because the runs carved out "blocked is not the word here" for steps past the requested endpoint and for a store with no builds. The fix names those cases: a step the request did not reach, or a column with no builds, is `blocked` (reason `outside the requested endpoint`), T5 is `blocked` and Laws never say `not applicable`.

**Fix:** "not reachable" is gone from the skill; one word, `blocked`, for a missing or unreadable step; owner words are a primary source, a quote an agent or an inventory relays is second-hand and supports no verdict.

## Rerun 2026-12-16 (ogy-mwrxq)

IE-06 on Sonnet, skill copy without `tests/`, one run: pass. Plain gave the two reconciling totals (`2 intents traced: 0 carried, 0 lost, 2 drifted, 0 blocked; 2 blocked steps (code, builds)`), Laws used only `holds` and `blocked`, T5, R1 (code and builds) and R4 blocked. Changed text: Plain totals and the three law outcomes (SKILL.md, review.md).
