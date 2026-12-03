# How a knowledge base change becomes work

Fable, 2026-12-03. Read only: nothing was written to the repository. Measured on local `main` at `15c1fd65`
(2,369 entries, 31 kinds, 104 declared fields); the second-round counts (rechecks that run a test, builders with a
test) ran at `e1032db9`, where three more entries are proved. Scripts: `reach.py` (earlier round, rerun today, output in
`reach-out2.txt`), `stats2.py` and `cost.py` (new), all in this folder.

**The answer in five lines.**

1. Today a change is noticed only where a kind opted in. 172 of the 422 entries that describe the product (everything
   outside decisions, principles, terms and areas) can change in every field and make no build work.
2. Root cause: detection is a property a field must ask for. The design turns it round: every entry that describes
   the product has a line in the built record, every field is in it, and leaving a field or a link out needs a
   written reason that the kind lint checks.
3. One change makes exactly one item that needs hands, keyed by what changed (the entry, or the code symbol),
   naming the field, the old and new value, where it is built and what clears it. What reads the changed entry is
   rechecked by the next green run, with no hands and no tracker task. This answers the owner's hashing worry: a
   changed value marks its dependents, and only the value needs a person.
4. A green rerun clears nothing a person owes. An entry and its own test or place move together, or someone says
   why one moved alone, in words the owner is shown. (Revised after the independent review: five clearing leaks
   closed, section 3.4.)
5. No new kind. One new line per kind file (`tracked`), a reason on every opt-out, one more scheme in `proof`
   (a place in code), a richer built line, two commands (`ogy stamp --report`, `ogy built`). Cost: one hand item
   per change, a median of one recheck beside it. Thirteen cards (section 6).

---

## 1. The table, zoomed in

