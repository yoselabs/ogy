check: looked-up ok | readings ok | sources ok | name ok | neighbours ok | close-second ok | helper ok | end-state ok | pains-read ok | new-word ok

# ogy v2: settled design for owner review

Keep seven kinds and six commands. Preserve the jobs PUSH recovered, with PULL's shared structures: one outcome model, one authority history, one checked writer. Keep uncertain protections; remove duplicate representations.

This settles the design review, not the owner's decisions. It is a proposed replacement, not the implemented ontology. Behavior is **untested**; no evaluation was run or restarted. Only this document and its HTML companion are changed.

Basis: `clean-room.md`, `round1-push.md`, `round2-pull.md`, `layer-map.md`, `insights.md`, README's “What goes where”, and current kind help. Necessity, rather than observed frequency, decides retention. Because `rigid-where-checked`, guards, authority and lifecycle edges remain structured. Because `one-owner-per-fact`, state exits and current answers are projections. Because `error-first`, an unfinished draft is saved but its holes remain visible.

## Settlement

| Disagreement or unfinished choice | Settled treatment | Job retained |
|---|---|---|
| Desired result required or optional | Optional `pain.wanted`; ask when it affects remedy selection. | A result independent of a solution, without mandatory duplication. |
| State exits beside transitions | Outcomes own moves; state exits are derived. | Causal, guarded lifecycle changes. |
| Interface and trigger separately | Flow entry records cover starts and later interactions. | Where people reach behavior and under which permissions. |
| Inline answers or shared history | One durable tool-maintained history for answers, removals and supersession. | Successive uncommitted answers remain recoverable. |
| Generic upgrade language | Case-specific converters produce normal checked batches. | Preview, loss reporting, stable identity and safe application. |
| Observation and proof removed | Optional source observations and executable verification contracts remain. | Evidence and selected value-to-code obligations, with separate meanings. |
| Ten checks as a headline | Ten named families, with their individual obligations listed below. | No hiding restored work behind a smaller count. |
| Core cannot reference optional packs | Core can hold opaque typed targets; resolution requires the owning pack. | Decisions can set behavior without embedding behavior rules in core. |

## Foundation: identity, packs and fields

An entry has a permanent base-wide id, a kind and an area placement. Its reference is `kind/id`, independent of its file and area. Local references append `#steps/key`, `#facts/key`, `#states/key` or `#outcomes/step/key`. Moving never changes identity. Local keys survive reorder; removed keys and entry ids stay reserved. A converter maps today's addresses explicitly.

Core contains area, term, pain and decision. The optional **numbers** pack adds parameter. The optional **behavior** pack adds actor and flow, plus term facts/states. The optional **verification** pack adds `verify` to parameters and decisions, with no new kind. Numbers and behavior can be enabled independently; a timed outcome requires numbers. Verification requires the kinds its contract inputs name. A base without behavior makes no behavior-coverage claim.

Enabling a pack is explicit base configuration, not a per-entry field. Disabling a pack never silently ignores stored requirements: preview affected entries and links, then refuse an invalid configuration or convert them explicitly. Configuration retains a format version, active pack set and distinguished constitution area. Ordinary policy and engineering areas preserve the business/technical distinction without restricted link directions or compulsory handover stages.

Types below: `text` is plain text; `ref<K>` names kind K; `part` is a stable local reference; `unknown` is an explicit sentinel, not null. Null removes a field in a patch or an entry in `sets`. Missing semantic answers save as drafts with findings. Required means needed for the stated completeness claim, except identity and syntactic shape, which must exist to write a record. No business default is invented.

### Shared fields

| Field | Type | Required or default | Job and links |
|---|---|---|---|
| `says` | text | Required | One meaning; on a decision it is the question, on a term its definition. The term's id supplies its canonical word. |
| `because` | list of ref<pain\|decision> or `unknown` | Default absent on area, ordinary term, pain and foundational constitution decisions; otherwise required or unknown | Justification, not applicability or evidence. Settled foundational constitution decisions are reason roots. A modeled term's facts inherit its reason or their consuming flow's reason. |
| `src` | list of Source records | Default empty | Optional observed locations and revisions; never agreement. Accepted on all seven kinds. |

### Every kind and its own fields

Shared fields above apply to every row. These are all additional top-level fields; there is no open property bag.

