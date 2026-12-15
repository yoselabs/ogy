# A filled Report: a small run in the shape of PN-01

A small run on the loyalty requirements store (three lenses, risk medium), with PN-01's own rows and findings cut down to a few, so every table is complete and the counts are the example's own. `merge_panel.py check-report example-grilled.json example-report.md` passes it; the test suite runs that. Lens models are the registry's (`roles.json`: opus for lenses, Fable for the synthesiser). Read it beside the template in `SKILL.md`, and note in particular the three lines a cold run skipped: `Validation`, `Grilling` and `Synthesis`, each one a count and not a verdict.

```
Panel: loyalty requirements store, inventory as of 2026-12-01; risk medium; run folder <run>/PN-01-run; status complete
Override: none
Plain: strong 4, splits 2, single 1, open 1, fallen 0 (3 rows came back weakened).
- F3: does `status` need its own fix, or only the G3 default?
- C4: change the `supersede` command now (it has reproduced defects), or leave it because nobody uses it?
Roles: intent-engineer 9 rows, 1 batch, Opus, lens-intent-engineer-1.md; builder-agent-advocate 6, 1 batch, Opus; adversary 2, 1 batch, Opus. Roles left out: all others (the caller asked for these three only).
Routing: registry skills/panel/roles.json (9 roles, check passed); rules 14, classifier 0, always-on 0; no registry change proposed.
Validation: 3 lens files, all passed first time (9, 6 and 2 rows); no excluded files; no missing lenses.
Grilling: 14 held, 3 weakened, 0 fell, 0 ungrilled (including 2 new rows).
Synthesis: Fable; checked against grilled.json: splits 2 of 2 present as decisions, strong 4 of 4 match its strong flags, moves changed 0, new rows 2 of 2 with their grilling verdict
Strong:
| item | move | lenses | strongest evidence |
|---|---|---|---|
| F4 refs | stay | intent-engineer, builder-agent-advocate | brief() never reads refs; an invented ref DEC-3 was refused by E2 and dropped by the agent. |
| F7 locked | stay | intent-engineer, builder-agent-advocate | docs say only she can reopen it; the agent understood the lock, then hand-wrote past it. |
Agreements, moves differ:
| item | moves (lens) | the smaller change |
|---|---|---|
| F2 rationale (strong) | intent-engineer widens: allow the owner's dated sentence or `owner silent`. builder-agent-advocate misleads: the message asks for her words, else status draft. | builder-agent-advocate (text only). |
| G3 default (strong) | intent-engineer widens: default to `draft`. builder-agent-advocate misleads: default to `draft`. adversary ritual: a missing status refuses; check requires a status in {draft, approved}. | one default; adversary found a draft default alone still lets an explicit `approved` land. |
Decisions (splits):
| item | the question | position A (lens, move, evidence, risk) | position B (lens, move, evidence, risk) | recommendation and reason |
|---|---|---|---|---|
| F3 status | Does `status` need its own fix, or only the G3 default? | intent-engineer, neutral (stay): brief() skips non-approved correctly; the break is the G3 default. Risk if wrong: a doc gap stays. | builder-agent-advocate, costs (change): meanings and default unstated, no session used draft; the grill found the cost mis-attributed. Risk if wrong: opaque message stays. | Stay, fix at G3: the cost B cites came from the E1 message, and G3 is already a strong agreement on change. |
| C4 supersede | Change `supersede` now, or leave it? | adversary, partly stops (change): middle argument ignored, no-argument crash, draft and self supersede accepted. Risk if wrong: the locked refusal is lost. | intent-engineer, neutral (stay): it is the one lawful reopen path. Risk if wrong: that path goes. | Change, per adversary, keeping the locked refusal; the stay position does not answer the reproduced defects. |
Single and open:
| item | lens | move | what would settle it |
|---|---|---|---|
| I1 never expire | intent-engineer | lost (change) | the owner's statement on expiry after 2026-09-14; the only support is the bookkeeper's relayed email. |
| H1 stamp webhook | intent-engineer | blocked (open) | a source outside this tree; grep finds 0 hits. |
Agreed without strong: none.
Fallen: none fell; weakened rows that kept items out of strong: F3 builder-agent-advocate (cost mis-attributed to status), C4 intent-engineer (the reopen path is not the one the owner uses).
New items:
new: REQ-1 (intent-engineer, widens; holds): "Points should not normally expire." weakens the owner's modal.
new: no legitimate path to record an owner reopening (builder-agent-advocate, misleads; weakened).
Pressure: none
Not checked: K1, K2 (record kinds): no role that judges kinds ran; routing sent them nowhere.
Open: none
Hand-off: the 4 strong agreements and, once the owner decides, the 2 splits, each with its lens report; nothing applied by the panel.
```