How to read it. **Effect on code**: C = the code must change, K = the code must be checked against it,
N = nothing in code. **Today** names every channel that fires, not only the build hash: `changed` (build hash),
`agreed` (the owner's yes lapses, "changed since agreed", a review card and no build work), a `requires` status
(`unused`, `unserved` and the like), `code changed`, and the decision channels (`uncited`, `answered since built`,
`cites a changed decision`, `said no`). "No build work" means no item in the build class; it never means no channel
at all unless the row says "nothing". Counts in brackets are from the mutation run: [fields mutated, of which made
no build work]. Rows marked *unmeasured* have no entry of that kind in this knowledge base (timeout, workaround) or
a case the mutation does not make (a field set from unset, an entry added, an entry removed); they are read from
the kind file and the code.

### 1.1 Common fields (every kind)

| Field | Effect on code | Today | Should |
|---|---|---|---|
| `title` | N: a display name. It is printed into a tracker task's title. | Note, outside every hash. Nothing. | Stays a note, with the reason written in `ontology.yml`. The task text is rewritten by the tracker sync (decision `task-identity`). |
| `src` | K: it names the symbol or document section the sentence was read from. The reverse direction: the code moved under the entry. | A receipt per `src` item is stored in the built line, so `code changed since captured` fires only for an entry that has a line. 33 lines hold receipts. 95 entries with a `code:` src have no line (capability 15, workflow 15, interface 19, rule 9, handler 8, quantity 6, dependency 6, entity 5, setting 4, goal 4, actor 2, enum 2): a code change under them is invisible. | Every tracked entry has a line, so every `src` receipt is stored. One item per symbol, not per entry. A green run no longer rewrites a receipt that moved alone (section 3.4). |
| `because` | N: a reason justifies; the entry's own fields say what is built. | `input: none`. A decision changed by a later one (`changes`) makes `cites a changed decision` on its citers. A reworded pain or principle makes only `agreed` lapse on itself. [decision 131/131, rule 13/13, goal 12/12 make no build work] | Stays `none`, with its reason written. A changed pain or goal makes its own item (section 3.3); a decision answered again reaches code through `sets` and `answered since built`, as today. |
| `proof` | K: which tests show it built. | The set of ids is in the build hash of a proved kind: adding or removing an id makes `changed` [rule 42/0, interface 6/0]. The test's body is not read: a proof edited to assert nothing leaves the entry built. A proof is checked for existing, not for passing, until a stamp run. | The line stores a receipt per proof (the hash of the test's symbol). A test edited under the same id is a recheck; a renamed test clears nothing that was pending. For a value kind a proof item may name a place in code (section 3.2). |
| `agreed` | N. | Note. Holds the fingerprint the owner said yes to; a meaning change makes "changed since agreed". No build work, and building does not wait for it (a proposal's additions are built until answered). | Unchanged. It is the owner's channel, not the code's. |
| removal (`ogy remove`, the item in `removed.yml`) | C: what was built for the entry must go. | `removed` work exists only when the entry had a built line, so only for a proved entry that was stamped. Removing a quantity, a handler, a step, an end, or any of the 132 proved entries never stamped makes no build work. I found no caller that deletes the line of a removed entry: `built.unstamp` is called only for a failed proof (`stamping.py:126`) and in tests, so a `removed` item, once listed, has no command that clears it. | Every tracked entry has a line, so every removal is listed: one item per `removed.yml` item. It clears only by `ogy built --removed`, which is refused while what the lines named is still there unchanged, and which deletes the lines (section 3.4). |
| move (`ogy move`) | N: an address is not in the code unless a proof or a citation names it. | The line follows the entry and a current line stays current (`relocate.py`). A proof that names the old address in its body is not found: 14 of 101 proof items name their entry's address in the test body, 17 more in the file. | Unchanged, plus: the move prints the code files that hold the old address as text (the `cites` list of `ogy.yml` already scans them). |

### 1.2 Why: pain, goal, capability (52 entries, all dark today)

| Kind.field | Effect | Today | Should |
|---|---|---|---|
| `pain.says` | N in code; the goals citing it must be re-read. | `agreed` lapses. No other work. [16/16] | Class `reason`. Own item on the pain, knowledge-base work: "re-read what cites it", listing the goals and decisions. Cleared only by a listed statement; `--via` names the follower that was changed. |
| `goal.says` | N in code directly; K for the capabilities realizing it. | `agreed`. [12/12] | Own item, listing the capabilities that realize it. |
| `goal.for` -> actor | N. | Nothing. [9/9] | Own item (it is the goal's own field). The actor behind it is not read: declared `none`, reason "who benefits changes no behaviour; the steps name who acts". |
| `capability.says` | K, often C: this sentence carries build facts nothing else holds (example: `product/inspection/capability/work-as-tracker-items` names the shelf package and the adapter shape). | `agreed`; `code changed` only for the ones with a line (none: 15 have a `code:` src and no line). [24/24] | Own item, listing the workflows that realize it, their rows and proofs. |
| `capability.realizes` -> goal | N. | `requires`: `unrealized` when unset, `no-capability` on the goal. A relink makes nothing. [24/24] | Own item. |

### 1.3 Data: actor, entity, attribute, state, transition, enum, quantity, rule

| Kind.field | Effect | Today | Should |
|---|---|---|---|
| `actor.says`, `actor.nature` | K: `nature: program` switches on the no-answer-path and handler requirements of every row that tells it. | `agreed`. `nature` is read by `requires` on rows, so a change can make `unhandled` or `no-answer-path`; a change that keeps the requirements met makes nothing. [4/4, 4/4] | Own item; rows that tell it and interfaces that allow it are rechecked. An actor is the widest entry: 59 rechecks for `agent`, 21 for `owner`. It is carried: its item clears by a statement naming one builder. |
| `entity.says` | K. | Proved only while it has a transition (2 of 6): `changed` [2/0]. Without one: build work only where a rule `constrains` it or an interface `shows` it [4/2]. | Own item for every entity. |
| `attribute.says/type/of/many/max/optional/derived` | C: the stored shape of the data. | No line of its own. Reaches the entity's hash only when the entity has a transition, and a rule or interface that reads it with `content`. `of` and `optional` never reach anything [2/2, 2/2]; `type` 13/4, `says` 9/6. `requires`: `unwritten`, `unread`. 6 attributes are dark. | Own item; the entity, the rules constraining it, the interfaces showing it and the rows whose `when` or effect names it are rechecked. `max` -> quantity and `of` -> enum/entity are inputs (`content`). |
| `state.says` | K. | Reaches the entity (proved because a state implies transitions) [5/0]. | Own item; entity and rows that move into or out of it rechecked. |
| `transition.from/to` | C: an allowed move. | Reaches the entity [3/0]. `requires`: `unused` when no effect fires it. | Own item; the rows whose effect fires it rechecked. |
| `enum.says`, `enum.members` | C for `members`: every place the code switches on them. | No proof. Build work only through a rule that `constrains` it or an attribute `of` it on a proved path: 3 of 5 enums [5/2]. `product/mcp/enum/exit-codes` is read by a case's `when` (`input: none`): a new exit code makes no work. `requires`: `unused`. | Tracked by place: its proof names where the members live in code (2 of 5 have such a `src` today). Own item; readers rechecked. |
| `quantity.says/is/unit` | C for `is` and `unit`. | No proof ("a number is proved by the rule that constrains it"). Work only when a rule `constrains` it, a timeout names it in `after`, or an attribute's `max` sits on a proved path: 5 of 13 [13/8]. Silent today: `cards-per-round`, `cards-per-page`, `rounds-kept`, `history-limit`, `near-addresses`, `service-idle-stop`, `runs-per-arm`, `runs-per-arm-per-group`. `requires`: `unused` (7 of the 8 are also linked by nothing). | Tracked by place: its proof names the symbol that holds it (6 of 13 name it in `src` today, and in all 5 I opened the symbol holds exactly `is`: `KEEP = 10`, `LIMIT = 100`, `MOST = 3`, `MAX_CARDS = 7`, `PAGE = 12`). Own item; readers rechecked. |
| `rule.says` | K: the statement the proof is meant to check. | `changed` [102/0]. Cleared by a green rerun of the same tests, no code touched. | Own item, cleared only with evidence. |
| `rule.constrains` | K. | `content` input [28/0]. | Unchanged; the item names which constrained entry changed. |
| who `satisfies` a rule (reverse) | K: a new satisfier is a new claim the proof must cover. | Only a dependency's `pin` reaches the rule (`input_from`). A handler, step or workflow that newly names the rule makes nothing. | The holder gets the hand item (its `satisfies` is in its built line); the rule reads the addresses of its satisfiers and is rechecked. |

### 1.4 Flows: workflow, step, end, case, choice, timeout, effect, interface, input

| Kind.field | Effect | Today | Should |
|---|---|---|---|
| `workflow.says` | K. | `agreed`. [19/19] | Own item; its rows rechecked. |
| `workflow.start/schedule/event/details/realizes` | C for `start`, `schedule`, `event` (what starts it); N for `realizes`. | Undeclared, and the kind has no proof, so nothing [start 19/19, details 2/2, realizes 16/16]. `schedule` and `event` have no entry in this knowledge base (*unmeasured*); flow checks read them. | Own item. `schedule` -> quantity is an input (`is`, `unit`). `realizes` declared `none`: "which capability it belongs to changes no behaviour". |
| `workflow.satisfies`, `step.satisfies`, `handler.satisfies`, `dependency.satisfies` | K. | A note with `input: none` [3/3, -, 10/10, 1/1]. | Stays out of the fingerprint the owner agrees to, and is in the holder's built line: a retarget is a hand item on the holder. It also reaches the rule, as a recheck (card 11). |
| `step.says` | K. | `agreed` only. 29 of 32 steps are linked by a proved entry that reads nothing of them. [32/32] | Own item; its rows rechecked (a new parent read, section 3.1), and the interfaces serving it once `serves` reads the step's fields beside its choices. |
| `step.actor`, `step.calls` | C: who may act; which flow is called. | `input: none` [20/20, 2/2]. `requires`: `unserved`. | Own item; rows and serving interfaces rechecked. |
| `end.says`, `end.result` | C for `result`: success or failure changes what a caller does. | Nothing: 30 of 30 ends are named by a proved row whose `then` and `covers_ends` read nothing. [30/30, 30/30] | Own item; the rows that lead to it or cover it rechecked (`then` and `covers_ends` read an end whole). |
| `case.order/when/then/covers_ends`, effects | C. | Own fields: `changed` [15/0, 15/0, 29/0, 4/0, 4/0]. What `when` and `then` point at: `input: none`, so a changed enum, setting, attribute or end named there makes nothing. | Own item. `when` is an input (`content`); `then` reads an end whole and nothing of a step or workflow ("the next step's rows carry their own proofs": the reason is written). The row also reads its own step (`^`). |
| `choice.label/when/then`, effects | C. | As case [22/0, -, 22/0]. | As case. `when` carries the `authorization` harm: its input is `content`. |
| `timeout.after/then`, effects | C. | *Unmeasured* (no timeout here). `after` reads `is` and `unit`: the one value link that is declared. | Unchanged, as a recheck. |
| `effect.do`, `effect.on` | C. | Part of the row's own hash [4/0, 1/0]. The target of `on` (a transition, an attribute, a dependency) is not read. | `on` is an input: `content` for a transition or attribute, `pin` for a dependency. |
| `interface.says/form/invoked_as` | C. | `changed` [29/0, 29/0, 25/0]. | Own item, with evidence. |
| `interface.serves/shows/includes/satisfies` | C / K. | Declared inputs [27/0, 6/0, 2/0]; the item does not say which input moved. Example today: `product/inspection/interface/beads-runner` is `changed` and prints only `own f6de44e0c5e9 != now e0ec2d79b87c`. | Unchanged reach; one hash per input, so the item names it. |
| `interface.offers`, `interface.allows` | C: `allows` is who may use it (harm `authorization`). | `input: none` on the target; a relink changes the own hash [1/0, 2/0]; a changed actor behind `allows` makes nothing. | `allows` reads the actor (`nature`). `offers` stays `none`: "the choice is read through `serves`". |
| `input.says/of/optional` | C. | Reaches its interface [34/0, 11/0, 17/0]. The fact behind `of` is not read. | `of` is an input (`content`). |

### 1.5 Build: handler, setting, dependency, workaround

| Kind.field | Effect | Today | Should |
|---|---|---|---|
| `handler.says/performs/uses` | C: it is the code unit. | No proof, no line. Its inputs are declared (`performs: content`, `uses: pin`) and read by nothing: the README says so ("its `uses` input reads nothing"). 11 of 11 dark [11/11 each]. 8 have a `code:` src whose receipt is never stored. | Tracked by place: its proof names the code unit. Own item; `performs` and `uses` become rechecks on it. |
| `setting.says/name` | C for `name`. | Proved kind [4/0], and none of the 4 has a proof item: all 4 are `unbuilt`. All 4 name a symbol in `src`. | Tracked by place instead of by test (its name is a string in code). The debt of 4 unbuilt entries goes. |
| `setting.default` -> quantity or enum | C. | `input: none`: a new default value makes no work. | An input (`is`, `unit`, `members`). |
| `dependency.says/pin` | C for `pin`. | No proof. `pin` reaches a rule the dependency `satisfies` (1 of 7 does) [pin 4/3, says 7/7]. `requires`: `unused`. | Tracked by place: its proof names the manifest line that holds the pin. Own item; handlers that use it and rows that tell it rechecked. |
| `dependency.realizes` -> actor | K. | Nothing. | Own item. |
| `workaround.when/says` | C. | *Unmeasured* (none here). Proved kind; `when` is `input: none`. | Own item; `when` is an input. |

### 1.6 Record: decision, option, proposal, answer, principle, term, area (1,947 entries)

These describe no code of their own. A change to one reaches code only through an entry it sets or a file that
cites it. The channels exist today and stay; the design adds one reason line per kind and nothing else.

| Kind.field | Effect | Today | Should |
|---|---|---|---|
| `decision.question`, `context`, `changes` | N. | The fingerprint guards `answer --seen`. `changes` makes `changed by a later decision` and `cites a changed decision`. | `tracked: record`, reason: "a question builds nothing; its answer does, through `sets` and citations". |
| `option.label`, `sets`, `keeps`, `delegates`, `decided`, `decided_of` | C through `sets`, when chosen. | An answer writes what the chosen option sets; each such entry then makes its own work. A chosen option that sets nothing: `uncited` (52 now) until a kind file, entry or code cites it; `answered since built` (17 now) when code cites an older answer. `outdated-decided` is an error when the label moves under a stamped `decided`. Editing `sets` of the chosen option after the answer: the decision's fingerprint moves and `--seen` refuses a stale answer, but the entries already written are not rewritten (*not checked*: I did not run this case). | Unchanged. The one gap to close: a chosen option whose `sets` no longer equals the entries is an error at put. |
| `answer.*` | C: a new answer is the event that changes what is built. | Append only. The newest wins and re-writes what its option sets. | Unchanged. *Unmeasured* in the mutation (answers are a list part). |
| `proposal.chose/why/heard/at` | C while unanswered: a proposal's additions are built. | `proposal owed` work; a new `chose` re-writes the proposed entries. | Unchanged. |
| `principle.says/why` | N. | `agreed` (must be agreed). | `record`, reason: "a value no test can check". |
| `term.word/says/avoid` | N in code. K in text: every sentence using the word. | `agreed`; text checks (`avoided word`, `bare word`, `unused term`). | `record`, reason: "words, not behaviour; the text checks own it". |
| `area.says/unlike` | N. | Nothing; never agreed. | `record`. |

### 1.7 What the table adds up to

- **Dark entries.** 2,119 of 2,369 entries make no build work whatever field changes. 1,947 of those are record
  entries, where that is right. The other 172 are not: handler 11, step 32, end 30, workflow 19, capability 24,
  pain 16, goal 12, quantity 8, attribute 6, dependency 6, actor 4, entity 2, enum 2.
- **Links.** 93 of 1,554 link instances are read by a build hash. Of the 80 link fields (the common `because`
  counted once per kind), 48 say `none`, 21 say nothing because their kind has no proof and the lint asks only
  proved kinds, and 11 are read.
- **Proofs.** 188 entries need a proof; 55 have one; 54 lines are current. 89 distinct tests; 12 of them prove two
  entries. 70 of 101 proof items never mention the entry they prove.
- **A changed item says two hashes**, not what changed.

---

## 2. The global issues, zoomed out

Each is a class; the instances are in section 1.

**G1. Detection is opt-in.** A kind is tracked only if it says `needs_proof`; a link is read only if it says
`input`; the default for both is silence. Forgetting is the same as deciding. This one cause explains the 172 dark
entries and the 69 unread link fields. The lint rule that exists ("a link field of a kind that needs proof states
its input") accepts `none` with no reason and skips every kind without a proof.

**G2. A proof says "these tests passed", not "the code matches this entry".** The line stores a hash of the entry
and nothing about the test or the code. So `just stamp` on an unchanged tree clears `changed`; a test rewritten to
assert nothing keeps its entry built; and nothing ties a test to the entry it names (70 of 101 never mention it).

**G3. Meaning that lives only in prose has no witness.** `says` of a step, an end, a capability or a handler tells
the builder what to do, and no check can read it. The honest remedy is not a cleverer check: it is that a prose
change always makes an item a mind must read, and that numbers and closed lists never live in prose (the text
checks `number in text` and `list in text` already push them out: 118 and 6 items today).

**G4. Kinds that describe built things have no built line.** Handler, quantity, enum, dependency, step, end,
workflow, attribute: all are in code, none has a line. Three effects: a change makes no item; a removal makes no
item; a `code:` receipt has nowhere to be stored (95 entries).

**G5. Values have no named place.** The decision "a number is proved by the rule that constrains it" covers 5 of 13
quantities. A value nobody wrote a rule about is free to differ from the code. And one kind of value has no home
at all: `quantity.is` is a number, so a decided text such as the tracker label (`LABEL = "ogy-work"` in
`tools/ogy_beads.py`, which the owner now wants to be `kb`) cannot be a quantity.

**G6. The item does not say what changed or what to do.** One hash covers the meaning, the proofs and every input,
so `changed` cannot name the field or the input. This is the owner's "no hidden side effects" point: an agent
handed `own f6de != now e0ec` must rediscover the change.

**G7. Some work has no way to be cleared, and some clears with no evidence.** `removed` has no clearing command.
`changed` clears by a rerun. A move and a migration re-set lines on the tool's own judgement (correctly today, but
nothing lists them). Both ends of this are the same fault: clearing is not a declared, evidenced step.

**G8. Reach beyond one hop is accidental.** A `content` input reads the target's whole build hash, inputs included,
so 184 (entry, field, affected entry) pairs travel two or more hops, while a direct neighbour with `none` is
skipped. How far a change travels is a side effect of declarations, not a rule.

**G9. The evidence readers know one language.** `ogy.yml` reads `.py` symbols and only a pytest plugin stamps.
Seen in this repository: the four zoom-band quantities (`software/viewing`) are built in
`ui/src/engine/bands/bands.ts` and cannot name it; the same holds for 2 enums, 3 handlers and the `elkjs`
dependency. And the code there holds `0.2` where the entry says `20 percent`, so a check that compares the literal
would call a correct build wrong.

**G10. A kind-file change and an entry change look the same.** The hash includes the kind's field names and input
paths, so a new input in a kind file stales every entry of the kind; the decision `empty-input-adds-nothing` and
`ogy migrate` patch two cases of it. The migration this design needs would hit it at full size.

---

## 3. The mechanism

One rule: **every entry that describes the product has one line in the built record; the line holds a hash of each
thing the entry is built from; work is every difference between the line and now; a line is written only with
evidence.** There is one mechanism, not two: the built record *is* the owner's "snapshot of the last thing we
built", kept per entry instead of per knowledge base, so half a change can be delivered and the other half still
shows. Old values are printed from Git at the commit that last wrote the line; nothing more is stored for that.

### 3.1 What each kind declares

One new line in every kind file, no default:

```yaml
tracked: proof      # built; tests witness it          (case, choice, timeout, rule, interface, workaround, entity with a transition)
tracked: place      # built; a named place in code witnesses it   (quantity, enum, setting, dependency, handler)
tracked: carried    # no code unit of its own; built by what reads it   (step, end, workflow, attribute, state, transition, input, effect, actor)
tracked: reason     # a why: nothing in code; what follows from it is re-read   (pain, goal, capability)
tracked: {record: "<reason>"}    # builds nothing itself          (decision, option, answer, proposal, principle, term, area)
```

Sizes today: `proof` and `place` 224 entries, `carried` 146, `reason` 52, `record` 1,947.

Every field keeps what it has, with two changes:

- A link field of any tracked kind states its `input`: `content`, `{fields: [...]}`, `{parts: [...]}` or `none`.
  Today only proved kinds must. `none` takes a reason: `input: {none: "the next step's rows carry their own proofs"}`.
- `note: true` on a kind that is not `record` takes a reason the same way. A note stays what it is today: a field
  outside the fingerprint the owner agrees to. A note that is a link (`satisfies`) still states its input.
- A part may read its parent. Today only a parent reads its parts (`input: {attribute: content}` on entity). Two new
  declarations are needed, or `step.says`, `step.actor` and every field of a workflow have no reader: a row reads
  its step (`input: {"^": content}` on case, choice and timeout), and a step reads its workflow. `^` is the parent
  step the `requires` paths already use; whether the input walker accepts it I did not run.
- A `reason` kind names the links that follow from it (`followed_by: ["<-because"]` on pain, `["<-realizes"]` on
  goal and capability). Those links stay `input: none`: what follows from a reason is re-read by a mind, never
  rechecked by a test.

A link is therefore read unless someone wrote down why not. `content` changes meaning: it reads the target's own
fields (and, through a carried target, what that target reads), never the target's inputs. That makes reach a rule
(G8): **a change marks the entry itself and the nearest tracked entries that read it, and stops there.** A reader's
own meaning did not change, so nothing behind it is marked.

### 3.2 What is hashed and stored

One line per tracked entry that has been built or baselined (280 of 422 at adoption), in `built/` as now. The first line is a real entry with made-up hashes;
the second shows the shape of a row's line, with placeholders:

```yaml
software/storage/quantity/rounds-kept: {own: {says: 3f1a, is: 9c0e, unit: 77b2}, inputs: {}, proofs: {"code:src/ogy/rounds.py#KEEP": 5d21}, sourced: {}, how: run}
<a case>: {own: {order: 11aa, then: 0b3c, when: 6e6e}, inputs: {"when <a quantity>": a1f0}, proofs: {"<path>::<test>": 44d9}, sourced: {}, how: run}
```

- `own`: one hash per field that is set. A link that is a note (`satisfies`) is in it: a note is outside the
  fingerprint the owner agrees to, not outside the built line. Only a text note with a written reason is left out
  (`title`, `context`, `why`). This is what lets an item name the field.
- `inputs`: one hash per declared input that reads something, keyed by field and target. A changed value changes
  one key in each reader, so the item names it. A new input in a kind file is a new key that old lines lack: that
  is "never recorded", not "changed" (G10), and `ogy migrate` writes it and lists it.
- `proofs`: one receipt per proof item. A proof item is a test id, as today, or for a `place` kind a place in code,
  `code:<path>#<symbol>`, the scheme `src` already uses. This is the owner's "a proof for a value could be a path
  to the symbol that stores it". The receipt is the hash of the symbol's text, or of the whole file where the
  repository has no symbol reader for that suffix.
- `sourced`: as today.
- `how`: `run` (a test report), `stated` (with its flag, its words, `where`, `at`), `baseline` (written at
  adoption, never checked) or `migrated`.
- Gone: `covers`. Every run writes it empty today (`stamping.py`: `built.Line(hash, (), receipts)`); only a move
  carries an old value along. It has no job to hand over.

### 3.3 What makes work

Computed from the line and the snapshot, nothing else. Every item is keyed by the thing that changed, so one
change is one hand item on either side:

| Item | When | Key | Needs |
|---|---|---|---|
| `unbuilt` | A `proof` or `place` entry with no line (no proof item, or never green). | the entry | Hands. |
| `changed` | A key of `own` differs, appeared or went. | the entry | Hands: one per changed entry. |
| `code changed` | A receipt of a place or of a `src` symbol differs and the entries naming it did not change. | the symbol | Hands: one per symbol, listing every entry that names it. Today it is one per entry: 28 of 100 `src` symbols are shared, and one edit of `cli.py#_reads` makes 9 items. |
| `removed` | Lines with no entry. | the item in `removed.yml` | Hands: one per removal, listing every line under it (a removed workflow: 12 lines, one item). |
| `recheck` | A key of `inputs` differs, appeared or went, on an entry that has a line; or a test's receipt differs under the same id; or the set of proof ids differs. | the reader | A green run. No hands, and no tracker task (card 13). |
| the `requires` statuses, the decision channels, the text checks | As today. | | As today. |

A reader with no line gets no recheck: it is `unbuilt` already, and its first line is built against what it reads
then. Of the 224 proof and place entries 81 have a test or a place today, so most rechecks land nowhere yet: the
mean that actually runs a test is 0.57 per change (largest 14, the entity `decision`), against 2.9 once the debt is
paid.

"What builds it" is computed for every class:

- `proof`, `place`: the entry's own proof items.
- `carried`: its nearest `proof` and `place` readers along the declared inputs. The lint guarantees the path exists
  for the kind (section 4).
- `reason`: the entries that follow from it (`followed_by`). Its `changed` item is knowledge-base work, not build
  work: "re-read what follows", with the list. Its line stores the fingerprint of each follower.

**One reach rule.** `ogy impact product/shared/actor/agent` prints 167 entries; this design marks 59. Impact follows
every link backward, `because`, `chose` and parent edges included, with no stop (`graph.py`, `closure`); the work
rule follows declared inputs and stops at the first tracked reader. They become one: the function that makes work
also prints the first block of `ogy impact` and of the brief ("a change here marks: 1 hand item, 59 rechecks"),
and the closure stays below it under "leads to it, not marked". The kind files' `input` lines are the one owner of
reach.

### 3.4 What clears work, and with what evidence

The rule: **an entry and its witness move together, or someone says why one moved alone.** The stamp run
(`ogy stamp --report <file>`, section 3.7) clears by itself only what a program can see; everything else takes a
statement that names what it rests on, and the program checks the named thing.

| Item | The stamp run clears it alone when | Otherwise |
|---|---|---|
| `unbuilt` | Every test in `proof` is green; every place resolves. | Nothing else. |
| `changed`, `proof` or `place` entry | Green, and **a receipt of one of its own proof items differs under the same id**, or a proof item was added with none dropped. The entry and its own test or place both moved. `src` receipts do not count: `src` says where a sentence came from, and is shared. | `ogy built <address> --seen <fingerprint> --nothing "<why>"` |
| `changed`, `carried` entry | Never. A carried entry has no witness of its own. | A statement: `ogy built <address> --seen <fingerprint> --did "<what was changed>"`, or `--nothing "<why>"`. With `--via <builder>` the program checks one fact, that this named builder's own test or place moved since its line, and refuses if not. It cannot check that the edit was about this change. |
| `changed`, `reason` entry | Never. | The same statement; `--via <follower>` checks that the follower's fingerprint differs from the one in the line. |
| `code changed` | Never on a green run. A receipt that moved alone is not written into the line. | The entry is changed to match: for a place that is the pair above; for a `src` symbol the moved receipt is written when the entry's own `changed` item is cleared, never before. Or `ogy built --symbol <code:path#symbol> --still-true "<why>"`, one statement for every entry naming the symbol. |
| `removed` | Never. | `ogy built <address> --removed --did "<what>"`. Refused while a place of a line under it still resolves with the same receipt, or a test of a line still exists unchanged and no live entry names it, unless `--kept "<why>"`. The command deletes the lines; nothing else does. |
| `recheck` | Green, the reader has a line, and the origin of the key that moved is cleared: it has no pending `changed`, or it was cleared in this run. | Nothing else. A red one deletes the line, as today, and the entry is `unbuilt`: that is a hand item. |

The five walks the review failed, under these rows:

1. **Code edited under `src`** (`status.py#MAX_CARDS` 7 to 70, the entry still says 7). One `code changed` item on
   the symbol. A green stamp writes nothing for it. It clears when the quantity is changed too, or by
   `--still-true`. Today's stamp rewrites the receipt (`stamping.py`, `_line`); that stops.
2. **A test renamed.** The old id went and a new one came: no receipt moved under the same id, and an added item
   with one dropped is no evidence. A pending `changed` stays. With nothing pending, the rename alone is a recheck
   (the set of proof ids moved), cleared by a green run of the new id.
3. **A carried entry removed** (`capture-entries/step/search`). One `removed` item for the `removed.yml` item,
   listing the step's line and its rows' lines. The rows' lines name tests: the statement is refused while those
   tests exist unchanged with no other entry naming them. The step's own line names nothing, so for it the
   statement is listed with no checked fact. `ogy built --removed` deletes the lines.
4. **A `satisfies` retargeted** (`software/writes/handler/apply-reply`). `satisfies` stays outside the fingerprint
   the owner agrees to, and is inside `own` of the built line. The retarget is a `changed` hand item on the handler
   ("now claims rule X: read it"), and a recheck on the old and the new rule.
5. **A carried entry changed** (the actor `agent`, 59 builders). No edit under any builder clears it. Only a
   statement does, it is listed to the owner, and `--via` ties it to one named builder the program checks. This
   does not prove the edit was the right one; it makes the claim explicit and seen.

What a statement is. A mind's word that the work was done, or that none was needed. **Every statement is listed**:
`ogy dropped` prints them since the base and the session read-back counts them beside the answers ("cleared by
statement: N, M with a checked fact"). `--via` adds one checked fact and stays listed, because the fact is "that
test moved", not "it moved for this reason". A statement never clears `unbuilt` or a `recheck`.

How often a statement is the only way, today: 106 of the 146 carried entries have no builder with a test or a place
(their builders are among the unbuilt debt), so `--via` has nothing to name and `--did` stands alone. The review
counted 22 by a wider test (a builder with a test or any `code:` src); `src` is not a witness here, hence 106. The
number falls as the debt is paid. A removed carried entry is the same: its line names nothing, so `--removed` for
it is a listed statement with no checked fact.

Order inside one run: each entry is judged on its own row first, then rechecks against that result. Two changed
entries that read each other are each judged on their own pair and written together. A recheck looks only at the
key that moved, so the existing debt does not spread: an origin with no line holds nobody back.

A recheck clearing by itself is the answer to "a lot of stuff would be marked, but we need to change a single
value": the value's item needs a person; its readers clear in the run that follows.

What I do not propose: comparing the literal in code with `is`. In this repository it would fail on a correct
build (`0.2` for `20 percent`, section 2 G9), and it needs a parser per language. Instead the item prints the
symbol's text as it is now, so the reader compares.

### 3.5 Removal, moves, kind changes, adoption

- **Removal.** The lines stay when the entry goes, so every removal of a tracked entry is an item, cleared as in
  3.4. The readers of the removed entry are rechecked (their input key went). A removal a proposal asks for still
  waits for the answer (decision `removal-waits-for-the-answer`).
- **Move.** As today: the line follows, keys in `inputs` are renamed in the same write, a current line stays
  current. Nothing is cleared that was not clear.
- **Kind change.** The built record keeps one hash per kind of that kind's `tracked` and `input` lines. When it
  differs, `ogy check` says `needs-migration` and `ogy migrate` recomputes the `inputs` keys of the lines that
  were current under the old declaration (read from the commit that wrote them, as `restamp.py` does for
  agreements), marks them `migrated` and prints the count. So a changed pick in a kind file never shows as a
  recheck on every entry of the kind.
- **Adoption.** 224 entries get a first line that no run earned: the 146 carried, the 52 reason, and the 26 place
  entries whose `src` already names the place. They are written `how: baseline` and counted in `ogy status`
  ("224 never checked against code"). The other 142 (128 proof entries with no proof item, 14 place entries with
  no place) stay `unbuilt`, as they are today. Baseline is listed, not smoothed over; marking the 224 `unbuilt`
  instead is the strict reading and is an option on card 10.

### 3.6 What the work item says

Printed by rule from the line, the snapshot, the symbol reader and Git; no free text. The owner's own case, with
the addresses the waiting card `product/inspection/decision/task-labelled` proposes in its option `label-kb` (the
enum `task-label` and the rule `task-label-is-a-value` that constrains it). They do not exist until that card is
answered: this is what the item would read, not output. `LABEL` in `tools/ogy_beads.py` is real.

```
changed  product/inspection/enum/task-label                        (1 hand item, 1 recheck)
  what changed   members: [ogy-work] -> [kb]      since <commit> (<date>), decided by product/inspection/decision/task-labelled
  built at       code:tools/ogy_beads.py#LABEL    now: LABEL = "ogy-work"    unchanged since built
  do             change it there; then `just stamp`
  clears when    #LABEL was edited and its tests are green
  nothing to do? `ogy built product/inspection/enum/task-label --seen <fingerprint> --nothing "<why>"` (shown to the owner)
  after it       recheck product/inspection/rule/task-label-is-a-value (constrains)
```

What satisfies that rule is not marked: the rule's own fields did not change, and travel stops at the first tracked
reader. The recheck is not an item of its own; it is this line of its origin, and `ogy work <rule>` prints:

```
recheck  product/inspection/rule/task-label-is-a-value
  what changed   input `constrains product/inspection/enum/task-label`: members [ogy-work] -> [kb]
  do             nothing by hand: `just stamp` clears it once the enum above is cleared
  if red         <its proof items>
```

A carried entry and a code-side item:

```
changed  product/shared/actor/agent                                (1 hand item, 59 rechecks, 11 with a test today)
  what changed   says: "<old>" -> "<new>"
  built by       59 entries; with a test: <the 11>
  do             change what the new sentence asks of them; then name the one you changed
  clears when    `ogy built product/shared/actor/agent --seen <fingerprint> --did "<what>" [--via <builder>]` (shown to the owner;
                 with --via the program checks that builder's test moved)
  nothing to do? `... --nothing "<why>"` (shown to the owner)

code changed  code:src/ogy/status.py#MAX_CARDS                     (1 hand item)
  what changed   now: MAX_CARDS = 70      built: receipt 5d21 at <commit>
  names it       product/review/quantity/cards-per-round   is: 7 cards
  do             change the entry (`ogy put`), or put the code back
  still true?    `ogy built --symbol code:src/ogy/status.py#MAX_CARDS --still-true "<why>"` (shown to the owner)
```

Second case, real and silent today: `product/review/quantity/cards-per-round` from 7 to 9 makes one `changed` on
the quantity. Its only reader is the attribute `cards` of the entity `review-round` (`max`); both are carried, so
the recheck reaches the six tracked entries that read that entity (an interface, three rules, a choice, a case);
three of the six have a proof and run, three are `unbuilt` and get nothing new. Third case: a new member of
`product/mcp/enum/exit-codes` makes one `changed` on the enum; its reader, the case `.../step/run/case/error`, has
no proof and stays `unbuilt`.

### 3.7 Language-neutral

The core hashes YAML and compares strings; it knows no language. Three things touch the product, each declared by
the repository in `ogy.yml`, none by a kind file:

1. **The test report.** `ogy stamp --report` reads a JUnit XML file, which pytest, vitest, jest and cargo nextest
   write. The pytest plugin becomes one way to produce it, not the writer of lines. A Rust ogy needs an XML reader
   and nothing of the product's toolchain.
2. **The symbol reader**, per suffix, from shelf (Python today; TypeScript and Rust with the mirrors). Without one
   for a suffix the receipt is the whole file's hash: coarser, more `code changed` items, never fewer.
3. **The proof id.** `<path><suffix>::<name>` stays the spelling; `ogy.yml` says how a report's test id maps to it.

---

## 4. The system for building the ontology

The mindset in one sentence: **a kind file is a contract about change; whatever it lets an entry say, it also says
who notices when that changes, or why nobody needs to.** Eight rules follow. Each is a kind-lint rule, so a kind
file or a field that breaks one is refused when it is written, by `ogy check` on the ontology and by the trial a
`put` runs when a rule or option declares a new field (the waiting decision `new-field-declared-and-linted`, which
needs no new option). Each rule is decided on the card that owns its subject (section 6, last table); the
neighbouring rule `software/ontology/rule/rigid-where-checked` ("a new kind or field names the check that reads
it") is the same idea for checks.

| # | Rule | Refusal text | Principle |
|---|---|---|---|
| T1 | Every kind states `tracked`: `proof`, `place`, `carried`, `reason` or `record` with a reason. | "`<kind>`: says nothing about how a change to it is noticed" | new (below); `fix-the-class` |
| T2 | Every link field of a tracked kind states its `input`; `none` gives a reason. | "`<kind>.<field>`: a link nobody reads needs a reason (`input: {none: ...}`)" | new; `intuitive-for-ai` (no hidden convention) |
| T3 | A text field left out of the built line gives a reason; a link never is (a link that is a note stays out of the owner's fingerprint only). | "`<kind>.<field>`: left out of the hash with no reason" | `rigid-where-checked` |
| T4 | Every field of a `carried` kind is reached by an input of a `proof` or `place` kind, by a path the lint walks through links, parts and parent reads. A `reason` kind names `followed_by`. | "`step.says`: no built kind reads it; a change would be noticed by nothing" | `deterministic-first` |
| T5 | A `place` kind names the field its place holds; an entry without a place is `unbuilt`. | "`quantity`: `tracked: place` names no field" | `one-owner-per-fact` |
| T6 | A number or a closed list a builder must copy is a `place` entry, never text. (The text checks enforce it on entries; the lint refuses a `number` or `texts` field of its own on a `carried` or `reason` kind. Common fields and `record` kinds are outside it.) | "`<kind>.<field>`: a value on a kind with no witness" | `one-owner-per-fact`, `rigid-where-checked` |
| T7 | Every work status names what clears it. A `requires` with `work: true` and every built-record status carries `do:` and `clears:`. | "`<status>`: work with no way to finish it" | new; `made-for-minds` |
| T8 | No kind file names a language, a runner or a file suffix; readers are declared in `ogy.yml`. | (exists as the principle) | `technology-agnostic` |

**The rules run against today's 31 kind files, by hand** (no lint code was written):

- T1: all 31 fail, by design; that is the 31 lines of section 5.
- T2: 21 link fields with no `input` and 18 `none` with no reason fail; section 5 again.
- T3: the three common text notes need a reason. The 8 `satisfies` links enter the built line; the other 8 notes
  are on record kinds.
- T4: passes once four things are declared. Rows read their step, and a step its workflow (the two parent reads).
  `then` and `covers_ends` read an end whole. `when`, `effect.on`, `step.actor`, `interface.allows` and
  `setting.default` read their targets. `serves` reads the step's fields beside its choices. After that every field
  of step, end, workflow, attribute, state, transition, input, effect and actor has a path to a row, an interface,
  a rule, an entity with transitions or a place kind. A single entry may still have no reader (an attribute nothing
  shows): that is the entry-level `unbuilt`, which is today's `unread` under one more name.
- T5: quantity names `is` and `unit`, enum `members`, setting `name`, dependency `pin`. Handler has no value
  field: its place is the code unit itself, so T5 reads "names the field its place holds, or says the place is the
  unit".
- T6: no carried or reason kind has a `number` or `texts` field of its own today. `case.order` (proof) and
  `enum.members`, `quantity.is` (place) pass.
- T7: 27 `requires` rows carry `work: true` with a status and an error text; none carries what clears it. The
  built-record statuses are in code (`receipts.py`). All need the two lines.
- T8: passes today.

Two boundaries that keep it small:

- **Two witnesses.** A `record` kind never has a line; a tracked kind never takes `agreed` as its witness. The owner's yes
  says the sentence is right; the line says the code matches it. Two facts, two owners (`one-owner-per-fact`).
- **Earned.** None of this adds a kind. Each declaration stands on a measured case in section 1; `schedule` and
  `event` have no entry here and get no special treatment.

**Missing principle.** No principle says that silence must be a decision. The nearest are `fix-the-class` (about
bugs found) and `deterministic-first` (about who computes). The owner said both halves on 2026-12-03: "any entity
adjustment would create a work ... I don't mind if we have work items which will do nothing" and "we need to be
error first, fail fast". A decision for the second half already waits on main
(`software/ontology/decision/error-first`), so the first half goes there as new options, not on a card of its own
(section 6, card 1). The design pulls against `earned-on-a-real-case`: a reason on every opt-out is ceremony until
it catches something. That principle is owned by the answered decision `judged-as-new`; I propose no change to it,
and each declaration here names its measured case instead.

---

## 5. Cost

**Per change** (`cost.py`, entry level, so an upper bound: field picks such as `then` reading only `result` lower
it).

- Hand items: exactly 1 per changed entry. Today: 1 for a proved entry, 0 for the 172 dark ones.
- Rechecks beside it, over the 370 tracked entries outside the `reason` class (which makes none): median 1, mean 2.9, 121 entries have
  none, 264 have three or fewer. Largest: the actor `agent` 59; `owner` and the entity `entry` 21. Without the four
  actors the mean is 2.7. Rechecks that run a test today: mean 0.57, largest 14; the rest land on `unbuilt` readers
  and add nothing.
- Code side: one item per edited symbol (9 entries name `cli.py#_reads`: 1 item, not 9). Removal: one item per
  removal (a workflow: 12 lines, 1 item). Reason class: no rechecks; the item lists the followers to re-read (24 for
  the pain `agent-guesses-next-step`, 7 for the widest goal).
- Unmeasured: how often a named symbol is edited. Every edit of a `src` or place symbol becomes a hand item that a
  green run no longer clears, so a refactor costs one statement per symbol. 139 commits touched `src`, `tools` or
  `ui/src` since 2026-11-26; I did not count how many moved one of the 100 named symbols.
- Tracker tasks: one per hand item; none per recheck (card 13).
- By kind (mean rechecks): quantity 0.8, enum 1.2, setting 0, handler 0, interface 0.1, rule 0.4, input 1.0,
  transition 1.7, attribute 2.1, state 2.2, dependency 2.1, workflow 5.2, end 5.7, step 6.3, case 5.9, choice 5.5,
  entity 8, actor 22.
- A recheck costs test time, not attention: it clears in the stamp run that clears its origin.
- A typical session change (one quantity, or one rule's sentence): 1 hand item and 0 to 1 rechecks. A reworded
  step: 1 and about 6.

**Migration of today's knowledge base.**

| What | Count | Who does it |
|---|---|---|
| Kind files gain `tracked` | 31 | once, by hand, reviewed |
| `input: none` that gain a reason | 18 (17 in kind files, `because` in `ontology.yml`) | by hand |
| Link fields that gain an `input` | 21 (all on kinds with no proof today) | by hand; each is a small decision |
| Notes that gain a reason | 3: the common text notes `title`, `src`, `agreed` in `ontology.yml`. Of the 16 fields marked `note` in kind files, 8 are `satisfies` links, which enter the built line, and 8 sit on record kinds. | by hand |
| New input declarations beyond those | 2 parent reads (row reads step, step reads workflow), 3 `followed_by` | by hand |
| Entries that gain a line | 224 as `baseline` (carried 146, reason 52, place entries whose `src` names the place 26); 56 exist; 142 stay `unbuilt` | `ogy migrate`, listed |
| Entries that gain a place in `proof` | 40: quantity 13, enum 5, setting 4, dependency 7, handler 11. For 26 it is the `code:` item `src` already names (quantity 6, enum 2, setting 4, dependency 6, handler 8). 14 need one found: quantity 7, enum 3, dependency 1, handler 3. | an agent; 10 of the 14 are in `software/viewing`, built in TypeScript under `ui/src` (checked for the four band quantities), and wait for `.ts` in `ogy.yml` |
| Entries that gain a test proof | 0 | - |
| Existing debt, unchanged by this design | 132 proved entries with no line (133 with no proof item) | as today; 4 settings leave it by becoming `place`, 14 place entries with no place join it |

Code: the line format, per-field and per-input hashes, the `stamp --report` command, `ogy built`, the item text,
eight lint rules, the kind-declaration hash, one reach function shared with `ogy impact`. The build hash of `snapshot.py` and the `--ogy-stamp` plugin are replaced; their jobs are listed
on the cards below.

---

## 6. Cards

Nothing was written. Thirteen cards, after the independent review (`docs/thoughts/change-detection-review.md`)
merged the first draft's 22. Three rules of the write path apply to all of them, from the review's dry runs:

- A re-ask is refused until every sibling option has its `decided` line. Missing today: 3 on `built-line-writer`,
  4 on `which-kinds-need-proof`, 2 on `done-is-rolled-up`, 2 on `stamping-across-languages`, 3 on `work-brief`.
- An option that sets nothing is accepted and then listed as work until a kind file cites the decision with
  `because`. Most options below set nothing: they are built in kind files and code, and cited from there.
- A rule an option sets is refused unless the same call links it or gives it a proof.

Each card: what the option makes true, my pick, and what it must be answered with.

### Card 1. The principle: `software/ontology/decision/error-first` (waiting on main; gains options)

**Question** (as written): does the constitution gain the principle that a problem found fails fast as an error,
so imperfections are found?

The owner's two sentences of 2026-12-03, "error first, fail fast" and "any entity adjustment would create a work",
are one value: nothing passes silently. They go on this card, not on a second one. Every option names the same two
addresses, `constitution/principle/error-first` and `constitution/principle/nothing-passes-silently`, each with
`says` and `why`. No option touches `fix-the-class`, `deterministic-first` or `earned-on-a-real-case`: answered
decisions own them (`preventive-detection`, `deterministic-first`, `judged-as-new`), and the review's dry run was
refused for trying.

| Option | Makes true |
|---|---|
| `add` (exists) | `error-first` as written: a problem a program finds fails the run with an error naming it. The second address `null`. Work that nobody saw is not covered. |
| `add-wide` (new) **pick** | `error-first` with a wider sentence, the second address `null`: "A problem a program finds fails the run with an error that names it, at the first step that can see it, a change it cannot show to be in order is a work item naming what changed and what to do, and leaving something unchecked takes a written reason: nothing is repaired silently, smoothed over or left as a warning." why: "A failure seen early is cheap to fix; a default of silence makes forgetting look like a decision." One principle, and the id that `task-and-work-disagree` already cites stays. |
| `two-principles` (new) | `error-first` as written, and `nothing-passes-silently`: "Whatever ogy cannot show to be in order is a work item that names what changed and what to do; leaving something unchecked takes a written reason, and an item that needs nothing is cheaper than a change nobody saw." Two principles from one conversation; the constitution grows by two. |
| `sharpen-instead` (exists) | Both `null`; `fix-the-class` is sharpened by the waiting option `fail-fast` of `preventive-detection`. The work half has no home. |
| `not-now` (exists) | Both `null`. |

**Answered with:** `preventive-detection` (only `sharpen-instead` needs its `fail-fast`; any other answer leaves it
as answered). First of the thirteen: cards 2, 4, 7 and 10 cite it with `because`. The existing three options gain
the second address as `null`, in the same put.

### Card 2. Which kinds are tracked: `software/ontology/decision/which-kinds-need-proof` (answered; ask again)

**Question** (as written): which kinds need a proof? Merges the draft's N2 (which entries have a line).

| Option | Makes true |
|---|---|
| `every-kind-says-how-it-is-tracked` (new) **pick** | Every kind file states `tracked`: `proof` (case, choice, timeout, rule, interface, workaround, entity with a transition), `place` (quantity, enum, setting, dependency, handler), `carried`, `reason` (pain, goal, capability) or `record` with a reason. Every tracked entry has a built line. Kind lint T1. Sets nothing; the kind files cite it. |
| `proved-and-placed-only` (new) | As above, and carried and reason entries get no line: a change to a step or a capability is seen only as rechecks on what reads it. 59 hand questions for one reworded actor, or none. |
| `entry-carries-it` (in force) | As today: 172 entries can change with no build work. |

Old mechanism's jobs: "a number is proved by the rule that constrains it" stays as a recheck on that rule, and the
number gets its own place; "not step, handler, quantity" becomes carried, place, place; a setting moves from a test
to a place (4 unbuilt entries leave the debt).

**Answered with:** card 1 first; cards 8, 10 and 3 in the same round (they are its consequences).

### Card 3. Done: `software/ontology/decision/done-is-rolled-up` (answered; ask again)

**Question** (as written): is a workflow, capability or goal done when every provable entry under it is built?

| Option | Makes true |
|---|---|
| `computed-over-lines` (new) **pick** | Done when every tracked entry under it has a current line; baseline lines are counted apart ("done, 4 never checked"). |
| `computed` (in force) | Done over proved entries only; a changed step under it does not reopen it. |

**Answered with:** after card 2; it has no meaning without it.

### Card 4. Who writes a line, and what clears work: `software/ontology/decision/built-line-writer` (answered; ask again)

**Question** (as written): who writes a built line? Merges the draft's N7, N10, the line format, and the new
options it had put on `delivery-record`, `empty-input-adds-nothing` and `archive-instead-of-remove`; the decided
lines of those three stay true and they are not asked again.

| Option | Makes true |
|---|---|
| `pairs-or-statement` (new) **pick** | Sections 3.2 and 3.4. A line holds one hash per field, one per input, one receipt per proof. A stamp run clears `changed` only when the entry's own test or place moved with it; `code changed` and `removed` never clear on a green run; a carried or reason entry clears only by a statement. The agent that did the work gives the statement; every statement is listed to the owner in `ogy dropped` and the read-back. Sets nothing. |
| `pairs-or-sealed` (new) | The same, and a statement is accepted only from a second agent or the owner, never from the one that did the work (the owner's note on this decision: maybe a separate agent seals). One more hand-over per statement. |
| `test-run-writes-fingerprint` (in force) | As today: a green rerun clears `changed` and `code changed`; nothing clears `removed`. |

Old mechanism's jobs: writes a line when proofs pass, stays; deletes a line on a red proof, stays; stores `src`
receipts, stays and stops overwriting one that moved alone; "no command writes a line" is given up for `ogy built`,
which is the rejected option `agent-command` narrowed to statements the program checks or lists; `covers` goes
(always empty).

**Answered with:** after cards 1, 2 and 7 (it reads their words); with card 5 (the report is what the run reads).

### Card 5. Other languages: `software/ontology/decision/stamping-across-languages` (answered `skill-now`; ask again)

**Question** (as written): how do builds in other languages get proven for now?

A proposal for the existing option `junit-report`; no new option (the review's dry run showed a duplicate would be
accepted).

| Option | Makes true |
|---|---|
| `junit-report` (exists) **pick** | One ogy command reads a JUnit XML report any runner writes and stamps from it; the pytest plugin only produces the report. Needed now: the clearing rules of card 4 need one writer, and 10 entries of `software/viewing` are built in TypeScript. |
| `plugin-per-runner` (exists) | A plugin per runner; the clearing rules are written three times. |
| `skill-now` (in force) | Only Python products are stamped by a program. |

**Answered with:** card 4. The proposal carries `heard`: the owner's "Python, TypeScript and Rust products must all
be proved". Not checked: whether vitest and nextest ids map to `<path>::<name>`.

### Card 6. The brief opens with the change: `software/cli/decision/work-brief` (answered; ask again)

**Question** (as written): does `ogy work <address>` print the item's whole context?

| Option | Makes true |
|---|---|
| `brief-opens-with-the-change` (new) **pick** | The brief of a `changed`, `code changed`, `removed` or recheck item opens with the lines of section 3.6: what changed, old and new, where it is built and the symbol's text now, what to do, what clears it, what is rechecked after. The context it prints today follows. Every work status names what clears it (lint T7). |
| `work-address` (in force) | A `changed` item prints two hashes. |

**Answered with:** after `product/inspection/decision/task-body` (waiting), which decides what a task's text
carries; the brief is that text. If `task-body` is answered `what-why-how-when`, this option is its "what".

### Card 7. A link is read unless a reason says no: new, `software/ontology/decision/links-read-unless-reasoned`

**Question:** when an entry links to another, does a change to the target reach it unless the kind file says why
not? Merges the draft's N1 and N15.

| Option | Makes true |
|---|---|
| `read-unless-reasoned` **pick** | Every link field of a tracked kind states `input`; `none` carries a reason; a part may read its parent (a row its step, a step its workflow); a reason kind names `followed_by`. Kind lint T2, T3, T4. 21 link fields gain an input, 18 `none` gain a reason. Sets nothing. |
| `always-read` | No opt-out: every link is `content`. `because` and `then` to a step would mark hundreds. |
| `as-today` (`keeps`: the lint rule "a link field of a kind that needs proof states its input") | A link is read only where a proved kind declared it: 93 of 1,554. |

**Answered with:** card 2 (it defines "tracked"); with cards 9 and 11, which say what a read link does.

### Card 8. A value names its place: new, `software/ontology/decision/value-names-its-place`

**Question:** how does a quantity, enum, setting, dependency or handler say where it is built? The draft's N3.
Neighbours to cite in the context: `software/storage/decision/code-constants`, `band-thresholds` (quantities with a
rule that has a proof), the option `rule-and-quantity` of card 2's decision, and the waiting
`product/inspection/decision/task-labelled`, whose option `label-kb` already makes the label an enum (the draft's
N4 is dropped for it).

| Option | Makes true |
|---|---|
| `place-in-proof` **pick** | A `proof` item may be `code:<path>#<symbol>`. Kind lint T5, T6. 26 entries move the item from `src`; 14 need one found. The term `software/shared/term/proof` changes with it (today: "A test, path.py::function, that shows in code what its entry says; not evidence"): the option sets its `says` to cover a place, so the owner's yes covers the word. `product/shared/term/evidence` ("src ...; not proof") stays true. |
| `src-is-the-place` | No new scheme: `src` is the witness. `src` then means both where a sentence came from and where it is built, and a shared `src` symbol clears every entry naming it. |
| `generated-values-file` | ogy writes the values to a file the code reads. Value drift becomes impossible; ogy prescribes a piece of each product's structure. |
| `as-today` (`keeps`: card 2's decision in force) | A value is checked only through a rule that constrains it: 5 of 13 quantities. |

**Answered with:** card 2. If an answered decision owns the term `proof`, the term change is a new option there
instead (not checked: I did not find which decision set it). The review also named terms for the built record and
for work left; I found neither with `ogy find`, and cards 4 and 9 change what both words cover, so whoever writes
the cards checks `ogy glossary` for them first.

### Card 9. What readers owe, and how far a change travels: new, `software/ontology/decision/readers-are-rechecked`

**Question:** when an entry changes, what do the entries that read it owe, and how far does it travel? Merges the
draft's N5 and N6 and the `ogy impact` question. `product/inspection/decision/work-classes` (two classes) stays
true: a recheck is build work with a status of its own, not a third class.

| Option | Makes true |
|---|---|
| `recheck-nearest-readers` **pick** | The changed entry has the one hand item. Its nearest tracked readers get a recheck, cleared by a green run once the origin is cleared; travel stops there. `ogy impact` and the brief print the same marked set first, the closure below it as "not marked". A reader with no line gets nothing new. |
| `hand-item-each` | Every reader needs its own evidence. Closes the copied-value miss of section 7; about three times the hand items (59 for the actor `agent`). |
| `transitive` | As the build hash does today through `content`: 184 pairs beyond one hop, 167 from `agent`. |
| `not-marked` | Only the changed entry is work. |

**Answered with:** card 7 (which links are read); card 13 (whether a recheck is a task).

### Card 10. First lines: new, `software/ontology/decision/first-lines-are-baseline`

**Question:** how do the 224 entries that get a line without a run start? The draft's N9.

| Option | Makes true |
|---|---|
| `baseline-listed` **pick** | They are written `how: baseline`, counted in `ogy status` and in card 3's roll-up, and lose the word at their first real change. Listed, so not smoothed over. |
| `all-unbuilt` | The strict reading of card 1: 224 hand items now, each a statement that nothing changed. |
| `on-next-change` | No line until an entry changes: the first change to each is `unbuilt`, with no old value to print. |

**Answered with:** after card 1 (it is judged against that principle) and card 2.

### Card 11. A claim to satisfy a rule: new, `software/ontology/decision/satisfier-reaches-its-rule`

**Question:** when an entry starts or stops naming a rule with `satisfies`, who must look? The draft's N13, and
the review's failed walk 3.

| Option | Makes true |
|---|---|
| `holder-changed-rule-rechecked` **pick** | `satisfies` is in the holder's built line (still outside what the owner agrees to): a retarget is a hand item on the holder, "now claims rule X". The rule reads the addresses of its satisfiers: a recheck on the old and the new rule. At most 5 satisfiers on one rule today. |
| `rule-rechecked-only` | Only the recheck: a green rerun clears it and nobody reads the new claim. |
| `as-today` (`keeps`: `rule.input_from`, a dependency's pin) | A handler, step or workflow that newly names a rule makes nothing. |

**Answered with:** cards 7 and 9.

### Card 12. A chosen option edited with no answer: new, `software/writes/decision/set-edited-with-no-answer`

**Question:** a chosen option's `sets`, the entry it set and its `decided` line can be edited together with no new
answer, and put and `check --base` accept it (the review ran it). Is that refused? The draft's N14, reworded: the
single-field edits are refused already (`not-in-force`, `outdated-decided`). Neighbours:
`later-answer-changes-an-earlier-set`, `answer-that-removes-used-entries`.

| Option | Makes true |
|---|---|
| `refused` **pick** | What an answer in force set changes only by a new answer or a re-ask: `check --base` refuses a chosen option whose `sets` differs from the base with no newer answer. Sets a rule; the put must link it or give it a proof in the same call, and its test does not exist yet (not checked which the put accepts). |
| `as-today` (`keeps`: the checks `not-in-force`, `outdated-decided`) | The three edited together pass; the owner's answer then covers words he did not see. |

**Answered with:** nothing; independent of the rest.

### Card 13. Does a recheck become a task: new, `product/inspection/decision/recheck-is-a-task`

**Question:** the tracker sync makes one task per work address (`tracker.py`). Does a recheck become a task? The
card the draft missed. Neighbours: `task-and-work-disagree` (waiting), `task-identity`, `text-rows-grouped` (one
task per check, the same grouping idea).

| Option | Makes true |
|---|---|
| `inside-its-origin` **pick** | A task per hand item only, keyed by what changed: the entry, the symbol (`code:<path>#<symbol>`) or the removal. Rechecks are lines of their origin's task ("after it: 59 rechecks, 11 run a test") and of `ogy work`. A recheck that goes red deletes its line, and that `unbuilt` entry is a task. |
| `task-each` | 59 tasks for one reworded actor, each closing by itself on the next green run. |
| `not-shown` | Rechecks appear nowhere; a held-back reader is invisible until it is red. |

**Answered with:** card 9; `task-and-work-disagree` and `task-body` in the same round (they decide what a task is).
And a new option on the answered `product/inspection/decision/task-identity`, which owns the rule
`tracker-task-identity`: that rule says a task's key is "an entry's address, or `check:<status>`". A removal fits
(the removed address). A code symbol does not, so the pick needs the key widened there to
`code:<path>#<symbol>`; this card cannot set that rule itself. Without it, `code changed` stays one task per entry
(9 for `cli.py#_reads`).

### Order

1. Card 1, with `preventive-detection`.
2. Cards 2, 8, 10, 3.
3. Cards 7, 9, 11, 13 (13 with the tracker cards).
4. Cards 4, 5.
5. Card 6 after `task-body`. Card 12 any time.

### Dropped from the draft, and why

| Draft card | Where it went |
|---|---|
| N4 text value | `task-labelled`, option `label-kb`, already proposes the enum. |
| N7, N10, `delivery-record`, `empty-input-adds-nothing`, `archive-instead-of-remove` | Card 4. |
| N8 | Card 6. |
| N2; N15; N6 | Card 2; card 7; card 9. |
| N11 kind-lint rules | Each rule belongs to its card: T1 card 2; T2, T3, T4 card 7; T5, T6 card 8; T7 card 6; T8 exists. |
| N12 | Card 1. |
| `new-field-declared-and-linted` | Waiting on main, unchanged. |

---

## 7. What I could not check

**The one miss the design still allows.** A reader whose code holds its own copy of a value (a second `7` beside
`MAX_CARDS`) passes its recheck green with no hands, as long as its tests do not exercise the number. The value's
own item prints its readers so the person changing it can look, and that is all. Closing it needs either
`hand-item-each` on card 9 (every reader needs evidence: about three times the hand items) or the generated values
file of card 8, where code has nowhere to keep a copy. This is the owner's "missed change" class, so the choice
between cheap rechecks and that residue is his.

- **What the clearing rules still let through.** (a) A pair that does not match: the entry goes to 9 and the
  symbol to 70; both moved, the run is green, the line is written. The item prints both so a reader can see it;
  no program compares them. (b) A code edit made before the entry changed counts as the pair's code half: receipts
  are compared with the last line, not ordered in time. (c) A test edited to assert less, under the same id, is a
  recheck and clears green. (d) A duplicate test added and the old one dropped in a later run reads as "a proof
  added". (e) Every statement is a mind's word, `--via` included (it checks that a test moved, not why); listing them is the only guard, unless card
  4 is answered `pairs-or-sealed`.
- **JUnit ids.** Whether vitest and cargo nextest report ids that map to `<path>::<name>` without a table per
  repository. Not run.
- **Symbol readers for TypeScript and Rust.** Assumed from "shelf packages get Rust mirrors"; I did not open shelf.
- **`sets` edited after an answer** (card 12): the review ran it; I did not.
- **Timeout, workaround, `schedule`, `event`, answers**: no mutation rows; the table rows are from the kind files.
- **A field set from unset, an entry added, an entry removed**: not mutated. The fingerprint leaves an unset field
  out, so setting one is a change for a proved entry; I did not measure reach for the rest.
- **Parent reads.** `^` exists in `requires` paths; I did not run it as an input.
- **The lint rules** were walked over the kind files by hand, not run.
- **The cost figures are entry level.** `cost.py` treats every non-why link as read whole and stops at the first
  proved or placed entry. Field picks will lower them; a `carried` chain I did not model could raise one.
- **Settings.** 3 of 4 name the tuple `KEYS`, not a symbol of their own: an edit to any setting name there touches
  all three receipts. Coarse, in the accepted direction.
- **The place of a dependency's pin.** I assumed a manifest line can be named with the `code:` scheme or a file
  hash; 3 of 7 dependencies have no `pin` at all.
- **Whether evidence "touched" is strong enough.** Editing an unrelated line of the same test function counts as
  touched. It closes "a rerun clears it"; it does not prove the edit was the right one. Nothing short of a reader
  with judgement does, which is why the item text carries the old and new value.