| Kind | Pack | Field | Type | Required or default | Job and links |
|---|---|---|---|---|---|
| area | core | — | — | Shared fields only | Own a topic boundary. Membership is placement metadata, not a second link list. |
| term | core | `avoid` | list<text> | Empty | Words not to use for this meaning. |
| term | behavior extension | `facts` | map<stable key, Fact> | Empty | Owned business facts, addressed under this term. |
| term | behavior extension | `states` | map<stable key, State> | Empty | Lifecycle names and initial/terminal meaning; exits are computed from moves. |
| pain | core | `wanted` | text | Absent | Desired result independent of a proposed means. |
| decision | core | `options` | ordered list<Option> | Required for a resolved question; empty draft allowed | Alternatives and sparse effects on any enabled kind. |
| decision | core | `proposal` | Proposal | Absent | Agent recommendation alongside the still-effective answer. |
| decision | core | `applies_to` | list<entry or part ref> | Empty | Subjects constrained by this policy; distinct from changed targets and reasons. |
| decision | core | `uses` | list<ref<parameter>> | Empty | Typed value consumption in policy not already expressed by a condition. Requires numbers for nonempty values. |
| parameter | numbers | `value` | exact number, text, boolean, ordered scalar list, or unknown | Required or unknown | Agreed literal or default; never a measured fact or live runtime value. No floating-point approximation for money. |
| parameter | numbers | `unit` | text or unknown | Required or unknown | Meaning of the literal: EUR, calendar days, time zone, or `one of` for a closed list. |
| actor | behavior | `nature` | human\|ai\|program\|unknown | Unknown | Determines human interaction obligations without guessing from prose. Retained because actor descriptions alone cannot support that check. |
| flow | behavior | `steps` | ordered list<Step> | Empty draft | Actions with stable keys; an empty flow keeps capability-level intent but owes detail. |
| flow | behavior | `entries` | list<Entry> | Empty | External starts and interaction routes, including later human steps. Known callers supply starts without duplication. |
| parameter, decision | verification extension | `verify` | list<Contract> | Empty | Selected executable obligations; no universal proof requirement. |

### Nested records: their full contracts

These structures are real writing cost even though they are not kinds. Each row lists every member, its type, default/requirement and job. A map key supplies identity unless an `id` member is listed.

| Record | Members: type; requirement/default; job |
|---|---|
| Source | `location`: text, required, repository-relative path and optional anchor; `revision`: text, required, immutable inspected revision or explicit unknown. No credentials or execution in a source reference. |
| Fact | `says`: text, required, definition; `source`: Supply, absent, exceptional outside/derived provision; `reads`: list<fact part>, empty, inputs when derived. Modeled writers are indexed rather than repeated here. |
| Supply | `kind`: external\|derived, required, supply mode; `ref`: ref<actor> or unknown, required for external and absent for derived, provider. Derived inputs belong to Fact.reads. |
| State | `says`: text, required, meaning; `initial`: boolean, false, entry state; `terminal`: boolean, false, no further move owed. Multiple initial states require an entry condition selecting one; missing selection is work. False does not mean the choice was approved. |
| Option | `id`: stable key, allocated once if omitted, identity; `label`: text, required, standalone answer; `sets`: map<entry ref, sparse patch or null>, empty, proposed changes; `delegates`: Grant, absent, bounded authority; `defers`: list<entry or part ref>, empty, work explicitly postponed. |
| Proposal | `chose`: local option ref, required, recommendation; `why`: text, required, preference rationale; `heard`: text, absent, paraphrase of what was heard when it grounds this proposal. |
| Grant | `targets`: list<ref<decision\|area>>, required and nonempty, explicit allowed scope; `when`: Condition, absent, limits on that scope. Scope binds the displayed area membership; future additions require renewed authority. No implicit subdelegation. |
| Step | `id`: stable key, allocated once if omitted; `who`: ref<actor> or unknown, required, performer; `does`: text, required, action; `to`: ref<actor\|flow>, absent, initial work recipient; `waits`: boolean, false on a handoff, continuation ownership; `uses`: list<ref<parameter>>, empty, other literal consumption; `reads`: list<fact part>, empty, unconditional inputs; `writes`: list<fact part>, empty, unconditional provision; `mode`: automatic\|choice\|call\|unknown, inferred only for declared call or one unconditional continuation, otherwise unknown; `consequential`: boolean or unknown, unknown, whether omission of outcomes is unsafe; `outcomes`: ordered list<Outcome>, absent, explicit ways to continue. |
| Outcome | `id`: stable key, allocated once if omitted; `label`: text, required, domain result or offered action; `to`: Destination, required or unknown, continuation; `when`: Condition, absent, selection/permission guard; `after`: ref<parameter> or unknown, absent, elapsed wait before this outcome; `reads`: list<fact part>, empty, conditional inputs; `writes`: list<fact part>, empty, conditional provision; `moves`: list<Move>, empty, performed lifecycle changes; `covers`: list<callee outcome part or `failure` or `silence`>, empty, results handled by this call continuation. |
| Condition | `text`: text, required, predicate in plain English; `uses`: list<ref<parameter>>, empty, literal inputs; `reads`: list<fact or state part>, empty, business inputs. Predicates are not an executable expression language. |
| Move | `of`: ref<term>, required, lifecycle owner; `from`: list<state part> or unknown, required, permitted source states; `to`: state part or unknown, required, destination. Both sides must belong to `of`. The containing outcome is the performing action. |
| Entry | `id`: stable key, allocated once if omitted; `source`: Start, required, cause or interacting actor; `to`: step part, first step by default, target; `via`: text, absent, screen/command/message route; `when`: Condition, absent, access or resume condition. A later interaction entry grants no external restart unless its Start says start. |
| Start | `kind`: start\|interaction\|event\|schedule, required, start versus encounter; `ref`: ref<actor>, outcome/state part, or ref<parameter> respectively, required or unknown, actor/event/schedule. Start and interaction require an actor; schedule requires numbers. |
| Contract | `runner`: text, required, declared executable adapter/test identity; `inputs`: list<entry or part ref>, required, values/policies exercised or compared. The containing parameter/decision is always an implicit input. Runner bindings belong to repository configuration, never arbitrary shell from KB text. |

