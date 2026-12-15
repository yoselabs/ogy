# v1 to v3 loss report (dry run)

Nothing was written to the knowledge base. Every v1 field, kind and entry has one home below.

## Summary

- v3 entries built: 25 (invalid: 0)
- history events built: 1; retained content: 1
- rule and decision pairs merged: 0
- id clashes refused: 4
- identity rows by status: converted 51, folded 1, lost 7, merged 14, refused 8, removed 1
- top-level fields (partial: read, part of it has no home) by status: awaiting-4b 6, converted 71, lost 53, partial 15, refused 37
- loss rows: 107; reviewed readings: 27
- built files not carried: 19 (50 lines)
- unaccounted values: 0
- unread inputs: 0
- v3 check findings on the converted base: 47 (CALL_HANDLING 4, CALL_TIMING 1, DATA_REASON 1, ENTRY_LINK 1, FLOW_START 3, KNOWN_REASON 16, MISSING_ALTERNATIVES 7, PARAMETER_CONSUMER 1, ROOTED_REASON 1, STEP_ACTION 6, STEP_REACHABILITY 4, TIMER_DURATION 1, UNANSWERED_PAIN 1)

## awaiting phase 4b (owner decision)

6 top-level fields hold owner agreements or answers; none was converted.

| field | count |
|---|---|
| agreed | 3 |
| answers | 3 |

15 nested owner answers (option `decided`, step and attribute `agreed`) wait the same way; 4 option `decided_of` fingerprints wait with them.

## Id clashes refused

- `late-fee`: product/lending/decision/late-fee, product/lending/quantity/late-fee
- `loan`: product/lending/entity/loan, product/shared/term/loan
- `member`: product/lending/actor/member, product/shared/term/member
- `reply-wait`: product/lending/decision/reply-wait, product/lending/quantity/reply-wait

## Whole entries and kinds with no v3 home

| §9 row that cuts it | entries | first three |
|---|---|---|
| id clash refused (coordinator decision 2026-12-15): one id, several v1 entries; only a rule and a decision of the very same id merge, so no entry is invented for the others | 8 | product/lending/actor/member, product/lending/decision/late-fee, product/lending/decision/reply-wait … |
| §9 kinds, dependency: Merged / cut. Outside behavior → actor. Package pins → manifest, no duplicate entries. | 1 | software/lending/dependency/mailer |
| §9 kinds, goal: Merged. pain.wanted. Distinct remedy results may be policy decisions. No converted pain hosts this goal's `wanted`. | 1 | product/lending/goal/tools-reach-members |
| §9 kinds, handler: Cut. Code owns implementation. Optional `verify` declares a contract; its check is deferred. | 2 | software/lending/handler/lend, software/lending/handler/send-reminder |
| §9 kinds, interface: Merged. Flow entries for starts and interactions. Detailed screen composition → design/code. It serves no converted step, so no flow can hold its entry. | 1 | product/lending/interface/loans-report |
| §9 kinds, setting: Cut / merged. Runtime binding → code. Agreed default → parameter. Override permission → decision. | 2 | software/lending/setting/remind-every, software/lending/setting/smtp-host |

## Fields with no v3 home

