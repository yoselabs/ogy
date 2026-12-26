# Settling any clash inside ogy, change by change (bead ogy-9x9wu)

Base: PR 359 head 0eaee453. [run] = my trials in `/tmp/claude-501/settle.ucroz3` (`run.sh`, `run2.sh`); [read] = code or a report; [told] = the brief; [inferred] = mine. The design itself was not built or run. PR 359 has since merged (3e9c605b), and it does let `resolve` set aside a card's only answer.

Found first:
- [run] Adjacent lines, mid-merge: `check`, `show` and `review` exit 3, so present `resolve` cannot start. History holds the start and both written versions.
- [run] An entry that no option sets gets no event from a `put`. It has no history, so ogy sees no clash on it (r12 is the same gap).
- [run] Events store `by`, `where`, `at`, `said`; no person's name.
- [told] The amendment that lets `resolve` drop the only answer is not in 0eaee453.

## 1. What the person sees

Always: `git merge` (or a red `ogy check`), then `ogy resolve docs/kb`; an agent reads one round at a time. Names come from the Git author of the commit that added the event [inferred]; "you" is the side being merged in.

**A. Amount against description, adjacent lines. Nobody disagrees.**
```
Git stopped on 1 entry. Nobody disagrees, so there is nothing to choose.

Refund limit
  Alice changed the amount: 50 -> 100
  Bob changed the description: "Refund limit." -> "The most money one refund may return."
  Both stand. Read it once as a whole:
    The most money one refund may return. 100 usd

To write it: ogy resolve docs/kb --seen 4f1c
```
```
Written and staged: Refund limit (parameter/ceiling). Nothing was chosen, so nothing is recorded.
Next: git commit
```

**B. Alice: manager. Bob: support lead, and the limit to 100.** Bob merges main.
```
2 answers never met. Nothing else moves until this is settled.

1 of 2. Who approves refunds?
  a. Manager         Alice, 24 Dec: "the manager signs off"
  b. Support lead    you, today: "support lead, they are on shift"
                     this answer also set the refund limit: 50 -> 100
  c. Neither. The question is open again.
Which one counts?
```
After a or c (after b there is no round 2):
```
2 of 2. "Support lead" no longer counts. It had set the refund limit to 100; before it was 50.
  a. Keep 100
  b. Back to 50
```
```
Settled, 2 choices.
  Who approves refunds? Manager (Alice). Your answer stays in the history, not counted.
  Refund limit: 100. The history shows: kept by you, taken from your answer "Support lead".
Next: git commit, then review.
```

**C. Two different decisions set one field.**
```
1 of 1. Hold length, in days. It was 5. Two answers set it and never met.
  a. 3   Alice answered "How long should the shop hold an animal?": Hold for three days.
  b. 9   Bob answered "Which way for the time?": Hold for nine days.
  c. 5   as before
The question whose answer loses is open again; with c, both are.
```
```
Settled, 1 choice.
  Hold length: 3 days.
  Open again: "Which way for the time?" Bob's answer stays in the history, not counted.
```

**D. Three people.** One round with every value, never pairs.
```
1 of 1. Hold length, in days. It was 5. Three changes never met.
  a. 3   Alice, edit, 23 Dec
  b. 7   Bob and Carol, each alone: Bob 24 Dec "a week", Carol today "seven"
  c. 5   as before
```
Carol's change to the description is listed under "Both stand", not asked.

## 2. The model [inferred]

**One change** = one event's effect on one field (`entries/fields.py`) of one entry: who, from, to. Also changes: an answer (the field is the card's answer), a confirmation (an answer holding a value it did not alter), a whole-entry change (create, withdraw, move). An answer *carries* the changes its option set.

**In force**: every change, unless a resolve event names it set aside. The entry is the start version plus the changes in force (`carried`, already there); lines and tips go.

**Not asked**: changes that never met and touch different fields. ogy writes the sum with no event, as in PR 359, and shows it once ("Both stand"), as the owner asked.

**Asked**: one round per group of changes that never met and share a field (table below), offering every value written and "as before". No default.

**Shown, not asked**: an answer counts only while everything it set is in force; otherwise its card is open again (ruling reopen). A reworded question against an answer: both stand, the card asks again (ruled).

**Asked next** (ruling ask-each): each change a dropped answer carried that nothing else touches: stays or goes back.

**Recorded**: one `resolve` event per call: `by`, `where`, `seen`, versions before and after, `follows` every head, and `choices`. A choice holds the field, the options shown with their events, the one chosen, the events set aside *for that field only*, and its `said`. A kept extra change is the settler's, citing the dropped answer. Dropped events stay stored: `ogy show` lists both answers and the choice.

