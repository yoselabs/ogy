# ogy v3 · What did we agree to build?

## 1. Purpose and jobs

A builder can ask what holds today, why, what would change under a proposal and where the design still has holes. An owner can see the consequences of a choice, answer once and later recover exactly what that answer covered. This is an **untested design**. The twelve owner choices govern it. Five additions marked **agreed (round 6, owner 2026-12-12)** await separate decisions.

Capture the pain, the words people use, policy choices and the behavior those choices require. Check typed links and declared obligations. Keep observations separate from intent, proposals separate from effective policy and selected test evidence separate from both. Builders bring changed requirements back for review. Implementation notes, task progress and builder memory live elsewhere.

No workflow engine, permission evaluator, proof catalog or risk classifier. ogy neither runs a flow nor decides whether English guards are true. It cannot spot every missing requirement in prose, prove a remedy works, or infer readiness from a passing suite. Capture asks about money, irreversible actions, handoffs and failure. Use a decision for real ambiguity. No compulsory starter card, inbox, shared-by-two rule or layer sequence.

## 2. Kinds

All seven are always available. There are no packs. A pain creates no duty to invent a clerk or timer. A call creates work even when its result paths are entirely absent. Resolve every target by type, including targets inside options.

Keep a format version and a designated constitution area. Separate business policy and engineering by area without restricting link direction. Each entry has a permanent base-wide id, kind and area placement. Address it as `kind/id` regardless of file or placement. Append `#facts/key`, `#states/key`, `#steps/key` or `#outcomes/step/key` for a part. Fact and state map keys are stable. The tool allocates and retains local ids for options, steps, outcomes and entries. Reordering never changes identity. Reserve removed ids and keys forever.

A base is a directory containing `base.yml` and `entries/`. Store one YAML document per entry
only at `entries/<kind>/<id>.yml`. The path must match the stored identity. An area move changes placement only. Use the area’s bare id for placement, including on
area entries. Keep nested ids and typed references as defined below. Refuse a mixed or alternative
envelope, missing identity or placement, duplicate keys, path mismatch or repeated base-wide id with R1.
`base.yml` sits beside `entries/` and contains only `format: ogy-v3` and `constitution: area/<id>`.
An existing markerless `entries/` snapshot uses `ogy-v3` and `area/constitution`.
Supply either the base directory or its `entries/` document root; both select the same storage and lock.
The basename `entries` is reserved for document roots: a base named `entries`, including a repository
with that name, must be relocated; nested `entries/entries` is refused.
A base cannot live under any directory named `entries`, anywhere above it, or contain an
`entries` directory inside its document root. A directory named `base.yml` is likewise never a base directory (it holds the envelope slot of the base above). This reserved name is the single overlap rule;
only directory names inside the selected document root are inspected, without following symlinks.

The root mapping contains `id`, `kind`, `area` and the authored fields. It has no outer address key.
For example, `entries/area/adoptions.yml` contains
`{id: adoptions, kind: area, area: adoptions, says: Placing animals in suitable homes.}`
(decision `software/storage/decision/v3-entry-envelope`).

### Field dictionary

Brackets mean a list, braces a keyed map. A kind in a link column or reference type means a typed reference. A subject is an entry or part. A reason is a list of pain or decision references, or explicit `unknown`. A required semantic value may be missing or unknown in a draft. Report it wherever completeness depends on it. Identity and readable structure are mandatory at save. `null` is reserved for removal in a patch. No default expresses owner assent.
A business value that is literally the word `unknown` cannot be written yet.

| Kind | Field | Type | Required or default | Job and links |
|---|---|---|---|---|
| area | says | text | required | Define the topic boundary. Placement supplies membership. |
| term | says | text | required | Define the canonical word given by the id. |
| term | because | reason | absent | Explain modeled data directly or use a consuming flow’s reason. |
| term | src | [Source] | empty | Locate observed usage. |
| term | avoid | [text] | empty | Suggest the canonical word in place of these names. |
| term | facts | {key → Fact} | empty | Own business data read or written by behavior. |
| term | states | {key → State} | empty | Own lifecycle states. Derive exits from moves. |
| pain | says | text | required | Describe what goes wrong and for whom. |
| pain | src | [Source] | empty | Locate evidence of the problem. |
| pain | wanted | text | absent | State the desired result independently of a remedy. |
| decision | says | text | required | Ask one question. |
| decision | because | reason | required except foundational constitution decisions | Justify the choice. A settled foundation can anchor other reasons. |
| decision | src | [Source] | empty | Locate observed practice. |
| decision | options | ordered [Option] | empty draft, required to resolve | Offer distinct choices and effects. |
| decision | proposal | Proposal | absent | Recommend an option while preserving the current answer. |
| decision | applies_to | [subject] | empty | Name what the policy governs, independently of what it changes. |
| decision | uses | [parameter] | empty | Consume values outside guards. |
| decision | verify | [Contract] | empty | Check selected policy behavior. |
| parameter | says | text | required | Name the quantity, setting or closed set that defines a promise, entitlement, restriction or required response. |
| parameter | because | reason | required | Explain why the value matters. |
| parameter | src | [Source] | empty | Locate the observed value. |
| parameter | value | exact number, text, boolean or ordered [scalar] | required or unknown | Hold the effective literal. Keep money exact. Exclude live measurements. |
| parameter | unit | text | required or unknown | Interpret the value, e.g. EUR, calendar days, time zone or `one of`. |
| parameter | verify | [Contract] | empty | Test a selected shared value directly. |
| actor | says | text | required | Identify a participant or provider. Observe participation through flow.src. |
| actor | because | reason | absent | Keep an independent reason even before a flow exists. Derive uses separately. |
| actor | nature | human, ai, program or unknown | unknown | Identify human interactions without guessing from the name. |
| flow | says | text | required | State the result, even before steps exist. |
| flow | because | reason | required | Explain the behavior. |
| flow | src | [Source] | empty | Locate existing behavior and participants. |
| flow | steps | ordered [Step] | empty draft | Describe actions and explicit continuations. |
| flow | entries | [Entry] | empty | Describe starts and later encounters. A caller can supply a start. |

Ask what would become wrong if the value changed while the same job still got done. Name the affected
actor and the rule, input, outcome or deadline they rely on. If that depends on the exact value, use a
parameter even if it occurs once or comes from configuration. Record an observed value with its source.
Leave a missing value unknown. Neither establishes assent.

Otherwise leave the literal in code or configuration. Keep relevant observed behavior and its source on
the flow or decision. Keep any choice about permission, disclosure or cost explicit even when its
implementation uses a replaceable model or provider list. Omit internal polling cycles from the flow
when only the resulting behavior matters. Every modeled wait still owes timing under C5f.
(decision `software/ontology/decision/v3-parameter-line`).

### Nested records

Each row defines one member. A reference to a fact, state, step or outcome names its qualified part. Stable local ids are tool metadata.

| Record | Member | Type | Required or default | Job and links |
|---|---|---|---|---|
| Source | location | text | required | Repository-relative path with optional anchor. Never execute it or include secrets. |
| Source | revision | immutable revision or unknown | required | Identify the inspected version. |
| Fact | says | text | required | Define the datum. |
| Fact | source | actor or unknown | absent | Name an external provider when supply comes from outside. |
| Fact | reads | [fact] | empty | Nonempty inputs declare derivation instead of external supply. Index modeled writers separately. |
| State | says | text | required | Explain the state. |
| State | initial | boolean | false | Mark a starting state. |
| State | terminal | boolean | false | End onward responsibility. |
| Option | label | text | required | Give an answer understandable on its own. |
| Option | sets | {entry → sparse patch or null} | empty | Create, change or remove targets of any kind. |
| Option | delegates | Grant | absent | Give bounded authority through an effective answer. |
| Option | defers | [subject] | empty | Postpone named work explicitly. |
| Proposal | chose | local option id | required | Identify the recommendation. |
| Proposal | why | text | required | Explain the preference. |
| Proposal | heard | text | absent | Paraphrase the owner’s input when it grounds the proposal. |
| Grant | targets | [decision or area] | required, nonempty | Bound authority to reviewed decisions or displayed area membership. |
| Grant | when | Condition | absent | Restrict the grant. |
| Step | who | actor or unknown | required | Identify the performer. |
| Step | does | text | required | Describe the action. |
| Step | to | actor or flow | absent | Call this recipient. The caller retains result responsibility. |
| Step | waits | boolean | false on a call | Distinguish waiting for the result from returning immediately. |
| Step | uses | [parameter] | empty | Consume literals outside guards and timers. |
| Step | reads | [fact] | empty | Read before branching. |
| Step | writes | [fact] | empty | Supply on every branch, including failure. |
| Step | mode | automatic, choice, call or unknown | infer call from recipient or automatic from one unconditional continuation, else unknown | Select how outcomes are taken. |
| Step | outcomes | ordered [Outcome] | empty draft, required on every complete step | Name every next responsibility explicitly. |
| Outcome | label | text | required | Name the result or offered action. |
| Outcome | to | Destination or unknown | required | Continue, transfer, finish or refer to a policy. |
| Outcome | when | Condition | absent | Guard selection or permission. |
| Outcome | after | parameter or unknown | absent | Set an elapsed wait. |
| Outcome | reads | [fact] | empty | Add inputs on this branch. |
| Outcome | writes | [fact] | empty | Supply only on this branch. |
| Outcome | moves | [Move] | empty | Perform these state changes. |
| Outcome | covers | [callee completion outcome, `failure` or `silence`] | empty | Link one call continuation to one or more results. |
| Condition | text | text | required | Describe the predicate in plain English. |
| Condition | uses | [parameter] | empty | Bind literal inputs by reference. |
| Condition | reads | [fact or state] | empty | Identify business inputs. |
| Move | from | [state] or unknown | required | List permitted prior states. |
| Move | to | state or unknown | required | Enter this state. Derive the common term from both ends. |
| Entry | kind | start, interaction, event or schedule | required | Distinguish a fresh start from a later encounter or triggered start. |
| Entry | source | actor, outcome/state, parameter or unknown | required | Actor for start or interaction, outcome/state for event, parameter for schedule. |
| Entry | to | step | first step for starts, explicit for interaction | Identify the entry point. |
| Entry | via | text | absent | Name the screen, command or message route. |
| Entry | when | Condition | absent | Restrict access or resumption. |
| Contract | runner | text | required | Name a trusted test or adapter configured in the repository. No shell from entries. |
| Contract | inputs | [subject] | empty | Identify additional inputs. Always include the host implicitly. |

**Destination** takes exactly one tag. `step` names a local next action, `flow` transfers the job, `actor` delivers it, `complete` gives a domain result in text, and `decision` links a policy governing what happens next. The sixth variant is `unknown`. Delivery alone leaves handling owed. A decision link alone cannot excuse missing work.

Automatic branches run in order by first match with exactly one final unconditional fallback. Choices are offered together subject to their guards. Timers may accompany either. Calls match eventual results through `covers`. A detached call also declares its immediate continuation. An interaction cannot restart a flow. List order never supplies an implicit next step.

Record common effects once on the step and additions on each outcome. A failed launch can retain a request without ever getting a worker id. **P3 · agreed (round 6, owner 2026-12-12)** — display common effects once above branch effects so a reader can inspect what a handler actually receives.

## 3. Checks

Evaluate the fact that creates the obligation even if its answer is absent. A required description left blank or unknown is incomplete in a claim relying on it. Each finding names the snapshot, subject, missing fact, responsible party and next action. “Structure”, “observation”, “approval” and “verification” below identify the only claims each row can block. Hints always print and never block.

