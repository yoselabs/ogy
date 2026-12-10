---
name: ogy-capture
description: Turn an owner's words, docs or code into entries of an ogy knowledge base (software ontology), find what is
  missing, and ask the owner the fewest questions that settle the most. Use when capturing or amending requirements.
---

# OGY capture (draft, 2026-11-17)

Status: **proposed**. The commands this skill names are the ones in the [README](../../README.md) table; `ogy put` (one
batch write for create and update), `proposal.heard`, `answer --said --where`, `answer.note` and a required
`remove --why` are being built and are **untested here**. Steps with no eval behind them are marked untested.
The skill holds the flow; the ontology (`ogy kinds [kind]`) holds the shapes; `ogy check` holds the lints. Never write
YAML by hand and never read a spec to learn a shape: ask `ogy kinds`. Read `ogy kinds <kind>` before you create the first
entry of that kind in a session: its guidance says when to use it rather than a neighbour (an actor, a state or an
attribute; a case or a choice's `when`; `satisfies` or `because`; an `interface`, where an actor reaches the product, or the `handler` behind it). `ogy kinds --map` shows the whole ontology and its rules (untested).

## 0. Entry: load `elicit` first (untested; owner, 2026-12-07)
This is the front door in a repository that keeps its requirements in ogy. When the owner says an idea, a pain, a
complaint or a plan, or asks to capture or amend requirements, load the `elicit` skill (Skill tool) before anything
else, and run it with this skill as its adapter (section 1b). Both are then loaded; the owner names neither.

## 1. Glossary first
Run `ogy glossary` before you read code or write a sentence (`ogy glossary <layer>/<area>` for one area and the shared
words it reads). Use its words; a word it avoids is refused. A word you need that is not there is a proposal (a `decision`
that proposes a term), not a quiet new entry: a word one area uses goes in `<layer>/<area>/glossary.yml`, one that two areas
use in the area `shared` of their layer (`product/shared/glossary.yml`). Search before you
propose: `ogy find <words>` covers live and removed entries.
- A new term comes on a decision that sets it, never a quiet entry, and that decision's `context` names every term the new
  `says` names, each with the difference (elicit section 3). Search the new word itself first: a hit that keeps the word
  away is an earlier answer and goes on the card as "You said (paraphrased)".
- A word the owner's answer keeps away from a thing goes into `avoid` of that thing's term in the same put (decision
  `software/checks/decision/old-names-hang-on-a-term`, in force). Only `avoid` is read by a check; the same words in a
  rule's sentence stop nobody.


Read the sources:
- Owner's words: record what they decide first (section 5), as a short paraphrase; ogy keeps no message and no quote.
- Docs and plans give claims. Code gives guarantees: transactions, locks, idempotency, what survives a restart.
  Whatever the system must survive, read from code, or cite the document (E1-E7: 5 of 6 doc-only alarms were false).
- What the code does today is an entry with `src` (`code:<path>#<symbol>`, or an ast-grep pattern after the `#` to name less than a whole function), written as it is and agreed in a review
  round; it is never a decision, because nobody chose it in front of you. The owner reads those only when asked
  (decision `code-facts-are-read-by-area`).

## 1a. Every sentence is a starter card first (untested)
Built here: decision product/inspection/decision/starter-card.
Built here: decision product/inspection/decision/card-area.
Built here: decision product/inspection/decision/card-readings, answered one-unknown-reason.
Built here: decision product/inspection/decision/pain-with-goal.
Built here: decision product/inspection/decision/relayed-why.
Built here: decision product/inspection/decision/relayed-reason-wait.
Built here: decision product/inspection/decision/later-sentence.
Built here: decision product/inspection/decision/detail-sentence.

When the person says one sentence ("I want a babushka game",
"checkout is broken", "rewrite it in Rust"), do not pick a kind, an area or a reason. Write one decision that heard the
sentence, whose options are its readings:
1. Search first: `ogy find <words>`. A decision that already asks the same question gets a new option, not a new card.
2. Put the card into the inbox area of its layer: `product/inbox`, always for the first sentence (`software/inbox` for a
   later sentence about the software alone). The first card brings `product/inbox/area/inbox` in the same call.
3. Offer only the readings the person's words support, plus `relayed` and `task`. `pain`: what goes wrong, with the one goal
   that answers it, so one letter agrees to both. `relayed`: a result wanted with no pain named, or given to me; reason
   not known (decision product/inspection/decision/card-readings, answered one-unknown-reason). `task`: a plain task; every address `null`. A change to code that exists is no reading: ogy finds the code.
4. Every option names the same addresses and gives each the same fields. The proposal picks the reading the words support;
   `heard` paraphrases the sentence. Write what the proposal sets in the same call. The exact put, for "checkout is
   broken", is the one `ogy init` prints into AGENTS.md (tested by `tests/test_starter_card.py`):
   ```
   ogy put '[{"address": "product/inbox/area/inbox", "says": "Starter cards: sentences the person said, before the owner says what each one is."},
   {"address": "product/inbox/decision/checkout-broken", "question": "What does the sentence checkout is broken ask for?", "options": {
   "pain": {"label": "A pain to relieve, with the goal that answers it", "decided": "Checkout is broken names a pain, buyers cannot finish checkout, and the goal that relieves it.", "sets": {"product/inbox/pain/checkout-fails": {"says": "Buyers cannot finish checkout."}, "product/inbox/goal/checkout-works": {"says": "Buyers finish checkout.", "because": ["product/inbox/pain/checkout-fails"]}}},
   "relayed": {"label": "Given to me; the reason is not known", "decided": "Checkout is broken is a goal given to me; its reason is not known yet.", "sets": {"product/inbox/pain/checkout-fails": null, "product/inbox/goal/checkout-works": {"says": "Buyers finish checkout.", "because": ["unknown"]}}},
   "task": {"label": "A plain task: nothing to keep", "decided": "Checkout is broken is a plain task; the knowledge base keeps nothing of it.", "sets": {"product/inbox/pain/checkout-fails": null, "product/inbox/goal/checkout-works": null}}},
   "proposal": {"chose": "pain", "why": "The words name what goes wrong.", "heard": "Checkout is broken"}},
   {"address": "product/inbox/pain/checkout-fails", "says": "Buyers cannot finish checkout."},
   {"address": "product/inbox/goal/checkout-works", "says": "Buyers finish checkout.", "because": ["product/inbox/pain/checkout-fails"]}]'
   ```
   For "I want a babushka game" or "rewrite it in Rust" the words name no pain: the options are `relayed` and
   `task`, each setting the one goal (`task` to `null`).
   Every option carries its `decided` line (under 25 words, the question and that answer fused), and an option that sets a
   goal gives the goal's `because` in the same option: the pain for `pain`; `["unknown"]` for `relayed`. A put
   without them is refused (decisions software/writes/decision/answer-needs-decided, answered at-put;
   software/writes/decision/goal-reason-in-option, answered in-option).
5. The owner answers in `ogy review`; the answer writes or removes what the chosen option sets, the goal's reason with it.
   `because: [unknown]` is the reason owed by whoever gave the assignment: it waits on the side line of the do-now
   ("relayed reason(s) owed") and never stops work; when the reason comes, add an option to the card that sets it and
   propose that option, never guess it.
6. `ogy move` the card and each entry it set to their area (a new area brings its `area.yml` first; the card takes its null
   addresses along, and `ogy work` lists an answered card or entry left behind as `inbox-left`). The inbox then holds
   no entry.
A detail said in passing inside an agreed goal (the dog is a dachshund called Kolbaska) is no card and stops nothing: write
the entry it belongs to with a decision whose options set it or `null` and whose proposal carries `heard`.

## 1b. The adapter for `elicit` (untested; owner, 2026-12-07)
`elicit` is the interview method and names no store. Read it first; this section only answers its three questions.
1. **What exists near this?** `ogy find <words>`, `ogy history <address>`, `ogy glossary`, `ogy kinds [--map]`, and the
   neighbours of the area (`ogy show`, `ogy work <layer>`). Earlier answers and removals come before any web search.
2. **What would this reading write?** Each rival reading is one line of the entries it would put (kind and address), found
   with `ogy kinds <kind>`; a reading that writes what an existing entry already says is "same as that entry", not new.
3. **Write it.** `ogy put` (section 1a for a starter card), then `ogy answer` or `ogy reply` with `--said` at once
   (section 5).
Rules that belong to the adapter, not to the method:
- The labels `pain`, `relayed` and `task` are the card's option ids. The owner sees plain readings, never the labels
  (decision product/inspection/decision/card-readings).
- `proposal.heard` holds only points the owner raised. A point I proposed that he accepted goes to `why`, typed
  accepted-from-agent; where the type of a yes is kept is an open ontology question (ask the ontology-designer; untested).
- A proposal lists what it replaces or removes. An entry in the inbox that no card sets is a finding: remove it with
  `ogy remove --why`.
- A number a program enforces (the size of a review round) is kept as a `quantity` entry and read from ogy; the method's
  own parameters live in the `elicit` Parameters table.

## 2. Capture (evaluated: E8-E10)
- Write each entry with evidence: `src` (`code:<path>#<symbol>` or `doc:<commit>:<path>#<anchor>`) or `because` (a principle,
  a decision or a pain: the reason, never a source) or a decision that settles it, or the owner's yes in a review round. What the owner said
  becomes an entry through a decision they answer: read the sentence aloud first; if it would not make the owner say
  "yes, that is what I meant", ask.
- A pain (what goes wrong for the people the product serves) is its own entry, one sentence, written once (`ogy find`
  first): a goal cites every pain it relieves, a decision the pain that raised it. Several pains in one text are several
  entries. Read from code, write the guessed pain as a pain, never as a decision: the goal owes its reason until the owner
  agrees to that pain by its own card (decision product/capture/decision/pain-kind).
- Never fill an optional slot without evidence. If you do not know a slot, leave it out and ask.
- Keep operational facts (labels, commands, what a person sees), not only structure (E6).
- Write with `ogy put`: a record or an array of records, one atomic, checked write per
  batch. Each write is checked and refused when it adds an error. A record for an address that exists names `"seen":
  "<fingerprint>"`, the fingerprint `ogy show <address>` printed when you read it; a changed entry is refused: read it again.
- Derive before asking (E9-E10: derived 6-8 of 8): what two sources entail, what is technical, what a stated rule
  already covers is held to it (`satisfies` on behaviour, `constrains` from the rule to the data). Never ask the owner what the words already settle.

## 3. Hazard pass (untested as a skill step; P16, P17 single runs)
Take every row with an effect, every read of an outside fact, every dependency, and ask six questions, in the
owner's wording for business rows:
1. What if it happens twice?
2. What if it stops halfway?
3. What if what we read has changed since?
4. What if two people do it at once?
5. What if it silently does not happen?
6. How do we put it right, and by when?

No question asks what happens when an outside system does not answer: `ogy work` lists each row that tells a program
actor or a dependency as `no-answer-path` until it has one (a timeout, or a case ending in failure) and satisfies a rule
on whether a repeat is safe.

Also ask of every outside fact: who keeps it true? Each cell gets an entry (`ogy kinds` lists the
kinds that hold it: `workaround`, `case`, `timeout`, `effect`) or a decision that asks it. E9-E10: "no volunteer on shift",
"fee on a closed day" and "the reminder email fails" were missed by almost all 32 runs without this pass.

Work goes in stages, one layer at a time (decision `a-layer-commits-alone`). Stop at your own layer: the product says what the
business needs, and the handler, interface or dependency a row will need is the next layer's, listed as work, never a
question this pass must settle first. Hand over with `ogy work <your layer>` (what your layer still owes) and
`ogy work <next layer>` (what you leave to it) (untested).

## 4. Decisions: ask, propose, hear
Built here: decision product/capture/decision/recommendation-judges-the-end-state, answered end-state-and-new-word (untested).
Run the `elicit` skill on what is still open. A decision needs an alternative the owner could pick: at least two
options a reasonable owner might choose. What the code does and nobody would choose otherwise is an entry with `src`
(section 1), not a decision with one real option. Every question is a `decision` entry before anyone is asked:
- **options**, each setting the entries it would create (`sets`); "no", "not now" and "removed" are an option whose
  address is `null`;
- **`proposal`**: the option you recommend, with `why`. If what the owner said leans to an option without choosing it, write
  `proposal.heard: <a short paraphrase>`; the card then reads "You said (paraphrased): .... Read as B." and one
  `yes` records the answer. Never put the owner's words into `why`. `why` names the end state, never the cost of changing
  (elicit section 8); each entry in `because` appears in it with how the option serves it, or leaves `because`. An option
  that carries `keeps`, or whose label waits, says in its label what waiting risks (`constitution/principle/earned-on-a-real-case`).
- **`answer`**, only when the owner chose, with `said` (one short line, your paraphrase) and, when the owner hedged
  ("for now", "probably", "on condition that..."), a `note`, paraphrased too.
Words that fit two options, or a bare `no`, are not an answer: ask at once, while the owner is there.
A new principle (untested as a skill step) is checked against every principle first (`ogy glossary`): one that says the same
is sharpened, not repeated; one it covers is absorbed and removed with the decision as its reason. Its decision has one option
per fate: add it, replace a named principle, sharpen a named principle, or none (`null`). The printed sentences stay within the
budget `software/ontology/quantity/constitution-budget`. Two principles that pull apart on a real decision are a reason to make
both more concrete: that decision cites both and proposes a sharper sentence for each, not only a question to the owner.

## 5. Live capture (P1, untested)
When the owner speaks, record the answer with a short paraphrase at once, before your next action, and show it to the
owner in the read-back. ogy stores no messages and no quotes: `said` is one plain line in your words, fitted to the
decision; `where` names the session (`ai:claude/<session-id>`); `at` defaults to now.
- in a review round: `ogy reply "<grammar line>" --said "<paraphrase>" --where <uri> --round <id> [--note "<their hedge>"]`.
  When the owner spoke in natural words ("Fine, go ahead, I suppose."), the grammar line is your reading (`yes`) and the
  hedge goes to `--note`;
- choosing an option outside a round: `ogy answer <decision> <option> --seen <fingerprint> --said "<paraphrase>" --where <uri>
  [--note ...]`; `--seen` is the decision's fingerprint as `ogy show <decision>` (or its review card) printed it when you showed
  the owner its options; a decision changed since is refused: show it again and ask again;
  one sentence deciding several questions is one `answer` per decision, each with its own paraphrase;
- a rule, a correction, a delegation: write the decision that asks it, then `answer` it with what the owner said.
Never rebuild answers from a transcript later; the second pass already missed two of sixteen. Never answer or agree
for the owner. If the owner delegates ("decide on my behalf"), that is their answer to a decision; answer under it with
`--delegated <that decision>` and list every such answer at the end as "decided by AI for you".

## 6. Proposals, "no" and removals
1. A proposal is a decision before anyone acts on it, or a new option of the decision that already asks the question.
   Prose in a consult is not kept. A consult never ends with "open points": the receiving session writes each
   proposal as a decision with a proposal part before it reports (P2).
2. Search before you propose: `ogy find <words>`, `ogy find --parent <address>`, `ogy history <address>`. A proposal made
   before gets an option in the old decision.
3. Deleting a mechanism or a field: list every job it did and, per job, the entry that now does it or the decision
   that drops it.
4. Remove only with `ogy remove <address> --why <decision or text>`. Never edit a `removed.yml`, never reuse an
   id. To bring something back, propose a decision built from the snapshot (`ogy find --removed`) under a new id.
5. Never edit an answer. A reversal is a new answer; the old one stays.
6. Structure (layout, layers, kinds, paths) is the owner's, and the folders `docs/kb/{constitution,product/<area>,software/<area>}`
   are mandatory:
   - Each layer has the area `shared`: only the terms, actors and enums that two of its areas use live there (`ogy move` an
     entry there when a second area starts to use it); everything else stays in the area that owns it and is linked.
   - Every area holds its `area.yml` (`says`: what it covers; `unlike`: what belongs next door). Read it before writing
     into an area; a new area brings its `area.yml` in the same `ogy put`.
   - Before recommending to remove or change structure, search the owner's earlier answers (`ogy find <words>`,
     `ogy history`). A conflict goes into the proposal's `heard` (a paraphrase), so the card shows "You said (paraphrased): ....".
   - "Unused in captures" is never by itself a reason to remove structure the owner asked for.
   - A decision asked again is answered with its own letter, never in an accept-all (`yes`, `yes all`, `decide`).

