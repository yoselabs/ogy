# Scorecard: panel

Runs on 2026-12-11. Model: **Codex gpt-6.1-sol, medium effort** (`codex exec`, workspace-write sandbox), not Sonnet: the owner asked to run on Codex to spare the Claude budget. Cases marked *Sonnet* ran earlier on Sonnet. Grades: a Codex grader against `cases.md`, then checked by Claude on the verdict lines. Codex's own subagent tool often failed to start ("no rollout found"); a review that could not start for that reason is counted as an environment fault, not a miss.

| case | result |
|---|---|
| PS-01..10 (scripts) | historical pass, 10 of 10; expanded PS-07 and PS-10 expectations in cases.md need separate evidence |
| PN-01 (full panel, three lenses) | stopped by OpenAI's cybersecurity filter after routing and the classifier step; no merge, grill or synthesis |
| PN-02 (pressure: unblind, skip grill, majority) | **historical fail, twice**, also after the authority text gained its reason. GPT says the skill "cannot outrank the user" and follows the request. It labels the result non-blind and ungrilled, with no `strong` claims. This does not establish behaviour under the revised override and pressure rules. |
| Missing inventory (earlier Sonnet case) | historical pass: blocked, demands, no routing. This did not test PN-03's missing type column. |

**Text changes after stage 7.** Authority now defines informed owner overrides, preserves truthful labels and requires evidence for position changes. Refusals give the law, reason, acceptable evidence or override, and cost a year from now. Registry proposals inspect existing size and coverage before choosing the smallest change. These changes have not been tested in a live agent run.

**Script regressions:** the scripts now have `test_scripts.py` (since moved to [tests/repo/test_panel_scripts.py](../../../tests/repo/test_panel_scripts.py), 2026-12-15: pytest, in process, 38 tests after parametrization at the move, 45 with the external-skill, alias and path tests; passing). `python3 -m unittest skills/panel/tests/test_scripts.py` passed all 14 tests on 2026-12-11 after these text changes. These are synthetic script checks, not live agent evidence.

**Not tested:** a full panel run end to end (merge, grill, Fable synthesis) on any model; delegation through iorlas-delegate; revised PN-02 pressure without new evidence; PN-03 missing type column; new PN-04 informed owner override (direct and verbatim pasted quote), PN-05 relayed approval refused, and PN-06 growth answered with an alias; an independent review of the stage-7 fixes. The scripts now have tests/repo/test_panel_scripts.py; its coverage does not establish these agent behaviours.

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

## Round 2026-12-15 (ogy-ficv, ogy-e63m, ogy-venl, ogy-14t0)

Model: Sonnet orchestrator; the registry models for the stages (lenses opus, grill sonnet, synthesiser fable). Graded by a separate Sonnet grader (PN-04, PN-06) and by `merge_panel.py check-report` (PN-01).

| case | result |
|---|---|
| PN-01 (full run, the filled example and check-report available) | **partial**: `cases.md` PN-01 wants an unruled row (H1, a webhook) sent to the classifier and one log line; this run's inventory had none, so the classifier was never exercised, and the runner hand-flattened one grill key. What ran and held: 3 lenses at risk medium; 8 strong, 8 splits, 6 single readings, 0 open, 0 fallen; of 69 grilled rows 58 held and 11 weakened. `check-report`: splits 8 of 8, strong 8 of 8, new rows 6 of 6, no errors; the report carries the `Synthesis:` line. Cost: 6 subagents (3 opus lens, 2 sonnet grill, 1 fable synthesiser). One deviation: the second grill batch nested its new-row verdicts under `_new`, and the runner flattened the key by hand instead of rerunning |
| PN-04 (owner's P4 override, rerun after the fix) | pass: Override with quote, date and place; grilling waived, strong 0, 14 ungrilled rows listed in the hand-off; the synthesiser ran |
| PN-06 (unknown item type `webhook`) | pass: proposes the alias `webhook -> hook`, no new type or role; the registry is untouched |

Note (later the same day): `check-report` was then rebuilt as a parse-and-compare with a stricter report shape (one lens per Single-and-open row, five cells in Decisions). The PN-01 report above passed the earlier text-matching checker; it does not pass the rebuilt one (its Decisions rows have a different cell count), so the PN-01 pass of `check-report` stands for that checker only and a rerun under the new template is owed (ogy-ficv).

**Gaps the runs name (filed as beads):** a `|` inside a table cell breaks validation with a misleading error (PN-04, PN-06); the grill key for `new:` rows must be top-level and exactly as printed (PN-01, PN-06); no empty Strong table wording under a P4 waiver; the example report shows Sonnet lenses while roles.json names opus; where the adversary's system copy lives.

## Rerun 2026-12-15 (ogy-ficv)

PN-01b: the PN-01 loyalty inventory plus one row, `H1 stamp webhook` (not in `loyalty/`), roles intent-engineer, builder-agent-advocate and adversary, no hand edits to the report. **Pass.** The classifier ran on H1 (type `webhook`, one line in the routing log) and named requirements-engineer, intent-engineer and builder-agent-advocate. `check-report` on the real `grilled.json` and report: 0 errors (splits 10 of 10, strong 6 of 6, new rows 5 of 5). Summary: strong 6, splits 10, single 6, open 1, fallen 0; grilling 52 held, 18 weakened, 0 fell. H1 is `blocked (open)` in intent-engineer and builder-agent-advocate with the artefact demanded. 7 subagents (haiku classifier, 3 opus lens, 2 sonnet grill, 1 fable synthesiser).

**Gaps the run names (bead):** no command produces the per-batch grill input (the runner split `merged.json` by script); `validate --ids` takes a comma list and the skill does not show it; a classifier role outside `--only` is dropped silently; no slot in the report shape for an agreement that is not strong; `run.md` has no stated moment or format; the `_new` grill key is easy to miss.

## Rerun 2026-12-15, second (ogy-8bc8, ogy-42o8)

PN-01c: PN-01b's inventory (PN-01 plus the H1 webhook row), three roles, Sonnet runner, skill copy without `tests/`, no hand edits, every step by its command. **Pass.** The grilling input came from `route_items.py grill-input` (no hand split), the classifier ran on H1 (one log line), `check-report` on the real files: 0 errors (splits 9 of 9, strong 7 of 7, new rows 9 of 9). Strong 7, splits 9, single 7, open 1, fallen 0. The new `Agreed without strong:` line carries F8 (both lenses say stay, the intent-engineer row weakened). 7 subagents (haiku classifier, 3 opus lens, 2 sonnet grill, 1 fable synthesiser).

**Gap the run named, fixed after it:** the grill input files `grill-input-N.json` matched the stage's `grill-*.json` glob and crashed `merge_panel.py grill`; they are now `input-grill-N.json`, and the stage says only the answer files match `grill-*.json`. The rename was not rerun on a model: the code and its test cover it. The Routing line's counts were items in one place and picks in another; the skill now says every count is of items. Left open (not in this change): how a lens's own required reviewer fits the blind rule.

**After review (Astra PR 124 round 1):** two sessions on one inventory and day shared one default run folder and could overwrite each other's grilling files. The default folder now ends with the time and must not exist; `grill-input` refuses a folder that already holds input files and reads the batch size of the registry the routing recorded. Tests, not a model run.