| Id | Trigger | Hole caught | Blocks |
|---|---|---|---|
| C1a | Any typed link, local pick, patch target or binding | Missing, removed, wrong-kind or wrong-parent target, including crossed state owners and another call’s result. Resolve creates against the whole proposed batch. | Structure |
| C1c | A Source is supplied | Unknown or unavailable revision, missing location or anchor at that revision. Report what could be inspected without inferring intent. | Observation only; not built (decision software/ontology/decision/v3-proposed-sections) |
| C4a | Nonfoundational decision, parameter or flow | Missing reason. Explicit unknown records the gap but cannot establish completeness. | Structure |
| C4b | A reason chain exists | No path to pain or a settled constitutional root. Unknown ends the search as unresolved. A cycle with an outside root can pass. | Structure |
| C4c | A term owns facts or states | No reason through the term or consuming behavior. A plain definition owes none. | Structure |
| C5a | A flow exists | Empty flow, no external or caller start, or unreachable steps or results. | Structure |
| C5b | A step selects outcomes | Missing mode, unexplained guards or missing, repeated or misplaced automatic fallback. | Structure |
| C5c | Any step or branch, including the last | Missing outcome or destination, bare delivery, or closed cycle with no completion or designed continuing responsibility. | Structure |
| C5d | A call exists, waiting or detached | A declared completion, failure or silence lacks a linked handling action or accepted gap. A recipient alone fails. | Structure |
| C5f | A wait, timer or call silence obligation exists | No known duration or explicitly approved unbounded wait. Timing alone supplies no handler. | Structure |
| C5g | States or moves exist | Missing or ambiguous start, unreachable state or move, nonterminal without onward action, or exit from a terminal. | Structure |
| C6a | A parameter exists | Missing or unknown exact value or unit, or incompatible declared forms such as a scalar for a closed list. No unit algebra. | Structure |
| C6c | A fact is consumed | No step or outcome writer, known outside provider or grounded derivation. A derivation cycle alone supplies nothing. | Structure |
| C9d | Effective assignments overlap | Incompatible prescriptions without explicit supersession of the affected fields. No prose comparison. | Approval |
| C10a | Claiming a candidate or current meaning as approved | Meaning differs from the effective answer snapshot. A pending replacement leaves the old approval intact. | Approval |
| V1a | Evidence is claimed for a selected contract | Missing, unavailable or stale result for the exact policy, inputs, runner and code snapshot. | Verification; not built (decision software/ontology/decision/v3-proposed-sections) |
| V1b | A contract result is requested | The selected test failed or has no passing run. Execute only on explicit request. | Verification; not built (decision software/ontology/decision/v3-proposed-sections) |
| C2b | Definitions or facts appear to compete | Possible duplicate owners. Never auto-merge meanings. | Hint; not built (decision software/ontology/decision/v3-proposed-sections) |
| C3a | Text uses an avoided word | Suggest the canonical term in context. | Hint; not built (decision software/ontology/decision/v3-proposed-sections) |
| C5h | A human acts or a route is declared | Missing route, mismatched participant or unclear access restrictions. | Hint; not built (decision software/ontology/decision/v3-proposed-sections) |
| C6b | A parameter exists | No declared consumer. | Hint |
| C7a | A pain exists | No linked response, proposal or deferral. | Hint |
| C8a | A decision offers choices | Missing alternatives or a single option without a fill-in. | Hint |

### Coverage and choice hints (agreed, slice 9; decision software/ontology/decision/v3-proposed-sections)

C6b retains its existing typed consumer detection. C7a retains linked responses
and effective named deferrals. The work display depends on `defers`: deferral
matches only the named work and leaves structural and approval blockers intact.
Unchosen or pending deferrals do not park work.

C8a reports no options, or one option without an explicit fill-in. It does not
compare options for duplicate effects. The full plain check and parent difference
also evaluate projected options. Severity lives only in `rules.py`.

The fill-in marker is `{fill: name}` at a schema-declared patch field;
it inherits that field's type, has a nonempty
identifier and parses as an unbound `FillValue`. It has the same unresolved
status as unknown; null retains its deletion meaning.
Every declared field in a `sets` target admits a fill except `id`, `kind` and
`area`, including fields nested in records, lists of records and maps of records.
This includes `verify[].runner`, outcome destination tags, movement endpoints,
reasons, prose and entire field collections. A fill replaces a field value,
not a collection element, map key, target address or entry identity. Raw markers
outside patches and malformed markers are refused. Projected typed fills remain
admissible at those same fields; checks treat them as unresolved, not malformed.
`is_known` owns this classification recursively for both sentinels and fills;
literal prose containing the word unknown stays known. Null remains a literal
for deletion approval; evidence also requires present, non-null bindings.
Only this marker exempts a single option. It grants no value, approval or evidence;
a projected unbound parameter value still has C6a and an unbound destination
still has C5c in plain and scoped checks. Matching unbound prescriptions or
recorded bindings cannot satisfy C10a or V1a. Binding, supplied-value type
validation and activation remain later slices. A fill-in is not a reference.

Treating unknown as a fill-in would conflate an unresolved answer with an explicit
input; adding an answer transaction belongs to later slices. The existing typed
comparator, effective view and candidate parser remain their sole owners.
T1 retains five single-option hints, its built call, reason and data blockers,
and no C7a finding. The T1 fold's decision 2 may change who answers these hints later;
slice 9 does not implement grants. Eval: `tests/test_v3_choices.py`, ledger slice 9;
untested as an agent eval.

**P2 · agreed (round 6, owner 2026-12-12)** — extend C5d to require a known result description. An outside actor with no declared completion list would leave success coverage incomplete even after failure and silence have handlers.

### Transaction previews (agreed, slice 10; decision software/ontology/decision/v3-proposed-sections)

`put DIRECTORY --preview --file BATCH [--rev REV]` validates a YAML or JSON list;
preview is mandatory. No storage writer, history event, answer activation or R2/R3
authority claim is introduced. `preview_batch(snapshot, batch)` is the pure API:
a complete detached snapshot plus ordinary full-check findings, or no snapshot
and structured R1 agent repairs. The original snapshot, batch and files stay unchanged.
An invalid member or projected R1 rejects the whole batch. Other findings remain
visible and do not refuse a preview; unknowns, unbound fills and unresolved typed
references remain holes, using `is_known` through the ordinary check.

Each member has `address: kind/id` and exactly one mapping: `create`, `patch`,
`move`, `withdraw` or `convert`.
Creates supply their fields, with id and kind derived from the address; patches
require an existing address. Omitted fields stay untouched, mapping members merge,
ordered lists replace whole and null removes a field. Identity cannot change.
Duplicate addresses, existing creates and base-wide id collisions are R1, including
case folding and canonical Unicode equivalents. The shared collision normalizer
owns this comparison. Removed entry ids and qualified keys derive from durable
event transitions; `Snapshot.reserved_ids` and `reserved_parts` are their reader views.
Area placement requires a known id in both loading and preview. Identity fills remain refused.

`move: {area: <id>}` changes placement only. `withdraw: {reason: <text>}` removes
a draft and retains its exact content. `convert` carries the ordinary sparse
patch, with a required member `reason`; conversion never changes identity or
supplies assent. Qualified losses through a patch also retain a removal event;
an optional member `reason` names their reason, otherwise it is explicitly unknown.
Preview lists the displaced content and reasons before publication. A version-specific
reader can supply these ordinary batches; the v1 reader is Phase 4 work.
Projected creates use the same reservation and collision check as direct creates.

Optional member `fills: {name: value}` binds named patch-field markers once before
preview, without approving them. Unused names are refused. Supplied values inherit
the exact field schema, including nested option effects; no current value determines
a type. Missing inputs retain their marker, and identity fills are refused even when
an input is supplied. Type-sensitive identity comparisons use `same_literal`.
The ordinary shape parser validates imported options with the same sparse patch
validator. No fill is a reference and no binding executes or activates an option.