Destination is a tagged value: `{step: part}`, `{flow: ref<flow>}`, `{actor: ref<actor>}`, `{complete: domain-label}`, `{decision: ref<decision>}` or unknown. Each has exactly one tag. This is one union, not six optional fields or a new kind. A flow destination transfers responsibility; `Step.to` is a call whose results return. An actor destination establishes delivery responsibility only; handling remains owed until an action or an owner-approved bounded decision supplies it.

Unknown can stand for a missing semantic member of these records, including a target or a timing value. It cannot stand for entry identity or disguise an invalid field type. Lists and maps may be incomplete drafts. A broken typed reference is a saved C1 finding, not an invented target.

Automatic outcomes are ordered first-match branches with exactly one final unconditional fallback. Choice outcomes are offered to the actor and may have permission guards; timed outcomes can coexist with either mode. A call handles each declared callee completion, failure and silence. `waits: true` never waives those obligations. A silence outcome has a duration parameter or points to an owner decision explicitly accepting an unbounded wait.

Omitted outcomes show a draft continuation to the next step. It counts as ordinary sequencing only for an explicitly nonconsequential local step; interaction, call, writes, moves or unknown consequentiality require explicit coverage. The last step never silently completes. Capture procedure must identify money and irreversible actions hidden in prose; the checker cannot infer them reliably.

No fact schema, general effect transaction language, screen tree or handler catalog returns. Business absence, multiplicity, calculation, rounding and atomicity rules live in applicable decisions when necessary. Source observations do not establish intent. A globally declared writer does not prove every path supplies its readers.

## Behavior: every check, refusal and status

Check families are a navigation aid, not a claim of ten simple conditions. The identifiers below name **33 separately specified obligations**, including two optional verification obligations. Shared traversal does not erase their cost. Each finding reports subject, missing fact, responsible party and next action. Syntactic corruption and forbidden writes are refused before saving; missing semantic knowledge is saved and reported.

| Family and pack | Obligations and the hole each catches |
|---|---|
| C1 References — core, extended by enabled packs | **C1a** entry/part links resolve to a live target of the permitted kind; catches dangling/wrong-kind links. **C1b** local identity belongs to its parent; catches cross-term state moves and misbound outcomes. **C1c** source form/revision and inspected location are valid; unavailable revision is reported not checked, never silently current. **C1d** every used feature has its pack enabled; catches silently unchecked data. |
| C2 One home — core | **C2a** live and removed identities are unique and reserved; catches aliasing and reuse (also R1 on a new write). **C2b** canonical vocabulary/fact definitions have one owner; catches duplicate definitions, not an actor and term sharing an ordinary word. Semantic synonyms still need human judgment. |
| C3 Vocabulary — core | **C3a** avoided words in domain ids, parameter names and authored behavior are reported with the canonical term; catches vocabulary drift. Token/scope matching, not substring bans on ordinary English; ambiguous matches need review and never block answer capture. Code scanning is an optional view, not a claim that all code obeys the vocabulary. |
| C4 Reasons — core | **C4a** nonfoundational decision, actor, parameter and flow have a reason or explicit unknown; catches unjustified additions. **C4b** reason chains reach a pain, settled constitutional decision or unknown; catches cycles with no independent root. Unknown creates owner work. **C4c** modeled facts/states inherit a connected term/consumer reason; catches abandoned data while exempting ordinary glossary words. |
| C5 Behavior coverage — behavior | **C5a** nonempty behavior has a declared/derived start and reachable steps/outcomes; catches unreachable refunds and empty capabilities claiming completeness. **C5b** branch mode, guards and automatic fallback are explicit; catches alternatives without selection meaning. **C5c** explicit completion or designed continuing responsibility is reachable; catches dead ends and closed responsibility-free cycles. **C5d** calls cover every callee completion plus failure and silence, for waiting and detached calls; catches the delegate hole. **C5e** actor result delivery names a handling action or an explicit owner decision; catches “failure goes to manager” without a response. **C5f** timed waits name a duration, or an explicit unbounded-wait decision; catches unspecified silence deadlines. **C5g** states have explicit initial/terminal meaning, reachable performed moves and onward responsibility for nonterminal states; catches orphan lifecycle states, unselected multiple starts and moves from terminal states. **C5h** human steps have matching interaction routes and actor/guard restrictions; catches steps nobody can reach through the product. **C5i** consequential or unknown-consequence steps have explicit outcomes; catches implicit success on money, calls, writes and irreversible changes. |
| C6 Supply and consumption — numbers/behavior | **C6a** parameter values/units are known or linked to an unresolved choice; catches guessed numbers and missing units, including incompatible numeric/list/unit shapes. **C6b** declared parameters have consumers; catches unused policy values, counting policy uses even without behavior. **C6c** consumed facts have a modeled writer, external source or derived inputs; catches unsupplied vaccination facts and source-free derivation cycles. This is global coverage, not path-sensitive analysis. |
| C7 Pain response — core | **C7a** a pain has a proposed/current remedy citing it, or an explicit owner deferral; catches recorded pains with no response. A proposal is labelled provisional. A link cannot establish real pain relief. |
| C8 Alternatives — core | **C8a** a decision has two meaningfully distinct alternatives or a typed fill-in slot in an option patch; catches a question with no choice. **C8b** proposal/answer choices resolve and their effective patches are intelligible; catches missing picks, invalid fill-in binding and inconsistent patches. Sparse options need not touch identical fields. |
| C9 Authority and prescriptions — core | **C9a** approval comes from an answer event, never edited fields; catches fabricated authority. **C9b** agent answers match an effective owner grant, bound scope and conditions; catches scope expansion and self-delegation. **C9c** conditional answers activate only the policy actually approved; catches unconditional effects from an unresolved hedge. **C9d** active target-field prescriptions are compatible or explicitly superseded; catches two live fees without forbidding independent policies on one entry. |
| C10 Reviewed meaning — core | **C10a** current candidate meaning matches effective approval or returns to review; catches post-yes edits. **C10b** answered cards and their effective targets match their displayed receipt; catches stale approvals, unseen effects and incomplete removal history. A newly attempted stale operation is refused as R2. |
| V1 Executable contract — optional verification | **V1a** declared runner/inputs are available and their result is bound to the current policy, inputs and code snapshot; catches stale, absent and unavailable evidence. **V1b** an explicitly requested run passes its declared contract; catches runtime behavior that still uses the old agreed value. Ordinary check does not execute code. |

