---
name: ogy-capture
description: Turn an owner's words, docs or code into entries of an ogy v3 knowledge base, find what is missing, and ask the
  owner the fewest questions that settle the most. Use when capturing or amending requirements.
---

# OGY capture (v3)

Commands: `ogy <verb> <base>`. `<base>` is the folder with `entries/` beside `base.yml`,
or `facts/` holding it. Verbs: `show`, `find`, `put`, `review`, `answer`, `check`. The exact files and a worked run:
`docs/thoughts/v3-capture-quickstart.md`.
- Never write entries by hand: `put --file batch.yml` (keep batch files outside `<base>`; `--preview` first).
- Never read a spec for a shape: `ogy show --view schema <kind>` (`all` for every kind) prints the fields and ends with one real entry.
- A command's own `--help` lists its flags; a refusal names the fix.
- Steps with no eval behind them are marked untested.

## 0. Entry: load `elicit` first (untested)
The owner says an idea, a pain, a complaint or a plan, or asks to capture or amend requirements → load `elicit` (Skill tool) before
anything else and run it with this skill as its adapter (section 1b).

## 1. Read first
- `ogy show --view context <base>`: constitution, glossary, work counts. Use its words; a word it avoids is refused.
- A word you need that is not there → a decision that proposes a `term`, never a quiet new entry (`elicit` section 3 names every term the new `says` uses).
- `ogy find <base> <words>`: live and removed entries and answers. Search before you propose; a hit that keeps a word away is an earlier answer.
- Sources: owner's words (record what they decide, section 5, as a paraphrase; ogy keeps no message and no quote); docs give claims;
  code gives guarantees (transactions, locks, idempotency, what survives a restart): read it, or cite the document.
- What the code does today is an entry with `src` (`location`, `revision`), written as it is and agreed in a review round; never a
  decision, because nobody chose it in front of you.

## 1b. The adapter for `elicit` (untested)
1. **What exists near this?** `ogy find`, `ogy show <address> <base>`, `ogy show --view impact <address> <base>` (reasons, reverse impact and, for a decision, the preview of section 5), `ogy show --view diff --against <revision> <base>`.
2. **What would this reading write?** One line per rival reading: kind and address of each entry it would put (`ogy show --view schema <kind>`); a reading that writes what an entry already says is "same as that entry".
3. **Write it.** `ogy put`, then `ogy answer` with `--said` at once (section 5).
Adapter rules:
- `proposal.heard` holds only points the owner raised; a point the owner accepted from you goes to `why`.
- A proposal lists what it replaces or removes.

## 2. Capture (evaluated before the switch: E8-E10)
- Each entry has evidence: `src`, or `because` (a principle, decision or pain: the reason, never a source), or a decision that settles it, or the owner's yes in a review round.
  What the owner said becomes an entry through a decision they answer; if reading the sentence aloud would not make them say "yes, that is what I meant", ask.
- A pain (what goes wrong for the people the product serves) is its own entry, one sentence, written once (`find` first), with `wanted`; a decision cites the pain that raised it. Several pains in one text are several entries. A pain guessed from code is written as a pain, never as a decision.
- A problem you find in how the ontology is built or logged is written as a pain plus one decision citing it that asks what deterministic guard would prevent its class (options: the named guards, `unguardable` with the reason, `not-now`), per `decision/problems-found-get-a-guard`.
- Never fill an optional field without evidence: leave it out and ask.
- Keep operational facts (labels, commands, what a person sees), not only structure.
- A batch member is `create`, `patch`, `move` (`{area}`, or `{id}` to rename: alone in its batch), `withdraw` (`reason` only) or `convert`. A member for an existing entry carries `inspection.targets: [{address, seen}]`, `seen` = the **Entry fingerprint** `show <address>` printed; a stale one is refused without saving: show again.
- Derive before asking: what two sources entail, what is technical, what a stated rule already covers is held to it. Never ask the owner what the words already settle.

