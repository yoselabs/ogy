# ogy from zero: a clean-room design

A proposal; the owner decides. Steps 1 and 2 were written before the current ontology was opened. Parts are judged by which job needs them, never by how often they were used. F, W, B numbers point into `insights.md`; "owner" lines into `owner-inputs.md`.

## Step 1. The jobs

| # | Job | Tied to |
|---|---|---|
| J1 | Keep one vocabulary that agents must use, with the words to avoid. | Owner 12-11: "AI talks in a language which is not known ... doesn't use it in a code base". F11. |
| J2 | Keep each decision with its reason and the point it changes. A decision that changes nothing is parked by word, not lost. | Owner 12-11: "something where what a decision will impact ... put on the backlog explicitly". |
| J3 | Only the owner decides. A proposal is visibly not agreed, and what changed after a yes comes back. | AGENTS.md "proposed stays proposed"; F62; W04. |
| J4 | Hold business numbers exactly: value, unit, clock, and where each is used. | Owner 12-11: "how much days grace period ... dynamic time zone or UTC only ... what percentage". F28, F50. |
| J5 | Show the path nobody designed: every end of work goes to a receiver, or to a decision about where it goes. | Owner 12-12: "finish of that delegation is success or failure - but there is no handler for it". F52. |
| J6 | Tie things to the pain they answer, so a thing without a reason and a pain without an answer both show. | Owner 12-11: "if we decide a pain point, it should be connecting this to something". |
| J7 | Split a product into areas that need not match code folders, so an existing product can be explained. | Owner 12-11: "areas might not match code structure". F13. |
| J8 | Cost less than the code it describes; an unfinished record is still writable. | Owner 12-11: "Why should it be more complex than defining it in the code?" F58, B02. |

Not a job: **memory for builders.** Code alone, prose and ogy all kept the tested decisions, and ogy cost far more (F37, F39, F40, B01, B03). So nothing below records what was built or proven. Code and tests are that record.

## Step 2. The minimal design

### Foundation: 7 kinds, 17 fields

Every entry has an address derived from its file (kind and id; the area is only the folder), plus three shared fields:

- `says`: one plain sentence.
- `because`: the pain or decision that is its reason, or the word `unknown`.
- `agreed`: the fingerprint of the content the owner said yes to. Absent means proposed; different means changed. Both are computed.

| Kind | Own fields | Job | What breaks without it |
|---|---|---|---|
| area | none | J7 | No way to split a product. |
| term | `avoid`, `states` | J1 | Agents invent words. `states` (optional) holds a lifecycle, which exposed gaps (F19). |
| decision | `options` (label, what it sets), `chosen`, `said` | J2, J3 | Choices and reasons stay in chat; nobody knows who decided. |
| pain | none | J6 | Reasons become free text that links to nothing. |
| parameter | `value`, `unit` | J4 | Numbers hide in prose and get guessed (F28). |
| actor | none | J5 | An end cannot name who receives it. |
| flow | `steps`; each step: `who`, `does`, `to`, `waits`, `uses`, `ends` | J5 | The delegate hole has no place to appear. |

- **Derived, not stored.** A decision's impact point is what its options set; one that sets nothing is "parked". Status, "proposed", "changed", "unanswered pain" and "unused parameter" are computed.
- **Defaults.** A step's `ends` default to "done, next step". `waits` defaults to false for a step that hands work to another actor or flow (`to`): a handoff is suspect until someone says otherwise.
- **No goal kind.** A goal is the `says` of whatever points at a pain.
- **Options list only what they change** (F46) and may leave a value blank for the owner to fill (F28).
- **No link restricted by layer** (F47). **`unknown` is legal** wherever a reason or number is asked (F26); it becomes work, not a refusal.

### Behaviors: 10 checks, 3 refusals, 5 statuses

| # | Check | Hole it catches |
|---|---|---|
| C1 | Every link names a live entry of a fitting kind. | A reason, receiver or number that points at nothing. |
| C2 | One home: a name is defined once. | Two entries that disagree about the same thing. |
| C3 | An avoided word in an id, a step or a parameter name is reported. | The wrong word reaching code names (F11). |
| C4 | Every entry that is not an area, term or pain has a reason, or says `unknown`. | Things built or decided for no stated pain. |
| C5 | No dead end: every end of a step, and every state of a term, leads to a receiver, a next step, or an open decision. **A step that hands work off without waiting must name ends for success, failure and no answer.** | The delegate case. |
| C6 | A parameter has a value and a unit or sits under an open decision, and some step uses it. | A number guessed or a number nobody applies. |
| C7 | Every pain has something that answers it, or a decision that parks it. | A pain written down and forgotten. |
| C8 | A decision has at least two options or one blank, and its chosen option exists. | A "decision" with no alternative. |
| C9 | `said` and `agreed` are written only through an answer; an agent's answer puts the delegating decision in `said`. A `chosen` without `agreed` is the agent's proposal. | An agent deciding for the owner. |
| C10 | Content changed after `agreed` goes back to the owner. | Silent edits to what was agreed. |