Behavior loops are legal if they have a modeled exit or an explicit, designed continuing responsibility. Initial/terminal markers are deliberate semantics, not inferred from missing edges. Guard truth and actual operational progress are not proven. A C5 dependency pointing to an unresolved decision remains visible as owner work; it is not a completed path. An owner can explicitly tolerate a bounded gap, but that does not fabricate a missing handling action.

| Refusal | Exact boundary |
|---|---|
| R1 Malformed input | Cannot parse/identify the batch, unknown field, wrong structural type, reused permanent identity, invalid format/pack configuration, invalid identity conversion. No partial write. Imported malformed files are also diagnosed by check. |
| R2 Stale inspected content | Missing/changed baseline for an existing target, decision, authority grant or displayed card. Re-show the changed content; never silently rebase an approval. |
| R3 Unauthorized write | An agent edits tool-owned authority/history, answers without the owner's choice or a valid delegation, destroys approved content without reviewed authority, or applies semantic conversion as already agreed. |

Three refusal classes keep detailed error messages. Unknown business answers, missing sources, missing routes, vocabulary issues and incomplete alternatives are findings, not R1. Ordinary I/O failure reports failure and rolls back; it is not a fourth business refusal.

| Computed status | Means |
|---|---|
| to ask | An unresolved decision, fill-in or unknown needs the owner. |
| waiting | Candidate wording/effects are proposed or changed since approval. |
| hole | An active check obligation is unsatisfied; say whether agent or owner can resolve it. |
| parked | An effective owner option explicitly defers this work. Empty effects alone never park anything. |
| settled | Current meaning is approved and has no outstanding applicable work, within the named packs and inspected snapshot. Not “implemented” or “proved.” |

Show all applicable work and statuses. Compact card priority is hole, to ask, waiting, parked, settled; settled is exclusive of unresolved work on the same subject. Parking one question never hides another hole. Display total waiting, owner questions and agent-fixable findings separately; they overlap and are not additive.

## Mechanisms: six commands and one authority path

All commands have nonmutating generated help; unknown flags fail. Read commands default to the worktree and accept the same explicit snapshot selector. Results name snapshot, format and active packs. An unavailable snapshot is an error, never an implicit fallback to HEAD. These are command contracts for v2, not claims that these flags exist today.