## 3. Hazard pass (untested as a skill step)
Per row with an effect, read of an outside fact and dependency, ask in the owner's wording for business rows:
1. What if it happens twice?
2. What if it stops halfway?
3. What if what we read has changed since?
4. What if two people do it at once?
5. What if it silently does not happen?
6. How do we put it right, and by when?
Also: what if an outside system does not answer (a timeout, or an ending in failure)? Who keeps each outside fact true? Each answer is an entry or a decision that asks it
("no volunteer on shift", "fee on a closed day", "the reminder email fails" were missed by almost all runs without this pass).
Stop at your own layer: ask only what the business needs; what a later layer will need is listed by `ogy check`, never a question this pass must settle first.

## 4. Decisions: ask, propose, hear
Run `elicit` on what is still open. A decision needs an alternative the owner could pick: at least two options a reasonable owner might choose.
What the code does and nobody would choose otherwise is an entry with `src`, not a decision with one real option. Every question is a `decision` entry before anyone is asked:
- **options**, each with its `sets` (the entries it would create or patch; a null target removes that entry); "no", "not now" and "removed" are an option that sets nothing or nulls the address;
- **`proposal`**: `chose` (the option you recommend) and `why`. If the owner leans to an option without choosing, write `heard: <short paraphrase>`; the card reads "You said (paraphrased): .... Read as B.". Never put the owner's words into `why`. `why` names the end state, never the cost of changing (`elicit` section 8); each entry in `because` appears in it with how the option serves it, or leaves `because`.
- an answer only when the owner chose (section 5).
Words that fit two options, or a bare `no`, are not an answer: ask at once, while the owner is there.

## 5. Live capture (untested)
`ogy review <base> --cards decision/<id> ...` prints each card and its **Display fingerprint**. Before asking, preview each card:
`ogy show --view impact decision/<id> <base>` (per option: what it sets, how many it asks again; `--option <id>`: each one with its path; saves nothing).
Show the owner the question, every option and the preview's counts, its "not seen" line included; **STOP and wait for their own words.**
Then, before your next action:
`ogy answer <base> decision/<id> [<option>] --seen '<Display fingerprint>' --by owner --said '<one plain line, your paraphrase>' --where ai:claude/<session-id> [--note '<their hedge, paraphrased>'] [--until <date or time>]`
- `--by owner` records the person's name from Git's `user.name`; when another person said it, state theirs with `--name '<name>'`.
- Postponing is a decision too: record it with `--until <date or time>`, at most two days ahead. A date is enough: name an option only when they said they lean to it. A date means 00:00 UTC, as does a time without a zone. It activates nothing; `ogy check` lists the card as postponed until then, then `ogy review` asks it again. Postponing again is fine; an unconditional answer closes it.
- One sentence that decides several questions → one choice per decision, each with its own paraphrase (`--file` takes an ordered batch).
- Refused as stale → review again, show the new display, get assent to it. Never reuse assent to an older display.
- Show every paraphrase in the read-back: `ogy show --view readback <base> [--where <session>]`.
- `answer` refuses `main already answered` → tell the owner who answered what; fetch and merge main; `review` the card again. `the same answer as yours` → saved; tell the owner it counts once after the merge (only when each side answered that card exactly once). It prints `could not look at main` → saved unchecked: say so.
- Never rebuild answers from a transcript later. Never answer or agree for the owner.
- Delegation: the owner answers a decision whose option has `delegates` (targets, `when`). Then you answer a covered decision without `--by owner`, with `--delegated <EVENT>`: the `event:` of that owner answer in the read-back. List every such answer at the end as "decided by AI for you".

## 5b. Rounds after an answer (untested)
An answer that changes something asks its direct dependants again; `answer` prints them under "To confirm now".
1. The round = bare `ogy review <base>`, "To confirm now": the `#reason-changed/...` and `#reopened` rows of `ogy check`.
2. Ask the whole round at once: `ogy review <base> --cards <all of them>`, one numbered question per card with your recommendation and its preview's counts (section 5); wait. Owner wants one by one → one card per turn.
3. A card that rests on another card of this round → next round (`ogy show --view impact decision/<id> <base> --option <id>` prints each path).
4. Record each as in section 5. Same option again → that branch ends. Another option → its dependants join the next round.
5. Done: no such row left. A dependence written only in prose is in no row: `ogy find <base> <words>` for the changed decision, and name what you find.