Refusals: a malformed record; a stale fingerprint; an agent writing the owner's fields. Everything else is a finding `check` prints, so an unfinished record can always be saved (F58) and wording never blocks an answer (F48).

Statuses of an entry: `to ask` (open decision or `unknown`), `waiting` (proposed or changed), `hole` (a check finding), `parked`, `settled`.

**The delegate case, walked.** The agent writes a flow `delegate` with a step "spawn a session", `who: agent`, `to: worker-session`, ends `started -> report id`. `check` prints: *hole C5 delegate#spawn: handed to worker-session without waiting; no receiver for success, failure, no answer. Name a receiver or put a decision.* The agent puts a decision "Who learns that a delegated run ended?" (the caller polls; the worker notifies; nobody). The hole becomes `to ask` until the owner answers.

Two limits. The check fires only if the handoff was written with `to`; no store can force that (F25), so the capture skill asks of every step "does the starter wait?". And a named receiver proves a name, not a handler (F59, B26).

**A number, walked.** `parameter/grace`: `value: 3`, `unit: calendar days`, `says: counted in shop-zone, ends at local midnight`; `parameter/shop-zone`: `value: Europe/Berlin`, `unit: time zone`. The step "charge late fee" lists both in `uses`. If the owner has not said the number, `value: unknown` and a decision with a blank asks for it. Limit: the computation stays prose (F50, B21).

### Mechanisms: 6 commands

| Command | Does |
|---|---|
| `put` | Create, change, move or remove (set to null) in one checked batch. An agreed entry is removed by a decision option that sets it to null, so the why is that decision. |
| `answer` | Record the owner's choice or fill-in with a paraphrase; sets what the option sets. |
| `review` | Show the owner what waits; one yes agrees many proposed entries. |
| `show` | One entry, an area, or with no address the glossary and status. |
| `find` | Search entries; a removed one is found through the decision that removed it. |
| `check` | Print holes and what is to ask. This is also the work list. |

Ids are unique in the whole base and the area is the folder, so a move changes no address. Git keeps history, removals and diffs.

### Extras, outside the core

The capture skill (ranked questions, fill-ins, read-back: W01-W03, W06); the board; diagrams; a projection of parameters into constants or tests; capture from existing code; hooks; the MCP adapter. None may add a kind, field or check.

### Should kinds be layered?

**Yes, and it is cheap**, on one condition that this design meets: optional kinds link into the core, the core never links out. The test: a base holding only core kinds passes every check.

| Pack | Kinds | Checks it brings |
|---|---|---|
| core | area, term, decision, pain | C1, C2, C3, C4, C7, C8, C9, C10 |
| numbers | parameter | C6 (its "some step uses it" half runs only when behavior is present) |
| behavior | actor, flow, and `term.states` | C5 |

A decision reaches any pack because an option sets an address, not a kind. Pain is core because `because` points at it, and the owner leans that way ("stepped up into a core"). A project that only wants a glossary, pains and a decision log runs the core: 4 kinds, 7 fields, 8 checks. What cannot be layered is the generic entry (address, `says`, `because`, `agreed`): every pack stands on it.

**Size:** 7 kinds, 17 fields, 10 checks, 3 refusals, 5 statuses, 6 commands.

## Step 3. Against the current ogy

One amendment came from the comparison: step 2 had no place for the agent's recommendation. It needs no field: a `chosen` without `agreed` is the proposal (C9 was reworded).

### The 31 kinds

| Kind | Verdict | Reason |
|---|---|---|
| pain | kept as is | J6. |
| goal | merged into flow | The goal is the `says` of what answers the pain. |
| capability | merged into flow | A flow with no steps yet is the capability. |
| actor | kept as is | J5 needs receivers; `nature` goes into `says`. |
| entity | merged into term | A thing the product keeps is a word of the glossary. |
| attribute | merged into term | A fact worth naming is a term; types and optionality are code. |
| state | merged into term | `term.states`. |
| transition | merged into term | A state lists its exits. |
| enum | merged into parameter | A closed list is a value with unit "one of". |
| quantity | kept as is | J4; renamed parameter. |
| rule | merged into decision | A rule is a decided sentence; a rule with a number is a parameter. |
| workflow | kept as is | J5; renamed flow. |
| end | merged into flow | A key of `ends`. |
| step | merged into flow | A list item, not an entry. |
| case | merged into flow | An end of a step. |
| choice | merged into flow | An end of a person's step. |
| timeout | merged into flow | The "no answer" end. |
| effect | cut | What a step changes is its `does`; the precise write is code. |
| interface | demoted to optional | No job needs where a person meets a step; a later pack may. |
| input | cut | Goes with interface detail; code holds it. |
| handler | cut | Builder memory, the non-job. |
| setting | cut | A knob's name is code; its decided value is a parameter. |
| dependency | merged into actor | A program we call is an actor that receives work. |
| workaround | cut | Forced by code; belongs beside the code. |
| decision | kept as is | J2, J3. |
| option | merged into decision | A field. |
| answer | merged into decision | `chosen`, `said`; Git keeps earlier answers. |
| proposal | derived | `chosen` without `agreed`. |
| principle | merged into decision | A principle is a decision other decisions cite. |
| term | kept as is | J1. |
| area | kept as is | J7. |