**Git**: `resolve` writes the computed entry files and its event, stages those paths and prints `git commit`. It never commits (ogy never does [read]). Versions come from history, not the conflicted file.

**One way**: keep the verb and event name `resolve`, replace its plan. Deleted: `--keep`, the positional target, and all of `history_resolve.py` (a line kept by its tip, and every refusal it raises). An old `keep` event reads as "every change of the discarded events set aside".

| clash (test table, finding 2) | after this |
|---|---|
| different fields on adjacent lines; value against unit; two added facts | written, not asked |
| same field, different values; part removed against part patched; option removed against its answer | asked, any value |
| rival answers, one sets, creates or withdraws | asked, then each extra change |
| edit against an answer setting it; overruled confirmation; two cards set one field | asked; the loser's card opens |
| merged version rewritten by a third person | asked on that field only; Alice's field stands |
| settlement merged with the one who lost | other field stands; same field is asked anew |
| withdraw or move against a patch (finding 5) | asked, slice 5 |

Out: a branch written by the old version (finding 4, a `migrate` job); entries without history (question 2).

## 3. How an agent drives it

Read: `ogy resolve docs/kb` (MCP: `resolve` without `choices`) writes nothing. It returns `fingerprint`, `stands` and `choices`, each with `id`, `asks`, `options` (label, value, who, `said`, what follows) and `when` (`{"1": "a"}` for round 2 of B).

Write, whole or not at all, `ogy resolve docs/kb --file choices.json`:
```json
{"seen": "4f1c", "by": "owner", "where": "<session>",
 "choices": [{"choice": "1", "option": "a", "said": "manager, as Alice said"},
             {"choice": "2", "option": "a", "said": "keep the 100"}]}
```
Refused: a stale `seen`; a missing or extra choice; `--by agent`. The agent never chooses.

## 4. Soundness [inferred]

Invariant, for entries with history:
1. **Function of the event set.** Entries and open choices depend only on the stored events and versions. Git merges history as a set union (one file per event [read]), so merge order, three-way and criss-cross cannot differ.
2. **Sum.** Each live entry equals start plus changes in force; `check` is 0 exactly when no two of them that never met share a field.
3. **Never stuck.** Every complete set of offered options is accepted and closes its group; unmet pairs strictly fall.
4. **Nothing invented or lost.** Every value in force was written or chosen by someone; a card has at most one answer; every dropped change is named in a resolve.

- Finding 2, last case: Bob's later edit of another field shares no field with the settlement, so it stands. The same field rewritten is a new clash, asked.
- Two settlements made apart: the same choice is no clash (question 1); different choices are asked once more.

Property test (extends `tests/events/test_v3_merge_property.py`): three or four branches of random edits, answers with `sets` and removals; a random merge graph; resolves at random points with random options, also on two branches apart; stale branches merged again. It asserts parts 1 to 4.

## 5. Slices

1. **Ends "stuck"** (a stuck base is committed and has history). Per-field plan; resolve event with `choices`; history validation reads a resolve as changes; the entry file is written from the sum, so whichever side Git kept does not matter; `--keep` deleted. Ids still print. Tests: the property test; one scenario per "no" row (r15, r18, mm/g5, pp round 5, i-confirm, extra-step-test); contract snapshot, golden help. If over a day, the reader of old `keep` events splits off.
2. **Rounds and plain text.** `when`, the screens, names, `ogy-capture` text. Tests: golden screens B, C, D.
3. **Unfinished merge.** An unmerged entry file loads from its history as a clash (exit 1, not 3); stage. The shelf has `unmerged()`, `stage()`, `merging()` [read]. Tests: g1, r7a, r19b with real `git merge`; screen A.
4. **Stopped at the merge.** `pre-merge-commit` hook (finding 6). Test: a clean merge that clashes is refused.
5. **Whole-entry changes** load and are asked (finding 5). Tests: c-lifecycle rows.
6. **Same choice twice**, after question 1.

Evals: untested, each slice.

## 6. Settled by the owner, 2026-12-26

- The same answer given twice counts once and is no clash; whoever merges is told (`decision/same-answer-twice`). Slice 6.
- Every entry keeps a history (`decision/every-entry-keeps-history`). A slice of its own, after slice 1.
- The person chooses each disputed change, not a whole side, and the screens above are the ones to build (`decision/settle-each-change`).