| Command | What it does |
|---|---|
| `put` | Preview or atomically save a checked batch of creates, patches, relocations or removals. Existing records name the `seen` fingerprint; creates assert absence. A relocation changes placement, not id. Empty-base bootstrap uses an ordinary batch and default core configuration, without invented owner agreements or integration edits. Semantic drafts save with findings. Approved removals wait for an answer to a decision with a null effect; unapproved draft withdrawal still records a reason and snapshot. |
| `answer` | Echo a show/review receipt, select options or fill slots, and record a live paraphrase. One or many cards use the same transaction. Owner approval, effective patches, history and exact meaning are saved together. A delegated answer names the grant; notes never smuggle authority. |
| `review` | Select owner questions and proposed/changed sentences, display effective changes and current policy, and issue the receipt. “Yes all” covers exactly its ordered card set. Reopened questions are distinct cards. Read-only: generating a receipt is not an agreement or a stored round. |
| `show` | Open with constitution, canonical words and work counts; inspect an entry/area, history, changes between snapshots, reverse impact, outstanding work or disclosure/read-back. Also show generated kind/pack help. Current policy and proposed replacement are separate. |
| `find` | Search words and permanent ids across live meanings, prior answers and removed snapshots. A hit says whether it is current, superseded, rejected or removed. |
| `check` | Diagnose every applicable obligation and owner wait on the chosen snapshot. Return nonzero while findings remain; report agent work separately. An explicit verification mode runs only declared trusted contracts and reports pass/fail/not-run/unavailable with exact inputs. Plain check reads recorded results without executing them. |

### Atomic approval, sparse alternatives and history

`put` changes the candidate base. It cannot overwrite the effective approved snapshot: a proposed edit remains visibly pending. Builders read current approved policy by default and can opt into labelled candidates. A changed approved entry is retained in history while its replacement is debated. Approved deletion and semantic replacement require a displayed option, never direct destructive `put` authority.

One receipt binds ordered cards, displayed question/options/proposal, exact effective changes, relevant target baselines, pack scope and granting authority. It is content-bound, not a bearer permission. Under one writer lock, `answer` validates it, checks authority, and commits the chosen candidate changes and answer event together. Stale batches fail whole; unchanged cards may then be shown and answered separately. Bare yes without a receipt cannot expand to a new queue.

Options are sparse patches, not repeated whole entries. A fill-in is a typed placeholder inside a patch; answer validates the value before preview/application. The typed slot uses the target field's declared type, not a new arbitrary schema. Null is a deliberate removal, never a blank to fill.

When switching options, recompute the whole effective change from the reviewed pre-choice baseline: show which previous effects persist, which revert and which are replaced. A field omitted by the new option cannot silently inherit an accidental old effect. Unrelated later edits survive only when outside that change's ownership and explicitly represented in the preview. A different decision displacing a current prescription names the superseded event and target fields; timestamps alone never choose policy.

One portable tool-written history retains answers, removals, target baselines, reviewed snapshots, authority and supersession. It is stored with the base, including before any commit; no automatic Git action occurs. Current chosen option, said paraphrase, agreement, removed-id index and disclosure queue derive from it. An event is immutable; a correction appends an event. Removal preserves content, reason and id reservation. No compaction until exact meanings and references are durably recoverable; a random commit existing is insufficient.

The tool record contract is deliberately counted separately from authored fields:

| Record | Members, types and defaults |
|---|---|
| History envelope (9) | `id`: generated stable event id; `operation`: put/answer/remove/convert; `at`: generated instant; `where`: session text or explicit unknown; `by`: authenticated owner/agent identity; `before`: immutable content references, required; `after`: immutable content references, required; `receipt`: Receipt or absent for ordinary put; `detail`: Operation detail. These are required except as stated; snapshots are retained in the same history. |
| Operation detail (8) | `choice`: decision/option refs or absent; `said`: live paraphrase, required on answer; `note`: optional condition/hedge; `delegated`: effective grant event ref or absent; `supersedes`: event+field references, empty; `reason`: removal/conversion reason, required on those operations; `condition`: effective/pending, effective unless a note leaves meaning unresolved; `disclosed`: owner acknowledgement ref or absent. These are tool-owned data, never patched by agents. |
| Receipt (7) | `cards`: ordered card ids; `meaning`: displayed-content fingerprints; `targets`: relevant baseline fingerprints; `effects`: exact effective-change fingerprints; `scope`: snapshot plus active packs; `authority`: grant fingerprints or owner path; `integrity`: tool-checkable content binding. All required, including explicit empty values where irrelevant. |

A receipt does not prove the caller is the owner. Identity comes from the interaction/adapter boundary; arbitrary CLI text cannot turn an agent into the owner. A condition that the tool cannot resolve is retained immediately as pending, shown back for clarification, and activates no new unconditional effects. Previous unambiguous policy remains current. Delegation cannot exceed the reviewed grant or bypass conditions; the current authority event is rechecked at answer time. Read-back always lists new answers, notes, delegated choices and removals, even after their work is settled. A disclosure acknowledgement records seeing them, not retroactive approval of new content.

### The delegate case

1. Agent writes a flow whose spawn step has `to: actor/worker`, `waits: false` and only `started -> report-id`.
2. C5d finds no continuations for worker success, failure and silence; C5e also rejects a bare result recipient as full handling. A reported worker id is not completion handling.
3. Agent writes the decision “Who handles the delegated run's result?” Options: caller polls; worker notifies; owner explicitly accepts no follow-up. Its effects specify actions and duration, or a bounded accepted gap. The case becomes owner work, with the original missing behavior visible.
4. `review` shows options, consequences and exact affected outcomes. The owner answers with the receipt. `answer` records the paraphrase and applies the chosen continuation design atomically.
5. `check` reruns coverage. Poll/notify paths must still distinguish success, failure and silence, with receiving actions. If no follow-up was chosen, show the accepted limitation; do not claim a handler now exists. Waiting for the worker instead does not erase C5d.