Kept 7, merged 17, derived 1, optional 1, cut 5.

### Check families

| Family (examples) | Verdict | Reason |
|---|---|---|
| File shape (`bad-yaml`, `unknown-field`, `wrong-type`) | merged into one refusal | `put` is the only writer. |
| Links (`dangling-link`, `link-kind`, `link-cycle`) | kept as C1 | |
| Layers (`bad-layer`, `layer-direction`, `shared-by-one`) | cut | No layers; made true reasons illegal (F47). |
| Flow shape (`unreachable`, `uncovered-end`, `no-answer-path`, `step-shape`) | merged into C5 | One rule: nothing dead-ends. |
| Chain (`no-reason`, `unanswered`, `unused`) | kept as C4, C6, C7 | |
| Chain of cut kinds (`unserved`, `unhandled`, `unwritten`, `no-capability`) | cut | Their kinds are gone. |
| Proof and source (`missing-proof`, `bad-src`, all built and cited statuses) | cut | Non-job. |
| Decision bookkeeping (`uneven-options`, `reason-twice`, `outdated-decided`, `set-edited-no-answer`) | merged into C8, C9, C10 | Stamps and symmetric options are gone. |
| Wording (`too-long`, `typed-fact`, `named-bare`, `number in text`) | cut, except `avoided-word` and `word-clash` (C3, C2) | Form, not meaning; blocked answers (F48). |
| Term agreement (`term-not-agreed`, `proposed-term`) | derived | The shared `agreed` covers every kind. |
| Removal ledger (`bad-removed`, `id-reused`) | cut | Git is the ledger. |
| Migration (`needs-migration`, `stored-state`) | cut | Nothing computed is stored; 17 fields rarely rename. |

A note on J5: the current ontology already has close relatives of C5 (`no-answer-path`, `uncovered-end`), and delegate was designed without ogy, so whether they would have fired is unknown (F52). What differs here is the default (a handoff is detached unless said otherwise) and a smaller model that might get a skill captured at all; both are untested.

### What becomes redundant

- **Commands** (26 to 6): `move`, `migrate`, `remove` and `init` fold into `put`; `reply` into `review` and `answer`; `status`, `work`, `dropped`, `glossary`, `impact` into `show` and `check`; `history` and `diff` are Git; `stamp` goes with proofs; `kinds` shrinks to help text; `hook`, `agent-hook`, `serve`, `mcp`, `diagram`, `anchors` are extras.
- **Stored bookkeeping:** review rounds, the removed ledger, `decided` and `decided_of` stamps, built records, `src`, `proof`, `title`, address rewriting.
- **Refusals** 14 to 3; **statuses** 44 to 5.
- **Extras:** the whole build skill; the starter card with three symmetric readings; the inbox and shared areas; the layer hand-over; most of the 12 knowledge-base bullets in AGENTS.md.

## Step 4. The three cuts most likely to be wrong

1. **The data model and conditions** (entity, attribute, effect, `when`). Holes like the delegate one may also hide in data ("nobody writes this fact"). Wrong if, on the next real capture, agents keep writing field lists and conditions as prose in `says`, or two flows disagree about a thing and no check sees it.
2. **Everything that ties the record to code** (handler, proof, built). The owner fears a wide gap between the base and the code. Wrong if a parameter changes in the base and the old constant ships with nothing red. The parameter projection extra is the cheap answer to try first.
3. **Product and software layers, and interface.** The split had one concrete use (W25). Wrong if the owner's review fills with technical cards he answers "you decide", or if steps that no screen or command offers go unnoticed.

## Summary

- ogy has 8 jobs: vocabulary, decisions with reason and impact, owner-only agreement, exact numbers, no undesigned ends, pains linking things, areas, and low cost. Builder memory is not one.
- The clean-room design is 7 kinds, 17 fields, 10 checks, 3 refusals, 5 statuses and 6 commands, against 31, 110, 69, 14, 44 and 26.
- Kinds can be layered: core (area, term, decision, pain) plus two packs (numbers, behavior) that link into the core and never the reverse.
- Of the 31 kinds: 7 kept, 17 merged, 1 derived, 1 optional, 5 cut; the delegate hole is check C5 with "detached unless said to wait" as the default.
- Riskiest cuts: the data model and conditions, the tie to code, and the product/software split with interface.
