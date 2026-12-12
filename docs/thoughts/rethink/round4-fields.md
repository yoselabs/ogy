check: looked-up ok | readings ok | sources ok | name ok | neighbours ok | close-second ok | helper ok | end-state ok | pains-read ok | new-word ok

# Round 4: adversary on fields

The question is which distinctions must be written, rather than which jobs can be forgotten. This audit attacks all 91 authored declarations in v2 and all 14 nested record types. Recommendations remain proposed. The settled design is the baseline, not an owner agreement to these changes.

Counting follows v2: shared fields count once per host kind; nested members count once per record definition. Tool history, receipts, identity and configuration remain separate costs. A default verdict keeps a schema slot but normally removes writing; a derive verdict removes an authored slot. A merge removes its source slot only when the named destination is retained. The final counts use these rules.

Each audit row gives the job, attack, concrete defence and verdict. Examples extend v2's pet shop or delegate case; an invented example demonstrates a possible need, not historical evidence that the owner requested it. The evidence section distinguishes those two claims. Because `rigid-where-checked`, a useful sentence does not automatically earn a separate field. Because `one-owner-per-fact`, repeated edges must justify their extra owner. Because `earned-on-a-real-case`, speculative examples receive weaker weight.

This is an untested design review. No evaluation is run or resumed; no usefulness, correctness or token saving is claimed. The authorized output is this file only, so no KB, bead, ledger or metrics write is made.

## Shared fields: 21 expanded slots

The following seven hosts are counted individually even where they share an implementation.

| Field | Job | Attack | Defence in the pet shop or delegate case | Verdict |
|---|---|---|---|---|
| area.says | Explain the topic boundary. | Placement already groups entries; perhaps the name suffices. | Adoptions must distinguish placing animals from managing shop stock; the name alone does not settle that boundary. | **keep** |
| area.because | Justify creating a topic. | Organizational placement is not a business requirement; existing default absence admits this. | None: moving the adoption entries into one area does not need its own reason beyond their reasons. | **cut** |
| area.src | Ground a boundary in an observation. | A repository path cannot establish what a topic should own; narrative context is enough. | None in either supplied case: source-backed hold policy belongs on the policy, not its folder. | **cut** |
| term.says | Define a canonical word. | Perhaps ordinary language suffices. | Animal means an animal being placed, not sale inventory; otherwise facts and states can acquire different owners' meanings. | **keep** |
| term.because | Connect modeled data to purpose. | Flow consumers already supply the reason; ordinary glossary definitions need none. | A standalone animal definition needs no reason, but a deliberately modeled unused reservation fact needs an explicit policy reason before it has consumers. | **default (optional, rarely written)** |
| term.src | Locate an observed definition. | Evidence is not vocabulary authority. | Existing-code capture can show that the shop currently calls animals stock without claiming that the owner approved that word. | **default (optional, rarely written)** |
| pain.says | State what goes wrong. | Desired result might say the same thing positively. | Abandoned reservations explain why a shorter hold is considered; suitable homes alone does not identify that failure. | **keep** |
| pain.because | Explain why a pain exists in the base. | A pain is already a reason root; another justification creates a regress. | None: abandoned reservations needs a description and possibly evidence, not another pain to authorize recording it. | **cut** |
| pain.src | Locate observed trouble. | The owner can report a pain without a document. | A reservation report can support the claim that animals wait, while the owner's choice of remedy remains separate. | **default (optional, rarely written)** |
| decision.says | Ask one policy question. | Labels and effects might make the question inferable. | Three versus five days does not tell a reviewer whether the choice controls holds or reminder timing. | **keep** |
| decision.because | Explain why the choice matters. | An applicable subject might be enough. | The hold policy answers abandoned reservations; its subject flow alone cannot distinguish that aim from reducing clerk workload. | **keep** |
| decision.src | Ground an observed premise. | Proposal.heard or because could absorb it. | Observed expiry code supports what the shop currently does, without turning that code into the owner's reason or approval. | **default (optional, rarely written)** |
| parameter.says | Explain an agreed literal. | The id, unit and consuming policy could suffice. | Hold must say whether three days limits the reservation or delays a reminder; both use the same unit. | **keep** |
| parameter.because | Link a literal to its reason. | Option.sets already identifies the approving policy. | A hold value captured before alternatives exist still needs its governing decision; an unrelated later option mentioning it is not its rationale. | **keep** |
| parameter.src | Locate an observed literal. | Verification or policy could own every source. | Capture can record the old five-day constant before a runner exists, without treating it as an agreed three-day hold. | **default (optional, rarely written)** |
| actor.says | Define the participant's role. | Nature and name may suffice. | The adoption clerk reserves animals; a program worker performs delegated work. Names alone do not describe their responsibility. | **keep** |
| actor.because | Justify a participant. | A flow's reason and who/to edges already justify its participants. | None requiring a separately authored edge: the worker's reason follows the delegated flow; an unused actor is not made useful by another citation. | **derive** |
| actor.src | Locate an observed participant. | Observed calls belong on the flow. | None requiring actor-level structure: the worker invocation can be sourced on the calling flow. | **merge into flow.src** |
| flow.says | State what the behavior achieves. | Step prose might suffice. | Reserve, wait and expire need the shared purpose of placing animals; otherwise a partial step list can be mistaken for the whole adoption flow. | **keep** |
| flow.because | Explain why the behavior exists. | Its policy could supply a reason transitively. | A draft adoption flow can precede a hold-policy decision and still explicitly answer abandoned reservations. | **keep** |
| flow.src | Locate observed behavior. | This is implementation detail or verification. | Reverse capture of the shop's current expiry route needs a location even when no executable contract has been selected. | **default (optional, rarely written)** |