| field | §9 row that cuts it | count | first at |
|---|---|---|---|
| actor | §9 kinds, step: Merged. flow.steps with stable key. Field actor: The actor is not a converted v3 actor; v3 names it `unknown`. | 1 | product/lending/workflow/borrow |
| after | §9 kinds, timeout: Merged. Timed outcome with after → parameter. Field after: The timer is no converted parameter; v3 names it `unknown`. | 1 | product/lending/workflow/borrow |
| allows | §9 kinds, interface: Merged. Flow entries for starts and interactions. Detailed screen composition → design/code. Field allows: no §9 row names this field; the kind row is cited | 1 | product/lending/interface/loans-report |
| constrains | §9 kinds, rule: Merged. Applicable policy decision. Literal values → parameter. Field constrains: A rule constrains entries; these have no converted v3 entry to apply to. | 3 | product/lending/rule/at-most-max-loans |
| covers_ends | §9 kinds, case: Merged. Automatic guarded outcome. Field covers_ends: no §9 row names this field; the kind row is cited | 2 | product/lending/workflow/remind |
| declares | §9 kinds, option: Merged. decision.options. Field declares: no §9 row names this field; the kind row is cited | 1 | software/lending/decision/mailer |
| default | §9 kinds, setting: Cut / merged. Runtime binding → code. Agreed default → parameter. Override permission → decision. Field default: no §9 row names this field; the kind row is cited | 1 | software/lending/setting/remind-every |
| delegates | §9 kinds, option: Merged. decision.options. Field delegates: no §9 row names this field; the kind row is cited | 1 | product/lending/decision/fee-details |
| derived | §9 kinds, attribute: Merged. term.facts and read/write links. Scalar storage schema stays in code. Field derived: no §9 row names this field; the kind row is cited | 1 | product/lending/entity/tool |
| effects | §9 kinds, effect: Merged. Outcome/step writes, moves and destinations. Database transaction detail → code. Only a state move has an outcome field; this effect has no v3 home. | 5 | product/lending/workflow/borrow |
| event | §9 kinds, workflow: Kept. Renamed flow. Field event: The event names no converted transition. | 1 | product/lending/workflow/close-loan |
| for | §9 kinds, goal: Merged. pain.wanted. Distinct remedy results may be policy decisions. Field for: No converted pain hosts this goal. | 1 | product/lending/goal/tools-reach-members |
| form | §9 kinds, interface: Merged. Flow entries for starts and interactions. Detailed screen composition → design/code. Field form: §9 kinds, interface: Detailed screen composition → design/code. | 4 | product/lending/interface/borrow-cli |
| hash | §9 kinds, rule: Merged. Applicable policy decision. Literal values → parameter. Field hash: A ledger bookkeeping field; the v1 revision in Git still holds it. | 1 | product/lending/rule/old-reminder-rule |
| id | §9 kinds, setting: Cut / merged. Runtime binding → code. Agreed default → parameter. Override permission → decision. Field id: no §9 row names this field; the kind row is cited | 2 | software/lending/setting/remind-every |
| includes | §9 kinds, interface: Merged. Flow entries for starts and interactions. Detailed screen composition → design/code. Field includes: no §9 row names this field; the kind row is cited | 1 | product/lending/interface/borrow-page |
| inputs | §9 kinds, interface: Merged. Flow entries for starts and interactions. Detailed screen composition → design/code. Field inputs: §9 kinds, input: Merged. Entry route plus fact writes; no input record remains. | 1 | product/lending/interface/borrow-cli |
| keeps | §9 kinds, option: Merged. decision.options. Field keeps: no §9 row names this field; the kind row is cited | 1 | product/lending/decision/fee-rounding |
| last_seen | §9 kinds, rule: Merged. Applicable policy decision. Literal values → parameter. Field last_seen: A ledger bookkeeping field; the v1 revision in Git still holds it. | 1 | product/lending/rule/old-reminder-rule |
| many | §9 kinds, attribute: Merged. term.facts and read/write links. Scalar storage schema stays in code. Field many: §9 kinds, attribute: Scalar storage schema stays in code. | 1 | product/lending/entity/tool |
| name | §9 kinds, setting: Cut / merged. Runtime binding → code. Agreed default → parameter. Override permission → decision. Field name: no §9 row names this field; the kind row is cited | 2 | software/lending/setting/remind-every |
| offers | §9 kinds, interface: Merged. Flow entries for starts and interactions. Detailed screen composition → design/code. Field offers: no §9 row names this field; the kind row is cited | 2 | product/lending/interface/borrow-cli |
| ontology | §9 kinds, rule: Merged. Applicable policy decision. Literal values → parameter. Field ontology: A ledger bookkeeping field; the v1 revision in Git still holds it. | 1 | product/lending/rule/old-reminder-rule |
| options.sets (patch to another entry) | §9 kinds, dependency: Merged / cut. Outside behavior → actor. Package pins → manifest, no duplicate entries. The target has no v3 entry: it is cut, merged, refused or a part with no qualified key. | 2 | software/lending/decision/mailer |
| performs | §9 kinds, handler: Cut. Code owns implementation. Optional `verify` declares a contract; its check is deferred. Field performs: §9 kinds, handler: Cut. Code owns implementation. | 2 | software/lending/handler/lend |
| pin | §9 kinds, dependency: Merged / cut. Outside behavior → actor. Package pins → manifest, no duplicate entries. Field pin: §9 kinds, dependency: Package pins → manifest, no duplicate entries. | 1 | software/lending/dependency/mailer |
| proof | §9 kinds, rule: Merged. Applicable policy decision. Literal values → parameter. Field proof: Test proof reaches code through `verify` contracts; their check is deferred (decision v3-ready-unbuilt-checks). | 1 | product/lending/rule/late-fee-is-per-day |
| reads | §9 kinds, case: Merged. Automatic guarded outcome. Field reads: A guard reads parameters, facts or states in v3; this target is none of those or is not converted. | 3 | product/lending/workflow/borrow |
| realizes | §9 kinds, capability: Merged. flow before steps are designed. Field realizes: A reason is a pain or decision; these targets are neither or are not converted. | 1 | product/lending/capability/lend-tools |
| realizes | §9 kinds, dependency: Merged / cut. Outside behavior → actor. Package pins → manifest, no duplicate entries. Field realizes: v3 declares no realizes link; a flow explains itself through `because`. | 1 | software/lending/dependency/mailer |
| realizes | §9 kinds, workflow: Kept. Renamed flow. Field realizes: v3 declares no realizes link; a flow explains itself through `because`. | 1 | product/lending/workflow/borrow |
| result | §9 kinds, end: Merged. Explicit labelled completion destination and call outcome coverage. Field result: no §9 row names this field; the kind row is cited | 7 | product/lending/workflow/borrow |
| satisfies | §9 kinds, case: Merged. Automatic guarded outcome. Field satisfies: v3 declares no satisfies link; policy reaches behavior through decision.applies_to. | 1 | product/lending/workflow/borrow |
| satisfies | §9 kinds, choice: Merged. Person-selected guarded outcome. Field satisfies: v3 declares no satisfies link; policy reaches behavior through decision.applies_to. | 1 | product/lending/workflow/borrow |
| satisfies | §9 kinds, dependency: Merged / cut. Outside behavior → actor. Package pins → manifest, no duplicate entries. Field satisfies: v3 declares no satisfies link; policy reaches behavior through decision.applies_to. | 1 | software/lending/dependency/mailer |
| satisfies | §9 kinds, handler: Cut. Code owns implementation. Optional `verify` declares a contract; its check is deferred. Field satisfies: v3 declares no satisfies link; policy reaches behavior through decision.applies_to. | 1 | software/lending/handler/send-reminder |
| satisfies | §9 kinds, interface: Merged. Flow entries for starts and interactions. Detailed screen composition → design/code. Field satisfies: v3 declares no satisfies link; policy reaches behavior through decision.applies_to. | 1 | product/lending/interface/borrow-page |
| satisfies | §9 kinds, step: Merged. flow.steps with stable key. Field satisfies: v3 declares no satisfies link; policy reaches behavior through decision.applies_to. | 1 | product/lending/workflow/borrow |
| satisfies | §9 kinds, timeout: Merged. Timed outcome with after → parameter. Field satisfies: v3 declares no satisfies link; policy reaches behavior through decision.applies_to. | 1 | product/lending/workflow/borrow |
| satisfies | §9 kinds, workflow: Kept. Renamed flow. Field satisfies: v3 declares no satisfies link; policy reaches behavior through decision.applies_to. | 1 | product/lending/workflow/borrow |
| says | §9 kinds, area: Kept. Placement independent of identity. Field says: no §9 row names this field; the kind row is cited | 1 | software/lending/area/lending |
| says | §9 kinds, dependency: Merged / cut. Outside behavior → actor. Package pins → manifest, no duplicate entries. Field says: no §9 row names this field; the kind row is cited | 1 | software/lending/dependency/mailer |
| says | §9 kinds, goal: Merged. pain.wanted. Distinct remedy results may be policy decisions. Field says: No converted pain hosts this goal. | 1 | product/lending/goal/tools-reach-members |
| says | §9 kinds, handler: Cut. Code owns implementation. Optional `verify` declares a contract; its check is deferred. Field says: no §9 row names this field; the kind row is cited | 2 | software/lending/handler/lend |
| says | §9 kinds, interface: Merged. Flow entries for starts and interactions. Detailed screen composition → design/code. Field says: no §9 row names this field; the kind row is cited | 4 | product/lending/interface/borrow-cli |
| says | §9 kinds, setting: Cut / merged. Runtime binding → code. Agreed default → parameter. Override permission → decision. Field says: no §9 row names this field; the kind row is cited | 2 | software/lending/setting/remind-every |
| shows | §9 kinds, interface: Merged. Flow entries for starts and interactions. Detailed screen composition → design/code. Field shows: no §9 row names this field; the kind row is cited | 2 | product/lending/interface/borrow-page |
| src | §9 kinds, goal: Merged. pain.wanted. Distinct remedy results may be policy decisions. Field src: no §9 row names this field; the kind row is cited | 1 | product/lending/goal/tools-reach-members |
| src | §9 kinds, handler: Cut. Code owns implementation. Optional `verify` declares a contract; its check is deferred. Field src: no §9 row names this field; the kind row is cited | 2 | software/lending/handler/lend |
| src | §9 kinds, interface: Merged. Flow entries for starts and interactions. Detailed screen composition → design/code. Field src: no §9 row names this field; the kind row is cited | 4 | product/lending/interface/borrow-cli |
| src | §9 kinds, setting: Cut / merged. Runtime binding → code. Agreed default → parameter. Override permission → decision. Field src: no §9 row names this field; the kind row is cited | 2 | software/lending/setting/remind-every |
| type | §9 kinds, attribute: Merged. term.facts and read/write links. Scalar storage schema stays in code. Field type: §9 kinds, attribute: Scalar storage schema stays in code. | 2 | product/lending/entity/tool |
| unlike | §9 kinds, area: Kept. Placement independent of identity. Field unlike: no §9 row names this field; the kind row is cited | 1 | software/lending/area/lending |
| uses | §9 kinds, handler: Cut. Code owns implementation. Optional `verify` declares a contract; its check is deferred. Field uses: no §9 row names this field; the kind row is cited | 2 | software/lending/handler/lend |
| why | §9 kinds, principle: Merged. Settled decision in distinguished constitution area. Field why: A principle's why is text, or a reference beside its `because`; v3 `because` keeps the references of `because`. | 1 | constitution/principle/members-first |
| workarounds | §9 kinds, dependency: Merged / cut. Outside behavior → actor. Package pins → manifest, no duplicate entries. Field workarounds: §9 kinds, workaround: Adapter detail → code. | 1 | software/lending/dependency/mailer |

## Built lines (a listed loss)

19 files under built/, 50 lines, are not carried.

## Readings the owner reviews in phase 4b

- 1 x area of the same name in the other layer folded into one v3 area (the layers principle is open)
- 7 x rule became a decision whose says is the rule sentence; it has no options yet

## Not read

- none

## Converted entries that v3 validation refuses

- none
