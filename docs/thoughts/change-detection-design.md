# How a knowledge base change becomes work

Fable, 2026-12-03. Read only: nothing was written to the repository. Measured on local `main` at `15c1fd65`
(2,369 entries, 31 kinds, 104 declared fields). Scripts: `reach.py` (earlier round, rerun today, output in
`reach-out2.txt`), `stats2.py` and `cost.py` (new), all in this folder.

**The answer in five lines.**

1. Today a change is noticed only where a kind opted in. 172 of the 422 entries that describe the product (everything
   outside decisions, principles, terms and areas) can change in every field and make no build work.
2. Root cause: detection is a property a field must ask for. The design turns it round: every entry that describes
   the product has a line in the built record, every field is in it, and leaving a field or a link out needs a
   written reason that the kind lint checks.
3. One change makes exactly one item that needs hands, on the entry that changed, naming the field, the old and new
   value, where it is built and what clears it. What reads the changed entry gets a recheck item that a green run
   clears by itself. This answers the owner's hashing worry: a changed value marks its dependents, and only the
   value needs a person.
4. A green rerun no longer clears "changed". Clearing needs evidence: the code or the test under the entry was
   touched after the change, or an agent states "nothing to change" in words the owner is shown.
5. No new kind. One new line per kind file (`tracked`), a reason on every opt-out, one more scheme in `proof`
   (a place in code), a richer built line, two commands (`ogy stamp --report`, `ogy built`). Cost: one hand item per change, a median of one recheck
   beside it.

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
| `src` | K: it names the symbol or document section the sentence was read from. The reverse direction: the code moved under the entry. | A receipt per `src` item is stored in the built line, so `code changed since captured` fires only for an entry that has a line. 33 lines hold receipts. 95 entries with a `code:` src have no line (capability 15, workflow 15, interface 19, rule 9, handler 8, quantity 6, dependency 6, entity 5, setting 4, goal 4, actor 2, enum 2): a code change under them is invisible. | Every tracked entry has a line, so every `src` receipt is stored. Unchanged otherwise. |
| `because` | N: a reason justifies; the entry's own fields say what is built. | `input: none`. A decision changed by a later one (`changes`) makes `cites a changed decision` on its citers. A reworded pain or principle makes only `agreed` lapse on itself. [decision 131/131, rule 13/13, goal 12/12 make no build work] | Stays `none`, with its reason written. A changed pain or goal makes its own item (section 3.3); a decision answered again reaches code through `sets` and `answered since built`, as today. |
| `proof` | K: which tests show it built. | The set of ids is in the build hash of a proved kind: adding or removing an id makes `changed` [rule 42/0, interface 6/0]. The test's body is not read: a proof edited to assert nothing leaves the entry built. A proof is checked for existing, not for passing, until a stamp run. | The line stores a receipt per proof (the hash of the test's symbol). A changed test makes `proof changed`, a recheck. For a value kind a proof item may name a place in code (section 3.2). |
| `agreed` | N. | Note. Holds the fingerprint the owner said yes to; a meaning change makes "changed since agreed". No build work, and building does not wait for it (a proposal's additions are built until answered). | Unchanged. It is the owner's channel, not the code's. |
| removal (`ogy remove`, the item in `removed.yml`) | C: what was built for the entry must go. | `removed` work exists only when the entry had a built line, so only for a proved entry that was stamped. Removing a quantity, a handler, a step, an end, or any of the 132 proved entries never stamped makes no build work. I found no caller that deletes the line of a removed entry: `built.unstamp` is called only for a failed proof (`stamping.py:126`) and in tests, so a `removed` item, once listed, has no command that clears it. | Every tracked entry has a line, so every removal is listed. The item names what the line held (places, proofs) and clears when those are gone or changed, or by a statement (section 3.5). |
| move (`ogy move`) | N: an address is not in the code unless a proof or a citation names it. | The line follows the entry and a current line stays current (`relocate.py`). A proof that names the old address in its body is not found: 14 of 101 proof items name their entry's address in the test body, 17 more in the file. | Unchanged, plus: the move prints the code files that hold the old address as text (the `cites` list of `ogy.yml` already scans them). |

### 1.2 Why: pain, goal, capability (52 entries, all dark today)

| Kind.field | Effect | Today | Should |
|---|---|---|---|
| `pain.says` | N in code; the goals citing it must be re-read. | `agreed` lapses. No other work. [16/16] | Class `reason`. Own item on the pain, knowledge-base work: "re-read what cites it", listing the goals and decisions. Cleared when one of them changed after it, or by a statement. |
| `goal.says` | N in code directly; K for the capabilities realizing it. | `agreed`. [12/12] | Own item, listing the capabilities that realize it. |
| `goal.for` -> actor | N. | Nothing. [9/9] | Own item (it is the goal's own field). The actor behind it is not read: declared `none`, reason "who benefits changes no behaviour; the steps name who acts". |
| `capability.says` | K, often C: this sentence carries build facts nothing else holds (example: `product/inspection/capability/work-as-tracker-items` names the shelf package and the adapter shape). | `agreed`; `code changed` only for the ones with a line (none: 15 have a `code:` src and no line). [24/24] | Own item, listing the workflows that realize it, their rows and proofs. |
| `capability.realizes` -> goal | N. | `requires`: `unrealized` when unset, `no-capability` on the goal. A relink makes nothing. [24/24] | Own item. |

### 1.3 Data: actor, entity, attribute, state, transition, enum, quantity, rule

| Kind.field | Effect | Today | Should |
|---|---|---|---|
| `actor.says`, `actor.nature` | K: `nature: program` switches on the no-answer-path and handler requirements of every row that tells it. | `agreed`. `nature` is read by `requires` on rows, so a change can make `unhandled` or `no-answer-path`; a change that keeps the requirements met makes nothing. [4/4, 4/4] | Own item; rows that tell it and interfaces that allow it are rechecked. An actor is the widest entry: up to 59 rechecks for `owner`. |
| `entity.says` | K. | Proved only while it has a transition (2 of 6): `changed` [2/0]. Without one: build work only where a rule `constrains` it or an interface `shows` it [4/2]. | Own item for every entity. |
| `attribute.says/type/of/many/max/optional/derived` | C: the stored shape of the data. | No line of its own. Reaches the entity's hash only when the entity has a transition, and a rule or interface that reads it with `content`. `of` and `optional` never reach anything [2/2, 2/2]; `type` 13/4, `says` 9/6. `requires`: `unwritten`, `unread`. 6 attributes are dark. | Own item; the entity, the rules constraining it, the interfaces showing it and the rows whose `when` or effect names it are rechecked. `max` -> quantity and `of` -> enum/entity are inputs (`content`). |
| `state.says` | K. | Reaches the entity (proved because a state implies transitions) [5/0]. | Own item; entity and rows that move into or out of it rechecked. |
| `transition.from/to` | C: an allowed move. | Reaches the entity [3/0]. `requires`: `unused` when no effect fires it. | Own item; the rows whose effect fires it rechecked. |
| `enum.says`, `enum.members` | C for `members`: every place the code switches on them. | No proof. Build work only through a rule that `constrains` it or an attribute `of` it on a proved path: 3 of 5 enums [5/2]. `product/mcp/enum/exit-codes` is read by a case's `when` (`input: none`): a new exit code makes no work. `requires`: `unused`. | Tracked by place: its proof names where the members live in code (2 of 5 have such a `src` today). Own item; readers rechecked. |
| `quantity.says/is/unit` | C for `is` and `unit`. | No proof ("a number is proved by the rule that constrains it"). Work only when a rule `constrains` it, a timeout names it in `after`, or an attribute's `max` sits on a proved path: 5 of 13 [13/8]. Silent today: `cards-per-round`, `cards-per-page`, `rounds-kept`, `history-limit`, `near-addresses`, `service-idle-stop`, `runs-per-arm`, `runs-per-arm-per-group`. `requires`: `unused` (7 of the 8 are also linked by nothing). | Tracked by place: its proof names the symbol that holds it (6 of 13 name it in `src` today, and in all 5 I opened the symbol holds exactly `is`: `KEEP = 10`, `LIMIT = 100`, `MOST = 3`, `MAX_CARDS = 7`, `PAGE = 12`). Own item; readers rechecked. |
| `rule.says` | K: the statement the proof is meant to check. | `changed` [102/0]. Cleared by a green rerun of the same tests, no code touched. | Own item, cleared only with evidence. |
| `rule.constrains` | K. | `content` input [28/0]. | Unchanged; the item names which constrained entry changed. |
| who `satisfies` a rule (reverse) | K: a new satisfier is a new claim the proof must cover. | Only a dependency's `pin` reaches the rule (`input_from`). A handler, step or workflow that newly names the rule makes nothing. | The rule reads the addresses of its satisfiers: a new or dropped satisfier is a recheck on the rule. |

### 1.4 Flows: workflow, step, end, case, choice, timeout, effect, interface, input

| Kind.field | Effect | Today | Should |
|---|---|---|---|
| `workflow.says` | K. | `agreed`. [19/19] | Own item; its rows rechecked. |
| `workflow.start/schedule/event/details/realizes` | C for `start`, `schedule`, `event` (what starts it); N for `realizes`. | Undeclared, and the kind has no proof, so nothing [start 19/19, details 2/2, realizes 16/16]. `schedule` and `event` have no entry in this knowledge base (*unmeasured*); flow checks read them. | Own item. `schedule` -> quantity is an input (`is`, `unit`). `realizes` declared `none`: "which capability it belongs to changes no behaviour". |
| `workflow.satisfies`, `step.satisfies`, `handler.satisfies`, `dependency.satisfies` | K. | A note with `input: none` [3/3, -, 10/10, 1/1]. | Stays out of the holder's own hash (so the owner is not asked again), and reaches the rule as above. |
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

One line per tracked entry (422 today), in `built/` as now. The first line is a real entry with made-up hashes;
the second shows the shape of a row's line, with placeholders:

```yaml
software/storage/quantity/rounds-kept: {own: {says: 3f1a, is: 9c0e, unit: 77b2}, inputs: {}, proofs: {"code:src/ogy/rounds.py#KEEP": 5d21}, sourced: {}, how: run}
<a case>: {own: {order: 11aa, then: 0b3c, when: 6e6e}, inputs: {"when <a quantity>": a1f0}, proofs: {"<path>::<test>": 44d9}, sourced: {}, how: run}
```

- `own`: one hash per field that is set and is not a note. This is what lets an item name the field.
- `inputs`: one hash per declared input that reads something, keyed by field and target. A changed value changes
  one key in each reader, so the item names it. A new input in a kind file is a new key that old lines lack: that
  is "never recorded", not "changed" (G10), and `ogy migrate` writes it and lists it.
- `proofs`: one receipt per proof item. A proof item is a test id, as today, or for a `place` kind a place in code,
  `code:<path>#<symbol>`, the scheme `src` already uses. This is the owner's "a proof for a value could be a path
  to the symbol that stores it". The receipt is the hash of the symbol's text, or of the whole file where the
  repository has no symbol reader for that suffix.
- `sourced`: as today.
- `how`: `run` (a test report), `stated` (with `did`, `where`, `at`), `baseline` (written at adoption, never
  checked) or `migrated`.
- Gone: `covers`. Every run writes it empty today (`stamping.py`: `built.Line(hash, (), receipts)`); only a move
  carries an old value along. It has no job to hand over.

### 3.3 What makes work

Computed from the line and the snapshot, nothing else:

| Item | When | Needs |
|---|---|---|
| `unbuilt` | A `proof` or `place` entry with no line, or with no proof item. | Hands. |
| `changed` | A key of `own` differs, appeared or went. | Hands: exactly one such item per changed entry. |
| `recheck` | A key of `inputs` differs, appeared or went; or a proof receipt differs. | A green run after the origin is cleared. No hands. |
| `code changed` | A `sourced` receipt differs. | Hands, as today. |
| `removed` | A line with no entry. | Hands. |
| the `requires` statuses, the decision channels, the text checks | As today. | As today. |

"What builds it" is computed for every class:

- `proof`, `place`: the entry's own proof items.
- `carried`: its nearest `proof` and `place` readers along the declared inputs, and their proof items. The lint
  guarantees the path exists for the kind (section 4); a carried entry with no such reader is `unbuilt` with the
  note "nothing built reads it".
- `reason`: the entries that follow from it (`followed_by`). Its `changed` item is knowledge-base work, not build
  work: "re-read what follows", with the list. Its line stores the fingerprint of each follower.

### 3.4 What clears work, and with what evidence

A line is written by one command, `ogy stamp --report <file>`, from a test report (section 3.7). For each entry it
writes the line only when all of these hold:

1. **Green.** Every test in `proof` is green in the report; every place in `proof` resolves to a symbol that
   exists.
2. **Evidence, if its own fields moved** (a key of `own` differs). One of:
   - **touched**: a receipt of what builds it differs from the old line, or a proof item was added. For a `proof`
     or `place` entry that is its own `proofs` and `sourced`; for a `carried` entry, those of an entry that builds
     it; for a `reason` entry, the fingerprint of a follower. The test, the code or the follower was edited after
     the change.
   - **stated**: `ogy built <address> --seen <fingerprint> --did "<one line: what was changed, or why nothing>" --where <session>`
     was given for exactly this fingerprint. The line records it (`how: stated`).
3. **Origin first, if an input moved** (a key of `inputs` differs). The entry behind that key is not `changed`:
   it has no line that differs, or it met 1 and 2 in this same run. A dependent is never cleared before its origin,
   so a green run from before the code change cannot clear it.

The line is written whole, in one pass over the run: first each entry is judged on 1 and 2, then on 3 against that
result. Two changed entries that read each other each meet 1 and 2 and are written together; neither waits. Rule 3
looks only at the key that moved, so the existing debt does not spread: an entry that reads one of the 132 unbuilt
entries is held back only if that entry changed, and an origin with no line at all holds nobody back (it stays
`unbuilt` on its own).

A `recheck` needs only 1 and 3. That is the answer to "a lot of stuff would be marked, but we need to change a
single value": the value's item needs a person; its readers clear themselves in the same run once the value is
done.

A statement is an agent's judgement that nothing in code needed to change. It is the one place a mind, not a
program, clears work, so it is shown: `ogy dropped` lists every line with `how: stated` since the base, and the
session read-back counts them next to the answers ("cleared by statement: N"). A statement clears `changed` and
`removed`, of any class; never `unbuilt`, never a `recheck`.

What I do not propose: comparing the literal in code with `is`. In this repository it would fail on a correct
build (`0.2` for `20 percent`, section 2 G9), and it needs a parser per language. "The symbol was edited after the
entry changed" is the same evidence for a number, a list of members and a pin, and needs only a hash.

### 3.5 Removal, moves, kind changes, adoption

- **Removal.** The line stays when the entry goes, so every removal of a tracked entry is an item. It prints the
  `why` from `removed.yml` and what the line held: "delete what was built for it: `code:src/ogy/rounds.py#KEEP`;
  proofs `tests/...`". It clears when every place and test the line names is gone or its receipt differs, or by a
  statement. The readers of the removed entry are rechecked (their input key went). A removal a proposal asks for
  still waits for the answer (decision `removal-waits-for-the-answer`).
- **Move.** As today: the line follows, keys in `inputs` are renamed in the same write, a current line stays
  current. Nothing is cleared that was not clear.
- **Kind change.** `ogy migrate` renames keys of `own` and `inputs`, writes a newly declared input as `migrated`
  and prints the count. A dropped field that held a value goes back to the owner, as today.
- **Adoption.** 366 entries get their first line. Writing them as built is a clear with no evidence, so they are
  written `how: baseline` and counted in `ogy status` ("366 never checked against code"). The first real change to
  one replaces the word. Marking all 366 `unbuilt` instead would be 366 hand items for no change; not marking them
  would hide that nobody checked.

### 3.6 What the work item says

Printed by rule from the line, the snapshot and Git; no free text. The owner's own case, once the label is an
entry (an enum of one member, card N4). The enum, the decision, the commit and the `constrains` link below do not
exist yet: this is what the item would read, not output. `LABEL` in `tools/ogy_beads.py` and the test are real.

```
changed  product/inspection/enum/task-labels                       (1 hand item, 1 recheck)
  what changed   members: [ogy-work] -> [kb]      since 4e1c9a2 (2026-12-01), decided by product/inspection/decision/task-label
  built at       code:tools/ogy_beads.py#LABEL    unchanged since built
  do             change it there; then `just stamp`
  nothing to do? `ogy built product/inspection/enum/task-labels --seen 8a41c2 --did "<why>"`
  clears when    #LABEL was edited and its tests are green, or the statement is given
  after it       recheck product/inspection/rule/tracker-task-identity (constrains)
```

The interface `beads-runner`, which satisfies that rule, is not marked: the rule's own fields did not change, and
travel stops at the first tracked reader.

and one of its readers:

```
recheck  product/inspection/rule/tracker-task-identity
  what changed   input `constrains product/inspection/enum/task-labels`: members [ogy-work] -> [kb]
  do             nothing by hand: `just stamp` clears it once the enum above is built
  if red         tests/test_ogy_beads.py::test_apply_creates_with_the_label_then_writes_the_address_and_fingerprint
```

Second case, real and silent today: `product/review/quantity/cards-per-round` from 7 to 9. Today it makes nothing.
Under the design it makes one `changed` on the quantity (built at `code:src/ogy/status.py#MAX_CARDS`, which holds
`7`). Its only reader is the attribute `cards` of the entity `review-round` (`max`); both are carried, so the
recheck lands on the six tracked entries that read that entity: the interface `product/review/interface/review`,
three rules of `product/review`, one choice and one case. Six is the entry-level upper bound; if `shows` and
`constrains` pick the attributes they read, it is fewer. Third case: a new member of `product/mcp/enum/exit-codes`
makes one `changed` on the enum and one `recheck` on the case `.../call-a-tool/step/run/case/error`, whose `when`
reads it.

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
`put` runs when a rule or option declares a new field (the open decision `new-field-declared-and-linted` is where
this lands).

| # | Rule | Refusal text | Principle |
|---|---|---|---|
| T1 | Every kind states `tracked`: `proof`, `place`, `carried`, `reason` or `record` with a reason. | "`<kind>`: says nothing about how a change to it is noticed" | new (below); `fix-the-class` |
| T2 | Every link field of a tracked kind states its `input`; `none` gives a reason. | "`<kind>.<field>`: a link nobody reads needs a reason (`input: {none: ...}`)" | new; `intuitive-for-ai` (no hidden convention) |
| T3 | A field left out of the hash (`note`) on a tracked kind gives a reason. | "`<kind>.<field>`: left out of the hash with no reason" | `rigid-where-checked` |
| T4 | Every field of a `carried` kind is reached by an input of a `proof` or `place` kind, by a path the lint walks through links, parts and parent reads. A `reason` kind names `followed_by`. | "`step.says`: no built kind reads it; a change would be noticed by nothing" | `deterministic-first` |
| T5 | A `place` kind names the field its place holds; an entry without a place is `unbuilt`. | "`quantity`: `tracked: place` names no field" | `one-owner-per-fact` |
| T6 | A number or a closed list a builder must copy is a `place` entry, never text. (The text checks enforce it on entries; the lint refuses a `number` or `texts` field of its own on a `carried` or `reason` kind. Common fields and `record` kinds are outside it.) | "`<kind>.<field>`: a value on a kind with no witness" | `one-owner-per-fact`, `rigid-where-checked` |
| T7 | Every work status names what clears it. A `requires` with `work: true` and every built-record status carries `do:` and `clears:`. | "`<status>`: work with no way to finish it" | new; `made-for-minds` |
| T8 | No kind file names a language, a runner or a file suffix; readers are declared in `ogy.yml`. | (exists as the principle) | `technology-agnostic` |

**The rules run against today's 31 kind files, by hand** (no lint code was written):

- T1: all 31 fail, by design; that is the 31 lines of section 5.
- T2: 21 link fields with no `input` and 18 `none` with no reason fail; section 5 again.
- T3: 16 notes need a reason. `satisfies` passes: it is a note that states its input.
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
error first, fail fast". One sentence carries both:

> `nothing-passes-silently`: Whatever ogy cannot show to be in order is an error or a work item that names what
> changed and what to do; leaving something unchecked takes a written reason, and an item that turns out to need
> nothing is cheaper than a change nobody saw.
> why: A default of silence makes forgetting look like a decision.

It pulls against `earned-on-a-real-case` (a reason on every opt-out is ceremony until it catches something). The
sharper sentence for that one: "nothing is added on the chance it is wanted; a declaration that says who notices a
change is not such an addition".

---

## 5. Cost

**Per change** (`cost.py`, entry level, so an upper bound: field picks such as `then` reading only `result` lower
it).

- Hand items: exactly 1 per changed entry. Today: 1 for a proved entry, 0 for the 172 dark ones.
- Rechecks beside it, over the 370 tracked entries outside the `reason` class (which makes none): median 1, mean 2.9, 121 entries have
  none, 264 have three or fewer. Largest: the actor `owner` 59, an entity 21. Without the four actors the mean is
  2.7.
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
| Notes that gain a reason | 16 | by hand |
| New input declarations beyond those | 2 parent reads (row reads step, step reads workflow), 3 `followed_by` | by hand |
| Entries that gain a line | 366 (56 exist; 422 tracked) | `ogy migrate`, as `baseline`, listed |
| Entries that gain a place in `proof` | 40: quantity 13, enum 5, setting 4, dependency 7, handler 11. For 26 it is the `code:` item `src` already names (quantity 6, enum 2, setting 4, dependency 6, handler 8). 14 need one found: quantity 7, enum 3, dependency 1, handler 3. | an agent; 10 of the 14 are in `software/viewing`, built in TypeScript under `ui/src` (checked for the four band quantities), and wait for `.ts` in `ogy.yml` |
| Entries that gain a test proof | 0 | - |
| Existing debt, unchanged by this design | 132 proved entries with no line (133 with no proof item) | as today; 4 settings leave it by becoming `place` |

Code: the line format, per-field and per-input hashes, the `stamp --report` command, `ogy built`, the item text,
eight lint rules. The build hash of `snapshot.py` and the `--ogy-stamp` plugin are replaced; their jobs are listed
on the cards below.

---

## 6. Cards

Nothing was written. Each line: the question, the options, my pick.

**Existing decisions to ask again with a new option**

| Decision | New option | Old mechanism's jobs and where they go |
|---|---|---|
| `software/ontology/decision/built-line-writer` (answered `test-run-writes-fingerprint`) | `report-and-evidence`: one command writes lines from a test report; a `changed` line needs touched code or a statement (`ogy built --did`). **Pick this.** | Writes a line when proofs pass: stays. Deletes a line on a red proof: stays. "No command writes a line": given up for the statement, which is listed to the owner. Stores src receipts: stays, for every tracked entry. |
| `software/ontology/decision/which-kinds-need-proof` (answered `behaviour`, then `entry-carries-it`) | `every-kind-says-how-it-is-tracked`: `proof` for the behaviour kinds as now less setting; `place` for quantity, enum, setting, dependency, handler; `carried` for the rest; `record` with a reason. **Pick this.** | "A number is proved by the rule that constrains it": stays as a recheck on the rule; the number also gets its own place. "Not step, handler, quantity": step stays without a proof; handler and quantity get a place, not a test. |
| `software/ontology/decision/empty-input-adds-nothing` (answered `nothing`) | `one-hash-per-input`: each input is stored under its own key; a key the line lacks is written by migrate and listed. **Pick this.** | Keeps a new link field from staling a kind: done by the missing key. Keeps reordering from moving a hash: keys are named. |
| `software/ontology/decision/stamping-across-languages` (answered `skill-now`) | `report-now`: the JUnit report is read now; the pytest plugin only produces it. **Pick this**, because evidence-based clearing needs one deterministic writer. | The `ogy-build` skill keeps saying how to build; it stops being the only path for non-Python products. |
| `software/ontology/decision/delivery-record` (answered: a built entry stores nothing new) | `line-holds-its-evidence`: the line holds per-field hashes, proof receipts and how it was written. **Pick this.** | Commit, date and author stay computed from Git. |
| `software/ontology/decision/done-is-rolled-up` (answered `computed`) | `computed-over-lines`: done when every tracked entry under it has a current line, baselines shown apart. **Pick this.** | Same roll-up, wider base. |
| `software/writes/decision/new-field-declared-and-linted` (open) | Add to `declared-and-linted`: the trial runs T1 to T7 on the declared field. **Pick `declared-and-linted`.** | - |
| `software/cli/decision/work-brief` (answered `work-address`) | `brief-opens-with-the-change`: the brief of a `changed` or `recheck` item opens with the field, old and new value, where it is built, what to do and what clears it (section 3.6). **Pick this.** This is card N8's home, not a new decision. | The context the brief prints today stays below those lines. |
| `software/ontology/decision/archive-instead-of-remove` (answered `not-now`: "its removal is build work") | `removal-clears-when-gone`: the removal item clears when what the line named is gone, or by a statement. **Pick this.** Today the item exists only for a stamped entry and no writer of built lines deletes the line of a removed entry: `stamping.py` writes and deletes lines of live entries, `relocate.py` moves them, `migrate.py:86` deletes the line of a live entry that needs no proof. | The `why` printed beside the item stays. |
| `software/storage/decision/code-constants` (answered `knobs-only`: four code constants were cut from the knowledge base) | Not a re-ask; a neighbour to cite. With a place in `proof` a constant in the knowledge base costs one line and is checked, so the reason for cutting them is weaker. Ask again only if the owner wants them back. | - |

**New decisions**

| # | Question | Options | Pick |
|---|---|---|---|
| N1 | Is a link read unless a reason says no? | `read-unless-reasoned` / `as-today` (read only when declared) / `always-read` (no opt-out) | `read-unless-reasoned` |
| N2 | Which entries have a built line? | `every-tracked-entry` (422) / `proved-and-placed` (224) / `as-today` (188) | `every-tracked-entry`: it is what puts the one hand item on the entry that changed |
| N3 | Where does a value say where it is built? | `place-in-proof` (a `code:` item in `proof`) / `src-is-the-place` / `new-field` / `generated-values-file` (ogy writes the values, code reads them) / `test-reads-the-kb` | `place-in-proof`. `generated-values-file` is the only option that makes value drift impossible, and it prescribes the product's structure; worth its own card when a second product wants it. |
| N4 | Where does a decided text value live (the label `kb`)? | `one-member-enum` / `quantity-takes-text` / `new-kind` | `one-member-enum`: no kind change |
| N5 | What do the readers of a changed entry owe? | `recheck-after-origin` (a green run after the origin clears) / `hand-item-each` / `not-marked` | `recheck-after-origin` |
| N6 | How far does a change travel? | `nearest-tracked-readers` / `transitive` / `one-link` | `nearest-tracked-readers` |
| N7 | (moved: a new option of `archive-instead-of-remove`, above) | | |
| N8 | (moved: a new option of `work-brief`, above) | | |
| N9 | How do entries with no line start? | `baseline-listed` / `all-unbuilt` (366 hand items) / `on-next-change` (silent) | `baseline-listed` |
| N10 | Who may state "nothing to change", and where is it shown? | `agent-listed` (in `ogy dropped` and the read-back) / `owner-only` / `nobody` (always touch code) | `agent-listed` |
| N11 | Are T1 to T8 kind-lint rules? | `all-at-lint` / `documented-only` | `all-at-lint` |
| N12 | Does the constitution gain `nothing-passes-silently`? | `add` / `replace fix-the-class` with it (the new sentence would have to carry "fixed for its whole class" too) / `sharpen fix-the-class` to cover unchecked changes / `sharpen deterministic-first` / `null` | `add`; with it, the sharper sentence for `earned-on-a-real-case` in section 4. `product/removal/decision/why-nothing-silently-dropped` (removed) asked the same of removals only; cite it in the context. |
| N13 | Does a satisfier reach its rule? | `rule-reads-satisfiers` / `as-today` (only a dependency's pin) | `rule-reads-satisfiers` |
| N14 | May `sets` of a chosen option differ from the entries it wrote? Neighbours: `software/ontology/decision/later-answer-changes-an-earlier-set` (a later answer re-asks the earlier decision) and `software/writes/decision/answer-that-removes-used-entries` (links to a nulled entry are work) cover a new answer; neither covers an edit to `sets` with no new answer. | `refused-at-put` / `as-today` | `refused-at-put`, after the case is run (not checked) |
| N15 | May a part read its parent, and does a reason name what follows from it? | `parent-read-and-followed-by` / `links-only` (then `step.says` and the workflow fields stay unread) | `parent-read-and-followed-by` |

Order: N12 first (it is what the rest cite), then N1, N2 and `which-kinds-need-proof` together, then the rest.

---

## 7. What I could not check

**The one miss the design still allows.** A reader whose code holds its own copy of a value (a second `7` beside
`MAX_CARDS`) passes its recheck green with no hands, as long as its tests do not exercise the number. The value's
own item prints its readers so the person changing it can look, and that is all. Closing it needs either
`hand-item-each` on card N5 (every reader needs evidence: about three times the hand items) or the generated values
file of card N3, where code has nowhere to keep a copy. This is the owner's "missed change" class, so the choice
between cheap rechecks and that residue is his.

- **JUnit ids.** Whether vitest and cargo nextest report ids that map to `<path>::<name>` without a table per
  repository. Not run.
- **Symbol readers for TypeScript and Rust.** Assumed from "shelf packages get Rust mirrors"; I did not open shelf.
- **`sets` edited after an answer** (card N14): read from the code, not run.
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
- **The tracker.** How a `recheck` item should appear in the task tracker (one task per origin with its rechecks
  inside, or none at all) is left to the tracker cards.