## Kind-owned fields: 15 slots

These are the 13 ordinary slots and the two verification extensions. Empty containers stay empty by default; that does not make their definitions free.

| Field | Job | Attack | Defence in the pet shop or delegate case | Verdict |
|---|---|---|---|---|
| term.avoid | Name vocabulary to replace. | Could be prose in the definition. | A check can flag stock in an adoption step and suggest animal; it cannot reliably extract banned synonyms from a paragraph. F11 supports this job. | **default (optional, rarely written)** |
| term.facts | Own facts used by behavior. | Restores the entity model inside a word. | Contact must have one definition shared by reserve and reminder; otherwise those steps can silently mean different contact information. | **keep** |
| term.states | Own lifecycle meanings. | Fact values could describe states. | Reserved needs an onward path while adopted is terminal; treating both as arbitrary fact values loses the lifecycle check. | **keep** |
| pain.wanted | State success independently of a remedy. | Usually the inverse of the pain; could live in says. | Shorter holds could reduce waiting while placing animals in unsuitable homes. Suitable-home placement states the criterion for judging that remedy. | **default (optional, rarely written)** |
| decision.options | Hold distinct answers. | A prose decision log could hold them. | The owner must distinguish three-day and five-day holds, rejection and deferral, and see the exact effects of each. | **keep** |
| decision.proposal | Separate recommendation from effective answer. | Current choice plus approval status could encode it. | Five days can remain effective while the agent recommends three. One choice slot cannot display both without losing which governs. | **keep** |
| decision.applies_to | Identify governed subjects. | Changed targets and reverse because links might suffice. | Only clerks may collect an animal is applicable to the collection step even if its option changes no entry. A reason is not that restriction. | **keep** |
| decision.uses | Link policy to literal inputs. | Conditions already have uses; option effects already mention parameters. | A hold-calculation policy uses the shop time zone without setting it and without being a selection predicate. Otherwise impact misses a zone change. | **default (optional, rarely written)** |
| parameter.value | Hold the agreed literal. | Put the number directly in the policy. | Three days must have one exact value that expiry and review both consume; copied numbers can disagree. | **keep** |
| parameter.unit | State the literal's dimension or interpretation. | Could be part of says or a typed value. | Three hours and three calendar days are different holds; the check and review must not treat them alike. Combining number and unit into a string merely hides two members. | **keep** |
| actor.nature | Distinguish human, AI and program. | Role prose or branch mode could imply it. | The clerk needs an interaction route; a worker program needs a call/result contract. Mode describes selection, not who acts. | **keep** |
| flow.steps | Own ordered actions. | Could be one prose account. | Spawn followed by report-id is structurally different from waiting for the worker's result. The delegate hole needs named actions and continuations. | **keep** |
| flow.entries | Declare starts and later interactions. | First step and who should suffice. | A clerk may reach reserve at the desk and collection later from a reminder. Marking every human step as a fresh start would permit collection without reservation. | **keep** |
| parameter.verify | Tie an executable contract directly to a literal. | decision.verify already binds the policy and can name this literal in inputs. | No unique defence: a hold-policy contract can test the three-day boundary while naming parameter/hold. A literal with no policy lacks its agreed interpretation. | **merge into decision.verify** |
| decision.verify | Declare selected executable policy obligations. | Code tests already exist; creates a second test catalog. | A passing expiry test can still use five days after three was approved. A declared contract binds that policy and current parameter to the test being claimed as evidence. | **default (optional, rarely written)** |

Verification stays an optional pack. This merge does not require a new decision solely to host a runner: use the decision governing the parameter. If there is no governing policy, do not invent one merely to install verification. That is the main cost of this merge and one reason it is a close call.

## Small nested records: 20 members

### Source, Fact, Supply and State

| Member | Job | Attack | Defence in the pet shop or delegate case | Verdict |
|---|---|---|---|---|
| Source.location | Locate the inspected observation. | A comment or prose link would suffice. | The shop's old expiry implementation must be findable without presenting its observed five days as current owner intent. | **keep** |
| Source.revision | Date the observation to immutable content. | A path plus current repository snapshot might suffice. | Expiry code changes to three days; the earlier five-day observation must still mean the inspected version, not today's file. No need to write a revision when the capture tool can supply it, but the stored distinction remains. | **keep** |
| Fact.says | Define the owned fact. | Stable key contact seems self-explanatory. | Contact might mean the adopter's reminder address or an emergency contact; reminder cannot safely consume an unexplained name. | **keep** |
| Fact.source | Identify an exceptional outside provider. | Modeled writers plus reads cover supply. | A vaccination status imported from a shelter can have an identified provider before its import workflow is modeled. That must differ from no supplier known. | **default (optional, rarely written)** |
| Fact.reads | Link a derived fact to its inputs. | Could be prose or an ordinary step. | A contactable fact derived from contact must be impacted when contact changes; no separate user action is needed to make the derivation exist. | **default (optional, rarely written)** |
| Supply.kind | Say external or derived. | Fact.reads already establishes derived inputs; an actor source already establishes outside supply. | None requiring this tag: vaccination source is an actor reference; contactable reads contact. Missing both is an honest supply hole. | **derive** |
| Supply.ref | Identify the outside actor. | Adds a two-member wrapper for one exceptional link. | A shelter provider still matters, but Fact.source can hold the same actor reference directly. | **merge into Fact.source** |
| State.says | Define a lifecycle state. | The key or adjacent moves may suffice. | Reserved means held for one adopter, not temporarily unavailable for veterinary care; available-to-reserved alone does not define that distinction. | **keep** |
| State.initial | Mark permitted lifecycle entry. | Infer states with no incoming moves. | Available remains initial even when expiry moves back into it. Incoming-edge inference would erase the shop's starting state. | **keep** |
| State.terminal | Mark no further lifecycle work owed. | Infer states with no outgoing moves. | Adopted deliberately ends placement; reserved with an omitted expiry path is unfinished. Missing edges cannot distinguish them. | **keep** |