## Extras and boundaries

| Extra or former mechanism | Destination and boundary |
|---|---|
| Capture/elicitation guidance | Search, rival readings, source inspection, ranked questions, fill-ins, hazard prompts, live paraphrase and read-back remain a short procedure. Capture explicitly asks about costly outcomes and who handles a call's result. It cannot grant authority or waive checks. |
| Starter cards, inbox and shared-by-two ritual | Cut as mandatory procedure. Actual ambiguity gets a decision; an intake area remains an ordinary area. A fact has one owner wherever it lives. No automatic pain is invented from a task or code observation. |
| Build guidance | Builders read current policy, implement and test, and raise new decisions for changed requirements. Cut universal stamping, build-status catalog and blanket second-reader/build holds. Selected contracts replace only their declared verification jobs. |
| Board, diagrams and review ranking | Optional projections over the same model. They neither invent edges nor maintain separate work queues or authority. |
| Hooks, agent reminders and MCP/service transports | Optional callers of the six operations. Explicit snapshot input and exact-content approval are core contracts, never adapter-only protections. No auto-installation or Git writes. |
| Existing-code capture | Optional observation producer. Source location/revision supports observed behavior, not an inferred goal or owner agreement. Missing access is reported. |
| Parameter/code projection | Optional trusted adapter feeding a verification contract. A copied constant alone does not establish runtime behavior. Calculation examples include clocks, rounding and boundary conditions when relevant. |
| Conversion | A one-time/version-specific reader emits a previewed normal put batch, stable identity mapping, lost-value report and agreement-preservation evidence. Pure placement preserves meaning; semantic merges and dropped values return for review. Unknown stored format is refused rather than guessed. No permanent generic migration language. |
| History retention and disclosure | Core tool behavior, not an optional renderer. Optional views can format it; they cannot discard intermediate uncommitted answers or reuse removed ids. |
| Source/code utilities | Shared tools own Git reads, hashing, YAML, anchors and test identity when implemented. No substrate rewrite is part of this design. |

The current 57 skill sections are not seven kinds' worth of model data. Their jobs consolidate into capture and build/read guidance plus adapter instructions. No replacement section count is asserted until those skills are actually written. Transport/rendering extras add no ontology; a future feature pack must declare and count its fields and checks.

### What the pet-shop example contains

This is a design illustration, not a pain attributed to the owner and not a real agreement. Exactly one entry of each kind:

| Kind / id | Example meaning and links |
|---|---|
| area/adoptions | Suitable-home placement; owns the other six entries. |
| term/animal | Animal awaiting placement; avoid “stock.” Fact `contact` means the adopter's reminder contact. States available (initial), reserved, adopted (terminal). |
| pain/abandoned-reservations | Reserved animals wait for adopters who do not return. Wanted: animals reach suitable homes promptly. |
| decision/hold-policy | Question: how long should a reservation last? Option short sets parameter/hold to 3 calendar days; option long sets it to 5. Proposal short. Because the pain; applies to flow/adopt; uses parameter/hold. |
| parameter/hold | Value 3, unit calendar days; because the hold-policy decision. The example approved answer would activate this value. Calculation boundaries belong to that policy, not another literal sentence. |
| actor/clerk | Human adoption clerk; because the reservation pain. |
| flow/adopt | Because the pain; entries identify clerk screens. Reserve writes animal#contact and moves available → reserved; wait offers collect → adopted or, after hold, expire → available; all paths have explicit completion. The wait reads contact. |

This example intentionally omits real payment, provider calls and executable proof, keeping one actor and one parameter. Its expiry clock still needs an agreed calculation policy before implementation. The visual example shows the links, not a falsely complete checked fixture. The delegate example separately exercises calls.

## Current part → v2 part

Every current kind and command appears exactly once below. “Cut” removes a representation, with its remaining job's destination stated. Optional means an optional pack or adapter, not silently discarded content.

### All 31 kinds

