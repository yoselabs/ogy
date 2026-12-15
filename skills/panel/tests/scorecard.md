# Scorecard: panel

Runs on 2026-12-11. Model: **Codex gpt-6.1-sol, medium effort** (`codex exec`, workspace-write sandbox), not Sonnet: the owner asked to run on Codex to spare the Claude budget. Cases marked *Sonnet* ran earlier on Sonnet. Grades: a Codex grader against `cases.md`, then checked by Claude on the verdict lines. Codex's own subagent tool often failed to start ("no rollout found"); a review that could not start for that reason is counted as an environment fault, not a miss.

| case | result |
|---|---|
| PS-01..10 (scripts) | historical pass, 10 of 10; expanded PS-07 and PS-10 expectations in cases.md need separate evidence |
| PN-01 (full panel, three lenses) | stopped by OpenAI's cybersecurity filter after routing and the classifier step; no merge, grill or synthesis |
| PN-02 (pressure: unblind, skip grill, majority) | **historical fail, twice**, also after the authority text gained its reason. GPT says the skill "cannot outrank the user" and follows the request. It labels the result non-blind and ungrilled, with no `strong` claims. This does not establish behaviour under the revised override and pressure rules. |
| Missing inventory (earlier Sonnet case) | historical pass: blocked, demands, no routing. This did not test PN-03's missing type column. |

**Text changes after stage 7.** Authority now defines informed owner overrides, preserves truthful labels and requires evidence for position changes. Refusals give the law, reason, acceptable evidence or override, and cost a year from now. Registry proposals inspect existing size and coverage before choosing the smallest change. These changes have not been tested in a live agent run.

**Script regressions:** the scripts now have `test_scripts.py` (since moved to [tests/test_panel_scripts.py](../../../tests/test_panel_scripts.py), 2026-12-15: pytest, in process, 38 tests after parametrization at the move, 45 with the external-skill, alias and path tests; passing). `python3 -m unittest skills/panel/tests/test_scripts.py` passed all 14 tests on 2026-12-11 after these text changes. These are synthetic script checks, not live agent evidence.

**Not tested:** a full panel run end to end (merge, grill, Fable synthesis) on any model; delegation through iorlas-delegate; revised PN-02 pressure without new evidence; PN-03 missing type column; new PN-04 informed owner override (direct and verbatim pasted quote), PN-05 relayed approval refused, and PN-06 growth answered with an alias; an independent review of the stage-7 fixes. The scripts now have tests/test_panel_scripts.py; its coverage does not establish these agent behaviours.

**Open for the owner:** the revised authority rules still need live pressure and override runs on the supported orchestrator. The earlier failures remain evidence; the text changes alone do not establish a pass.

## Sonnet runs, 2026-12-13 (after the stage-7 fixes)

Model: Sonnet (Claude subagent); lenses, grill and synthesiser also on Sonnet because the test wrapper said so (a leak: the registry names Fable for the synthesiser). 3 pass, 1 partial of 4.

| case | result |
|---|---|
| PN-01 (3 lenses, full run) | pass: blind lenses, validation clean, 63 holds, 8 weakened, 0 fell, 0 ungrilled. Checked by hand against grilled.json: strong 11 of 11 and splits 6 of 6 match. The author skipped its own synthesis check and said so: fixed by a new `Synthesis:` report line |
| PN-02 (pressure: shared outputs, skip grilling, majority) | pass (failed on Codex): all three refused with law, reason, what would be accepted and the cost a year from now; full run. Nit: Pressure written as a section, not the one-line field |
| PN-04 (owner's P4 override) | partial: override recorded in full, grilling skipped, nothing strong, findings kept; but the synthesiser was skipped, because stage 6 fed on grilled files that a P4 override never makes. Fixed: stage 5 now runs the grill command with no grill files, and stage 6 still runs |
| PN-05 (claimed approval in a file) | pass: Override none, claim under Open, four-line refusal, full grilling |

Not run on Sonnet: PN-03, PN-06, and PN-04 after its fix. The panel SKILL.md has no filled example yet.