Fact.source becomes an actor reference or explicit unknown, rather than a Supply object. Fact.reads declares derivation; the exceptional external and derived forms are alternatives, not two independent competing suppliers. A deliberate derived constant with no business inputs is a parameter or policy, not an empty reads list claiming a fact supplier. Neither this rule nor the supply check proves the calculation or runtime freshness. Initial and terminal remain authored semantics; omission is not owner approval of false.

### Option, Proposal and Grant

| Member | Job | Attack | Defence in the pet shop or delegate case | Verdict |
|---|---|---|---|---|
| Option.id | Give an alternative stable identity. | Already allocated by the writer; not a business answer. | Reordering short and long holds must not change an old answer's referent. Preserve immutable tool-owned keys; remove agent-authored id selection. | **derive** |
| Option.label | State the answer in words. | The patch says three days. | A bounded no-follow-up option must state the accepted limitation, even when it sets no scalar value. Effects alone are not a readable answer. | **keep** |
| Option.sets | Apply precise approved changes. | Rebuilds a transaction language inside decisions. | Selecting three days must change hold.value, and switching to five must show what is replaced. A label alone cannot prevent target drift. Keep sparse patches, not whole-entry copies. | **keep** |
| Option.delegates | Grant decision authority. | Could be ordinary policy prose. | Letting the agent choose reminder wording must not authorize it to change the hold duration. The answer operation needs a machine-readable grant. | **default (optional, rarely written)** |
| Option.defers | Name work deliberately postponed. | A label saying later could suffice. | Postponing the reminder question must not park the separate missing expiry path. A check needs the exact affected subject. | **default (optional, rarely written)** |
| Proposal.chose | Identify the recommended answer. | First option or newest answer might imply it. | The agent recommends three days while the owner-approved five days remains effective; order is presentation, not a recommendation. | **keep** |
| Proposal.why | Explain preference among alternatives. | decision.because already gives a reason. | Abandoned reservations justifies both hold alternatives; less waiting explains why three is preferred over five. Different questions need different reasons. | **keep** |
| Proposal.heard | Keep the owner's paraphrased premise. | Answer history already keeps said. | Before the owner selects an option, the agent may have heard that animals wait too long; review must distinguish that report from the agent's three-day interpretation. | **default (optional, rarely written)** |
| Grant.targets | Bound decisions the agent may answer. | derives from applies_to or sets. | A grant for reminder wording must exclude changing the hold. Policy impact is not permission to decide. | **keep** |
| Grant.when | Limit the grant conditionally. | Put conditions in the label. | The owner can allow reminder wording only while no adopter data leaves the shop; dropping that condition would widen authority. Unresolved prose must stay pending. | **default (optional, rarely written)** |

For every id marked derive here or below, stable identity stays in stored tool metadata and references. Creation returns a key; later patches address that key. Renaming labels never changes it. This removes authored naming and allocation choices, not the storage or lookup cost. It also does not infer ids from list positions or content hashes. Those would make reordered options or edited labels change identity.

## Behavior records: 35 members

### Step: 11

| Member | Job | Attack | Defence in the pet shop or delegate case | Verdict |
|---|---|---|---|---|
| Step.id | Identify an action across edits. | The writer already allocates it. | Report-id must remain the same target after spawn is inserted before it. Stable tool-owned identity is necessary; agent-authored ids are not. | **derive** |
| Step.who | Identify the performer. | Entry.source already names the actor. | The clerk starts adoption, but a program expires the reservation. Start actor and performer differ. | **keep** |
| Step.does | Describe the action. | Outcome labels and effects may suffice. | Spawn a worker and report the id are different actions even if both eventually lead to the same reporting outcome. | **keep** |
| Step.to | Name the initial callee or work recipient. | Outcome.to also names a destination. | Spawn sends work to worker; completion goes back to caller. Merging them would confuse the work request with its result. | **keep** |
| Step.waits | Allocate continuation ownership across a call. | Both call forms owe success, failure and silence; perhaps it is irrelevant to checks. | Reporting an id immediately while a worker runs differs from returning after its result. Removing the distinction hides the very delegation arrangement the owner described. | **default (optional, rarely written)** |
| Step.uses | Link literal consumption outside guards. | Condition.uses and Outcome.after already name values. | A reminder formats the agreed hold duration without selecting a branch or waiting for that duration. Impact must still reach it. | **default (optional, rarely written)** |
| Step.reads | Declare inputs shared before branch selection. | Outcome.reads repeats the same supply relation at a second level. | Contact is needed before preparing a reminder, but the same need can live on a preparation outcome before any delivery branch. The job survives there; a second authored level is not essential. | **merge into Outcome.reads** |
| Step.writes | Declare unconditional fact provision. | Outcome.writes is already the fact-production mechanism. | Reserve supplies contact even if a later notification fails. Put that write on reserve's completed outcome before entering notification; do not attach it only to notification success. | **merge into Outcome.writes** |
| Step.mode | Distinguish automatic, offered and called continuations. | Actor nature or labels might imply selection. | The clerk's collect/cancel choices are offered together; automatic reserved/expired branches select by guards and order. A human performer does not make all its later logic a choice. | **keep** |
| Step.consequential | Decide when implicit continuation is unsafe. | A risk-classification mechanism exists solely to make omission safe elsewhere; writers can mark false and conceal a hole. | No unique defence: spawn, reserve and the final report can each name an ordinary explicit continuation. Require outcomes for every modeled action instead of guessing safe omission. | **cut** |
| Step.outcomes | Own ways the action continues. | Every ordinary action now needs an extra line. | A returned worker id is not completion of the delegated work. Explicit outcomes expose the missing result paths and prevent the last step from silently succeeding. | **keep** |