## 5c. Settle a clash (untested)
`ogy check` says `clash on <address>` → nothing else moves until it is settled.
1. `ogy resolve <base>`: the questions, each value written with who wrote it, what stands unasked, and `seen`. It writes nothing.
2. Ask the owner one question at a time, as printed; **STOP and wait for their own words.** `asked only if <n> is <letters>` → ask it only after such a pick.
3. Write every answered question at once: `ogy resolve <base> --file choices.yml` with `seen`, `by: owner`, `where`, `choices: [{choice, option, said}]` (`said`: your one-line paraphrase). Never choose for the owner.
4. Refused as stale → run step 1 again and ask again. `Nobody disagrees` → write `choices: []`.
5. Then `git add` the entries, `git commit`, `ogy review` for the questions it says are open again.

## 6. Proposals, "no" and removals
1. A proposal is a decision before anyone acts on it, or a new option of the decision that already asks the question. Prose in a consult is not kept; a consult never ends with "open points": write each proposal as a decision with a `proposal` before you report.
2. Search before you propose (`ogy find`). A proposal made before gets an option in the old decision.
3. Deleting a mechanism or a field: list every job it did and, per job, the entry that now does it or the decision that drops it.
4. Remove with a batch member `withdraw` and its `reason` (preview shows what goes); approval goes through `answer`. To bring something back, propose a decision under a new id.
5. Never edit an answer. A reversal is a new answer; the old one stays.
6. Move an entry to another area with a `move` member (`{area}`); its id and meaning stay. Rename one with `move: {id: <new id>}`, alone in its batch: every citation follows in the same write, its answers stay in force, the old id is reserved for good.
7. Structure (layout, areas, kinds) is the owner's. Read an area's entry before writing into it. Before recommending to remove or change structure, search the owner's earlier answers (`ogy find`) as `elicit`'s "Before you write a decision" says; a conflict goes into the proposal's `heard`.

## 7. Read back
`ogy review <base>` lists the open cards (unanswered and reopened). Read entries back in plain language, in three groups: what the owner said,
what you concluded (and from what), what you proposed (one batch to confirm or correct). The owner's yes to a set of cards is one `answer --file` with an
ordered choice per card, each with its own paraphrase.

## 8. Check, hand over, end the session
1. `ogy check <base>`: no error you may fix is left. A wait for the owner is not yours to clear; show the owner the waiting count.
2. `ogy show --view readback <base>`: show the owner what it lists (answers, notes, delegated answers, removals).
3. The read-back opens with "Recorded today: N answers, M with a note", then the answers you recorded live, each with its paraphrase, so the owner can correct or veto one; any answer given for the owner under a delegation is listed as such.

## 9. Hand-offs, second reads and fixing a reviewed set (untested)
- **A hand-off carries its sources.** When you hand work to another agent, give each fact with the address or the command
  output it rests on (`ogy show <address> <base>`, the line `ogy check` printed), never from memory; pass a reviewer's finding as the
  reviewer's exact text, or as a condition the receiver can check, never in your own words.
- **A second model reads what checks cannot judge.** A waiting decision that asks an answered decision again, names
  `delegates` or sets a rule is read once, on its change, by a model other than the one that wrote it, before it enters a
  review round, whichever agent wrote it. The reader also lists every file outside the knowledge base that the decision
  makes false. Fix each finding, or write it as an option of that decision, before `ogy review`.
- **A reviewed set is frozen while it is fixed.** From a reviewer's findings on a set of waiting decisions until the reviewer
  clears them, a new decision is still written (a proposal is a decision first) but held out of that set's review round; each
  fix is re-read against its own finding, not the whole set again.

## Output
1. The entries written (addresses).
2. Owner questions: the open cards from `ogy review`, most important first.
3. Proposed for read-back: each open decision with its proposal.
4. Hazard cells left open.

## Judge critically
When re-absorbing a product's knowledge (docs, code, the glossary), do not copy: judge. Trim words plain English already covers,
fix statements that contradict the code or other sources, merge duplicates, drop what nobody needs. Decide on your own (the owner
delegated this), record each such decision through ogy, and list them at session end for the owner's veto.
