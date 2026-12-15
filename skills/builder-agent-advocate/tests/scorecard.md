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