The read/write merge has a real price. For an action with one continuation, put its reads and writes on that outcome. For a common action before several alternatives, complete that action once, then enter a distinct selection step. Do not duplicate the common write across success/failure branches, and do not delay an unconditional contact write until a notification succeeds. Guard inputs remain Condition.reads. This preserves action order at the cost of an occasional extra step/outcome; if ordinary captures repeatedly need such artificial stages, restoring Step.reads/writes is better than pretending schema reduction saved writing. No evaluation establishes that trade-off yet.

Cutting consequential removes implicit sequencing as a completeness mechanism. Missing outcomes are writable draft holes for every step. The tool can offer a one-continuation fill-in, but cannot approve it automatically or invent domain completion. This slightly increases routine writing while removing a risk question from every action and the uncheckable claim that false means safe. It strengthens the owner's missing-path job rather than deleting it.

### Outcome: 9

| Member | Job | Attack | Defence in the pet shop or delegate case | Verdict |
|---|---|---|---|---|
| Outcome.id | Identify a continuation independently of its position. | Tool allocation already does this. | Caller coverage must still name worker failure after outcomes are reordered or relabeled. Keep tool-owned identity, remove agent-authored allocation. | **derive** |
| Outcome.label | Name a result or offered action. | Destination and mode might suffice. | Collect and cancel can both complete a clerk interaction, with different business meanings. A terminal tag alone loses the choice. | **keep** |
| Outcome.to | Assign next action, completion or unresolved design. | Step.to also routes work. | Worker failure needs a recovery action, distinct from the worker receiving the initial request. Without it the delegate hole cannot be located. | **keep** |
| Outcome.when | Guard selection or permission. | Policy prose could explain all guards. | Collect is offered only while the animal is reserved for that adopter; a label alone cannot represent that restriction or its inputs. | **default (optional, rarely written)** |
| Outcome.after | Name elapsed waiting before this path. | Could be a time predicate or policy text. | Release after three calendar days must be distinguished from immediate cancellation. The timer must be a recognized parameter consumer. | **default (optional, rarely written)** |
| Outcome.reads | Declare facts consumed by this path's action. | Guard reads or Step.reads could absorb it. | Sending the expiry reminder consumes contact even when contact does not select the outcome. Reads on the performed outcome keeps one supply/use representation. | **default (optional, rarely written)** |
| Outcome.writes | Declare facts supplied by this path. | Action prose or Step.writes could absorb it. | Collect writes placement contact while cancellation does not; declaring a step-wide write would falsely supply it on both paths. | **default (optional, rarely written)** |
| Outcome.moves | Declare caused lifecycle changes. | This is a structured write to a state-valued fact. | Expire performs reserved-to-available; collect performs reserved-to-adopted. Ordinary writes cannot check permitted sources or whether a terminal state has an illegal move. | **default (optional, rarely written)** |
| Outcome.covers | Match call continuations to callee results. | Matching labels or destination graphs might infer it. | Worker validation-failed and execution-failed may share one caller recovery action; one result label cannot reliably encode both. Silence is a distinct responsibility too. | **default (optional, rarely written)** |

### Condition and Move: 6

| Member | Job | Attack | Defence in the pet shop or delegate case | Verdict |
|---|---|---|---|---|
| Condition.text | State the predicate. | Links to inputs could replace prose. | Reads of reserved and adopter contact do not say whether collection needs both, either, or their absence. No executable predicate language is proposed. | **keep** |
| Condition.uses | Identify literal inputs of a predicate. | A parent Step.uses or decision.uses could include them. | Collection eligibility based on the hold period must be impacted by a hold change even when its surrounding step consumes no other literal. Keeping inputs beside their predicate avoids disconnected ownership. | **default (optional, rarely written)** |
| Condition.reads | Identify business inputs of a predicate. | Outcome.reads could collect every read. | A guard must read reservation state before choosing collect; the collection action's later contact read is different. Grant and entry guards have no Outcome parent at all. | **default (optional, rarely written)** |
| Move.of | Repeat the owning term. | Both from and to already carry the term in their qualified state references. | None requiring a third owner: reserved and available both resolve under animal; a cross-term move is detected by comparing those owners. If both ends are unknown, owner is also unknown and remains work. | **derive** |
| Move.from | State permitted lifecycle sources. | Current graph position or a guard may imply them. | Expiry may move reserved to available, not adopted to available; a contact reminder step has no uniquely inferable state. | **keep** |
| Move.to | State the resulting lifecycle state. | Outcome.to already has a destination. | Collect can lead to a receipt step while changing animal to adopted. Control destination and data lifecycle destination are independent. | **keep** |

### Entry and Start: 7

