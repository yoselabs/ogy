# ogy v3 · What did we agree to build?

## 1. Purpose and jobs

A builder can ask what holds today, why, what would change under a proposal and where the design still has holes. An owner can see the consequences of a choice, answer once and later recover exactly what that answer covered. This is an **untested design**. The twelve owner choices govern it. Five additions marked **agreed (round 6, owner 2026-12-12)** await separate decisions.

Capture the pain, the words people use, policy choices and the behavior those choices require. Check typed links and declared obligations. Keep observations separate from intent, proposals separate from effective policy and selected test evidence separate from both. Builders bring changed requirements back for review. Implementation notes, task progress and builder memory live elsewhere.

No workflow engine, permission evaluator, proof catalog or risk classifier. ogy neither runs a flow nor decides whether English guards are true. It cannot spot every missing requirement in prose, prove a remedy works, or infer readiness from a passing suite. Capture asks about money, irreversible actions, handoffs and failure. Use a decision for real ambiguity. No compulsory starter card, inbox, shared-by-two rule or layer sequence.

## 2. Kinds

All seven are always available. There are no packs. A pain creates no duty to invent a clerk or timer. A call creates work even when its result paths are entirely absent. Resolve every target by type, including targets inside options.

Keep a format version and a designated constitution area. Separate business policy and engineering by area without restricting link direction. Each entry has a permanent base-wide id, kind and area placement. Address it as `kind/id` regardless of file or placement. Append `#facts/key`, `#states/key`, `#steps/key` or `#outcomes/step/key` for a part. Fact and state map keys are stable. The tool allocates and retains local ids for options, steps, outcomes and entries. Reordering never changes identity. Reserve removed ids and keys forever.

Store one YAML document per entry at `entries/<kind>/<id>.yml`. The path must match the stored
identity. An area move changes placement only. Use the area’s bare id for placement, including on
area entries. Keep nested ids and typed references as defined below. Refuse a mixed or alternative
envelope, missing identity or placement, duplicate keys, path mismatch or repeated base-wide id with R1.
A sibling of `entries/`, `base.yml`, contains only `format: ogy-v3` and `constitution: area/<id>`.
If absent, use `ogy-v3` and `area/constitution`.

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

**Evidence claims (proposed, slice 6).** Until durable result storage exists, an explicit
in-memory `EvidenceClaim` selects a host address and zero-based `verify` index, with an optional
`RecordedEvidence`. Declaring a contract alone makes no evidence claim. A recorded result holds
`bindings` (`host`, `inputs`, `runner`, `code`) and `result` (pass, fail, not-run or unavailable).
V1a checks freshness, including a fresh failure; V1b will check success and execute selected trusted
adapters. Slice 6 adds no execution or persistence.

The host binding copies its entry, including its declared contracts. For a decision, it replaces
candidate options, proposal and inline answer with surviving effective prescriptions from
`assignments.py`, including answer identity, target and field path. Inputs use that same view and bind the
ordered declared addresses and their resolved subject content through shelf's `content-digest`
(full SHA-256); every declared input must resolve with known content, including a parameter's value.
Missing or unknown input content is not hashed as evidence. An omitted input list
means no additional inputs. Runner identity is the exact declared string. Code is the full commit
SHA supplied by the slice 1 revision reader, which disables replacement objects; a working-copy
context, unavailable revision or symbolic revision cannot provide it. A blank host, runner or code
binding is an R1 shape finding. Compare each binding through
the shared type-sensitive comparator exposed by `links.py`. Any missing, unknown or changed binding
requires a rerun by the agent. Evidence findings retain full `verify[index].evidence` occurrence paths
and enter the ordinary full check, including parent-diffed option projections and readiness filtering.