| Current part | Disposition | v2 part / destination |
|---|---|---|
| actor | Kept, optional behavior | actor, including typed nature or unknown. |
| answer | Merged | Tool history answer event; current answer derived on decision. |
| area | Kept | area; placement independent of identity. |
| attribute | Merged, optional behavior | term.facts and read/write links; scalar storage schema stays in code. |
| capability | Merged, optional behavior | flow before steps are designed. |
| case | Merged, optional behavior | Automatic guarded outcome. |
| choice | Merged, optional behavior | Person-selected guarded outcome. |
| decision | Kept | decision with sparse alternatives and independent proposal. |
| dependency | Merged / cut | Outside behavior → actor; package pins → manifest, no duplicate entries. |
| effect | Merged, optional behavior | Outcome/step writes, moves and destinations; database transaction detail → code, consequential atomicity → policy. |
| end | Merged, optional behavior | Explicit labelled completion destination and call outcome coverage. |
| entity | Merged | term with optional owned facts/states. |
| enum | Merged, optional numbers | parameter with list value and `one of` unit. |
| goal | Merged | pain.wanted; distinct remedy results may be policy decisions. |
| handler | Cut | Code owns implementation; optional verify supplies selected executable bridge. |
| input | Merged, optional behavior | Entry route plus fact writes; business absence rules → decision. |
| interface | Merged, optional behavior | Flow entries for starts and interactions; detailed screen composition → design/code. |
| option | Merged | decision.options. |
| pain | Kept | pain, optionally wanted. |
| principle | Merged | Settled decision in distinguished constitution area. |
| proposal | Merged | decision.proposal; separate from effective answer. Not derived from chosen. |
| quantity | Kept, optional numbers | Renamed parameter, exact value and unit. |
| rule | Merged | Applicable policy decision; literal values → parameter. |
| setting | Cut / merged | Runtime binding → code; agreed default → parameter; override permission → decision. |
| state | Merged, optional behavior | term.states. |
| step | Merged, optional behavior | flow.steps with stable key. |
| term | Kept | term; canonical word is its id. |
| timeout | Merged, optional behavior | Timed outcome with after → parameter. |
| transition | Merged, optional behavior | Outcome-owned Move; reverse state exits derived. |
| workaround | Cut / merged | Adapter detail → code; observable consequence → flow/decision/parameter. |
| workflow | Kept, optional behavior | Renamed flow. |

### All 26 commands

| Current part | Disposition | v2 part / destination |
|---|---|---|
| agent-hook | Optional | Reminder adapter calling show/check. |
| anchors | Cut from ogy | Shared Markdown utility; no requirements command. |
| answer | Kept | answer, single/batch choice and fill-in. |
| check | Kept | check, explicit snapshot and optional contract execution. |
| diagram | Optional | Renderer over flows/states. |
| diff | Merged / derived | show between snapshots for meaning; ordinary repository tools for textual diffs. |
| dropped | Merged / derived | show disclosure/read-back of delegated answers, notes and removals. |
| find | Kept | find, live and removed meanings. |
| glossary | Merged / derived | Opening show: constitution then words. |
| history | Merged | show/find over stable identity and durable history, including uncommitted events. |
| hook | Optional | Gate adapter calling check on the intended snapshot. |
| impact | Merged / derived | show reverse typed dependencies, separating reasons from impact. |
| init | Merged | put bootstrap batch; integration installation remains explicit outside core. |
| kinds | Merged / derived | Generated help through show/help, including nested schemas and active packs. |
| mcp | Optional | Transport over the same six operations. |
| migrate | Merged | Converter produces previewed ordinary put batch; no separate writer. |
| move | Merged | put relocation, preserving stable id and meaning. |
| put | Kept | One atomic candidate writer. |
| remove | Merged | put withdrawal/removal preview; approved removal through answer. |
| reply | Merged | answer with the displayed receipt and card selection. |
| review | Kept | review, exact content and effects before approval. |
| serve | Optional | Local service/board transport with the same authority checks. |
| show | Kept | show, opening context and focused computed views. |
| stamp | Cut | No universal build ledger; check verification mode for declared contracts. |
| status | Merged / derived | show overview from work model. |
| work | Merged / derived | check findings and show work; no universal implementation-status claims. |

## Owner questions: five, with options

These are choices about adopting and prioritizing the settled proposal. No answer is inferred, and this file-only session does not create a review round. If adopted, present them through ogy review before implementation.

| Question | Options and recommended starting point |
|---|---|
| 1. Which packs should a new base start with? | **Core only**, explicitly add behavior/numbers when capturing them (recommended); core + behavior + numbers; a repository-selected template. Verification remains explicitly enabled. |
| 2. May the owner deliberately accept no follow-up for a delegated run? | **Allow a visible bounded exception with stated consequences** (recommended to preserve owner choice); require designed result handling for every declared call. Neither option treats actor delivery as a handling action. |
| 3. Which policies get executable contracts first? | **Selected money/time/permission policies** (recommended); every parameter/policy; none initially. Unverified is displayed honestly in every option. |
| 4. How should semantic conversion losses be handled? | **Keep recoverable old content and review changed meaning in batches** (recommended); keep the old base alongside a manually curated new base. No option silently preserves an agreement across changed meaning. |
| 5. What should be tried before replacing today's model? | **A small end-to-end prototype on one real capture, after explicit authorization to resume evaluation** (recommended); a larger implementation first; retain today's implementation while reviewing this design. No trial is authorized by this document. |

## Counts and accounting