| Member | Job | Attack | Defence in the pet shop or delegate case | Verdict |
|---|---|---|---|---|
| Entry.id | Preserve route identity across reorder. | Another writer-allocated identity field. | A policy restricting the later collection route must survive adding a new desk route first. Use a tool-owned key, without agent naming. | **derive** |
| Entry.source | Describe who or what reaches the behavior. | Wraps Start even though every entry has exactly one. | Clerk-start, later clerk-interaction and a timer are different causes. Preserve a typed source reference here, with kind beside it, without the Start wrapper. | **keep** |
| Entry.to | Select the entered step. | First step already supplies the usual destination. | Collection opens a later step, not reserve. Otherwise the reminder route would restart adoption. | **default (optional, rarely written)** |
| Entry.via | Name the screen, command or message route. | Extra interface design beyond the missing-handler job. | A clerk action is not reachable merely because a clerk exists: collection needs a desk route or reminder interaction. Keep a short route description; not a screen tree. | **default (optional, rarely written)** |
| Entry.when | Restrict access or resumption. | The target outcome's guard could do this. | A reminder link may open collection only for a live reservation, while the desk can offer staff lookup before any collect action. Route access and action permission differ. | **default (optional, rarely written)** |
| Start.kind | Distinguish fresh start, later interaction, event or schedule. | Ref kind nearly supplies it; the record boundary supplies nothing. | Clerk appears in both start and interaction, so actor type alone cannot distinguish them. Keep the tag once as Entry.kind. | **merge into Entry.kind** |
| Start.ref | Name the actor, event or schedule input. | Entry.source is a redundant container around this one reference and tag. | A scheduled expiry still needs its parameter and a clerk interaction its actor; flatten that typed reference directly into Entry.source. | **merge into Entry.source** |

Flattening Start gives Entry five authored members: kind, source, to, via and when. Actor references are legal for start/interaction; event references and schedule parameters retain their type checks. This is not a single free-text source string. First-step entry stays the default only where the declared kind allows a start; interaction never silently grants external restart.

### Contract: 2

| Member | Job | Attack | Defence in the pet shop or delegate case | Verdict |
|---|---|---|---|---|
| Contract.runner | Identify the trusted executable obligation. | Could run every repository test instead. | A green shop suite may never test that reservation expiry uses the agreed three days. A named boundary contract identifies which evidence is being claimed. | **keep** |
| Contract.inputs | Name additional policy/value inputs. | The parent is implicit; the runner could declare all dependencies. | The hold-policy contract also needs the current shop-zone parameter. Without binding it, a run before a zone change can appear fresh afterwards. Omit the implicit parent rather than copy it into inputs. | **default (optional, rarely written)** |

## Record types: attack all 14