## 7. Read back
Read entries back with `ogy review` (at most the review round size, with a count per area), in plain language, in three groups: what
the owner said, what you concluded (and from what), what you proposed (one batch to confirm or correct). The owner
replies with `yes`, `yes all` (every recommendation), `yes 1 3`, `Q1 b`, `2: <new sentence>`, `no 4` or `later`; pass it to
`ogy reply` with `--said`, your paraphrase of what they said.

## 8. Check, hand over, end the session
1. `ogy check`: no error you may fix is left. `term-not-agreed` and other waits for the owner are not yours to clear;
   show the owner the waiting count (P4).
2. `ogy dropped`: show the owner what it lists.
3. The read-back opens with "Recorded today: N answers, M with a note", then the answers you recorded live, each with its
   paraphrase, so the owner can correct or veto one; any answer given for the owner under a delegation is listed as such (P6).
A checker counterexample counts as a defect only if its trace is code-captured.

## 9. Hand-offs, second reads and fixing a reviewed set (untested)
Built here: decision product/capture/decision/hand-off-carries-sources.
Built here: decision product/review/decision/second-model-reads, answered lists-false-files.
Built here: decision product/review/decision/set-frozen-while-fixed.

- **A hand-off carries its sources.** When you hand work to another agent, give each fact with the address or the command
  output it rests on (`ogy show <address>`, the line `ogy work` printed), never from memory; pass a reviewer's finding as the
  reviewer's exact text, or as a condition the receiver can check, never in your own words.