Rival readings were embedding results in Contract, reusing explicit snapshot claims, or postponing
freshness until execution. Reuse is the narrowest independent test of row 6 because
deterministic-first keeps freshness computable without running code. The close second, embedding,
would prematurely add a persistence contract. Prior art opened:
[SLSA provenance](https://slsa.dev/spec/v1.2/provenance), which relates results to source and production
inputs; existing approval claims and shelf canonical hashing supply the local precedent.

### Selected execution (proposed, slice 7)

`check DIRECTORY --rev COMMIT --run HOST#verify/INDEX` explicitly selects one declared
contract by zero-based occurrence. Since slice 14, `--ready` can accompany an explicit
`--run`; readiness without `--run`, plain check, option projections and help never launch an adapter. V1b is the plain
check over explicit success requests and V1a records, including freshness and projected differences.

The evaluated revision's `base.yml` may add `trusted_runners`, a mapping from runner
name to `{path: tools/expiry-boundary, timeout: 30}`. Path names one executable regular
file relative to the repository root; timeout is finite, positive seconds. No entry can
grant trust. Untrusted selection yields `not-run` and an owner finding. Missing immutable
tree, incomplete bindings, missing executable or timeout yields `unavailable`. Exit zero
is `pass`; other completed exits are `fail`. All four results retain the slice 6
`RecordedEvidence(bindings, result)` shape. CLI shows the evidence claim as JSON with a
diagnostic reason; it saves no record. A fresh failure satisfies V1a but fails V1b.

Shelf `stream-proc.capture` executes the trusted file directly, without shell command
construction, with a process-group timeout. Shelf `child-env.allow` passes only a temporary HOME,
TMPDIR and fixed locale, with no inherited environment. The working directory is a
temporary materialization of the immutable revision tree; links, submodules, escaping
paths and credential locations are refused before blob reads. This isolates working
files and environment; it is not an OS filesystem or network sandbox. The configured
runner and its code are trusted. Working-copy execution is unavailable.
The declared runner is the trust boundary: ogy kills the process group it started;
processes detached by a trusted runner are outside its containment, and evidence reports only the run's own exit.

Rival readings were constitution-hosted trust, shell commands from entries, and reusing
V1a claims without an explicit success request. Config-hosted executable paths and a
separate request are the narrow reading because deterministic-first keeps selection,
trust and checking computable, while one-owner-per-fact reuses the existing evidence.
The close second, constitution-hosted trust, would add entry schema before a real need.
Prior art opened: [GitHub secure use](https://docs.github.com/en/actions/reference/security/secure-use)
for trust and secrets, and shelf's any-proc, child-env, any-contract, any-shell-policy
and stream-proc contracts. `any-proc.call` times out only the direct child; capture stops
the process group on timeout. Shell-policy explicitly is not a security boundary.
Validation: `tests/test_v3_execution.py`; untested as an agent eval. Durable persistence
and authority history remain later rows.

**Destination** takes exactly one tag. `step` names a local next action, `flow` transfers the job, `actor` delivers it, `complete` gives a domain result in text, and `decision` links a policy governing what happens next. The sixth variant is `unknown`. Delivery alone leaves handling owed. A decision link alone cannot excuse missing work.

Automatic branches run in order by first match with exactly one final unconditional fallback. Choices are offered together subject to their guards. Timers may accompany either. Calls match eventual results through `covers`. A detached call also declares its immediate continuation. An interaction cannot restart a flow. List order never supplies an implicit next step.

Record common effects once on the step and additions on each outcome. A failed launch can retain a request without ever getting a worker id. **P3 · agreed (round 6, owner 2026-12-12)** — display common effects once above branch effects so a reader can inspect what a handler actually receives.

## 3. Checks

Evaluate the fact that creates the obligation even if its answer is absent. A required description left blank or unknown is incomplete in a claim relying on it. Each finding names the snapshot, subject, missing fact, responsible party and next action. “Structure”, “observation”, “approval” and “verification” below identify the only claims each row can block. Hints always print and never block.

| Id | Trigger | Hole caught | Blocks |
|---|---|---|---|
| C1a | Any typed link, local pick, patch target or binding | Missing, removed, wrong-kind or wrong-parent target, including crossed state owners and another call’s result. Resolve creates against the whole proposed batch. | Structure |
| C1c | A Source is supplied | Unknown or unavailable revision, missing location or anchor at that revision. Report what could be inspected without inferring intent. | Observation only |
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
| V1a | Evidence is claimed for a selected contract | Missing, unavailable or stale result for the exact policy, inputs, runner and code snapshot. | Verification |
| V1b | A contract result is requested | The selected test failed or has no passing run. Execute only on explicit request. | Verification |
| C2b | Definitions or facts appear to compete | Possible duplicate owners. Never auto-merge meanings. | Hint |
| C3a | Text uses an avoided word | Suggest the canonical term in context. | Hint |
| C5h | A human acts or a route is declared | Missing route, mismatched participant or unclear access restrictions. | Hint |
| C6b | A parameter exists | No declared consumer. | Hint |
| C7a | A pain exists | No linked response, proposal or deferral. | Hint |
| C8a | A decision offers choices | Missing alternatives, a single option without a fill-in or apparently duplicate answers. | Hint |

### Coverage and choice hints (proposed, slice 9)

C6b retains its existing typed consumer detection. C7a treats a direct `because`
link from another entry, or a decision's `applies_to`, as a linked response.
An effective reviewed option's `defers` explicitly names deferred work; an unchosen
or pending deferral and prose mentioning a pain do not. Deferral leaves the other
checks intact. Responses read parsed `effective_content`; candidate choices are
read only through `candidate_options`. No grant or computed work status is added.

C8a reports no options, or one option without an explicit fill-in. Two options
with nonempty declared effects are apparently duplicate when their `sets`,
`delegates`, `defers` and `accepts` compare equal with `same_literal`. Missing empty
effect collections have their declared empty defaults. Identity and label are
not effects. Different scalar types, list order, null removal and absent fields
remain distinct. Pairs without declared effects cannot be compared from prose;
different labels alone are not judged equivalent. Every duplicate pair carries
both option addresses and IDs; missing alternatives carry the decision identity,
and unanswered pains carry the pain identity. Severity lives only in `rules.py`.
The full plain check and parent difference also evaluate projected options.

The spec has no fill-in spelling. The minimal proposed marker is `{fill: name}`
at a schema-declared patch field; it inherits that field's type, has a nonempty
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

Rival readings were literal assigned effects, comparing prose labels, and no
duplicate detector. Literal effects are the narrowest deterministic reading
because deterministic-first forbids invented semantic equivalence. Comparing labels
is the close second but misses identical assignments under different labels.
The existing typed comparator, effective view and candidate parser are the local
precedent. For fill-ins, treating unknown as a fill-in would conflate an unresolved
answer with an explicit input; adding an answer transaction belongs to later slices.
Prior art opened: [JSON Schema value constraints](https://json-schema.org/understanding-json-schema/reference/generic)
distinguish enumerated and constant values; [Python comparisons](https://docs.python.org/3/library/stdtypes.html#comparisons)
allow cross-type numeric equality, requiring our stricter existing comparator.
These sources support the comparison distinction, not the proposed marker spelling.
T1 adds five single-option hints, preserves all 91 blocking findings and has no
C7a finding. The T1 fold's decision 2 may change who answers these hints later;
slice 9 does not implement grants. Eval: `tests/test_v3_choices.py`, ledger slice 9;
untested as an agent eval.

### Definition and route hints (proposed, slice 8)

C2b compares nonblank `term.says` definitions with other terms and `Fact.says`
definitions with other facts. Equality after NFC normalization, case folding and trimming
suggests competing owners; it never merges them. Different sentences are not judged
semantically equivalent. C3a matches each term's literal `avoid` phrases against
schema-declared prose with Unicode word boundaries and the same normalization.
Quoted and code spans are included: the spec grants no exemption. Allowed words
absent from `avoid` produce no substitution hint. Declarations of avoided words,
identities, references, local picks, source locations and runner names are not prose.
Typed unknown is not text; literal prose spelling unknown remains text.

Both checks read parsed effective content through `effective_content`; candidate patches
are checked by the existing full-check projection and parent difference, without reading
raw choices. C5h requires a nonblank route with the same participant for a human
action. A declared route needs a known source; start and interaction sources are actors.
Participant matching applies to human performers, since an actor may enter an automated
action. An explicit access predicate needs nonblank text; absence of `when` imposes no
invented access policy. Only a start defaults its destination to the first step.
Every hint's nonblocking severity lives in the `rules.py` registry, covering C2b, C3a,
C5h and the existing C6b. Hints affect neither exit status nor readiness and introduce
no save refusal; slice 8 adds no writer.

Rival readings were exact matching, semantic similarity, or adding no detector.
Exact matching is the narrowest computable reading because deterministic-first avoids
invented semantic judgements; semantic similarity is the close second but has no
specified threshold. Existing route checks and the schema parser are the local precedent.
Prior art opened: [Vale substitutions](https://docs.vale.sh/checks/substitution)
use preferred forms, word boundaries and optional case-insensitivity;
[Python Unicode normalization](https://docs.python.org/3/library/unicodedata.html#unicodedata.normalize)
distinguishes canonical NFC from broader compatibility folding. Neither establishes
duplicate business meaning. No new ontology field, term or owner answer is introduced.
Validation: `tests/test_v3_definitions.py`; untested as an agent eval, recorded in
`evals/ledger.md` and `evals/metrics.md`.

**P2 · agreed (round 6, owner 2026-12-12)** — extend C5d to require a known result description. An outside actor with no declared completion list would leave success coverage incomplete even after failure and silence have handlers.

### Transaction previews (proposed, slice 10)

`put DIRECTORY --preview --file BATCH [--rev REV]` validates a YAML or JSON list;
preview is mandatory. No storage writer, history event, answer activation or R2/R3
authority claim is introduced. `preview_batch(snapshot, batch)` is the pure API:
a complete detached snapshot plus ordinary full-check findings, or no snapshot
and structured R1 agent repairs. The original snapshot, batch and files stay unchanged.
An invalid member or projected R1 rejects the whole batch. Other findings remain
visible and do not refuse a preview; unknowns, unbound fills and unresolved typed
references remain holes, using `is_known` through the ordinary check.

Each member has `address: kind/id` and exactly one mapping, `create` or `patch`.
Creates supply their fields, with id and kind derived from the address; patches
require an existing address. Omitted fields stay untouched, mapping members merge,
ordered lists replace whole and null removes a field. Identity cannot change.
Duplicate addresses, existing creates and base-wide id collisions are R1, including
case folding and canonical Unicode equivalents. The slice 7 collision normalizer
owns this comparison. `Snapshot.reserved_ids` supplies explicit in-memory removed-id
reservations; durable reservations remain a history adapter's job in later slices.
Area placement (proposed, slice 10): the shared `id?` schema admits an explicit
`unknown` sentinel in both loading and preview; placement must be present, but may
remain unresolved because drafts preserve unknowns. Identity fills remain refused.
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

#### Computed work display (proposed, slice 13)

Count work items, not unique entries: each structured finding is one obligation;
each decision has a separate pending proposal/answer or unanswered question item,
and surviving effective answers have their own meaning items. This lets effective
five days be settled while proposed three days waits. A proposal matching the
effective pick and effects creates no new waiting item; changed effects under the
same option id still wait. No status is stored or accepted as YAML.
Every work display line starts with `status:` (proposed, slice 13), including
headlines and section headings. Finding lines keep their leading check code;
the snapshot header keeps its `# snapshot:` prefix.
Projected findings under a waiting option also carry waiting. Deferral matches only
the named work and its qualified parts; it never clears a finding or changes its party.
The decision's own proposal, pending answer or question also carries parked when
an effective deferral names it, alongside any waiting or to ask label.
Unknown reasons stay hole / agent research, using the finding's existing routing.

Only effective, known prescriptions that match current content can be settled, with
no applicable unresolved structural, integrity or approval finding. Unchosen option
holes, including a changed candidate reusing the approved option id, do not
unsettle the effective meaning. Observation and verification keep
their findings separately: neither a test result nor its absence answers a proposal.
The display says **settled on this snapshot**, under a proposed display header;
plain-loaded picks still have no receipt-validated claim of owner assent (rows 19/21).
This does not change check findings, readiness closure, execution or exit codes.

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
3. **Claim readiness.** Name a subject, snapshot and claim. Fail on integrity faults or any applicable blocker in the corresponding table rows. Report structural completeness, current approval, checked observations when requested and selected verification independently. Outside work and hints stay visible without vetoing this claim. Never interpret exit zero as universal correctness.

**P4 · agreed (round 6, owner 2026-12-12)** — follow dependencies from the named flow across areas, explain each inclusion and group findings by obligation. One missing timeout could carry hole, to ask and waiting together. Changing a remote worker’s completions would reopen the caller’s coverage even without an edit to the launch.

### Barrier display (proposed, slice 14)

Plain `check` now exits zero for ordinary C-findings, observation holes, unanswered
work, waiting, accepted limitations and hints. Integrity findings still exit 3;
usage is 2, an unavailable entry is 4, and a blocked named claim is 1. A requested
`--run` is a selected verification claim and can exit 1. Integrity corruption is
global, even outside a readiness closure, and prevents execution and any trustworthy
base claim. The existing batch preview alone determines save eligibility; no writer
or second validation path is introduced. Refused candidate checks retain all diagnostics.

Readiness reuses the full check, its effective-reference fixpoint closure and the
existing explicit C10a/V1a/V1b selections. It introduces no blanket approval request:
unselected approval or verification prints `not requested`. `--observations` requires
`--ready` and adds C1c to that claim's blockers. Findings remain visible when that
dimension is not selected. Only `--run` permits execution, with or without readiness;
invalid readiness targets never execute. Separate result sections name structure,
approval, observations and verification. Exact current meaning, recorded prescriptions,
choices and evidence accompany each obligation, including satisfied entries. Work
labels overlap within an obligation. Every inclusion has a dependency path; outside
work remains visible without vetoing the scoped claim, except global integrity.
Scoped option differences retain their applicable blockers: a proposed three-day
projection can fail an explicit approval request against recorded five days without
changing five days in the base. The display separates candidate choices from that
recorded meaning; it does not filter out projected C10a findings.
Loaded choices and synthetic effective answers are labelled not receipt-verified.
Exit zero explicitly covers only the printed scope and requested claims.

Rival readings: silently claim approval for every field, retain explicit requests,
or postpone the display. Explicit requests are narrowest because `one-owner-per-fact`
and `deterministic-first` preserve the existing check's selection contract. Blanket
approval would change C10a's trigger; postponement would omit this slice's acceptance.
Prior art opened: [SLSA provenance](https://slsa.dev/spec/v1.2/provenance) distinguishes
verifiable production information from an unsupported claim; the local explicit
approval requests, evidence bindings and computed work supply the implementation.
No new approval, authority or receipt mechanism is introduced. Deterministic validation
and the old exit-code dependencies are recorded in `evals/P3-readiness/README.md`;
untested as an agent eval. No KB decision is answered.

### Stale inspection (proposed, slice 11)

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
Because `one-owner-per-fact` and `deterministic-first`, resolution reuses the effective
view and canonical digest rather than duplicating assignment or hash logic.
Prior art opened: [RFC 9110 §§13.1.1–13.1.2](https://www.rfc-editor.org/rfc/rfc9110.html#section-13.1.1),
conditional target comparison and absence assertions. This is freshness support only;
it supplies no approval authority. Validation: `tests/test_v3_inspections.py`, ledger and
metrics; untested as an agent eval. No KB decision is answered.

### Source inspection (proposed, slice 3)

C1c inspects each supplied Source separately. Missing or unknown revisions, unavailable
commits, missing locations and missing anchors block observation alone. Plain check prints
these findings; `--ready` still claims structure and displays the same closure-filtered
findings without letting observation holes veto structure. No new claim command is added.

The narrow reading of immutable revision is a 7–40 lowercase hexadecimal commit id,
resolved through shelf `git-porcelain` before reading the tree at the resolved commit.
Mutable names, including `HEAD` and `.`, cannot establish observations. Locations are
repository-relative regular or executable blobs, never symlinks or submodules. Repository
discovery starts at the command's cwd; source paths never select a repository or touch the
checkout. Unsafe and credential paths are refused before any blob read.

Anchors use shelf `any-markdown`: GitHub heading anchors and its `lines:` ranges. No
language-specific symbol lookup or execution is implied. Absence of `src` creates no
observation obligation. Option-produced snapshots run the same inspection and retain only
findings new against their parent, with structured `src[index].field` identities.

Rival readings: accept mutable names, require immutable commit ids, or add no inspection.
The second follows the Source revision type and `error-first`; named snapshots prevent a
checkout replacement from certifying an observation. Existing shelf readers supply the
mechanism (`one-owner-per-fact`). Prior art opened: [Git revisions](https://git-scm.com/docs/gitrevisions),
`git-porcelain`'s commit/tree and path contracts, and `any-markdown`'s section reader.
Heading and line anchors reuse those contracts; code symbols and new claim interfaces wait
outside slice 3. Agent eval: untested; deterministic scenarios and the T1 probe only.

### Structured finding metadata (proposed, slice 2)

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

1. `put` edits the candidate. Builders see effective policy by default. Show a pending replacement alongside it. A proposal recommends, an answer selects, and only effective answers activate effects.
2. `review` or a focused `show` displays current meaning, ordered cards, options, proposal, consequences, targets and authority. Issue one tool-bound receipt. A batch yes covers precisely those cards. A bare yes cannot select a changing queue. Clarify ambiguous replies.
3. Each option patches only what it changes. Omitted fields are untouched relative to the reviewed baseline. A typed fill-in occupies a target field and inherits its type. Validate the supplied value and preview the bound effects before activation. A null field removes that field, a null target removes that entry. Record rejection even when nothing changes.
4. On a switch, reconstruct from the reviewed pre-choice baseline. Display effects retained, reverted and replaced. Preserve independent later edits outside the choice only as shown. Explicitly name any displaced event and fields. A later timestamp cannot win a conflict.
5. Under one writer lock validate the entire receipt, baselines, selected options, effects and live authority. Save answer, snapshots, history and effective patches atomically. A stale card fails the batch. Unchanged cards may be reviewed separately. Never activate an unresolved target effect.
6. Capture a live paraphrase immediately, with any hedge in a note. Keep an unresolved condition pending and the previous policy effective. Clarification or correction appends a new event. Read back answers, notes, agent choices and removals even after settlement. No stored “already shown” position. Repetition after resumption is safe.

### Durable tool records

#### Protected batch interface (proposed, slice 12)

`preview_batch(snapshot, ProtectedBatch(members, answers, claims, receipt))` accepts typed
in-memory records before durable history exists. `members` retains slice 11's list or
inspection envelope. Bare lists remain explicitly unsaveable previews. R3 applies to
previews too. No writer, receipt issuer, authentication adapter or history store is added.

R3 covers the batch path only. Plain loading continues to trust a raw `answer.chose`
from YAML. Until reviewed history exists (row 19) and tool-bound receipts exist (row 21),
a committed answer in YAML is trusted as committed by Git. This slice adds no loading
trust rule and no receipt field to entry YAML.

The narrow trust boundary is `Snapshot.authority`: its owner, authenticated speaker,
retained receipts and grants come from the constitution/config at the evaluated revision,
supplied by a trusted adapter. Loading ordinary YAML supplies none of them; candidate
entries cannot supply or change them. Like slice 7's trusted runners, these are trusted
snapshot inputs, never fields the batch may set about itself. Python callers holding the
whole snapshot are inside that boundary; this interface does not authenticate a person.

`review_binding` computes the five receipt members, never proof of display. Owner approval
requires exact equality with a receipt retained by the snapshot and the current binding.
Cards preserve order. Meaning binds the displayed decision content, format, revision,
constitution selector and the other members. Targets reuse effective bindings and slice
11 inspections, including a missing-value fingerprint for absent entries. Effects bind
the exact member batch, bound option, condition, supersession and approval field paths.
Authority binds the snapshot's owner, speaker and exact grants. Recomputed hashes alone
cannot issue a receipt. A retained receipt's `by` is the snapshot's owner; delegated
speakers remain separate from this owner attribution. Owner approval requires the snapshot's owner as speaker; a
delegated answer records its agent as speaker and cites a snapshot-held owner grant.

`AnswerEvent` carries an `EffectiveAnswer`, `by`, optional grant reference and an explicit
effective/pending condition. Pending events append without applying effects. Validation
compares the before and after effective views through the full shared prescription projection.
Every newly effective answer or prescription, and changed effective content, must match
an event covering the final content, with an owner receipt or an in-scope snapshot grant.
Selected effects use the typed `sets` accessor and `is_known`; a whole-map fill or sentinel
cannot activate or supersede. Earlier event ids cannot recur. Raw answer fields cannot create assent.
The selected option must already exist in the inspected snapshot and survive the batch
unchanged; creating an option and answering it together waits for the later answer transaction.
Chosen option edits and direct writes over approved prescriptions fail R3; new options,
proposals and unrelated fields remain saveable. Snapshot-held historical answer content
stays effective until a valid answer, including explicit sparse supersession, replaces it.

Grants enumerate existing decision addresses; area selectors and future members are
excluded. Only direct owner grants are recognised. A delegated answer cannot issue a
subgrant or replace an existing effective answer or another decision's protected meaning.
Because historical `EffectiveAnswer` has no authenticated author yet, any previous effective
answer is conservatively protected from delegated replacement. This narrower reading
waits for durable attribution in later slices. The existing typed comparator, `is_known`,
content-digest fingerprint and effective prescription view remain their sole owners.
An effective removal reserves its normalised bare id in the returned snapshot across
all kinds. Durable reservation persistence remains with `ogy-sr30`.

Prior art opened: [OWASP Transaction Authorization](https://cheatsheetseries.owasp.org/cheatsheets/Transaction_Authorization_Cheat_Sheet.html),
especially displayed significant data, server-side validation and tamper protection.
Rival readings: trust caller-computed hashes; validate typed records against snapshot
trust (chosen, because `error-first` and `deterministic-first`); defer R3 until storage
(rejected for this slice because it leaves the specified protected writes unchecked).
Regression eval: `tests/test_v3_protection.py`; untested as an agent eval.

One append-only history travels with the base. Retain exact content behind references, including successive answers before a commit. Retain events for answers, removals, semantic conversions and the baselines needed to recover them. Ordinary puts need only the inspected baseline and current candidate. Git may be the only record of earlier unreviewed text. Never compact away a needed baseline or removal. Derive current choice, agreements, removed-id reservations and read-back from events. No separate detail wrapper.

| History member | Type and presence | Job |
|---|---|---|
| id | generated permanent event key | Identify this operation. |
| operation | put, answer, remove or convert, required | Distinguish ordinary change, assent, loss and conversion. |
| at | generated instant | Order events for inspection. |
| where | session text or explicit unknown | Locate the interaction. |
| by | required owner or agent identity | Attribute the choice using the adapter’s trust boundary. |
| before | required immutable content references | Recover baselines and removed content. |
| after | required immutable content references | Recover the exact result. |
| receipt | Receipt required for approval, otherwise absent when inapplicable | Preserve what was displayed. |
| choice | decision and option references with bound fill-ins on answers | Preserve the actual selection, including a no. |
| said | plain text required on answer | Keep a live paraphrase. No message archive or quotes. |
| note | optional text | Preserve a hedge or qualification. |
| delegated | Grant event reference for explicit delegation, or the bound §5 rule version for default authority. Required for every agent answer. | Trace the authority used then. |
| supersedes | list of event and field references, default empty | Displace only named prescriptions. |
| reason | decision reference or text required for removal or conversion | Explain the loss or change. |
| condition | effective or pending, effective for valid unconditional action | Separate recording from activation. |

| Receipt member | Required content, including explicit empty collections |
|---|---|
| cards | Ordered card identities, including reopened questions. |
| meaning | One checkable binding over the displayed questions, options and proposal, readable snapshot and format context, and the other four members. Retain the display behind it. |
| targets | Relevant target baseline fingerprints, including absence on creates. |
| effects | Fingerprints of exact displayed changes, removals and reversals. |
| authority | Owner path, effective grant fingerprints and reviewed scope, or default rule version, reviewed scope and justification for eligibility. Retain the rule text with the display. |

A caller recomputing hashes cannot establish display. Validate the tool-issued binding against retained content. Identity comes from the interaction boundary. Report weak local trust explicitly. A name typed into a CLI proves nothing about the speaker. Local records cannot defend against someone rewriting the entire base.

**Git** preserves committed files, diffs, revision ancestry and commit attribution. **ogy** preserves which person or agent chose what, the review they saw, conditions, displaced effects, removed identities and intermediate answers between commits. A commit author cannot stand in for assent. ogy performs no automatic Git writes.

## 6. Commands

All six have read-only generated help and reject unknown flags. Reads default to the working copy, accept an explicit snapshot and print the snapshot and format. An unavailable revision is an error. Never silently substitute another.

**Snapshot reader syntax (proposed, slice 1).** `check <directory>` and
`show <address> [directory]` accept `--rev <revision>`; `.` means the working copy.
A revision must name a commit and resolves once to its immutable Git tree through
shelf's reader. Repository discovery starts from the process's current directory;
the target is mapped lexically inside that repository. A target outside it or a
revision naming a tree or blob is a usage error (exit 2). Both
entries and `base.yml` come from that tree, including when working files differ
or are absent. Reads print the resolved commit SHA (or `.`) and format in a YAML comment.
`base.yml` sits beside an `entries` directory, or inside a directly supplied entry
directory, and requires exactly `format: ogy-v3` and `constitution: area/<id>`.
Unsupported formats and unavailable revisions are errors. Existing entry-only
snapshots without `base.yml` retain `ogy-v3` and `area/constitution`; a present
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
| answer | Use the displayed receipt to choose or fill one or several cards, record live paraphrases and notes, validate authority and apply effective changes together. |
| review | Select questions and changed meanings, compare options and consequences against current policy and issue the receipt. Display alone creates no stored round or assent. |
| show | Open with constitution, glossary and work counts. Inspect entries, areas, generated schemas, current and proposed meaning, history, snapshot differences, reverse impact, work or read-back. Separate reasons from impact. |
| find | Search by words or stable ids across live and removed entries and answers. Distinguish current, superseded, rejected and removed hits. |
| check | Diagnose integrity and work or test named claims. Plain mode reads recorded evidence only. Explicit execution selects trusted declared contracts and reports pass, fail, not run or unavailable with exact inputs and freshness. |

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

**Answer.** Suppose the owner chooses notification and supplies a duration. Bind the choice, value, receiving steps and changes to the receipt. Save the paraphrase and effects together. Until effective, this remains a candidate. Link the run id to its originating request on acknowledgement.

| Launch outcome covers | Handling action | Explicit continuation |
|---|---|---|
| `flow/worker#outcomes/finish/report` | Coordinator matches the id and attaches the report to that request. | Complete as delivered. |
| `failure` | Coordinator sends the failure to the requester. | Complete as failed. |
| `silence`, after `parameter/deadline` from launch | Coordinator checks by id and escalates to the operator. | Operator opens an investigation and completes the escalation. |

Inspect two simultaneous launches and a late result. An inbox alone cannot identify which request to close. Linked actions establish responsibility. They cannot prove delivery, correct correlation or handling on every runtime path.

**Ready?** Ask about `flow/launch` on snapshot S. Check the declared continuations, worker results, receiving actions, deadline and effective policy. Report structure, approval and selected evidence separately. A complete proposal can still be waiting. A pending exception, deferral or recipient alone covers nothing. An agreed unbounded wait settles timing only.

If the owner instead accepts no follow-up, keep the limitation next to the result. Example display for a single run with timing explicitly included in the answer:

```
flow/launch · snapshot S · run 42 · spawn
Structure   ready with an accepted gap for this run
Approval    decision/no-follow-up · effective owner answer
Absent      report attachment, failure notice, silence escalation
Timing      no deadline for this run, explicitly accepted
Consequence the requester may never learn that the work failed
Evidence    no contract selected
```

**P5 · agreed (round 6, owner 2026-12-12)** — match exceptions against the reviewed call and individual obligations. Excuse timing only if named. A new completion outside that match would block again. The owner’s right to a visible bounded exception is already agreed.

### Effective assignment comparison (proposed, slice 4)

C9d compares prescriptions after effective answers and their explicit supersessions are projected.
An unanswered proposal prescribes nothing, including while its option is tried for structural findings.
Five agreed days and a pending three days therefore do not conflict. A projection that introduces
another effective answer runs C9d through the same full plain check and parent finding difference.

Before durable history exists, `Snapshot.answers` accepts trusted in-memory `EffectiveAnswer`
records: an answer id, decision address, reviewed Option, explicit supersessions and an effective
flag. Pending records contribute neither assignments nor supersession. An explicit empty tuple
means no effective answers. `None` retains the prototype's `decision.answer.chose` projection from
the selected option; it supplies no supersession. These inputs prove neither approval nor authority.
Supplied reviewed options survive candidate edits and option projections. Durable loading,
activation, receipts and history protection remain later slices; no answer fields are added to YAML.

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

### Approved meaning requests (proposed, slice 5)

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

### Accepted-gap snapshot syntax (proposed, slice 2)

The read-only prototype consumes a projected effective answer as `decision.answer: {chose: <option id>}`.
This is supplied snapshot data, not proof of owner authority. It neither records answers nor implements receipts,
history, activation or protection against editing approved options. A future history adapter must produce this
projection from the reviewed effective option, never from an edited candidate. A proposal alone accepts nothing.

An option's `accepts` lists bounded exceptions. Each has `call` (one qualified call step), `reviewed` (the exact
Step mapping shown at review), and `obligations`. Each obligation has `kind` (`handling`, `description` or `timing`)
and `result`. Handling names one callee completion, `failure` or `silence`. Description names one callee completion
or `results` (the missing known-result declaration). Timing names only `silence`. Handling and description remain
separate even for the same completion; each needs its own acceptance. Both print C5d; timing prints C5f.
A completion obligation also supplies `reviewed`, its exact Outcome mapping; symbolic results cannot carry it.
Other kind/result combinations are refused with R1. A call without an identified recipient remains a hole.
There are no wildcard results, check-wide exceptions or implicit timing exceptions.

```yaml
answer: {chose: accept}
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
| handler | Cut | Code owns implementation. Optional verify supplies selected executable bridge. |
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
| check | Kept | check, explicit snapshot and optional contract execution. |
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
| reply | Merged | answer with the displayed receipt and card selection. |
| review | Kept | review, exact content and effects before approval. |
| serve | Cut as a verb | Local service/board transport with the same authority checks. |
| show | Kept | show, opening context and focused computed views. |
| stamp | Cut | No universal build ledger. Check verification mode for declared contracts. |
| status | Derived | show overview from work model. |
| work | Derived | check findings and show work. No universal implementation-status claims. |

## 10. Counts

Count declarations, including defaults. Expand shared fields once per host kind, nested members once per record definition and obligations once per distinct id. Exclude examples, repeated instances, destination variants, identity and configuration from authored fields. Keep tool metadata separate. Today’s inventory counts checker codes, whereas v2 and v3 count obligations. The comparisons describe surface area only.

| Inventory | Today | v2 | v3 |
|---|---:|---:|---:|
| Kinds | 31 | 7 | 7 |
| Authored fields | 110 | 91 | 78 |
| Nested record types | — | 14 | 12 |
| Check codes or obligations excluding separate hints | 69 | 33 | 17 |
| Separate hints | — | — | 6 |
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
| Checks including hints | 12 structure + 1 observation + 2 approval + 2 verification + 6 hints | 23 |
| Tool metadata | 15 history + 5 receipt + 4 local ids | 24 |
| Authored plus audited metadata | 78 + 24 | 102 |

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

Carry that same capture through partial save, review, stale-answer rejection, valid answer and builder handoff. Compare notification against a bounded exception. Test concurrent runs, a late report and a new completion. Record which proposed displays or checks would change the outcome. Use shop expiry as a second boundary check within the trial. Change five days to three, confirm the pending proposal leaves five effective, then check that old evidence cannot certify the changed cutoff. No replacement or behavioral evaluation has been performed.