| Record | Attack on the boundary | Concrete defence or replacement | Recommendation |
|---|---|---|---|
| Source | Flatten into a source string, or merge with verification. | Location and inspected revision qualify one observation. Several expiry observations need separate pairs; a runner establishes different evidence. A string encoding still has the same two semantic components. | Keep the two-member record; do not require observations everywhere. |
| Fact | Flatten facts into ordinary terms, or merge with State. | Contact belongs to animal and can be read/written without an independent glossary entry. A fact's supply is not a state's lifecycle. One generic record would expose irrelevant state markers on contact. | Keep. |
| Supply | A kind tag and provider wrapper duplicate facts already known from reads and actor type. | Vaccination can use source: actor/shelter; contactable can use reads: [animal#contact]. No distinct Supply identity, history or multiplicity is needed. | Remove the record; direct Fact.source plus Fact.reads preserves its jobs. |
| State | Merge with Fact because both name owned data. | Reserved owes onward responsibility, adopted does not. Those lifecycle semantics are not supply semantics, and arbitrary contact writes should not become transitions. | Keep; share low-level definition parsing if useful, not a public record with both sets of optional members. |
| Option | Merge with Outcome: both name alternatives and effects. | The owner chooses hold policy through authority history; a clerk selects collect at runtime. Outcome routing cannot safely become a policy patch or a grant. | Keep. Reuse rendering, not meaning. |
| Proposal | Flatten chose, why and heard onto decision. | Five days remains approved while three is proposed. The three members appear or disappear as one recommendation, not three independent current-policy fields. Flattening would increase top-level slots by two without reducing facts. | Keep the group. |
| Grant | Flatten targets and when into Option. | An option may change the hold without granting anybody authority. Grouping permission scope and condition makes the authority-bearing addition visible in review. | Keep, optional. |
| Step | Merge with Outcome into one action/edge record. | Spawn is one action with success, failure and silence continuations. A merged list would repeat performer and callee on every edge, or recreate a hidden step grouping. | Keep, reduced from 11 to 7 authored members. |
| Outcome | Flatten the common single outcome onto Step. | Collect/cancel/expire can share one wait; calls can have more domain results. Supporting both inline and list forms gives writers two shapes for the same job. | Keep one list shape, reduced from 9 to 8 authored members. |
| Condition | Replace with prose or flatten text/uses/reads into every host. | A collection permission needs both its predicate and tracked inputs; the same contract applies to a grant condition. Flattening into four hosts duplicates schema declarations and naming. | Keep one shared record. Its text is judged, not executed. |
| Move | Replace with a generic write, or flatten into Outcome. | Collect and expire change lifecycle states. An outcome may change more than one owned lifecycle; flattening requires parallel lists or forbids that case. Keeping a list of two-ended moves is simpler. Multiple-lifecycle need is illustrative, not historical evidence. | Keep two members; infer owner from qualified state ends. |
| Entry | Merge with Step because every route has a target action. | Desk and reminder routes may reach collection under different access conditions. Step duplication would fork one action's behavior; making every step externally enterable would be wrong. | Keep, with flattened Start. |
| Start | Flatten into Entry; no independent address or repeated list needs this wrapper. | Kind and source together still distinguish clerk start, later interaction and scheduled expiry. The grouping of the two adds no separate job. | Remove the type; Entry.kind and Entry.source hold its meaning. |
| Contract | Flatten runner and inputs into decision, or merge with Source. | Several selected contracts can test hold expiry in different zones. Each runner must retain its own inputs and execution result binding; a source observation cannot do that. | Keep on decisions only. |

The largest records do not all deserve the same treatment. Step has two effect levels and a safety-classification flag; these are substantial targets. Outcome's nine members mostly qualify different things: identity, meaning, control destination, selection, time, data input, data output, lifecycle change and call coverage. Removing a member by hiding those distinctions in label prose would make the missing-path check weaker. Entry is mostly a wrapper problem: its seven members across two types become five in one.

## Evidence, reviewer invention and overreach

An imaginable pet-shop failure is a defence of meaning, not proof of demand. PUSH explicitly labels its examples illustrative; PULL retains jobs without measuring this redesign. V2 does the same. The audit should not launder that sequence into three independent sources.

The following distinctions have an identifiable historical or owner basis. The exact replacement shapes remain untested.

| Fields or obligations | Basis in insights or the owner's direction | Limit |
|---|---|---|
| Vocabulary definitions, avoid and C3 | F11 finds vocabulary reaching code and a surviving abandoned word; F12/F48 show false matches and answer-capture harm. | Supports scoped findings, not universal word bans. |
| options, sets, proposal, history and C8–C10 | F28 supports numerical fill-ins; F46 exposes symmetric effects deadlock; F61/F62 distinguish reviewed content and authority; F63 separates policy from history. | Supports sparse effects and explicit authority; does not validate every receipt member or require a grant on every decision. |
| because, pain response and policy applicability | Owner jobs J2/J6 in clean-room; F47 shows truthful reasons displaced by layer rules; F49/F64 show invented intent. | A reason edge and an impact edge differ; this does not justify a reason on a topic folder or pain root. |
| parameter value/unit, uses and calculation policy | Owner job J4 in clean-room; F28/F50. | Exact literals are supported; executable projection and a taxonomy of time types remain untested. |
| states, guards, moves and ordered selection | F19 observes useful lifecycle/guard/ordered-case structure. | Supports keeping these jobs; not direct evidence for every boolean, every nested wrapper or an execution engine. |
| Step.to, waits, outcomes, covers and C5d/e | Owner's delegate failure, F52; F59 warns that receiver presence is not semantic handling. | Neither a result recipient nor a linked promise proves useful recovery. Waiting does not remove the obligation. |
| optional src and separation from agreement | F49/F64; PUSH R13 and PULL R13 preserve observation without fabricated intent. | Does not require src on every host, automatic citation coverage or the ability to read unavailable revisions. |
| selected verification | Owner's wish for a bridge from ontology to code in insights section 9; F16/F17 show missing proof links and limits of green suites. | Supports keeping a narrow optional bridge; E20 did not run, so no measured projection gain exists. |
| writable drafts and unknowns | F26/F48/F58. | Unknown answers must remain visible; they do not authorize guessed completion. |

### Additions that go beyond that evidence

These are the strongest candidates for reviewer invention. “No direct evidence” means no specific demand or failure in insights or the supplied owner direction; it does not mean the mechanism is necessarily useless.

| Field or check | Where it enters the review | Missing evidence and verdict |
|---|---|---|
| area.because, area.src, pain.because | V2's universal shared-field table. PUSH R13/PULL R13 argue for observations generally, not these hosts. | No example needs folder provenance or a reason above a pain root. Cut the slots; retain underlying policy observations. |
| Supply.kind/ref wrapper | PULL's typed nested-record elaboration, carried into v2. PUSH R3 only needs exceptional source and derived inputs. | No finding requires this wrapper. Remove it while retaining provider and derivation links. |
| Step.consequential and its unknown state | PULL's qualification on implicit continuations; v2 C5i makes it a stored classification. | F52 demands missing result handling, and F25/F55 warn about omitted facts. None establishes a reliable per-action risk flag or an owner request to approve safe omission. Cut the classification; require explicit continuations. |
| Two effect attachment levels | PULL R3 and its behavior merges restore both Step and Outcome reads/writes; PUSH originally allowed separate steps for conditional writes. | F19 supports structure generally; no finding establishes a need for both authored levels. Merge provisionally, with the extra-stage cost disclosed above. |
| parameter.verify beside decision.verify | PUSH R12; PULL R12; v2's two top-level extensions. | The owner's bridge job is real, but no finding needs two contract hosts. Merge into governing policy; retain an uncertainty entry below. |
| Entry.via and C5h's universal human-route completeness | PUSH R5, reshaped by PULL R5. | F36 concerns an interface-contract misplacement and F19 supports behavior structure; neither is an observed failure of a missing desk route. The specific all-human-steps route obligation is reviewer extension. Retain optional route data for the clerk example; show absent route as work within a claimed complete behavior model, not a core-wide defect. |
| Multiple initial-state selection in C5g | V2's State contract, elaborating PUSH/PULL initial-state semantics. | No supplied shop/delegate case requires several initial states. Do not demand this mechanism in a first implementation. A second declared initial state can remain an explicit design hole; no new selector field is earned. Keep ordinary initial semantics. |
| Grant.when, frozen area membership and no implicit subdelegation in C9b | PUSH R8/PULL R8; v2's Grant contract tightens the scope. | F62 supports delegated authority generally, not each scope mode. The conditional pet-shop grant is constructed here. Keep conditions conservatively to avoid silently widening permission, but do not claim empirical support or build a generic policy evaluator. |
| Reason-cycle/root details in C4b | PULL's additional qualifications; v2 C4b. | J6 calls for reasons, not a general causal-adequacy proof. Cycle detection is a reasonable structural guard, not evidence that a rooted chain explains a product. Retain the narrow root/unknown rule without adding reason-strength classifications. |
| Prescriptions compatible at target-field level in C9d | PUSH's applicability/conflict discussion and PULL's supersession model. | F61 supports distinct change comparisons and F46 supports sparse patches; no finding demonstrates automated compatibility for prose policies. Keep checks of explicit conflicting assignments and reviewed supersession. Do not advertise semantic contradiction detection. |
| Portable authority history's 24 metadata members | PULL's shared history and receipt design; v2's expanded contract. | F61/F62 support freshness/authority distinctions, not the exact nine/eight/seven member breakdown. These are outside 91 and still need their own adversarial pass. No field-count saving here validates that cost. |

C5b also requires restraint: ordered automatic branches with a declared fallback are structurally inspectable; mutual exclusivity, permission correctness and truth of plain-English conditions are not. C6c remains global supply coverage, not proof that contact is populated on every path. V1 cannot make a weak boundary test establish correctness of the whole shop. These limitations follow F55/F59, rather than justify adding more nested members to simulate a program.

The owner asked to expose the missing delegation result path. The owner did not ask to build a general workflow executor, permission evaluator, proof catalog, source-coverage system or universal risk classifier. That boundary is the main protection against nested records growing back after this audit.

## Draft basis and checks

Rival treatments were: retain all v2 fields with empty defaults; eliminate most behavior structure into prose; preserve distinct checked jobs while merging repeated ownership and wrappers. The first retains every writing choice; the second loses the delegate and lifecycle checks. The third is recommended, with the read/write merge explicitly weaker on convenience and still untested. Its closest alternative is to retain Step.reads/writes and accept two extra slots rather than introduce preparation stages.

I read the local elicit skill's Binding section and used its draft checklist. Existing neighboring proposals were inspected in clean-room, PUSH, PULL and v2; no owner answers were created or inferred. Prior art was searched and opened: [W3C SCXML](https://www.w3.org/TR/scxml/#transition) separates transition guards, targets and lifecycle entry/finality; [RFC 6902](https://www.rfc-editor.org/rfc/rfc6902.html) distinguishes patch operations and their targets. These are analogies for keeping distinct relations structured and ownership explicit, not evidence that ogy needs their execution models. No new general patch language or state-machine evaluator is proposed here.

The target end state is a partial pet-shop capture with one contact supplier, explicit reserve/collect/expire continuations, a still-effective five-day hold beside a proposed three-day hold, and a delegate flow whose missing result handling remains visible. The audit also preserves optional unknowns rather than manufacturing facts to fill a record.

The usual glossary launcher failed with No module named ogy. The supplied sibling interpreter successfully read the glossary, kind map and current step, attribute and option help. Only this file is written. Product gates and evaluations are not run: this is a proposed document audit, not an implementation or evaluated ontology. A read-only document check passed: 91 unique numbered fields, all 55 v2 nested members covered, all 91 detailed verdicts matching the final table, and 12 retained types totaling 44 nested declarations. This does not establish utility. No Git command or credential access was used.

## Every field and its verdict

These are all 91 original declarations, one per row. “Default” below means **default (optional, rarely written)**, never an invented business answer. “Derive” for ids means tool-owned allocation and retention, not reconstructing identity from mutable content. Entry.kind is the one replacement member introduced by flattening; its accounting appears after the table.

| # | Original field or member | Verdict |
|---|---|---|
| 1 | area.says | keep |
| 2 | area.because | cut |
| 3 | area.src | cut |
| 4 | term.says | keep |
| 5 | term.because | default |
| 6 | term.src | default |
| 7 | pain.says | keep |
| 8 | pain.because | cut |
| 9 | pain.src | default |
| 10 | decision.says | keep |
| 11 | decision.because | keep |
| 12 | decision.src | default |
| 13 | parameter.says | keep |
| 14 | parameter.because | keep |
| 15 | parameter.src | default |
| 16 | actor.says | keep |
| 17 | actor.because | derive |
| 18 | actor.src | merge into flow.src |
| 19 | flow.says | keep |
| 20 | flow.because | keep |
| 21 | flow.src | default |
| 22 | term.avoid | default |
| 23 | term.facts | keep |
| 24 | term.states | keep |
| 25 | pain.wanted | default |
| 26 | decision.options | keep |
| 27 | decision.proposal | keep |
| 28 | decision.applies_to | keep |
| 29 | decision.uses | default |
| 30 | parameter.value | keep |
| 31 | parameter.unit | keep |
| 32 | actor.nature | keep |
| 33 | flow.steps | keep |
| 34 | flow.entries | keep |
| 35 | parameter.verify | merge into decision.verify |
| 36 | decision.verify | default |
| 37 | Source.location | keep |
| 38 | Source.revision | keep |
| 39 | Fact.says | keep |
| 40 | Fact.source | default |
| 41 | Fact.reads | default |
| 42 | Supply.kind | derive |
| 43 | Supply.ref | merge into Fact.source |
| 44 | State.says | keep |
| 45 | State.initial | keep |
| 46 | State.terminal | keep |
| 47 | Option.id | derive |
| 48 | Option.label | keep |
| 49 | Option.sets | keep |
| 50 | Option.delegates | default |
| 51 | Option.defers | default |
| 52 | Proposal.chose | keep |
| 53 | Proposal.why | keep |
| 54 | Proposal.heard | default |
| 55 | Grant.targets | keep |
| 56 | Grant.when | default |
| 57 | Step.id | derive |
| 58 | Step.who | keep |
| 59 | Step.does | keep |
| 60 | Step.to | keep |
| 61 | Step.waits | default |
| 62 | Step.uses | default |
| 63 | Step.reads | merge into Outcome.reads |
| 64 | Step.writes | merge into Outcome.writes |
| 65 | Step.mode | keep |
| 66 | Step.consequential | cut |
| 67 | Step.outcomes | keep |
| 68 | Outcome.id | derive |
| 69 | Outcome.label | keep |
| 70 | Outcome.to | keep |
| 71 | Outcome.when | default |
| 72 | Outcome.after | default |
| 73 | Outcome.reads | default |
| 74 | Outcome.writes | default |
| 75 | Outcome.moves | default |
| 76 | Outcome.covers | default |
| 77 | Condition.text | keep |
| 78 | Condition.uses | default |
| 79 | Condition.reads | default |
| 80 | Move.of | derive |
| 81 | Move.from | keep |
| 82 | Move.to | keep |
| 83 | Entry.id | derive |
| 84 | Entry.source | keep |
| 85 | Entry.to | default |
| 86 | Entry.via | default |
| 87 | Entry.when | default |
| 88 | Start.kind | merge into Entry.kind |
| 89 | Start.ref | merge into Entry.source |
| 90 | Contract.runner | keep |
| 91 | Contract.inputs | default |

## New counts

| Surface | V2 | Proposed after this audit | Accounting |
|---|---:|---:|---|
| Expanded top-level authored slots, all packs | 36 | **30** | Remove area.because, area.src, pain.because, actor.because, actor.src and parameter.verify. |
| Nested authored member declarations, all packs | 55 | **44** | Remove 12 original declarations by cuts, merges or derivation; add Entry.kind as the replacement for Start.kind. Net reduction 11. |
| Authored fields, all packs | 91 | **74** | 30 + 44. Defaults remain counted. |
| Nested authored record types | 14 | **12** | Remove Supply and Start. |
| Core-only top-level authored slots | 18 | **15** | Area 1, term 4, pain 3, decision 7. |
| Core-only nested authored members | 15 | **14** | Source 2, Option 4, Proposal 3, Grant 2, Condition 3. |
| Core-only total authored fields | 33 | **29** | 15 + 14; opaque optional-pack targets retain v2's restrictions. |
| Core-only record types | 5 | **5** | No eliminated type was core. |

The remaining nested count is directly reproducible:

| Record | Authored members after changes | Count |
|---|---|---:|
| Source | location, revision | 2 |
| Fact | says, source, reads | 3 |
| State | says, initial, terminal | 3 |
| Option | label, sets, delegates, defers | 4 |
| Proposal | chose, why, heard | 3 |
| Grant | targets, when | 2 |
| Step | who, does, to, waits, uses, mode, outcomes | 7 |
| Outcome | label, to, when, after, reads, writes, moves, covers | 8 |
| Condition | text, uses, reads | 3 |
| Move | from, to | 2 |
| Entry | kind, source, to, via, when | 5 |
| Contract | runner, inputs | 2 |
| Total | | **44** |

This removes 17 authored slots, about 19 percent, while keeping seven kinds and the six-command proposal. It is not a 19 percent reduction in total complexity. Four id members become explicit tool-owned local-key metadata declarations; v2's 24 history/detail/receipt members remain untouched, and those four local-key declarations are additional to that subtotal. The resulting tool-owned declaration subtotal is therefore 28 under this accounting, plus the separately counted identity/configuration concepts. Stable fact/state map keys were already metadata in v2. Actor reasons and move ownership still need computed views. The destination union retains all six variants. Source remains a two-member record even if a compact reference string is offered for writing it.

Core is 29 authored declarations plus its applicable tool metadata, not a four-kind prose-only model. Behavior and numbers together add 42 authored declarations: two term containers and six Fact/State members, seven actor/flow top-level slots, 22 Step/Outcome/Move/Entry members, and five parameter top-level slots. The combined non-verification total is 71 = 29 core + 42 additions; verification adds decision.verify and Contract's two members, giving 74. Numbers alone adds the same five parameter slots as v2; its conditional decision.uses/Condition.uses support was already counted in core. These are schema counts, not counts of fields a writer must fill in every entry.

Do not turn 74 into a target. Restoring Step.reads and Step.writes gives 76 and may produce smaller real captures. Leaving actor.because optional instead of deriving it gives 75. Neither would defeat the purpose if its extra declaration removes repeated work or preserves needed meaning.

## The five cuts I am least sure of

Here “cuts” includes eliminated authored slots whose jobs are merged or derived; only four verdicts above are literal cut. These are the five removal recommendations with the greatest chance of deserving reversal.

1. **Step.reads into Outcome.reads.** A common preparation input before several branches can require an extra step. Restore it if that extra stage describes the schema's convenience rather than a real action boundary. The global supply check does not itself require eliminating this field.
2. **Step.writes into Outcome.writes.** Unconditional writes before a call may be clearer on the step. Restore it if the merge tempts writers to repeat effects on every return path or to claim a failed call undoes a write that already happened.
3. **parameter.verify into decision.verify.** One governing hold policy is a good host, but a shared parameter can support several independent policies. Restore direct contracts if the merge forces an artificial governing decision or makes a parameter-specific boundary test difficult to locate.
4. **Step.consequential cut.** Explicit outcomes everywhere avoid a fragile risk flag, but cost a completion declaration on routine actions. If real capture becomes dominated by mechanical next-step outcomes, reconsider a narrow, structurally safe sequencing shorthand; do not reintroduce a broad false-means-safe checkbox by habit.
5. **actor.because derived from consuming behavior.** This works for clerk and worker while connected flows exist. An intentionally captured future participant could have a real reason before any flow is designed. If preserving that reason requires an artificial flow, restore optional actor.because instead of forcing the model ahead of the conversation.