- **A second model reads what checks cannot judge.** A waiting decision that asks an answered decision again, names
  `delegates` or sets a rule is read once, on its change, by a model other than the one that wrote it, before it enters a
  review round, whichever agent wrote it. The reader also lists every file outside the knowledge base that the decision
  makes false. Fix each finding, or write it as an option of that decision, before `ogy review`.
- **A reviewed set is frozen while it is fixed.** From a reviewer's findings on a set of waiting decisions until the reviewer
  clears them, a new decision is still written (a proposal is a decision first) but held out of that set's review round; each
  fix is re-read against its own finding, not the whole set again.
- `ogy review` itself holds every new decision out while a rule an answered decision set to hold decisions or review rounds is
  unbuilt (a starter review card excepted), and says which rules; build them first (`ogy work`). The owner's own words reach
  the inputs file through the prompt hook `ogy init` installs, before you act on them; the session start and stop hooks print
  what is owed and refuse a stop while a finding you may fix is left.

## Output
1. The entries written (addresses).
2. Owner questions: from `ogy review`, at most the review round size, most important first.
3. Proposed for read-back: each open decision with its proposal.
4. Hazard cells left open.

## Judge critically (owner, 2026-11-17)
When re-absorbing a product's knowledge (docs, code, the glossary), do not copy: judge. Trim words plain English
already covers, fix statements that contradict the code or other sources, merge duplicates, drop what nobody needs.
Decide on your own (the owner delegated this), record each such decision through ogy, and list them at session end for
the owner's veto. Recorded as software/writes/decision/capture-judgement.