| Surface | Current | Clean-room | Settled v2, all packs |
|---|---:|---:|---:|
| Kinds | 31 | 7 | 7: core 4, numbers 1, behavior 2 |
| Authored fields, including nested members | 110 | 17 claimed, different counting basis | **91** = 36 expanded top-level slots + 55 nested member declarations |
| Check codes / families | 69 codes | 10 checks | **11 families** = C1–C10 + optional V1; **33 obligations**, not equivalent to current code count |
| Refusal classes | 14 | 3 | 3 |
| Computed display statuses | 44 | 5 | 5 |
| Core command verbs | 26 | 6 | 6 |
| Inventoried skill sections | 57 | Not rewritten | Not rewritten; no claimed section reduction |

Field accounting is explicit: seven kinds × three shared fields = 21; kind-owned top-level slots = 13 (term 3, pain 1, decision 4, parameter 2, actor 1, flow 2); verify on two kinds = 2. Total top-level slots 36. Count a shared schema once per host kind at the top, matching the writer's possible fields; count each nested record definition once, not once for every instance or reference.

Nested declarations: Source 2, Fact 3, Supply 2, State 3, Option 5, Proposal 3, Grant 2, Step 11, Outcome 9, Condition 3, Move 3, Entry 5, Start 2, Contract 2 = **55 across 14 record types**. Destination contributes six tagged variants, not six independently combinable fields. Metadata adds **24 tool-record member declarations** (history 9, detail 8, receipt 7), separate from 91 authored fields; five identity/configuration concepts are id, kind, area placement, format version and active packs, plus the constitution-area selector. These are costs, not hidden free fields. Adapter configuration and run-result formats are not finalized here and are not claimed in the 91.

With only core: 4 kinds, 18 expanded top-level field slots and 15 nested declarations (Source, Option, Proposal, Grant, Condition), 8 check families (C1–C4, C7–C10), 3 refusals, 5 labels and 6 verbs. Numbers adds 5 top-level slots and C6; behavior adds 11 top-level slots and C5 plus fact supply obligations. Verification adds 2 top-level slots, Contract's 2 members and V1. Nested core types may contain opaque target references, but cannot silently validate a disabled pack's semantics.

The count does not promise a 91/110 reduction in total complexity. Current 110 includes a different ontology decomposition; v2 also retains authority machinery and qualified graphs. Seven kinds and six verbs reduce repeated choices, while the field and obligation counts expose the protections kept. No latency, token-cost, correctness or owner-effort improvement has been measured.

## Review basis and validation limits

Rival readings were: unchanged clean-room (least structure, loses concrete authority/behavior jobs); PUSH literally (keeps jobs, duplicates state and events); PULL's shared structures (chosen, with typed actor nature and explicit missing-consequence handling retained). The nearest alternatives are inline answer lists and separately authored lifecycle exits. They keep the same jobs but add ownership/retention synchronization. The target end state is a partial reservation model that shows its missing expiry policy and result handler, while an old approved hold remains active during a new proposal.

Prior art searched and opened for this settlement: [RFC 9110 conditional writes](https://www.rfc-editor.org/rfc/rfc9110.html#section-13.1.1), for stale-content checks; [SCXML transitions and finality](https://www.w3.org/TR/scxml/#transition), for guarded lifecycle edges; [SQLite foreign-key actions](https://www.sqlite.org/foreignkeys.html#fk_actions), for deliberate reference handling on removal. These are design analogies, not evidence that ogy needs those implementations or that this proposal works. The first pattern supports conditional mutation; it does not by itself authenticate an owner or define a multi-entry transaction.

Historical findings supporting retention: F19 behavioral structure; F46 sparse alternatives; F47 truthful reasons across organizational boundaries; F48 save answers without wording refusals; F52 missing delegation completion; F58 writable drafts. Limits: F16/F17 no generic-green-suite proof, F25/F55 omissions outside the model, F59 receiver presence without semantic handling, F61/F62 distinct reviewed meaning and authority. Low use, including F18's fixture concerns, never decides necessity.

Binding checklist: looked-up ok; readings ok; sources opened; known names and close alternatives compared; no helpers per the owner's instruction; end state and cited pains read; no new glossary word is treated as agreed. The local elicit skill is used only as a draft-review checklist; its store writes and interview are outside the two-file scope.

Document validation passed: balanced HTML elements, unique ids, resolved accessibility labels, no external resources, four XML-valid SVGs, exact 31-kind/26-command mapping coverage, 33 distinct obligations, five owner questions and the field arithmetic. Headless Chromium rendered all four diagrams in light and dark modes: no overlapping text labels, labels outside the SVG, or text overflowing its box. At a 390-pixel viewport, page width stays 390 pixels and the four diagrams scroll inside their panels. Screenshots were inspected; a crossing return arrow and cramped labels were corrected before the final check.

This is not an evaluation of the proposed model. No product code, ontology or skills were changed, and no product quality gates or behavioral evaluations were run. No KB or eval ledger/metrics writes are authorized; the design remains explicitly untested. The normal `just ogy glossary` launcher failed because this checkout's environment lacks ogy; the supplied sibling interpreter successfully read the glossary and current kind help. No Git or credential access is part of this work.

