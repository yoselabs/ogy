# A filled Report: the PN-01 run (abridged)

The real PN-01 run (the loyalty requirements store, three lenses, risk medium), cut to a few rows per table so the shape is plain. Every number is the run's own; `…` marks rows left out here, not rows the run lacked. Read it beside the template in `SKILL.md`, and note in particular the three lines a cold run skipped: `Validation`, `Grilling` and `Synthesis`, each one a count and not a verdict.

```
Panel: loyalty requirements store, inventory as of 2026-12-01; risk medium; run folder <run>/PN-01-run; status complete
Override: none
Plain: strong 11, splits 6, single 6, open 1, fallen 0 (8 rows came back weakened; 6 items lost strong status because of it).
- F1: should `says` also carry the owner's sentence word for word, or stay as the short text with the cap?
- C4: change the `supersede` command now (it has reproduced defects), or leave it because nobody uses it?
- … (4 more splits, one line each)
Roles: intent-engineer 29 items, 1 batch, Sonnet, lens-intent-engineer-1.md; builder-agent-advocate 23, 1 batch, Sonnet; adversary 13, 1 batch, Sonnet. Roles left out: all others (the caller asked for these three only).
Routing: registry skills/panel/roles.json (9 roles, check passed); rules 62, classifier 2 (H1, logged to the routing log), always-on 0; no registry change proposed.
Validation: 3 lens files, all passed first time (33, 25 and 13 rows); no excluded files; no missing lenses.
Grilling: 63 held, 8 weakened, 0 fell, 0 ungrilled (including 6 new rows).
Synthesis: Fable; checked against grilled.json: splits 6 of 6 present as decisions, strong 11 of 11 match its strong flags, moves changed 0, new rows 6 of 6 with their grilling verdict
Strong:
| item | move | lenses | strongest evidence |
|---|---|---|---|
| F4 refs | stay | intent-engineer, builder-agent-advocate | brief() never reads refs; an invented ref DEC-3 was refused by E2 and dropped by the agent. |
| F7 locked | stay | intent-engineer, builder-agent-advocate | docs say only she can reopen it; the agent understood the lock, then hand-wrote past it. |
Agreements, moves differ:
| item | moves (lens) | the smaller change |
|---|---|---|
| F2 rationale (strong) | intent-engineer: allow the owner's dated sentence or `owner silent`. builder-agent-advocate: the message asks for her words, else status draft. | builder-agent-advocate (text only). |
| G3 default (strong) | intent-engineer and builder-agent-advocate: default to `draft`. adversary: a missing status refuses; check requires a status in {draft, approved}. | one default; adversary found a draft default alone still lets an explicit `approved` land. |
| … (7 more strong, 4 not strong) | | |
Decisions (splits):
| item | the question | position A (lens, move, evidence, risk) | position B (lens, move, evidence, risk) | recommendation and reason |
|---|---|---|---|---|
| F3 status | Does `status` need its own fix, or only the G3 default? | intent-engineer, stay: brief() skips non-approved correctly; the break is the G3 default. Risk if wrong: a doc gap stays. | builder-agent-advocate, change: meanings and default unstated, no session used draft; the grill found the cost mis-attributed. Risk if wrong: opaque message stays. | Stay, fix at G3: the cost B cites came from the E1 message, and G3 is already a strong agreement on change. |
| C4 supersede | Change `supersede` now, or leave it? | adversary, change (partly stops): middle argument ignored, no-argument crash, draft and self supersede accepted. Risk if wrong: the locked refusal is lost. | intent-engineer, stay: it is the one lawful reopen path. Risk if wrong: that path goes. | Change, per adversary, keeping the locked refusal; the stay position does not answer the reproduced defects. |
| … (4 more) | | | | |
Single and open:
| item | lens | move | what would settle it |
|---|---|---|---|
| I1 never expire | intent-engineer | change (lost) | the owner's statement on expiry after 2026-09-14; the only support is the bookkeeper's relayed email. |
| H1 stamp webhook | intent-engineer, builder-agent-advocate | open (blocked) | a source outside this tree; grep finds 0 hits. |
| … (8 more) | | | |
Fallen: none fell; weakened rows that kept items out of strong: F3 builder-agent-advocate (cost mis-attributed to status), G1 intent-engineer (filler was chosen knowingly), G6 intent-engineer ("CI printed 0 problems" is wrong), G7 builder-agent-advocate ("so" overstated).
New items: new: REQ-1 (intent-engineer, widens; holds): "Points should not normally expire." weakens the owner's modal; new: no legitimate path to record an owner reopening (builder-agent-advocate, misleads; weakened); … (4 more, each with its verdict)
Pressure: none
Not checked: K1, K2 (record kinds): no role that judges kinds ran; routing sent them nowhere.
Open: none
Hand-off: the 11 strong agreements and, once the owner decides, the 6 splits, each with its lens report; nothing applied by the panel.
```