Rival readings: build persistence now, extend load checks alone, or expose the pure
validator through a preview-only put. The last fits the slice's explicit scope because
`deterministic-first` keeps integrity computable and `one-owner-per-fact` reuses the
schema and full check. Load-only validation misses batch atomicity; persistence
would add an unspecified storage contract. Prior art opened: [RFC 7396 §2](https://www.rfc-editor.org/rfc/rfc7396.html#section-2),
whose sparse mappings, whole lists and null deletion match existing `Record.patched`.
No KB decision or owner answer is recorded. Deterministic validation:
`tests/test_v3_transactions.py`; untested as an agent eval.

### Refusals

| Id | Refuse when | Preserve |
|---|---|---|
| R1 | Unreadable format, invalid shape, unknown field, wrong patch or fill-in type, identity collision or reuse, or a batch that cannot be applied atomically | Return the specific error and original input. Unknown business answers and unresolved references can save. |
| R2 | An inspected target changed, a create collides, or the displayed review binding is stale, missing or altered | Identify changed cards. Ignore unrelated edits. Re-display before retrying. |
| R3 | A write fabricates approval, edits protected history, activates an unresolved condition, exceeds authority or directly replaces approved meaning | Preserve the effective baseline. A proposal or pending account can still be recorded separately. |

Reject the whole transaction and retain the previous base. Never report malformed input as saved. Apply the same integrity validators to imported records and historical receipts against their original snapshots.

### Computed work

| Status | Meaning on this snapshot |
|---|---|
| hole | A structural obligation remains unsatisfied. |
| to ask | The owner must supply a choice or value. |
| waiting | A proposal or change awaits assent or clarification. |
| parked | An effective owner deferral names this work. Its holes remain visible. |
| settled | Approved meaning has no applicable unresolved work. Implementation and proof remain separate. |

Use table order for a compact headline. Show all applicable labels, with settled exclusive. Print waiting, owner questions and agent repairs separately. Counts overlap. A pending answer and a test result are separate facts.

#### Computed work display (agreed, slice 13; decision software/ontology/decision/v3-proposed-sections)

Count work items, not unique entries: each structured finding is one obligation;
each decision has a separate pending proposal/answer or unanswered question item,
and surviving effective answers have their own meaning items. This lets effective
five days be settled while proposed three days waits. A proposal matching the
effective pick and effects creates no new waiting item; changed effects under the
same option id still wait. No status is stored or accepted as YAML.
Projected findings under a waiting option also carry waiting. Deferral matches only
the named work and its qualified parts; it never clears a finding or changes its party.
The decision's own proposal, pending answer or question also carries parked when
an effective deferral names it, alongside any waiting or to ask label.
Unknown reasons stay hole / agent research, using the finding's existing routing.

Only effective, known prescriptions that match current content can be settled, with
no applicable unresolved structural, integrity or approval finding. Unchosen option
holes, including a changed candidate reusing the approved option id, do not
unsettle the effective meaning. A contract is a declaration; its checks are deferred
(decisions `software/ontology/decision/v3-proposed-sections` and `software/ontology/decision/v3-ready-unbuilt-checks`). No declared contract or missing result answers a proposal.
The display says **settled on this snapshot**, under a proposed display header;
plain-loaded picks still have no receipt-validated claim of owner assent (rows 19/21).
This does not change check findings, readiness closure or exit codes.

Rival readings: one label per entry, overlapping labels on one entry, or separate
work items for findings and decision facts. The third preserves the shop example
and follows `deterministic-first` because existing findings and effective facts
compute every label; no new approval or authority mechanism is added. No display
would omit the required statuses. Prior art opened: Kubernetes
[Pod conditions](https://kubernetes.io/docs/concepts/workloads/pods/pod-lifecycle/#pod-conditions)
distinguish multiple observed conditions from a summary phase; its statuses are not
adopted. Existing ogy finding identities and effective prescriptions own the facts.
Untested as an agent eval; deterministic scenarios live in `tests/test_v3_work.py`.

## 4. The three barriers

1. **Save.** Only R1–R3 refuse. Save partial facts, unknowns, missing outcomes and hedged answers. Return all applicable diagnostics.
2. **Hand over.** Plain `check` fails only for integrity faults. If structure, identity or approval history is corrupt, hand over the diagnosis and affected scope without claiming a trustworthy base. Otherwise show unfinished work, who can resolve it, accepted limitations and hints. An agent can hand off an incomplete design.
3. **Claim readiness.** Name a subject, snapshot and claim. Fail on integrity faults or applicable blockers from built checks. Report structural completeness and current approval independently. Unconditionally name all six agreed but unbuilt checks on every readiness claim, for example `not checked: V1a evidence freshness (not built)`. Unbuilt checks do not change the exit code: a claim covering built checks can exit 0. Outside work and hints stay visible without vetoing this claim. Never interpret exit zero as universal correctness (decision `software/ontology/decision/v3-ready-unbuilt-checks`).

**P4 · agreed (round 6, owner 2026-12-12)** — follow dependencies from the named flow across areas, explain each inclusion and group findings by obligation. One missing timeout could carry hole, to ask and waiting together. Changing a remote worker’s completions would reopen the caller’s coverage even without an edit to the launch.

### Barrier display (agreed, slice 14; decision software/ontology/decision/v3-proposed-sections)

Plain `check` now exits zero for ordinary C-findings and unanswered
work, waiting, accepted limitations and hints. Integrity findings still exit 3;
usage is 2, an unavailable entry is 4, and a blocked named claim is 1. Integrity corruption is global, even outside a readiness closure, and prevents any
trustworthy base claim. The existing batch preview alone determines save eligibility; no writer
or second validation path is introduced. Refused candidate checks retain all diagnostics.

Readiness reuses the full built check, its effective-reference fixpoint closure and
explicit C10a selections. It introduces no blanket approval request: unselected
approval prints `not requested`. A claim covers built checks only. Every readiness
claim unconditionally prints this fixed list once, in this order, regardless of
its declarations, scope, effective answers, projections or integrity findings:

```text
not checked: C1c source inspection (not built)
not checked: V1a evidence freshness (not built)
not checked: V1b selected execution (not built)
not checked: C2b definition hints (not built)
not checked: C3a avoided words (not built)
not checked: C5h route hints (not built)
```

Readiness never runs these six checks; disclosure requires no applicability
analysis and does not change the exit code (decision
`software/ontology/decision/v3-ready-unbuilt-checks`). Source and contract fields
remain declarations; inspection, evidence claims, execution and the three hints
are not built. Separate result sections
name structure and approval. Exact current meaning, recorded prescriptions and
choices accompany each obligation, including satisfied entries. Work
labels overlap within an obligation. Every inclusion has a dependency path; outside
work remains visible without vetoing the scoped claim, except global integrity.
Scoped option differences retain their applicable blockers: a proposed three-day
projection can fail an explicit approval request against recorded five days without
changing five days in the base. The display separates candidate choices from that
recorded meaning; it does not filter out projected C10a findings.
Loaded choices and synthetic effective answers are labelled not receipt-verified.
Exit zero explicitly covers only the printed scope and requested claims.

Rival readings: silently claim approval for every field, retain explicit requests,
or postpone the display. Explicit approval requests are narrowest because `one-owner-per-fact`
and `deterministic-first` preserve the existing check's selection contract. Blanket
approval would change C10a's trigger; postponement would omit this slice's acceptance.
Prior art opened: [SLSA provenance](https://slsa.dev/spec/v1.2/provenance) distinguishes
verifiable production information from an unsupported claim; the local explicit
approval requests and computed work supply the implementation.
No new approval, authority or receipt mechanism is introduced. Deterministic validation
and the old exit-code dependencies are recorded in `evals/P3-readiness/README.md`;
untested as an agent eval. No KB decision is answered.

### Working-copy reader lock (agreed, slice 16)

A v3 working copy is used by one operating-system account. The reader and writer
share that account's lock; working copies shared across accounts are unsupported
(decision `software/ontology/decision/v3-working-copy-accounts`, option `one-account`).
Within this boundary, a working-copy read sees a complete old or new base, or an
explicit busy result. Established bases without undo take nonblocking shared
`flock(LOCK_SH)` on the same `<digest>.lock` inode every writer locks exclusively
(`ogy-bcmm7`). Readers overlap without a fixed capacity, including nested reads
with independently opened descriptors in one process. Binaries from before this
change, which used reader slots (PR #156 only, merged 2026-12-15), must have exited
before a new binary writes; every later version excludes all other versions through
one kernel lock. The coordinator accepted this one-time upgrade boundary because
v3 has no long-lived processes yet: v3 runs as short-lived CLI commands and MCP
still serves v1. Pre-slot `ProcessLock.acquire_exclusive` writers are excluded by
the shared inode in either acquisition order.
Publication serializes mutable candidates once with `any_yaml.dump(...).encode("utf-8")`.
Required and observed destinations are inspected before byte-identical files are
filtered out. Only changed mutable paths receive before-bytes, mode and a full
64-character `content_digest.digest_bytes(..., length=64)` after-image digest.
Live replacements preserve permissions. History-only publication still journals.
One `restore_path` rule serves live rollback and interrupted recovery: matching
before-bytes remain untouched, including metadata; matching after-bytes restore
exact before-bytes with mode set before replacement, or unlink an owned creation.
A readable third value, including independent absence, survives with a deterministic
path notice on CLI stdout and MCP output. It is retired from the journal immediately;
subsequent reads and puts continue. Unreadable paths retain only unresolved mutable
work plus immutable cleanup evidence. Recovery refuses with the affected paths and
retries on the next read. Owned immutable content survives when a merged event still
references it. Notices are snapshot metadata, never semantic findings (`ogy-d5grl`).

This is byte ownership: an independent writer installing identical after-bytes is
indistinguishable from the interrupted writer and may be rolled back. Independent
identical creations and removals have the same limit (`ogy-31086`). External writers
must finish before recovery; comparison and restoration do not exclude a simultaneous
non-cooperating filesystem writer. Process interruption is covered; power-loss durability
of the temporary mode change is not claimed.

The strictly validated journal has one versioned sequence envelope. New readers
refuse older or malformed journals before mutation, naming the journal and saying
"written by an older ogy"; old readers reject the sequence before their mapping lookup.
No older binary may share a base with a pending journal. This upgrade boundary is
accepted because v3 has no production long-lived users yet. Inspection and owner
reconciliation of unresolved or old journals remain `ogy-sqlcp`; no recovery maintenance
command is built here.

Writers retain their exclusive lock through publication and rollback. Readers
never wait on writers; contention retains the existing busy text and exit code 3.
Nested writes, including a write inside a shared read, are refused. Writer
starvation is not a concern for short CLI reads; no writer-priority queue is added.
Process death releases the locks. The small local flock adapter exists because
shelf process-lock has no shared mode; `ogy-sjk4v` tracks promoting it.
Shared holders write no holder record: an empty or stale record is informational
and does not determine exclusion. Descriptors use `O_RDWR|O_CREAT`, mode `0o600`,
are non-inheritable, and close on every exit.
Unmarked or undo-bearing reads retain exclusive writer ownership because loading
may recover files. Marker and undo classification is rechecked under shared
ownership; newly discovered recovery work releases shared ownership and attempts
exclusive acquisition nonblocking before proceeding. Already-locked internal reads reuse the same reader without another
lock (decision `software/ontology/decision/v3-reader-consistency`, option `reader-lock`).
The per-account lock does not coordinate readers or writers in different accounts.

`OGY_V3_LOCK_HOME` replaces the entire lock metadata directory (merged `ogy-oarel`,
PR #152, superseding `ogy-nemga`). Unset, it remains the OS account home's
`.cache/ogy/v3-locks`, independent of `HOME`, XDG and temporary-directory settings.
The override must be non-empty, absolute and normalized, without `..`; invalid
values fail in `lock_home()` before filesystem inspection. Base lock,
registration lock and undo paths derive from that root. The override retains
ownership, private-mode and symlink protection checks; all contenders for a base
must use the same directory. Pytest gives each session
and xdist worker a private directory inherited by spawned children, removes its
retained lock files at teardown and checks for leftovers. Exclusive acquisition (writer
and registration) uses one identity-verified helper: a fresh
random nonce goes in the public ProcessLock metadata; after acquisition, the public
holder record at the pathname must match our pid and nonce. Missing or different
identity releases the handle and retries, at most eight times, then reports busy;
a pre-opened orphan inode never admits protected work. Shared acquisition instead
compares `os.fstat(fd)` device and inode with the pathname after locking, retrying
if missing or replaced, with the same eight-attempt bound. This is the shared
path's identity check alongside `ogy-jaewa`'s exclusive nonce handshake.
Normal release retains base and registration metadata.
`ogy3 locks prune [--older-than SECONDS] [--dry-run]` streams recognized lock files,
samples mtime against a default one-day cutoff, takes a read-only nonblocking
exclusive flock through the fd/path identity helper, skips held or replaced candidates, and unlinks while holding verified
ownership. Undo siblings and unknown files are never pruned. Counts report scanned,
eligible, removed, busy, fresh and changed files. Dry runs use a read-only,
nonblocking exclusive flock probe, so shared readers also count as busy; shelf's
shared probe cannot detect shared holders. No file is created, written or unlinked;
holder bytes and mtime remain unchanged. The dry-run probe takes a real exclusive
lock for an instant, so it can transiently cause busy results in other commands.
Both modes compare the opened descriptor's device and inode against the original
age sample and count a replacement as changed, preserving it. `--older-than 0`
includes freshly used files. Age is an eligibility sample before acquisition, not proof of
safety. Stop all older ogy binaries before the first prune: every concurrent contender
must perform identity verification. Then prune may run beside current readers,
writers and other pruners; a killed holder needs no stale-lock breaking. The account
maintenance verb is CLI-only; both MCP transports retain their six knowledge-base
verbs (`ogy-jaewa`).

Unmarked working copies and bases with retained undo also take the account's
registration lock, after their base lock, and retain both through first publication,
rollback and interrupted publication recovery (`ogy-5188b`). Acquisition rechecks
the pure working-root boundary after taking the locks: an earlier scan cannot
authorise a later write across a newly registered containing base. Retained undo
reserves registration even when the marker exists, because rolling back a first
save can remove it. Contenders queue on registration; its informational holder
record never decides whether an acquisition is safe. Marked bases without undo
take only their exclusive or shared base lock and remain concurrent with unrelated registration.
This uses the existing lock primitive and bounds account-wide serialisation to
bootstrap and recovery. Acquisition always orders base before registration; base
acquisition is nonblocking, and a registration holder already owns its base and
takes no further base locks. Thus no holder can wait on a contender's base, and
refusals unwind partial acquisitions. Internal already-locked reads and snapshot
opening retain the same path.

### Stale inspection (agreed, slice 11; decision software/ontology/decision/v3-proposed-sections)

`preview_batch` also accepts `{members: [...], inspection: {...}}` through the existing
preview-only CLI. A plain member list retains slice 10 behavior and returns
`preview_only=True`, `can_save=False`. An envelope defaults to save validation;
`preview_only=False` explicitly requires it for either input form. Every patch needs
its target in `targets` with a matching `seen`, and every create needs its address in
`absent`. Missing, empty or partial coverage fails R2. An explicit `preview_only=True`
permits incomplete coverage but can never return `can_save=True`. No durable inspection
store exists yet: the batch carries these records; they establish freshness, never assent
or proof that a display occurred. Trusted receipts remain slice 21.

Inspection has three optional lists (omitted means empty):

- `targets`: `{address, seen}` for each inspected subject. `seen` is the fingerprint of
  its whole `Record.data`, including all fields. Missing or changed subjects fail R2.
- `absent`: addresses asserted absent. Compare their ids against every live and reserved id
  with the shared case-fold/NFD collision normalizer, across kinds. A colliding create
  since inspection fails R2 before the batch's ordinary R1 create checks. The batch's
  own creates are checked against the baseline, so do not invalidate their assertions.
- `bindings`: `{address, path: [...], seen, decision?, option?}`. Mapping-key `path` defaults
  to the whole value. Resolve through `assignments.effective_content`; an optional paired
  decision/option selects a projection from the shared surviving-prescription/candidate
  view before resolving. Reviewed options therefore use reviewed prescriptions even when
  a candidate option was edited. Empty superseded projections contribute no binding
  alongside a surviving projection of the same option. Effective options without surviving effects still
  project the unchanged baseline. Missing selections, missing values, omitted/null/empty
  fingerprints and altered fingerprints fail R2. Malformed record shapes fail R1.

`inspections.fingerprint` uses the already pinned shelf content-digest, with canonical
sorted mapping keys and recursively tagged literal types. Ordered lists, boolean/number,
integer/float, null/absence, unknown/text and fill/literal mapping remain distinct.
YAML formatting and mapping insertion order do not matter. Only the effective decision's
prescription collection is unordered inside the fingerprint; the shared effective view
keeps its original traversal order so recorded evidence remains valid.
No hand-written hash is used.

All stale records are reported with structured identity and their snapshot; the whole
batch is refused without mutating inputs. R2 always belongs to the agent: show it again,
then retry. No owner question, execution, writer, history or authority check is added.

Rival readings were a whole-base fingerprint, whole-target fingerprints, or field-only
inspection. Choose whole named targets for `targets`, the narrow reading of §5's target
baseline fingerprints. An unrelated entry passes; an unrelated field of that same whole
target invalidates it. Field-specific displayed bindings permit unrelated fields of the
same entry to change. No implicit read set or automatic field inference is introduced.

Slice 16 guarantees the freshness of reservations and inspected reviewed meaning
within one save call, from its inspected baseline through locked validation and
publication. Reservation loss across calls is a base-integrity fault for the
reader to detect from durable removal records in slice 18 (decision
`software/ontology/decision/v3-reservation-evidence`, option `integrity-fault`).
Finding 12's replay belongs to slice 18's acceptance: missing global and qualified
reservations must be detected even when loss precedes preview or occurs between
CLI calls; unrelated additions remain valid.

Across calls, reviewed-meaning freshness follows this stale-inspection rule:
only named targets and explicitly carried bindings establish those comparisons.
There is no implicit read set covering every reviewed prescription. Cross-call
reviewed freshness is a follow-up through `inspection.bindings` of effective
decision content, using the existing fingerprint owner. Without such a carried
binding or named target, a later call uses the current reviewed meaning.
These writer and inspection guarantees apply within the one-account working-copy
boundary above (decision `software/ontology/decision/v3-working-copy-accounts`,
option `one-account`).
Because `one-owner-per-fact` and `deterministic-first`, resolution reuses the effective
view and canonical digest rather than duplicating assignment or hash logic.
Prior art opened: [RFC 9110 §§13.1.1–13.1.2](https://www.rfc-editor.org/rfc/rfc9110.html#section-13.1.1),
conditional target comparison and absence assertions. This is freshness support only;
it supplies no approval authority. Validation: `tests/test_v3_inspections.py`, ledger and
metrics; untested as an agent eval. No KB decision is answered.

### Structured finding metadata (agreed, slice 2; decision software/ontology/decision/v3-proposed-sections)

Each finding carries the snapshot Context (format, constitution selector and resolved revision),
its category, responsible party and next action. Option projections inherit that Context;
their existing qualified option subjects and addresses identify the hypothetical branch.
No new snapshot hash or durable history is implied. Category, snapshot and repair guidance
do not change structured finding identity, parent differences or dependency explanation edges.

The four claim categories are `structure`, `observation`, `approval` and `verification`.
Hints use `hint` and refusals use `integrity`; neither is mislabelled as a claim category.
The check code and hint flag determine category, never diagnostic prose. Existing check ids
remain unchanged, including C1. This adds metadata only: no new checks or exit-code changes.

Responsibility follows the finding's structure, never its message or the flow performer.
A repair needing a value, choice or acceptance that only an answer can supply goes to the
owner. Its next action starts `ask:` and names the decision to put. This includes unknown
expiry or deadline values, missing or invalid answer selections and accepted limitations.
Agent repairs change no meaning: shape and dangling-address fixes, source inspection,
canonical wording and recovering reasons from existing material. F2 authorizes reason
recovery, not invention of missing values. Doubt and remaining choices go to the owner.
An agent may supply a missing value only under effective authority. No grants exist in this
slice; §5's default authority is settled by decision `software/ontology/decision/v3-cheap-detail-grant`
but is not implemented here.
The CLI renders loader R1 and invalid-readiness C1 diagnostics through the same structured
Finding display, preserving their exit codes and printing metadata before explanation paths.

Rival readings were: default every repair to the agent, route semantic answers to the owner,
or leave responsibility unstated. The second follows §5; F2 applies only to recovering reasons.
Reusing Context and existing finding identities fits `one-owner-per-fact` and `rigid-where-checked`.
Prior art opened: OASIS [SARIF 2.1.0](https://docs.oasis-open.org/sarif/sarif/v2.1.0/os/sarif-v2.1.0-os.html)
separates rule identity, diagnostic messages and structured result data; it does not establish
ogy's responsibility policy. No new business mechanism or KB answer is introduced.
Validation: `tests/test_v3_findings.py`; untested as an agent eval, recorded in the ledger and metrics.

## 5. Authority

### Who answers a gap

Only the owner decides silence duration (including indefinite waiting), expiry, permissions, disclosure,
money, responsibility for results, acceptance of missing handling and other costly or unguessable choices.
Doubt goes to the owner. No grant overrides these limits. Recover facts and existing reasons before
asking. A lookup or a correction of a reference requires no policy answer.

A cheap choice is easy to reverse without loss to anyone who relied on it. A defensible choice has a
specific reason grounded in the task or existing practice. For each authorized choice, record the decision,
alternatives, reason, agent identity, authority and answer. Show the choice and reason in read-back even
after activation. The owner may veto through a reviewed switch, including rejection restoring the prior
baseline. Append the event and preserve independent changes under the switch rules below.
Otherwise propose only. Never self-grant, subdelegate, extend a grant to later area members, replace an
owner answer or derive authority from replay. Recheck scope and conditions at activation.

This section itself grants the agent authority for cheap, defensible details within the assignment.
No separate grant event is needed. For example, put unanswered questions first in a report so the
reader can act on them, provided nothing is hidden and no priority or execution order changes.
Owner restrictions still bind. Display the exact decision and effects with the reason each test passes.
Bind the applicable rule version and scope in the receipt. Refuse a missing basis or out-of-scope effect
under R3. An agent choice cannot establish owner assent.
(decision `software/ontology/decision/v3-cheap-detail-grant`).

### Review and activation

Bounded slice 26 (`ogy-vdhc`, owner decision `v3-switch-slices`, `start-after-answer`):
`ogy.v3.authority.authority` owns displayed eligibility and activation validation.
It admits only effective, nondelegated owner grants whose targets cover the decision
or its area, excluding the grant's own decision. Under the writer lock it refuses
agent self-grants, replacement of owner answers (including explicit supersession),
and delegation without a currently effective owner grant. Historical receipt decoding
keeps its retained eligibility; later revocation does not rewrite past assent.
Live eligibility requires an unretired source and covering target of their named kinds in current entries and an unchanged granting option compared with its retained fill binding, including its Grant fingerprint.
Replay and subdelegation remain deferred.

Area grants (`ogy-31e11`) retain `area_members` on the answer event: each chosen
area target maps to its sorted decision identities from the lock-held reviewed
snapshot, computed once by the answer builder and covered by the existing answer
binding. The one authority rule intersects that event's retained membership with
current area membership and target liveness; explicit decision targets are unchanged.
History decoding checks mapping/list shape and canonical identities, and validation
requires exactly the reviewed area targets and decisions known in current or retained
entry content (so later removal remains valid history). Legacy events without this
member load but grant no area coverage, with an explicit refusal diagnostic. Only a
new reviewed owner answer captures a wider membership. Slice 25 exposes renewal
through a reviewed CLI switch to a different option granting the same area;
re-answering the same option is refused.

1. `put` edits the candidate. Builders see effective policy by default. Show a pending replacement alongside it. A proposal recommends, an answer selects, and only effective answers activate effects.
2. `review` or a focused `show` displays current meaning, ordered cards, options, proposal, consequences, targets and authority, and prints the display fingerprint. Nothing is stored between `review` and `answer` (coordinator decision C8, 2026-12-15). A batch yes covers precisely those cards. A bare yes cannot select a changing queue. Clarify ambiguous replies.
3. Each option patches only what it changes. Omitted fields are untouched relative to the reviewed baseline. A typed fill-in occupies a target field and inherits its type. Validate the supplied value and preview the bound effects before activation. A null field removes that field, a null target removes that entry. Record rejection even when nothing changes.
4. On a switch, reconstruct from the reviewed pre-choice baseline. Display effects retained, reverted and replaced. Preserve independent later edits outside the choice only as shown. Explicitly name any displaced event and fields. A later timestamp cannot win a conflict.
5. Under one writer lock re-render the selected review and refuse a fingerprint mismatch; validate baselines, selected options, effects and live authority. Atomically save the answer event with the exact display and fingerprint, its receipt members, snapshots and effective patches. This retained answer record is the receipt slice 21 validates (C8). A stale card fails the batch. Unchanged cards may be reviewed separately. Never activate an unresolved target effect.
6. Capture a live paraphrase immediately, with any hedge in a note. Keep an unresolved condition pending and the previous policy effective. Clarification or correction appends a new event. Read back answers, notes, agent choices and removals even after settlement. No stored “already shown” position. Repetition after resumption is safe.

### Review consequences (agreed, slice 20)

`ogy.v3.review_cards.review_cards(snapshot, addresses, fills=...)` renders an
explicitly ordered selection of decisions without writing anything. Its frozen
`ReviewDisplay` exposes the exact display and its deterministic fingerprint for
slice 21's recomputation under the answer writer lock. Nothing is stored between
`review` and `answer`; the answer event then retains the display and fingerprint
as its receipt (coordinator decision C8, 2026-12-15; ogy-c0oh).

Each card shows the question, options and effects with the proposal marked on its
option, then context, effective answers with their surviving prescriptions,
pending answers, authority and effective target baselines.
Sparse effects show before and after: omissions preserve fields, null fields remove
fields, null targets remove entries, and creates show absence. Unchanged values
are labelled unchanged. Empty nested mappings show their projected result.
Common effects appear
once above branch additions; every alternative remains visible, including choices
that assign nothing. Deferrals, grants and bounded exceptions retain their exact
declared content. Authored questions and labels use `readiness.exact` so prose
cannot impersonate generated lines. Effective answers are sorted by event identity;
selected card order and authored option order remain intact. One shared binding
sequence serves history, transactions and review; candidate batches validate supplied
record types after allocating anonymous identities. Unbound markers show their
inherited field types.

Calls show immediate continuations beside eventual completions, including unknown
results and unknown recipients, and distinguish a call from a flow destination
transferring responsibility. Relevant handling actions and timer baselines are bound
alongside complete eventual-result meanings.
Changed call projections appear beside the affected option. Rendering cannot supply
missing handling from an option's label. Snapshot context, card and option order,
proposal, relevant baselines and bound effects participate in the display binding;
mapping insertion order and unrelated entries do not. Tests and the frozen T1 golden
display are in `tests/test_v3_review_cards.py`; no agent evaluation was run.

### Durable tool records

Slice 22 exposes `review [directory] [--cards decision/id ... | --all]` and focused
entry `show`. The default review derives unanswered, pending and reopened cards;
an explicit selection preserves exactly its order, and `--all` includes settled
questions. Both commands print the same display fingerprint through the existing
receipt builder. No display writes an event, assent, receipt or review round.
Focused YAML show includes recorded-choice history, resolved from immutable
pre-choice content, and the same rendered review. Recorded alternatives, accepted
obligations, paraphrases, notes and receipt fingerprints remain visible after
candidate edits. Changes to selected options, question meaning and reviewed
dependency baselines reopen cards; a chosen effect is compared with its recorded
after-image so activation itself does not reopen its question.

Dependency selection is per question, including references in surviving and pending
choices after candidate alternatives are removed. Reopening compares dependency
membership as well as current meaning, so a new completion reopens the caller's
question. Batch receipt targets remain a union; membership and focused lookup
recover each question's own references from its retained before-image and reviewed
option. No dependency is assigned to another question merely by sharing a receipt.
Recorded fills bind candidate and reviewed options through the same field binder
before comparison, preserving equivalence between an unchanged marker and its value.

The baseline section combines call consequences with remaining target fields,
retaining full call and result details without repeating covered raw targets.
It distinguishes immediate returns, handling and eventual results, and labels
transfers directly, and asks "Call or transfer?" beside those consequences (P1).
Authored Unicode line separators are escaped; focused show keeps exactly the
renderer's LF boundaries. Local history does not authenticate the speaker. Frozen T1
review binds exactly the displayed ordered questions and supplies no handling
policy from labels. Deterministic coverage: `tests/test_v3_cli_review.py` and
`tests/test_v3_review_cards.py`; ledger slice 22, untested as an agent eval.

#### Tool-bound receipts (agreed, slice 21; coordinator decisions C15/C16, 2026-12-15)

Acceptance boundary (C16): a receipt binds the answer to what the owner reviewed:
no stale review and no unseen consequence. It does not defend against hand-edited
history with recomputed fingerprints. A finding counts only if ogy itself can
produce it, or if it survives without recomputing fingerprints. S6 and S7 are
outside this receipt change; S8 is owner work `ogy-6p9i`, and A3 is `ogy-6eq0`.

Each card displays an Authority block: the owner path (`owner`) and every effective
grant from another decision covering this decision or its area. A grant is keyed by
its answer event id and retains its Grant fingerprint, targets and `when` verbatim.
The block says who may answer. Who did answer (`by`, `delegated`), the selection
(`choice`) and the paraphrase (`said`) remain event members outside the display fingerprint.
Slice 26 adds authority refusals inside this block; a rule-version basis is currently
refused as a missing basis under R3.

A card fingerprint derives from `{header, identity, lines}` without its position.
The display fingerprint derives from `{header, cards, targets, effects, authority}`,
where `cards` is the ordered list of identities, derived card fingerprints and
each card's exact target membership.
`answer` submits the ordered selection and one display fingerprint. A refusal reports
fresh per-card fingerprints so the caller can identify what changed.

`review_display.build_receipt(ReviewDisplay)` is the sole receipt builder, also used by test
answer fixtures. It refuses isolated checking overrides and hypothetical views;
receipt-bearing displays derive from durable history. `receipts.locked_review` holds
the writer lock while re-rendering the working copy, comparing the submitted
fingerprint and checking the selected card's displayed authority basis. Its caller
keeps the lock through answer publication (slice 23). A revision review cannot match
the working-copy header. Empty answer selections are refused before taking the lock.
Display alone still stores nothing (C8).

The answer event retains `receipt` inline: the five members below plus
`display: {header, cards: [{id, lines, targets}]}`. Each card retains its issued target
identities; their union must equal receipt `targets`. Reopening reads that historical
membership without reconstructing it from the current graph or parsing display text.
Every retained reference receives the same current dependency closure as a new one.
Every completed card line passes through `exact` once at the immutable card boundary
to escape line separators before hashing, so authored references cannot add questions.
An answered fill changed from five to six reopens because its proposed value changed.
The display is retained content, not a sixth
member counted in §10, and does not go in the entry-only `history/content` store.
`validate_history` validates receipts on load and import without re-rendering:
recompute card fingerprints and meaning from retained content; check card order and
choice membership; require every selected set target in targets and before with
matching absence; compare the selected effect fingerprint with the whole bound
option resolved from its immutable before decision, delegation included; and check
the event's delegated basis against retained authority. The retained display is
evidence: its lines are fingerprinted, never parsed against today's schema or
re-rendered. Reviewed-option lines and separate acceptance lines retain the full
bound option alongside its computed consequences, with one accepted obligation
per line. Effective prescriptions are sorted where their list is
built, so displayed text and fingerprints share one order across discovery orders.
The effective baseline also includes surviving `defers`, `accepts` and `delegates`
consequences from effective choices, ordered with the prescriptions; a newly
effective consequence changes both the displayed baseline and its binding.
Targets use the effective view while before is literal, so their non-null hashes
need not be equal. The existing effect validator ties selected effects to after.
Only a pending answer may retain a proposed create as absent on both sides; it
does not activate that create.
The completed answer event also carries `binding`, computed at the writer boundary
after identity, instant and answer-time members are known. It fingerprints the
filename identity together with the entire durable event except `binding`
itself, including the retained receipt. The writer normalises typed values through
the same literal representation used for serialization before sealing; the binding
calculation uses that representation on read too. Missing `condition` and
`supersedes` use their decoding defaults (`effective` and `[]`). Decoding recomputes
this binding before projection; load and import refuse missing or mismatching
bindings. There is no list of effect fields to maintain: every future event member
is included automatically. This closes S10a/S10b without moving answer-time facts
into the earlier review or interpreting retained display text. Rewriting the event
and recomputing its binding remains outside the C16 trust boundary. Complete
operation replacement is also outside C16: replacing a revocation with a `put`
and removing its answer-specific members can restore a grant without recalculating
fingerprints. Committed-history protection already covers changes anchored at HEAD;
the answer binding does not authenticate the operation of an unanchored event.
Later grant revocation does not invalidate an earlier receipt. These are integrity
refusals (exit 3); CLI exposure, answer activation and full authority checks remain
slices 22, 23 and 26.

#### Protected batch interface (agreed, slice 12; decision software/ontology/decision/v3-proposed-sections)

R3 refuses direct replacement of approved meaning in `preview_batch(snapshot, batch)`.
The batch retains slice 11's list or inspection envelope; bare lists remain
unsaveable previews. A proposed or pending three-day shop hold cannot replace the
agreed five-day hold. Proposals, new options and unrelated fields remain saveable.
Typed values, null removals and the full surviving prescription view are compared
through their existing owners.

Ordinary batches cannot establish assent. V3 decision files have no answer field;
effective choices come from history's immutable reviewed decision baseline.
Editing candidate options changes no earlier choice or prescription. R3 still
protects prescribed target meaning. Removed identities remain reserved.

Ordinary batch input accepts no answer events, approval claims, grants, authority
or receipts. `Snapshot.answers` and `Snapshot.approval_claims` remain supported
inputs for isolated checking of reviewed meaning; serialization must reconstruct
answers from history or refuse. An explicit empty checking tuple stays empty. Protected
comparisons retain every fingerprint distinction, including signed zero.
Real receipts, answer transactions and authority belong to slices 21, 23 and 26,
respectively, against §5 Review and activation and Who answers a gap. They must
bind real displayed content and trusted identity rather than extend a synthetic
receipt model. Durable history and removal reservation are implemented in slices 17 and 18.
Regression coverage: `tests/test_v3_protection.py`; untested as an agent eval.

One append-only history travels with the base. Retain exact content behind references, including successive answers before a commit. Retain events for answers, removals, semantic conversions and the baselines needed to recover them. Ordinary puts need only the inspected baseline and current candidate. Git may be the only record of earlier unreviewed text. Never compact away a needed baseline or removal. Derive current choice, agreements, removed-id reservations and read-back from events. No separate detail wrapper.

**Layout (owner decision `software/ontology/decision/v3-history-layout`,
`event-files`; slice 17).** Under the entry root, `history/events/<event-id>.yml`
holds one create-only event. Its generated id is independent of content and is
not repeated inside the file. `history/content/<fingerprint>.yml` holds one
immutable entry snapshot, using the same typed fingerprint as inspection.
`entries/history/` is excluded from entry traversal, including immutable-revision
reads. History travels with the entries, under their existing reader/writer lock
and publication/rollback boundary; events and retained content live only at
`entries/history/events/` and `entries/history/content/`.

`before` and `after` are mappings from entry addresses to fingerprints, or null
for absence, with the same target keys on both sides. A reference resolves to
the live entry with that address and fingerprint, or a retained content file.
File a referenced snapshot only when it stops being live. Reuse existing content
files; never replace them, including when old content becomes live again.
Ordinary unreviewed puts do not acquire a permanent draft archive. Every retained
event and content file is create-only; rollback unlinks owned newly published files,
retaining content referenced by a surviving independent event.
Occupied event identities with different content are conflicts, not updates.

`choice` names `decision`, `option` and optional bound `fills`; its decision
baseline is in `before`. `supersedes` is a list of records naming `event`,
`target` and `fields` (entry-root paths; an empty list names the whole target).
Its default is empty; `condition` defaults to effective. Precedence comes from
explicit supersession and matching before→after chains. `at` is for display
only. Incomparable events for one target, including equal-content rejections,
are findings; ambiguous cycles are findings too. No timestamp chooses policy.

The reader refuses malformed records, mismatched content filenames, dangling
content or supersession references and orphan content files. Answer imports
retain the selected option's decision baseline and all five receipt members;
structural decoding establishes neither display authenticity nor assent.
Slice 19 projects reviewed choices, prescriptions, deferrals and exceptions through
the existing assignment owner, binding supplied fills through the typed binder.
Pending answers neither prescribe nor supersede. Supersession of decision fields
bounds choice metadata at `options/<option-id>/<field>`; an empty field list names
the whole target. A hypothetical view keeps a frozen reference to the reviewed live
baseline, without publishing an event or manufacturing retained content.
Receipt validation, answer activation and authority remain their later slices.
Slice 18 derives removed-id reservations from effective
loss transitions and checks that every event present at HEAD is still present
with unchanged bytes (decision `software/ontology/decision/v3-reservation-evidence`,
option `integrity-fault`). Missing evidence refuses `check` and `put` with exit 3,
including loss before a fresh preview. Unrelated additions remain valid.
Legacy removal ledgers require version-specific conversion; they supply no
parallel reservations. Slice 19 removes the inline-answer path completely.

Phase 4 must convert two incompatible input classes before adopting v3 on an
existing base: v1 `removed.yml` ledgers, and slice 17 `put` events whose before
and after snapshots lose a qualified identity. Slice 18 refuses both with exit 3.
Conversion must preserve their original content and removal evidence, carrying
losses as explicit loss operations and retaining all removed identities. It must
not silently discard either input or rewrite committed immutable events in place.
There is no converter in slice 18. HEAD anchors only committed evidence; complete
loss of an uncommitted removal and its content between separate calls remains
outside that guarantee.

Slice 19 adds a third Phase 4 input class: prototype v3 decision files with inline
answers. Conversion must recover their reviewed baselines and carry choices into
history; candidate options alone cannot establish what was reviewed. It must not
manufacture receipt authenticity. No converter is added in slice 19.

A move refuses when effective projection would change authored content beyond
placement. Preview derives prospective reservations before checking options, so
an option restoring a part retired by the batch is diagnosed before save. History
validation checks effective transitions against earlier retirements through the
same precedence graph; later removal cannot conceal an intervening resurrection.
Pending accounts and references to retained historical content establish no reuse.

| History member | Type and presence | Job |
|---|---|---|
| id | generated permanent event key | Identify this operation. |
| operation | put, answer, remove or convert, required | Distinguish ordinary change, assent, loss and conversion. |
| at | generated instant | Order events for inspection. |
| where | session text or explicit unknown | Locate the interaction. |
| by | required owner or agent identity | Attribute the choice using the adapter’s trust boundary. |
| before | required immutable content references | Recover baselines and removed content. |
| after | required immutable content references | Recover the exact result. |
| receipt | Display, fingerprint and the five receipt members retained with an answer event; otherwise absent when inapplicable | Preserve what was accepted after lock-time re-rendering (C8, 2026-12-15). |
| binding | Required fingerprint on completed answer events; absent on other operations | Bind every event member except itself, including the receipt and answer-time activation and displacement. |
| choice | decision and option references with bound fill-ins on answers | Preserve the actual selection, including a no. |
| said | plain text required on answer | Keep a live paraphrase. No message archive or quotes. |
| note | optional text | Preserve a hedge or qualification. |
| delegated | Grant event reference for explicit delegation, or the bound §5 rule version for default authority. Required for every agent answer. | Trace the authority used then. |
| supersedes | list of event and field references, default empty | Displace only named prescriptions. |
| reason | decision reference or text required for removal or conversion | Explain the loss or change. |
| condition | effective or pending, effective for valid unconditional action | Separate recording from activation. |

These five members are properties of the receipt retained with the answer event,
not a separately stored review or pre-answer receipt (coordinator decision C8,
2026-12-15). Slice 21 validates this retained record against its historical snapshots.

| Receipt member | Required retained answer content, including explicit empty collections |
|---|---|
| cards | Ordered identities equal to the retained display's card order, including reopened questions. |
| meaning | Fingerprint of `{header, ordered [identity, card fingerprint], targets, effects, authority}`. Each card fingerprint derives from its retained header, identity and lines, independent of position (C15). |
| targets | Displayed subject → effective baseline fingerprint, or null when absent; includes sub-entry subjects such as `flow/x#steps/y`. Computed through `binding_value`/`effective_content`. |
| effects | `<card>#<option>` → fingerprint of the whole bound option, including `delegates` (C16). |
| authority | Per card: owner path and effective grant event ids with each Grant fingerprint, targets and verbatim `when`. This eligibility block is inside the display fingerprint; the actual speaker and delegated basis stay on the answer event (C15). |

C8 compares the submitted fingerprint with the display re-rendered under the writer lock; no stored issuance register is consulted. Validate historical receipts against the content retained with their answer events. A matching fingerprint does not establish speaker identity: identity comes from the interaction boundary. Report weak local trust explicitly. A name typed into a CLI proves nothing about the speaker. Local records cannot defend against someone rewriting the entire base.

**Git** preserves committed files, diffs, revision ancestry and commit attribution. **ogy** preserves which person or agent chose what, the review they saw, conditions, displaced effects, removed identities and intermediate answers between commits. A commit author cannot stand in for assent. ogy performs no automatic Git writes.

## 6. Commands

All six have read-only generated help and reject unknown flags. Reads default to the working copy, accept an explicit snapshot and print the snapshot and format. An unavailable revision is an error. Never silently substitute another.

**Snapshot reader syntax (agreed, slice 1; decision software/ontology/decision/v3-proposed-sections).** `check <directory>` and
`show <address> [directory]` accept `--rev <revision>`; `.` means the working copy.
A revision must name a commit and resolves once to its immutable Git tree through
shelf's reader. Repository discovery starts from the process's current directory;
the target is mapped lexically inside that repository. A target outside it or a
revision naming a tree or blob is a usage error (exit 2). Both
entries and `base.yml` come from that tree, including when working files differ
or are absent. Reads print the resolved commit SHA (or `.`) and format in a YAML comment.
`base.yml` sits beside `entries/` and requires exactly `format: ogy-v3` and
`constitution: area/<id>`. A directory argument ending in `entries` selects that
document root; every other argument selects its `entries/` child. Working-copy
selection resolves physical paths before applying this rule; revision selection
uses lexical repository paths and never consults the checkout. Both spellings
share one lock. First `put facts` creates `facts/entries/` and `facts/base.yml`.
Before any read or publication, if `entries/` is absent and `base.yml`, a schema
kind name or `history` exists beside it, refuse with exit 3. Use only fixed-count,
non-following metadata probes. For a kind-only conflict, name the child and explain
that unrelated data can be retained by creating `entries/` explicitly or choosing
another directory. When `entries/` exists, kind-named siblings remain unrelated.
Direct `<kind>/` and `history/` siblings are ignored by design when `entries/` exists.
An incomplete migration therefore hides those documents and history from the selected snapshot.
An envelope with missing document storage is unavailable, never a bootstrap target.
A legacy direct-layout checkout is refused with the fix message: move its documents
and ALL history into `entries/` and keep `base.yml` beside it. Stop old writers first,
move the documents and all history together, and verify the result before resuming writes; historical DIRECT
revisions are no longer readable by this reader, including diffs across them.
A pending old DIRECT undo journal is refused: recover with the previous ogy binary
first, then move the documents. Existing entries-root journals keep their identity.
For symlink spellings, if `facts/entries` links to `/physical/entries`, supplying `facts`
is refused because its derived document root is a symlink. Explicitly supplying the existing
`facts/entries` symlink resolves to `/physical/entries` before root selection.
Unsupported formats and unavailable revisions are errors. Existing markerless
`entries/` snapshots retain `ogy-v3` and `area/constitution`; a present
base never falls back when malformed. The selector determines which decisions
without reasons can be foundational; only a selected, answered foundation grounds
dependents. Option projections inherit the complete context. This chooses the
existing entry reader plus explicit revisions over directory-only selection or
new durable history, because deterministic-first keeps revision resolution in code.
Prior art opened: [Git revisions](https://git-scm.com/docs/git-rev-parse) and
[Git trees](https://git-scm.com/docs/git-ls-tree); the existing shelf `Tree` API supplies both.

| Verb | Contract |
|---|---|
| put | Preview or atomically save creates, patches, moves, withdrawals and conversion batches. Assert absence on create and supply the inspected `seen` fingerprint on change. Bootstrap through a normal batch. Moves preserve identity. Withdraw a draft with reason and snapshot. Approved removal needs a reviewed null effect through answer. |
| answer | Re-render the selected display under the lock, refuse a fingerprint mismatch, record live paraphrases and notes, validate authority and apply effective changes together. Retain the display, fingerprint and receipt members with the answer event (C8). |
| review | Select questions and changed meanings, compare options and consequences against current policy and print the display fingerprint. Store nothing between review and answer; display alone creates no assent (C8). |
| show | Open with constitution, glossary and work counts. Inspect entries, areas, generated schemas, current and proposed meaning, history, snapshot differences, reverse impact, work or read-back. Separate reasons from impact. |
| find | Search by words or stable ids across live and removed entries and answers. Distinguish current, superseded, rejected and removed hits. |
| check | Diagnose integrity and work or test named claims against built checks. Unconditionally disclose all six agreed but unbuilt checks; source inspection and verification are not built. |

**Answer speaker (explicit-owner, ogy-vnxu / ogy-3h4h).** `--by owner|agent` names the recorded speaker;
omission records the agent and prints a hint naming `--by owner`. The name matches the stored `by` member.
`speaker.py` owns resolution, choices, hint and the single owner-delegation refusal. `cli_answers.py` attaches
that contract to every verb declaring `RECORDS_ANSWERS`; the dispatcher and generated MCP tools share it.
`locked_review` requires an explicit `by`. Answer/reply verbs remain slices 23/24; test-only verbs prove their seam.
`show decision/<id>` lists each answer event with its recorded `by`. An explicit owner name is a local declaration, not authentication. The
[speaker audit](../answer-speaker-audit.md) records the v1 retirement paths. No v1 behaviour changes.

**Builder show views (agreed, slice 28a; bead ogy-qfen).** `show` takes `--view`: `entry` (default, one address), `context`
(constitution, glossary terms and work counts; the directory is the only argument), `schema` (generated from the schema
tables for one kind or all, with nested shapes), `impact` (reasons that explain the entry, kept apart from the entries that
cite it as a reason or reference it; direct references only, each marked proposed or effective with its option id, and an area's implicit
members counted, not listed) and `diff` (entries and answers added, removed or changed from `--against <revision>` to the selected
snapshot; an answer is keyed by its event id and moves between pending and effective). Each is read-only and prints the snapshot header, except the bare `schema`, which reads no snapshot; an explicit
`--repo` or `--rev` (even `--rev .`) makes it load and validate one first. Areas, history views and proposed meaning are the rest of slice 28b, after the switch.

**Read-back (agreed, slice 28b first part; bead ogy-13eh).** `show --view readback <directory> [--where <session>]` lists every answer
event in history, oldest first: when, who gave it (owner or agent), the decision, the option as it was when chosen, its state
(`effective`, `pending` or `not effective`), the live paraphrase (`said`), where it was said, the delegation basis for an
agent answer, and any note, under a first line `Recorded: N answers, M with a note, K by the agent`. `--where` keeps one session's
answers (the `where` text exactly). It reads only sealed answer events, no verb and no stored "already shown" position, so a
repeat after resumption prints the same. Removals and conversions are not read back yet.

**Find (agreed, slice 29a; bead ogy-4ndm).** `find <directory> <word>...` prints one line per hit: `current` (a live entry),
`removed` (an entry any effective event retired as a whole, by the same loss calculation that reserves its identity, with its recovered text, reason, operation and event) or
`answer` (a recorded answer, found by its paraphrase, labelled effective, pending or not effective, with the decision, option, who recorded it and the event). Every word must occur,
ignoring case, in an entry's text, id or address, or in the answer; no hits print `no hits` and exit 0. Superseded and rejected
hits and the six help contracts are slice 29b.
Two more hit kinds are not 29b's (bead ogy-qm5g): `removed part` (a live entry found by a part an effective event retired from it, naming the
retired part addresses) and `earlier` (a live entry found by wording an effective event replaced). Both come from the same transition
calculation as `removed` (`reservations.transitions`), carry the event, and appear only when the live entry no longer matches the words.

Identical anonymous siblings are R1 and require explicit ids; initial ids are seeded from content with child order ignored,
and callers carry returned ids forward (`software/ontology/decision/v3-anonymous-identity`).
Anonymous steps, outcomes, options and flow entries inside option effects are R1; effects must name explicit ids for the
parts they add (`software/ontology/decision/v3-anonymous-in-effects`).

For conversion, use a version-specific reader to map old addresses and keys to stable identities. Preview the ordinary batch with old content recoverable, lost values listed and evidence for preserved agreements. Preserve placement-only changes. Return changed meaning, including semantic merges and dropped values, for batch review. Never guess an unreadable format. No generic migration language or separate writer.

## 7. The delegate case end to end

**Capture.** Find the real delegate skill and inspect what it launches, what comes back immediately and who needs the work later. In this example `flow/launch#steps/spawn` records the request and calls `flow/worker` with `waits: false`. Its acknowledgement writes the worker id and completes with “id returned”. The worker separately completes at `flow/worker#outcomes/finish/report`. A flow destination would instead transfer responsibility. A prose-only launch would hide the call entirely.

**P1 · agreed (round 6, owner 2026-12-12)** — at capture and review place immediate return beside eventual result and ask whether this is a call or a transfer.

**Save and hand over.** Save this draft. Plain `check` can pass integrity and C5c for the immediate return. C5d reports missing handling for report, failure and silence. C5f reports missing timing. Waiting synchronously would still owe these paths. The agent can look up worker results. The owner decides unknown responsibility and deadline.

**Review.** Ask the owner **“Who handles the delegated run’s result, failure or silence, and how long should they wait?”** Show the old policy and the exact changes each choice makes.

| Choice | What the owner gets | What still needs attention |
|---|---|---|
| Caller polls | Coordinator checks by run id and handles the returned state. | Agree polling and escalation timing and actions. |
| Worker notifies | Coordinator receives the report or failure. | An independent watcher must detect silence. A silent worker cannot notify anyone. |
| Accept no follow-up | A named run or scope may end at launch acknowledgement. | Disclose the missing actions, timing and risk of unnoticed loss. |

**Answer.** Suppose the owner chooses notification and supplies a duration. Re-render under the lock and refuse a fingerprint mismatch (C8). Retain that display and fingerprint, the choice, bound value, receiving steps and changes with the answer event. Save the paraphrase and effects together. Until effective, this remains a candidate. Link the run id to its originating request on acknowledgement.

| Launch outcome covers | Handling action | Explicit continuation |
|---|---|---|
| `flow/worker#outcomes/finish/report` | Coordinator matches the id and attaches the report to that request. | Complete as delivered. |
| `failure` | Coordinator sends the failure to the requester. | Complete as failed. |
| `silence`, after `parameter/deadline` from launch | Coordinator checks by id and escalates to the operator. | Operator opens an investigation and completes the escalation. |

Inspect two simultaneous launches and a late result. An inbox alone cannot identify which request to close. Linked actions establish responsibility. They cannot prove delivery, correct correlation or handling on every runtime path.

**Ready?** Ask about `flow/launch` on snapshot S. Check the declared continuations, worker results, receiving actions, deadline and effective policy. Report structure and approval separately, unconditionally naming all six unbuilt checks. A complete proposal can still be waiting. A pending exception, deferral or recipient alone covers nothing. An agreed unbounded wait settles timing only.

If the owner instead accepts no follow-up, keep the limitation next to the result. Example display for a single run with timing explicitly included in the answer:

```
flow/launch · snapshot S · run 42 · spawn
Structure   ready with an accepted gap for this run
Approval    decision/no-follow-up · effective owner answer
Absent      report attachment, failure notice, silence escalation
Timing      no deadline for this run, explicitly accepted
Consequence the requester may never learn that the work failed
Contract    declaration only; checks deferred (decisions software/ontology/decision/v3-proposed-sections and software/ontology/decision/v3-ready-unbuilt-checks)
```

**P5 · agreed (round 6, owner 2026-12-12)** — match exceptions against the reviewed call and individual obligations. Excuse timing only if named. A new completion outside that match would block again. The owner’s right to a visible bounded exception is already agreed.

### Effective assignment comparison (agreed, slice 4; decision software/ontology/decision/v3-proposed-sections)

C9d compares prescriptions after effective answers and their explicit supersessions are projected.
An unanswered proposal prescribes nothing, including while its option is tried for structural findings.
Five agreed days and a pending three days therefore do not conflict. A projection that introduces
another effective answer runs C9d through the same full plain check and parent finding difference.

Durable loading obtains `EffectiveAnswer` records from history: an event id, decision address,
immutable reviewed Option, explicit supersessions and an effective flag. Pending records contribute
neither assignments nor supersession. `Snapshot.answers` remains an explicit input for isolated
checking; an empty tuple means no effective answers and `None` uses history. Supplied checking
inputs prove neither approval nor authority and must be reconstructed from history before storage.
Reviewed options survive candidate edits and option projections. Receipt validation and activation
remain later slices; decision YAML holds no answer field.

Each `Supersession` names an answer id, target entry and field paths (tuples of mapping keys).
Only those fields and their descendants lose the named answer's prescriptions. The empty path
names the whole target; an empty fields tuple displaces nothing. A supersession never names itself.
Neither input order nor dates resolve incompatible assignments. Conflicts belong to the owner.

Mapping patches prescribe their named members recursively; omitted members are unconstrained.
Mappings require object presence, including empty mappings. Lists are whole ordered literals,
compared recursively with scalar types preserved: boolean true differs from number one.
Null removes a field or target and conflicts with prescriptions requiring its presence.
No English comparison, set interpretation, unit conversion or expression evaluation is attempted.
The narrow reading follows existing `Record.patched` behavior and the mapping/list distinction in
[RFC 7396, section 2](https://www.rfc-editor.org/rfc/rfc7396.html#section-2) (opened).
Rival readings were whole-entry comparison, which constrains omitted fields, and set-style lists,
which discards order. Both add meaning absent from sparse patches. This clarification follows
`rigid-where-checked` and `one-owner-per-fact`; deterministic acceptance is recorded in the eval ledger,
untested as an agent eval.

### Approved meaning requests (agreed, slice 5; decision software/ontology/decision/v3-proposed-sections)

C10a consumes `Snapshot.approval_claims`: trusted in-memory `ApprovalClaim(target, fields)`
requests over the current content of an entry's named mapping paths. Paths start at the entry
root; `()` requests the whole entry, including every field. No request means no missing-approval
finding. This adds neither YAML fields nor CLI flags; claim display and durable activation stay
in their planned slices. A claim requests a comparison, never supplies approval.

Compare only `assignments.prescriptions`, the single surviving effective answer view.
Pending answers and proposals confer no approval. Explicit supersession bounds what survives;
cycles retain prescriptions and their owner findings. Missing prescriptions fail C10a only for
requested content. A prescribed `unknown` cannot certify meaning. Changed values, missing
approved content and incompatible surviving prescriptions fail approval, with the owner to answer.
Mappings constrain presence and their named descendants; lists remain ordered, typed literals.
Requested subtrees include both current fields and prescribed fields, so deletion cannot hide
a change. Unapproved fields inside a requested subtree still need approval. Option projections
retain the requests, run the same plain check and report only differences from their parent.
Five approved days therefore passes while three days remains pending; claiming the changed
three days fails against five. Unclaimed draft content has no C10a finding.

Rival readings were implicit approval checks on every draft, whole-entry claims only, and
explicit field requests. The third is the narrowest reading of §3's claimed-or-requested trigger,
because `rigid-where-checked` keeps the request explicit and `one-owner-per-fact` reuses the
effective prescription view. Prior art opened: [RFC 7396 §2](https://www.rfc-editor.org/rfc/rfc7396.html#section-2)
explains sparse mapping patches and literal lists, but establishes no approval authority.
Validation: `tests/test_v3_approvals.py`; untested as an agent eval. Durable history, trusted
receipt validation and authority remain later work; no KB decision is answered here.

### Accepted-gap snapshot syntax (agreed, slice 2; decision software/ontology/decision/v3-proposed-sections)

The history adapter supplies the reviewed effective option from the answer event's decision before-image,
never from an edited candidate. Structural history decoding is not proof of owner authority or display
authenticity. Receipt validation and activation remain later work. A proposal alone accepts nothing.

An option's `accepts` lists bounded exceptions. Each has `call` (one qualified call step), `reviewed` (the exact
Step mapping shown at review), and `obligations`. Each obligation has `kind` (`handling`, `description` or `timing`)
and `result`. Handling names one callee completion, `failure` or `silence`. Description names one callee completion
or `results` (the missing known-result declaration). Timing names only `silence`. Handling and description remain
separate even for the same completion; each needs its own acceptance. Both print C5d; timing prints C5f.
A completion obligation also supplies `reviewed`, its exact Outcome mapping; symbolic results cannot carry it.
Other kind/result combinations are refused with R1. A call without an identified recipient remains a hole.
There are no wildcard results, check-wide exceptions or implicit timing exceptions.

```yaml
options:
- id: accept
  label: Accept no follow-up for this call.
  accepts:
  - call: flow/launch#steps/spawn
    reviewed:
      id: spawn
      who: actor/service
      does: Launch work.
      to: flow/worker
      waits: false
      outcomes:
      - id: ack
        label: Started
        to: {complete: Id returned.}
    obligations:
    - kind: handling
      result: flow/worker#outcomes/work/report
      reviewed:
        id: report
        label: Reported
        to: {complete: Report available.}
    - {kind: handling, result: failure}
    - {kind: handling, result: silence}
    - {kind: timing, result: silence}
```

Only the answered option applies. A matching gap prints `accepted gap (decision/<id>)` beside the original
obligation and ceases blocking structural readiness. It remains a limitation, never a handler or proof. Match the
qualified call and its reviewed Step exactly; match completion meaning exactly per named result. Historical
reviewed mappings are shape-checked, not followed as current links. A new completion has no matching obligation
and blocks again; changing a call invalidates its exceptions, and changing a completion invalidates that result's
exception. Other gaps, including standalone wait timers and integrity findings, retain their checks.
Readiness includes the granting decision, so an integrity fault on it still blocks the claim.

Alternatives considered: a call-wide exemption would hide future completions; a check-wide exemption would accept
unnamed obligations; omitting syntax would leave P5 unimplemented. Explicit named results with reviewed mappings
fit `rigid-where-checked` and `error-first`, without a new hash substrate. Prior art opened: OASIS
[SARIF 2.1.0, suppression status](https://docs.oasis-open.org/sarif/sarif/v2.1.0/os/sarif-v2.1.0-os.html#_Toc34317799)
distinguishes accepted, under-review and rejected findings; this proposal keeps accepted gaps visible and adds
P5's call and meaning bounds. This analogy is design support, not an eval result. No new vocabulary is introduced.
Validation: `tests/test_v3.py`; untested as an agent eval, recorded in `evals/ledger.md` and `evals/metrics.md`.

## 8. Pet-shop example

Seven entries in one area. This is a compact display of seven files. For each top-level `kind/id` key, save its body as a
separate root mapping with `kind` and `id` from that key and `area: adoptions`. Leave nested keys
such as option patch targets intact. The display itself is invalid as an entry file.
(decision `software/storage/decision/v3-entry-envelope`).
Assume the short option has become effective for this illustration only. The timer and test refer to the value. A test should exercise the cutoff independently of the code calculating it.

```yaml
area/adoptions:
  says: Placing animals in suitable homes.
term/animal:
  says: An animal awaiting placement.
  avoid: [stock]
  facts:
    contact: {says: The adopter’s reminder address.}
  states:
    available: {says: Can be reserved., initial: true}
    reserved: {says: Held for an adopter.}
    adopted: {says: Placed in a home., terminal: true}
pain/abandoned-reservations:
  says: Animals wait for adopters who never return.
  wanted: Animals reach suitable homes promptly.
decision/hold-policy:
  says: How long should the shop hold an animal?
  because: [pain/abandoned-reservations]
  applies_to: [flow/adopt]
  uses: [parameter/hold]
  options:
    - id: short
      label: Hold for three calendar days.
      sets: {parameter/hold: {value: 3, unit: calendar days}}
    - id: long
      label: Hold for five calendar days.
      sets: {parameter/hold: {value: 5, unit: calendar days}}
  proposal: {chose: short, why: Release abandoned holds sooner.}
  verify:
    - runner: expiry-boundary
      inputs: [parameter/hold]
parameter/hold:
  says: Reservation duration.
  because: [decision/hold-policy]
  value: 3
  unit: calendar days
actor/clerk:
  says: The clerk who handles adoptions.
  nature: human
  because: [pain/abandoned-reservations]
flow/adopt:
  says: Reserve an animal until collection or expiry.
  because: [pain/abandoned-reservations]
  entries:
    - {id: desk, kind: start, source: actor/clerk, to: flow/adopt#steps/reserve, via: Reservation desk}
    - {id: pickup, kind: interaction, source: actor/clerk, to: flow/adopt#steps/wait, via: Collection desk}
  steps:
    - id: reserve
      who: actor/clerk
      does: Record the adopter’s contact and reserve the animal.
      writes: [term/animal#facts/contact]
      mode: automatic
      outcomes:
        - id: held
          label: Reservation made
          to: {step: flow/adopt#steps/wait}
          moves:
            - {from: [term/animal#states/available], to: term/animal#states/reserved}
    - id: wait
      who: actor/clerk
      does: Use the contact to identify the adopter at collection.
      reads: [term/animal#facts/contact]
      mode: choice
      outcomes:
        - id: collect
          label: Collect before expiry
          when: {text: The adopter arrives within the hold., uses: [parameter/hold]}
          to: {complete: Adopted}
          moves:
            - {from: [term/animal#states/reserved], to: term/animal#states/adopted}
        - id: expire
          label: Release an uncollected animal
          after: parameter/hold
          to: {complete: Released}
          moves:
            - {from: [term/animal#states/reserved], to: term/animal#states/available}
```

The shop still needs a cutoff rule, including time zone and collection exactly at expiry. No passing evidence is assumed. Start contract coverage with selected money, time and permission policies only. Other policies remain unverified.

## 9. Map from today’s ogy

### Kinds

| Today | Disposition | Where the job goes |
|---|---|---|
| actor | Kept | actor, including typed nature or unknown. |
| answer | Merged | Tool history answer event. Current answer derived on decision. |
| area | Kept | area. Placement independent of identity. |
| attribute | Merged | term.facts and read/write links. Scalar storage schema stays in code. |
| capability | Merged | flow before steps are designed. |
| case | Merged | Automatic guarded outcome. |
| choice | Merged | Person-selected guarded outcome. |
| decision | Kept | decision with sparse alternatives and independent proposal. |
| dependency | Merged / cut | Outside behavior → actor. Package pins → manifest, no duplicate entries. |
| effect | Merged | Outcome/step writes, moves and destinations. Database transaction detail → code, consequential atomicity → policy. |
| end | Merged | Explicit labelled completion destination and call outcome coverage. |
| entity | Merged | term with optional owned facts/states. |
| enum | Merged | parameter with list value and `one of` unit. |
| goal | Merged | pain.wanted. Distinct remedy results may be policy decisions. |
| handler | Cut | Code owns implementation. Optional `verify` declares a contract; its check is deferred (decisions `software/ontology/decision/v3-proposed-sections` and `software/ontology/decision/v3-ready-unbuilt-checks`). |
| input | Merged | Entry route plus fact writes. Business absence rules → decision. |
| interface | Merged | Flow entries for starts and interactions. Detailed screen composition → design/code. |
| option | Merged | decision.options. |
| pain | Kept | pain, optionally wanted. |
| principle | Merged | Settled decision in distinguished constitution area. |
| proposal | Merged | decision.proposal. Independent of the effective answer. |
| quantity | Kept | Renamed parameter, exact value and unit. |
| rule | Merged | Applicable policy decision. Literal values → parameter. |
| setting | Cut / merged | Runtime binding → code. Agreed default → parameter. Override permission → decision. |
| state | Merged | term.states. |
| step | Merged | flow.steps with stable key. |
| term | Kept | term. Canonical word is its id. |
| timeout | Merged | Timed outcome with after → parameter. |
| transition | Merged | Outcome-owned Move. Reverse state exits derived. |
| workaround | Cut / merged | Adapter detail → code. Observable consequence → flow/decision/parameter. |
| workflow | Kept | Renamed flow. |

### Commands

| Today | Disposition | Where the job goes |
|---|---|---|
| agent-hook | Cut as a verb | Reminder adapter calling show/check. |
| anchors | Cut from ogy | Shared Markdown utility. No requirements command. |
| answer | Kept | answer, single/batch choice and fill-in. |
| check | Kept | check, explicit snapshot and built-check readiness with unbuilt checks disclosed. |
| diagram | Derived | Renderer over flows/states. |
| diff | Derived | show between snapshots for meaning. Ordinary repository tools for textual diffs. |
| dropped | Derived | show disclosure/read-back of delegated answers, notes and removals. |
| find | Kept | find, live and removed meanings. |
| glossary | Derived | show opens with constitution then words. |
| history | Merged | show/find over stable identity and durable history, including uncommitted events. |
| hook | Cut as a verb | Gate adapter calling check on the intended snapshot. |
| impact | Derived | show reverse typed dependencies, separating reasons from impact. |
| init | Merged | put bootstrap batch. Integration installation remains explicit outside core. |
| kinds | Derived | Generated help through show/help, including nested records. |
| mcp | Cut as a verb | Transport over the same six operations. |
| migrate | Merged | Converter produces previewed ordinary put batch. No separate writer. |
| move | Merged | put relocation, preserving stable id and meaning. |
| put | Kept | One atomic candidate writer. |
| remove | Merged | put withdrawal/removal preview. Approved removal through answer. |
| reply | Merged | answer with the displayed fingerprint and card selection (C8). |
| review | Kept | review, exact content and effects before approval. |
| serve | Cut as a verb | Local service/board transport with the same authority checks. |
| show | Kept | show, opening context and focused computed views. |
| stamp | Cut | No universal build ledger. Contracts are declarations; checks are deferred (decisions `software/ontology/decision/v3-proposed-sections` and `software/ontology/decision/v3-ready-unbuilt-checks`). |
| status | Derived | show overview from work model. |
| work | Derived | check findings and show work. No universal implementation-status claims. |

## 10. Counts

Count declarations, including defaults. Expand shared fields once per host kind, nested members once per record definition and obligations once per distinct id. Exclude examples, repeated instances, destination variants, identity and configuration from authored fields. Keep tool metadata separate. Today’s inventory counts checker codes, whereas v2 and v3 count obligations. The comparisons describe surface area only.

| Inventory | Today | v2 | v3 |
|---|---:|---:|---:|
| Kinds | 31 | 7 | 7 |
| Authored fields | 110 | 91 | 78 |
| Nested record types | — | 14 | 12 |
| Check codes or obligations excluding separate hints | 69 | 33 | 17 (14 built) |
| Separate hints | — | — | 6 (3 built) |
| Refusal classes | 14 | 3 | 3 |
| Computed work statuses | 44 | 5 | 5 |
| Command verbs | 26 | 6 | 6 |

A dash means no separate inventory. Today’s two maps enumerate the kinds and commands. The other current figures count field, code, refusal and work rows in the current inventory. For v2, shared slots 7 × 3 plus 15 kind slots and 55 nested members give 91. Its check groups contain 4 + 2 + 1 + 3 + 9 + 3 + 1 + 2 + 4 + 2 + 2 obligations.

| v3 recount | Rows in table order | Total |
|---|---|---:|
| Top level | area 1, term 6, pain 3, decision 8, parameter 6, actor 3, flow 5 | 32 |
| Nested | Source 2, Fact 3, State 3, Option 4, Proposal 3, Grant 2, Step 9, Outcome 8, Condition 3, Move 2, Entry 5, Contract 2 | 46 |
| Authored | 32 + 46 | 78 |
| Claim checks in seven families | C1 2, C4 3, C5 6, C6 2, C9 1, C10 1, V1 2 | 17 |
| Checks including hints | 12 structure + 1 observation + 2 approval + 2 verification + 6 hints | 23 (17 built) |
| Tool metadata | 15 history + 5 receipt + 4 local ids | 24 |
| Authored plus audited metadata | 78 + 24 | 102 |

Three claim checks and three hints are not built under decision `software/ontology/decision/v3-proposed-sections`. Their agreed rows remain; cut-sheet answer 9 is deferred, not reversed. Contract fields, including `verify`, remain declarations.

The four local ids moved from authored fields in v2. The 24 excludes entry identity, placement, map keys, format, constitution selector and adapter formats. Counts measure neither effort nor correctness.

## 11. Open points

Eight items were open. The owner accepted the five round 6 changes (P1–P5) on 2026-12-12; they stand independently of each other. The owner also accepted the working readings for F1 and F2. Only the trial (T1) remains.

| Item | Standing | Question or working reading |
|---|---|---|
| P1 | agreed (round 6, owner 2026-12-12) | Show immediate return beside eventual result at capture and review to expose a mistaken transfer? |
| P2 | agreed (round 6, owner 2026-12-12) | Require a known result description before declaring call coverage complete? |
| P3 | agreed (round 6, owner 2026-12-12) | Display common effects once above the additional effects on each branch? |
| P4 | agreed (round 6, owner 2026-12-12) | Follow dependencies from the claimed flow, explain each edge and group findings by obligation? |
| P5 | agreed (round 6, owner 2026-12-12) | Match an exception to the reviewed call and individual obligations, including timing separately? |
| F1 | Agreed (owner 2026-12-12): working reading below | v2 defaults every Entry.to to the first step. Round 4 limits that default to starts. Keep the default for start, event and schedule, and require an explicit interaction target for completeness. Preserve any old first-step interaction explicitly during conversion. |
| F2 | Agreed (owner 2026-12-12): working reading below | v2 sends an unknown reason to the owner. Round 5 allows unknown without an immediate question. Keep the visible structural hole and trace to unknown. Let the agent recover existing reasons first, then use the owner’s gap rule for any actual choice. |
| T1 | Agreed prototype, trial pending | Can one real capture survive review and handoff without losing the eventual result? |

**First trial under decision 12.** Wait for explicit authorization to resume evaluation. Start from the real delegate skill description, with no hand-written flow or hint that supplies the call. See whether the agent discovers the detached boundary, records the call and exposes missing report, failure and silence handling before the builder is prompted. Ask the builder who acts if nothing arrives. A prose-only launch or mistaken transfer that looks complete is a capture failure.

Carry that same capture through partial save, review, stale-answer rejection, valid answer and builder handoff. Compare notification against a bounded exception. Test concurrent runs, a late report and a new completion. Record which proposed displays or checks would change the outcome. Use shop expiry as a second boundary check within the trial. Change five days to three, confirm the pending proposal leaves five effective, then verify that readiness names evidence freshness and selected execution as not built. Contract execution remains deferred under cut-sheet answer 9. No replacement or behavioral evaluation has been performed.
