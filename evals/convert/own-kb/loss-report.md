# v1 to v3 loss report (dry run)

Nothing was written to the knowledge base. Every v1 field, kind and entry has one home below.

## Summary

- v3 entries built: 676 (invalid: 0)
- history events built: 260; retained content: 284
- owner answers: 179 emitted as answer events, 407 listed (history cannot establish them)
- groups of one id merged into one entry: 49
- id clashes refused: 5
- identity rows by status: converted 2168, folded 5, lost 41, merged 136, refused 28, removed 97
- top-level fields (partial: read, part of it has no home) by status: awaiting-4b 439, converted 2317, lost 1101, partial 268, refused 55
- loss rows: 2213; reviewed readings: 1999
- built files not carried: 147 (299 lines)
- unaccounted values: 0
- unread inputs: 0
- v3 check findings on the converted base: 829 (CALL_DESCRIPTION 2, CALL_HANDLING 8, CALL_TIMING 2, DATA_REASON 5, ENTRY_LINK 168, FACT_SUPPLY 1, FLOW_START 25, INITIAL_STATE 2, KNOWN_REASON 333, MISSING_ALTERNATIVES 66, MOVE_REACHABILITY 2, NONTERMINAL_ACTION 1, PARAMETER_CONSUMER 11, ROOTED_REASON 183, STATE_REACHABILITY 5, STEP_ACTION 12, STEP_REACHABILITY 2, UNANSWERED_PAIN 1)

## awaiting phase 4b (owner decision)

439 top-level fields hold owner agreements or answers; none was converted.

| field | count |
|---|---|
| agreed | 186 |
| answers | 253 |

959 nested owner answers (option `decided`, step and attribute `agreed`) wait the same way; 878 option `decided_of` fingerprints wait with them.

## Id clashes refused

- `constitution-budget`: software/ontology/decision/constitution-budget, software/ontology/quantity/constitution-budget
- `no-answer-path`: product/shared/term/no-answer-path, software/ontology/decision/no-answer-path
- `overlap-read`: product/inspection/capability/overlap-read, product/inspection/decision/overlap-read
- `preview-a-new-requirement`: product/inspection/capability/preview-a-new-requirement, product/inspection/decision/preview-a-new-requirement
- `stage-views`: product/inspection/capability/stage-views, product/inspection/decision/stage-views

## Whole entries and kinds with no v3 home

| §9 row that cuts it | entries | first three |
|---|---|---|
| id clash refused (coordinator decision 2026-12-15): one id, several v1 entries; only a decision with a rule or a principle, an entity and a term, or an actor and a term of the very same id merge, so no entry is invented for the others | 10 | product/inspection/capability/overlap-read, product/inspection/capability/preview-a-new-requirement, product/inspection/capability/stage-views … |
| §9 commands, remove: Merged. put withdrawal/removal preview; a removed id stays reserved. | 18 | constitution/principle/missing-is-computed, product/language/rule/shared-entries-home, product/review/rule/review-delegation … |
| §9 kinds, attribute: Merged. term.facts and read/write links. Scalar storage schema stays in code. the snapshot does not pass v1's field check, so it is listed whole | 4 | product/capture/entity/entry/attr/src, product/removal/entity/removed-item/attr/at, product/removal/entity/removed-item/attr/replaced-by … |
| §9 kinds, case: Merged. Automatic guarded outcome. the removed address does not belong to v1's ontology (its layer, folder, owner chain or the key it sat under) | 3 | product/review/guard/all-round-names-its-cards, software/mcp/guard/reply-names-its-round, software/writes/guard/write-lock-free |
| §9 kinds, case: Merged. Automatic guarded outcome. the snapshot does not pass v1's field check, so it is listed whole | 3 | product/checks/workflow/check-and-land/step/judge/case/findings, software/checks/workflow/pre-commit-check/step/check/case/findings, software/checks/workflow/pre-commit-check/step/check/case/untouched |
| §9 kinds, dependency: Merged / cut. Outside behavior → actor. Package pins → manifest, no duplicate entries. | 4 | software/mcp/dependency/argparse-mcp, software/mcp/dependency/fastmcp, software/storage/dependency/shelf … |
| §9 kinds, dependency: Merged / cut. Outside behavior → actor. Package pins → manifest, no duplicate entries. the v1 kind has no v3 identity to keep reserved | 1 | software/viewing/dependency/lit-html |
| §9 kinds, end: Merged. Explicit labelled completion destination and call outcome coverage. the removed part has no qualified key in v3, or its owner was not converted | 1 | product/setup/workflow/init-repository/end/refused |
| §9 kinds, goal: Merged. pain.wanted. Distinct remedy results may be policy decisions. No converted pain hosts this goal's `wanted`. | 1 | product/ontology/goal/describes-its-target-products |
| §9 kinds, handler: Cut. Code owns implementation. Optional `verify` declares a contract; its check is deferred. | 11 | software/checks/handler/check, software/mcp/handler/run-tool, software/setup/handler/init … |
| §9 kinds, handler: Cut. Code owns implementation. Optional `verify` declares a contract; its check is deferred. the v1 kind has no v3 identity to keep reserved | 1 | software/writes/operation/store-message |
| §9 kinds, interface: Merged. Flow entries for starts and interactions. Detailed screen composition → design/code. It serves no converted step, so no flow can hold its entry. | 2 | product/inspection/interface/entry-details, product/inspection/interface/waiting-list |
| §9 kinds, interface: Merged. Flow entries for starts and interactions. Detailed screen composition → design/code. the removed address does not belong to v1's ontology (its layer, folder, owner chain or the key it sat under) | 1 | software/cli/command/message |
| §9 kinds, setting: Cut / merged. Runtime binding → code. Agreed default → parameter. Override permission → decision. | 4 | software/cli/setting/config-file, software/cli/setting/land, software/cli/setting/ontology … |
| §9 kinds, state: Merged. term.states. the snapshot does not pass v1's field check, so it is listed whole | 1 | product/review/entity/review-round/state/kept |
| §9 kinds, transition: Merged. Outcome-owned Move. Reverse state exits derived. A removed entity's transition: no live outcome performs it, so no Move names it. | 2 | software/storage/entity/write-lock/transition/acquire, software/storage/entity/write-lock/transition/release |
| §9 kinds, transition: Merged. Outcome-owned Move. Reverse state exits derived. No converted outcome performs it, so no Move names it. | 1 | product/capture/entity/entry/transition/change |
| §9 kinds, transition: Merged. Outcome-owned Move. Reverse state exits derived. the removed part has no qualified key in v3, or its owner was not converted | 3 | product/review/entity/decision/transition/answer-again, product/review/entity/review-round/transition/forget, product/review/entity/review-round/transition/save |

## Fields with no v3 home

| field | §9 row that cuts it | count | first at |
|---|---|---|---|
| allows | §9 kinds, interface: Merged. Flow entries for starts and interactions. Detailed screen composition → design/code. Field allows: no §9 row names this field; the kind row is cited | 2 | product/inspection/interface/entry-details |
| at | §9 kinds, proposal: Merged. decision.proposal. Independent of the effective answer. Field at: no §9 row names this field; the kind row is cited | 72 | product/capture/decision/from-pain-to-built |
| because | §9 kinds, decision: Kept. decision with sparse alternatives and independent proposal. Field because: A reason is a pain or decision; these targets are neither or are not converted. | 3 | product/capture/decision/write-plan |
| because | §9 kinds, dependency: Merged / cut. Outside behavior → actor. Package pins → manifest, no duplicate entries. Field because: no §9 row names this field; the kind row is cited | 4 | software/mcp/dependency/argparse-mcp |
| because | §9 kinds, goal: Merged. pain.wanted. Distinct remedy results may be policy decisions. Field because: A goal's `wanted` sits on one pain; its other pains have no home. | 4 | product/capture/goal/one-checked-door |
| because | §9 kinds, goal: Merged. pain.wanted. Distinct remedy results may be policy decisions. Field because: No converted pain hosts this goal. | 1 | product/ontology/goal/describes-its-target-products |
| because | §9 kinds, handler: Cut. Code owns implementation. Optional `verify` declares a contract; its check is deferred. Field because: no §9 row names this field; the kind row is cited | 3 | software/viewing/handler/derive-inspection |
| because | §9 kinds, interface: Merged. Flow entries for starts and interactions. Detailed screen composition → design/code. Field because: no §9 row names this field; the kind row is cited | 3 | product/inspection/interface/board |
| because | §9 kinds, rule: Merged. Applicable policy decision. Literal values → parameter. Field because: A reason is a pain or decision; these targets are neither or are not converted. | 1 | product/inspection/rule/inspection-preserves-declarations |
| because | §9 kinds, workflow: Kept. Renamed flow. Field because: A reason is a pain or decision; these targets are neither or are not converted. | 1 | product/inspection/workflow/preview-requirement |
| constrains | §9 kinds, rule: Merged. Applicable policy decision. Literal values → parameter. Field constrains: A rule constrains entries; these have no converted v3 entry to apply to. | 1 | software/ontology/rule/constitution-fits-its-budget |
| context | §9 kinds, decision: Kept. decision with sparse alternatives and independent proposal. Field context: No decision field holds background text; the question and options carry the meaning. | 442 | product/capture/decision/agent-hooks |
| covers_ends | §9 kinds, case: Merged. Automatic guarded outcome. Field covers_ends: no §9 row names this field; the kind row is cited | 4 | product/checks/workflow/check-and-land |
| delegates | §9 kinds, option: Merged. decision.options. Field delegates: no §9 row names this field; the kind row is cited | 9 | product/review/decision/judgement-delegation |
| derived | §9 kinds, attribute: Merged. term.facts and read/write links. Scalar storage schema stays in code. Field derived: no §9 row names this field; the kind row is cited | 6 | software/viewing/entity/inspection-projection |
| derived | §9 kinds, state: Merged. term.states. Field derived: no §9 row names this field; the kind row is cited | 2 | product/inspection/entity/inspection-projection/attribute/diagnostics |
| details | §9 kinds, workflow: Kept. Renamed flow. Field details: no §9 row names this field; the kind row is cited | 2 | software/setup/workflow/init-reads-its-files |
| effects | §9 kinds, effect: Merged. Outcome/step writes, moves and destinations. Database transaction detail → code. Only a state move has an outcome field; this effect has no v3 home. | 4 | product/capture/workflow/capture-entries |
| for | §9 kinds, goal: Merged. pain.wanted. Distinct remedy results may be policy decisions. Field for: A goal's `wanted` sits on one pain; its other pains have no home. | 11 | product/checks/goal/built-is-proven |
| for | §9 kinds, goal: Merged. pain.wanted. Distinct remedy results may be policy decisions. Field for: No converted pain hosts this goal. | 1 | product/ontology/goal/describes-its-target-products |
| form | §9 kinds, interface: Merged. Flow entries for starts and interactions. Detailed screen composition → design/code. Field form: §9 kinds, interface: Detailed screen composition → design/code. | 29 | product/capture/interface/answer |
| hash | §9 kinds, actor: Kept. actor, including typed nature or unknown. Field hash: A ledger bookkeeping field; the v1 revision in Git still holds it. | 4 | product/shared/actor/analyst |
| hash | §9 kinds, area: Kept. Placement independent of identity. Field hash: A ledger bookkeeping field; the v1 revision in Git still holds it. | 1 | product/people/area/people |
| hash | §9 kinds, attribute: Merged. term.facts and read/write links. Scalar storage schema stays in code. Field hash: A ledger bookkeeping field; the v1 revision in Git still holds it. | 14 | product/capture/entity/entry/attr/says |
| hash | §9 kinds, case: Merged. Automatic guarded outcome. Field hash: A ledger bookkeeping field; the v1 revision in Git still holds it. | 10 | product/capture/workflow/capture-entries/step/check/case/locked |
| hash | §9 kinds, decision: Kept. decision with sparse alternatives and independent proposal. Field hash: A ledger bookkeeping field; the v1 revision in Git still holds it. | 16 | product/checks/decision/why-kb-checked-in-git |
| hash | §9 kinds, dependency: Merged / cut. Outside behavior → actor. Package pins → manifest, no duplicate entries. Field hash: A ledger bookkeeping field; the v1 revision in Git still holds it. | 2 | software/mcp/external/mcp-clients |
| hash | §9 kinds, end: Merged. Explicit labelled completion destination and call outcome coverage. Field hash: A ledger bookkeeping field; the v1 revision in Git still holds it. | 1 | product/setup/workflow/init-repository/end/refused |
| hash | §9 kinds, entity: Merged. term with optional owned facts/states. Field hash: A ledger bookkeeping field; the v1 revision in Git still holds it. | 3 | product/capture/entity/message |
| hash | §9 kinds, enum: Merged. parameter with list value and `one of` unit. Field hash: A ledger bookkeeping field; the v1 revision in Git still holds it. | 4 | product/review/enum/harm-tags |
| hash | §9 kinds, handler: Cut. Code owns implementation. Optional `verify` declares a contract; its check is deferred. Field hash: A ledger bookkeeping field; the v1 revision in Git still holds it. | 1 | software/writes/operation/store-message |
| hash | §9 kinds, interface: Merged. Flow entries for starts and interactions. Detailed screen composition → design/code. Field hash: A ledger bookkeeping field; the v1 revision in Git still holds it. | 1 | software/cli/command/message |
| hash | §9 kinds, option: Merged. decision.options. Field hash: A ledger bookkeeping field; the v1 revision in Git still holds it. | 1 | product/capture/decision/every-reply-is-a-message/option/answer-only |
| hash | §9 kinds, principle: Merged. Settled decision in distinguished constitution area. Field hash: A ledger bookkeeping field; the v1 revision in Git still holds it. | 1 | constitution/principle/no-flexibility-until-needed |
| hash | §9 kinds, quantity: Kept. Renamed parameter, exact value and unit. Field hash: A ledger bookkeeping field; the v1 revision in Git still holds it. | 5 | software/storage/value/fingerprint-length |
| hash | §9 kinds, rule: Merged. Applicable policy decision. Literal values → parameter. Field hash: A ledger bookkeeping field; the v1 revision in Git still holds it. | 20 | product/capture/rule/reply-is-a-message |
| hash | §9 kinds, state: Merged. term.states. Field hash: A ledger bookkeeping field; the v1 revision in Git still holds it. | 2 | product/review/entity/review-round/state/forgotten |
| hash | §9 kinds, step: Merged. flow.steps with stable key. Field hash: A ledger bookkeeping field; the v1 revision in Git still holds it. | 3 | software/checks/workflow/pre-commit-check/step/skip |
| hash | §9 kinds, term: Kept. Canonical word is its id. Field hash: A ledger bookkeeping field; the v1 revision in Git still holds it. | 7 | product/shared/term/card |
| hash | §9 kinds, transition: Merged. Outcome-owned Move. Reverse state exits derived. Field hash: A ledger bookkeeping field; the v1 revision in Git still holds it. | 3 | product/review/entity/decision/transition/answer-again |
| id | §9 kinds, setting: Cut / merged. Runtime binding → code. Agreed default → parameter. Override permission → decision. Field id: no §9 row names this field; the kind row is cited | 4 | software/cli/setting/config-file |
| includes | §9 kinds, interface: Merged. Flow entries for starts and interactions. Detailed screen composition → design/code. Field includes: no §9 row names this field; the kind row is cited | 2 | product/inspection/interface/board |
| inputs | §9 kinds, interface: Merged. Flow entries for starts and interactions. Detailed screen composition → design/code. Field inputs: §9 kinds, input: Merged. Entry route plus fact writes; no input record remains. | 15 | product/capture/interface/answer |
| keeps | §9 kinds, option: Merged. decision.options. Field keeps: no §9 row names this field; the kind row is cited | 18 | product/capture/decision/recommendation-judges-the-end-state |
| last_seen | §9 kinds, actor: Kept. actor, including typed nature or unknown. Field last_seen: A ledger bookkeeping field; the v1 revision in Git still holds it. | 4 | product/shared/actor/analyst |
| last_seen | §9 kinds, area: Kept. Placement independent of identity. Field last_seen: A ledger bookkeeping field; the v1 revision in Git still holds it. | 1 | product/people/area/people |
| last_seen | §9 kinds, attribute: Merged. term.facts and read/write links. Scalar storage schema stays in code. Field last_seen: A ledger bookkeeping field; the v1 revision in Git still holds it. | 14 | product/capture/entity/entry/attr/says |
| last_seen | §9 kinds, case: Merged. Automatic guarded outcome. Field last_seen: A ledger bookkeeping field; the v1 revision in Git still holds it. | 10 | product/capture/workflow/capture-entries/step/check/case/locked |
| last_seen | §9 kinds, decision: Kept. decision with sparse alternatives and independent proposal. Field last_seen: A ledger bookkeeping field; the v1 revision in Git still holds it. | 16 | product/checks/decision/why-kb-checked-in-git |
| last_seen | §9 kinds, dependency: Merged / cut. Outside behavior → actor. Package pins → manifest, no duplicate entries. Field last_seen: A ledger bookkeeping field; the v1 revision in Git still holds it. | 2 | software/mcp/external/mcp-clients |
| last_seen | §9 kinds, end: Merged. Explicit labelled completion destination and call outcome coverage. Field last_seen: A ledger bookkeeping field; the v1 revision in Git still holds it. | 1 | product/setup/workflow/init-repository/end/refused |
| last_seen | §9 kinds, entity: Merged. term with optional owned facts/states. Field last_seen: A ledger bookkeeping field; the v1 revision in Git still holds it. | 3 | product/capture/entity/message |
| last_seen | §9 kinds, enum: Merged. parameter with list value and `one of` unit. Field last_seen: A ledger bookkeeping field; the v1 revision in Git still holds it. | 4 | product/review/enum/harm-tags |
| last_seen | §9 kinds, handler: Cut. Code owns implementation. Optional `verify` declares a contract; its check is deferred. Field last_seen: A ledger bookkeeping field; the v1 revision in Git still holds it. | 1 | software/writes/operation/store-message |
| last_seen | §9 kinds, interface: Merged. Flow entries for starts and interactions. Detailed screen composition → design/code. Field last_seen: A ledger bookkeeping field; the v1 revision in Git still holds it. | 1 | software/cli/command/message |
| last_seen | §9 kinds, option: Merged. decision.options. Field last_seen: A ledger bookkeeping field; the v1 revision in Git still holds it. | 1 | product/capture/decision/every-reply-is-a-message/option/answer-only |
| last_seen | §9 kinds, principle: Merged. Settled decision in distinguished constitution area. Field last_seen: A ledger bookkeeping field; the v1 revision in Git still holds it. | 1 | constitution/principle/no-flexibility-until-needed |
| last_seen | §9 kinds, quantity: Kept. Renamed parameter, exact value and unit. Field last_seen: A ledger bookkeeping field; the v1 revision in Git still holds it. | 5 | software/storage/value/fingerprint-length |
| last_seen | §9 kinds, rule: Merged. Applicable policy decision. Literal values → parameter. Field last_seen: A ledger bookkeeping field; the v1 revision in Git still holds it. | 20 | product/capture/rule/reply-is-a-message |
| last_seen | §9 kinds, state: Merged. term.states. Field last_seen: A ledger bookkeeping field; the v1 revision in Git still holds it. | 2 | product/review/entity/review-round/state/forgotten |
| last_seen | §9 kinds, step: Merged. flow.steps with stable key. Field last_seen: A ledger bookkeeping field; the v1 revision in Git still holds it. | 3 | software/checks/workflow/pre-commit-check/step/skip |
| last_seen | §9 kinds, term: Kept. Canonical word is its id. Field last_seen: A ledger bookkeeping field; the v1 revision in Git still holds it. | 7 | product/shared/term/card |
| last_seen | §9 kinds, transition: Merged. Outcome-owned Move. Reverse state exits derived. Field last_seen: A ledger bookkeeping field; the v1 revision in Git still holds it. | 3 | product/review/entity/decision/transition/answer-again |
| many | §9 kinds, attribute: Merged. term.facts and read/write links. Scalar storage schema stays in code. Field many: §9 kinds, attribute: Scalar storage schema stays in code. | 5 | product/review/entity/review-round |
| many | §9 kinds, state: Merged. term.states. Field many: §9 kinds, attribute: Scalar storage schema stays in code. | 2 | product/inspection/entity/inspection-projection/attribute/diagnostics |
| max | §9 kinds, attribute: Merged. term.facts and read/write links. Scalar storage schema stays in code. Field max: §9 kinds, attribute: Scalar storage schema stays in code. | 1 | product/review/entity/review-round |
| name | §9 kinds, setting: Cut / merged. Runtime binding → code. Agreed default → parameter. Override permission → decision. Field name: no §9 row names this field; the kind row is cited | 4 | software/cli/setting/config-file |
| of | §9 kinds, attribute: Merged. term.facts and read/write links. Scalar storage schema stays in code. Field of: no §9 row names this field; the kind row is cited | 2 | software/viewing/entity/inspection-request |
| offers | §9 kinds, interface: Merged. Flow entries for starts and interactions. Detailed screen composition → design/code. Field offers: no §9 row names this field; the kind row is cited | 1 | product/inspection/interface/board |
| ontology | §9 kinds, actor: Kept. actor, including typed nature or unknown. Field ontology: A ledger bookkeeping field; the v1 revision in Git still holds it. | 4 | product/shared/actor/analyst |
| ontology | §9 kinds, area: Kept. Placement independent of identity. Field ontology: A ledger bookkeeping field; the v1 revision in Git still holds it. | 1 | product/people/area/people |
| ontology | §9 kinds, attribute: Merged. term.facts and read/write links. Scalar storage schema stays in code. Field ontology: A ledger bookkeeping field; the v1 revision in Git still holds it. | 14 | product/capture/entity/entry/attr/says |
| ontology | §9 kinds, case: Merged. Automatic guarded outcome. Field ontology: A ledger bookkeeping field; the v1 revision in Git still holds it. | 10 | product/capture/workflow/capture-entries/step/check/case/locked |
| ontology | §9 kinds, decision: Kept. decision with sparse alternatives and independent proposal. Field ontology: A ledger bookkeeping field; the v1 revision in Git still holds it. | 16 | product/checks/decision/why-kb-checked-in-git |
| ontology | §9 kinds, dependency: Merged / cut. Outside behavior → actor. Package pins → manifest, no duplicate entries. Field ontology: A ledger bookkeeping field; the v1 revision in Git still holds it. | 2 | software/mcp/external/mcp-clients |
| ontology | §9 kinds, end: Merged. Explicit labelled completion destination and call outcome coverage. Field ontology: A ledger bookkeeping field; the v1 revision in Git still holds it. | 1 | product/setup/workflow/init-repository/end/refused |
| ontology | §9 kinds, entity: Merged. term with optional owned facts/states. Field ontology: A ledger bookkeeping field; the v1 revision in Git still holds it. | 3 | product/capture/entity/message |
| ontology | §9 kinds, enum: Merged. parameter with list value and `one of` unit. Field ontology: A ledger bookkeeping field; the v1 revision in Git still holds it. | 4 | product/review/enum/harm-tags |
| ontology | §9 kinds, handler: Cut. Code owns implementation. Optional `verify` declares a contract; its check is deferred. Field ontology: A ledger bookkeeping field; the v1 revision in Git still holds it. | 1 | software/writes/operation/store-message |
| ontology | §9 kinds, interface: Merged. Flow entries for starts and interactions. Detailed screen composition → design/code. Field ontology: A ledger bookkeeping field; the v1 revision in Git still holds it. | 1 | software/cli/command/message |
| ontology | §9 kinds, option: Merged. decision.options. Field ontology: A ledger bookkeeping field; the v1 revision in Git still holds it. | 1 | product/capture/decision/every-reply-is-a-message/option/answer-only |
| ontology | §9 kinds, principle: Merged. Settled decision in distinguished constitution area. Field ontology: A ledger bookkeeping field; the v1 revision in Git still holds it. | 1 | constitution/principle/no-flexibility-until-needed |
| ontology | §9 kinds, quantity: Kept. Renamed parameter, exact value and unit. Field ontology: A ledger bookkeeping field; the v1 revision in Git still holds it. | 5 | software/storage/value/fingerprint-length |
| ontology | §9 kinds, rule: Merged. Applicable policy decision. Literal values → parameter. Field ontology: A ledger bookkeeping field; the v1 revision in Git still holds it. | 20 | product/capture/rule/reply-is-a-message |
| ontology | §9 kinds, state: Merged. term.states. Field ontology: A ledger bookkeeping field; the v1 revision in Git still holds it. | 2 | product/review/entity/review-round/state/forgotten |
| ontology | §9 kinds, step: Merged. flow.steps with stable key. Field ontology: A ledger bookkeeping field; the v1 revision in Git still holds it. | 3 | software/checks/workflow/pre-commit-check/step/skip |
| ontology | §9 kinds, term: Kept. Canonical word is its id. Field ontology: A ledger bookkeeping field; the v1 revision in Git still holds it. | 7 | product/shared/term/card |
| ontology | §9 kinds, transition: Merged. Outcome-owned Move. Reverse state exits derived. Field ontology: A ledger bookkeeping field; the v1 revision in Git still holds it. | 3 | product/review/entity/decision/transition/answer-again |
| optional | §9 kinds, attribute: Merged. term.facts and read/write links. Scalar storage schema stays in code. Field optional: §9 kinds, attribute: Scalar storage schema stays in code. | 2 | software/viewing/entity/inspection-request |
| options.sets (patch to another entry) | §9 kinds, actor: Kept. actor, including typed nature or unknown. The target has no v3 entry: it is cut, merged, refused or a part with no qualified key. | 8 | product/language/decision/audiences |
| options.sets (patch to another entry) | §9 kinds, capability: Merged. flow before steps are designed. Field realizes: A patch field with no v3 name; the v1 option's effect on it cannot be restated. | 17 | product/capture/decision/capabilities-realize-goals |
| options.sets (patch to another entry) | §9 kinds, entity: Merged. term with optional owned facts/states. Field says: A patch field with no v3 name; the v1 option's effect on it cannot be restated. | 4 | product/review/decision/decision-entity |
| options.sets (patch to another entry) | §9 kinds, entity: Merged. term with optional owned facts/states. The target has no v3 entry: it is cut, merged, refused or a part with no qualified key. | 6 | product/review/decision/question-waiting-line |
| options.sets (patch to another entry) | §9 kinds, enum: Merged. parameter with list value and `one of` unit. The target has no v3 entry: it is cut, merged, refused or a part with no qualified key. | 3 | software/ontology/decision/harm-names |
| options.sets (patch to another entry) | §9 kinds, goal: Merged. pain.wanted. Distinct remedy results may be policy decisions. A goal became the `wanted` of its pain; removing it alone is not a v3 patch. | 11 | product/checks/decision/why-kb-checked-in-git |
| options.sets (patch to another entry) | §9 kinds, goal: Merged. pain.wanted. Distinct remedy results may be policy decisions. Field because: A patch field with no v3 name; the v1 option's effect on it cannot be restated. | 8 | product/inspection/decision/guided-agent |
| options.sets (patch to another entry) | §9 kinds, goal: Merged. pain.wanted. Distinct remedy results may be policy decisions. Field for: A patch field with no v3 name; the v1 option's effect on it cannot be restated. | 7 | product/inspection/decision/inspection-outcome |
| options.sets (patch to another entry) | §9 kinds, goal: Merged. pain.wanted. Distinct remedy results may be policy decisions. The target has no v3 entry: it is cut, merged, refused or a part with no qualified key. | 4 | product/ontology/decision/target-products |
| options.sets (patch to another entry) | §9 kinds, goal: Merged. pain.wanted. Distinct remedy results may be policy decisions. Two v1 targets became one v3 entry and their effects overlap; the later effect is not restated. | 2 | product/work-flow/decision/change-scatter |
| options.sets (patch to another entry) | §9 kinds, handler: Cut. Code owns implementation. Optional `verify` declares a contract; its check is deferred. The target has no v3 entry: it is cut, merged, refused or a part with no qualified key. | 4 | software/writes/decision/every-reply-is-a-message |
| options.sets (patch to another entry) | §9 kinds, interface: Merged. Flow entries for starts and interactions. Detailed screen composition → design/code. The target has no v3 entry: it is cut, merged, refused or a part with no qualified key. | 30 | product/capture/decision/no-quote-marks |
| options.sets (patch to another entry) | §9 kinds, pain: Kept. pain, optionally wanted. Two v1 targets became one v3 entry and their effects overlap; the later effect is not restated. | 1 | product/work-flow/decision/change-scatter |
| options.sets (patch to another entry) | §9 kinds, principle: Merged. Settled decision in distinguished constitution area. Field why: A patch field with no v3 name; the v1 option's effect on it cannot be restated. | 4 | software/ontology/decision/judged-as-new |
| options.sets (patch to another entry) | §9 kinds, principle: Merged. Settled decision in distinguished constitution area. The principle merged into the entry of its id, whose says is the host's: an effect on the principle sentence has no v3 form. | 16 | software/ontology/decision/deterministic-first |
| options.sets (patch to another entry) | §9 kinds, principle: Merged. Settled decision in distinguished constitution area. The target has no v3 entry: it is cut, merged, refused or a part with no qualified key. | 15 | software/ontology/decision/error-first |
| options.sets (patch to another entry) | §9 kinds, quantity: Kept. Renamed parameter, exact value and unit. The target has no v3 entry: it is cut, merged, refused or a part with no qualified key. | 10 | software/storage/decision/code-constants |
| options.sets (patch to another entry) | §9 kinds, rule: Merged. Applicable policy decision. Literal values → parameter. Field constrains: A patch field with no v3 name; the v1 option's effect on it cannot be restated. | 24 | product/capture/decision/agent-hooks |
| options.sets (patch to another entry) | §9 kinds, rule: Merged. Applicable policy decision. Literal values → parameter. The rule merged into a decision, whose says is the question: an effect on the rule sentence has no v3 form. | 127 | product/capture/decision/hand-off-carries-sources |
| options.sets (patch to another entry) | §9 kinds, rule: Merged. Applicable policy decision. Literal values → parameter. The target has no v3 entry: it is cut, merged, refused or a part with no qualified key. | 101 | product/capture/decision/every-reply-is-a-message/option/answer-only |
| options.sets (patch to another entry) | §9 kinds, term: Kept. Canonical word is its id. Field word: A patch field with no v3 name; the v1 option's effect on it cannot be restated. | 10 | product/inspection/decision/zoom-bands |
| options.sets (patch to another entry) | §9 kinds, term: Kept. Canonical word is its id. The target has no v3 entry: it is cut, merged, refused or a part with no qualified key. | 18 | software/checks/decision/glossary-keeps-only-distinctions |
| options.sets (patch to another entry) | §9 kinds, workflow: Kept. Renamed flow. Field realizes: A patch field with no v3 name; the v1 option's effect on it cannot be restated. | 4 | product/mcp/decision/mcp-door-home |
| options.sets (patch to another entry) | §9 kinds, workflow: Kept. Renamed flow. The target has no v3 entry: it is cut, merged, refused or a part with no qualified key. | 13 | product/removal/decision/removal-end-line |
| performs | §9 kinds, handler: Cut. Code owns implementation. Optional `verify` declares a contract; its check is deferred. Field performs: §9 kinds, handler: Cut. Code owns implementation. | 11 | software/checks/handler/check |
| pin | §9 kinds, dependency: Merged / cut. Outside behavior → actor. Package pins → manifest, no duplicate entries. Field pin: §9 kinds, dependency: Package pins → manifest, no duplicate entries. | 4 | software/mcp/dependency/argparse-mcp |
| position | §9 kinds, attribute: Merged. term.facts and read/write links. Scalar storage schema stays in code. v3 restores the part at index 1; v1 recorded position 0. | 1 | product/review/entity/decision/attr/question |
| position | §9 kinds, attribute: Merged. term.facts and read/write links. Scalar storage schema stays in code. v3 restores the part at index 3; v1 recorded position 0. | 1 | product/removal/entity/removed-item/attr/id |
| position | §9 kinds, attribute: Merged. term.facts and read/write links. Scalar storage schema stays in code. v3 restores the part at index 6; v1 recorded position 3. | 1 | product/inspection/entity/inspection-projection/attribute/diagnostics |
| position | §9 kinds, attribute: Merged. term.facts and read/write links. Scalar storage schema stays in code. v3 restores the part at index 7; v1 recorded position 1. | 1 | product/inspection/entity/inspection-projection/attribute/models |
| position | §9 kinds, case: Merged. Automatic guarded outcome. v3 restores the part at index 0; v1 recorded position 1. | 1 | product/checks/workflow/check-and-land/step/judge/case/otherwise |
| position | §9 kinds, case: Merged. Automatic guarded outcome. v3 restores the part at index 0; v1 recorded position 2. | 2 | product/capture/workflow/capture-entries/step/check/case/locked |
| position | §9 kinds, state: Merged. term.states. v3 restores the part at index 0; v1 recorded position 1. | 1 | product/review/entity/review-round/state/forgotten |
| proof | §9 kinds, case: Merged. Automatic guarded outcome. Field proof: Test proof reaches code through `verify` contracts; their check is deferred (decision v3-ready-unbuilt-checks). | 4 | software/setup/workflow/init-reads-its-files |
| proof | §9 kinds, choice: Merged. Person-selected guarded outcome. Field proof: Test proof reaches code through `verify` contracts; their check is deferred (decision v3-ready-unbuilt-checks). | 3 | product/checks/workflow/prove-built |
| proof | §9 kinds, interface: Merged. Flow entries for starts and interactions. Detailed screen composition → design/code. Field proof: Test proof reaches code through `verify` contracts; their check is deferred (decision v3-ready-unbuilt-checks). | 6 | product/capture/interface/kinds |
| proof | §9 kinds, rule: Merged. Applicable policy decision. Literal values → parameter. Field proof: Test proof reaches code through `verify` contracts; their check is deferred (decision v3-ready-unbuilt-checks). | 53 | product/capture/rule/agent-hooks-print-what-is-owed |
| reads | §9 kinds, case: Merged. Automatic guarded outcome. Field reads: A guard reads parameters, facts or states in v3; this target is none of those or is not converted. | 15 | product/capture/workflow/capture-entries |
| realizes | §9 kinds, workflow: Kept. Renamed flow. Field realizes: v3 declares no realizes link; a flow explains itself through `because`. | 16 | product/capture/workflow/capture-entries |
| result | §9 kinds, end: Merged. Explicit labelled completion destination and call outcome coverage. Field result: no §9 row names this field; the kind row is cited | 30 | product/capture/workflow/capture-entries |
| said | §9 kinds, attribute: Merged. term.facts and read/write links. Scalar storage schema stays in code. Field said: The removal's own words are not in the content kept for it. | 4 | product/capture/entity/entry/attr/src |
| said | §9 kinds, case: Merged. Automatic guarded outcome. Field said: The removal's own words are not in the content kept for it. | 3 | product/review/guard/all-round-names-its-cards |
| said | §9 kinds, dependency: Merged / cut. Outside behavior → actor. Package pins → manifest, no duplicate entries. Field said: The removal's own words are not in the content kept for it. | 1 | software/viewing/dependency/lit-html |
| said | §9 kinds, end: Merged. Explicit labelled completion destination and call outcome coverage. Field said: The removal's own words are not in the content kept for it. | 1 | product/setup/workflow/init-repository/end/refused |
| said | §9 kinds, handler: Cut. Code owns implementation. Optional `verify` declares a contract; its check is deferred. Field said: The removal's own words are not in the content kept for it. | 1 | software/writes/operation/store-message |
| said | §9 kinds, interface: Merged. Flow entries for starts and interactions. Detailed screen composition → design/code. Field said: The removal's own words are not in the content kept for it. | 1 | software/cli/command/message |
| said | §9 kinds, state: Merged. term.states. Field said: The removal's own words are not in the content kept for it. | 1 | product/review/entity/review-round/state/kept |
| satisfies | §9 kinds, dependency: Merged / cut. Outside behavior → actor. Package pins → manifest, no duplicate entries. Field satisfies: v3 declares no satisfies link; policy reaches behavior through decision.applies_to. | 1 | software/storage/dependency/shelf |
| satisfies | §9 kinds, handler: Cut. Code owns implementation. Optional `verify` declares a contract; its check is deferred. Field satisfies: v3 declares no satisfies link; policy reaches behavior through decision.applies_to. | 10 | software/checks/handler/check |
| satisfies | §9 kinds, interface: Merged. Flow entries for starts and interactions. Detailed screen composition → design/code. Field satisfies: v3 declares no satisfies link; policy reaches behavior through decision.applies_to. | 9 | product/capture/interface/answer |
| satisfies | §9 kinds, workflow: Kept. Renamed flow. Field satisfies: v3 declares no satisfies link; policy reaches behavior through decision.applies_to. | 3 | product/inspection/workflow/inspect-map |
| says | §9 kinds, area: Kept. Placement independent of identity. Field says: no §9 row names this field; the kind row is cited | 5 | software/checks/area/checks |
| says | §9 kinds, dependency: Merged / cut. Outside behavior → actor. Package pins → manifest, no duplicate entries. Field says: no §9 row names this field; the kind row is cited | 4 | software/mcp/dependency/argparse-mcp |
| says | §9 kinds, goal: Merged. pain.wanted. Distinct remedy results may be policy decisions. Field says: No converted pain hosts this goal. | 1 | product/ontology/goal/describes-its-target-products |
| says | §9 kinds, handler: Cut. Code owns implementation. Optional `verify` declares a contract; its check is deferred. Field says: no §9 row names this field; the kind row is cited | 11 | software/checks/handler/check |
| says | §9 kinds, interface: Merged. Flow entries for starts and interactions. Detailed screen composition → design/code. Field says: no §9 row names this field; the kind row is cited | 29 | product/capture/interface/answer |
| says | §9 kinds, setting: Cut / merged. Runtime binding → code. Agreed default → parameter. Override permission → decision. Field says: no §9 row names this field; the kind row is cited | 4 | software/cli/setting/config-file |
| shows | §9 kinds, interface: Merged. Flow entries for starts and interactions. Detailed screen composition → design/code. Field shows: no §9 row names this field; the kind row is cited | 6 | product/inspection/interface/board |
| snapshot | §9 kinds, area: Kept. Placement independent of identity. The snapshot does not pass v1's field check; listed whole. | 1 | product/people/area/people |
| snapshot | §9 kinds, attribute: Merged. term.facts and read/write links. Scalar storage schema stays in code. The snapshot does not pass v1's field check; listed whole. | 4 | product/capture/entity/entry/attr/src |
| snapshot | §9 kinds, case: Merged. Automatic guarded outcome. The snapshot does not pass v1's field check; listed whole. | 3 | product/checks/workflow/check-and-land/step/judge/case/findings |
| snapshot | §9 kinds, decision: Kept. decision with sparse alternatives and independent proposal. The snapshot does not pass v1's field check; listed whole. | 11 | product/language/decision/address-wording |
| snapshot | §9 kinds, entity: Merged. term with optional owned facts/states. The snapshot does not pass v1's field check; listed whole. | 2 | product/capture/entity/message |
| snapshot | §9 kinds, rule: Merged. Applicable policy decision. Literal values → parameter. The snapshot does not pass v1's field check; listed whole. | 1 | product/capture/rule/reply-is-a-message |
| snapshot | §9 kinds, state: Merged. term.states. The snapshot does not pass v1's field check; listed whole. | 1 | product/review/entity/review-round/state/kept |
| snapshot | §9 kinds, term: Kept. Canonical word is its id. The snapshot does not pass v1's field check; listed whole. | 6 | product/shared/term/card |
| src | §9 kinds, dependency: Merged / cut. Outside behavior → actor. Package pins → manifest, no duplicate entries. Field src: no §9 row names this field; the kind row is cited | 3 | software/mcp/dependency/argparse-mcp |
| src | §9 kinds, goal: Merged. pain.wanted. Distinct remedy results may be policy decisions. Field src: no §9 row names this field; the kind row is cited | 5 | product/checks/goal/kb-checked-in-git |
| src | §9 kinds, handler: Cut. Code owns implementation. Optional `verify` declares a contract; its check is deferred. Field src: no §9 row names this field; the kind row is cited | 8 | software/checks/handler/check |
| src | §9 kinds, interface: Merged. Flow entries for starts and interactions. Detailed screen composition → design/code. Field src: no §9 row names this field; the kind row is cited | 25 | product/capture/interface/answer |
| src | §9 kinds, setting: Cut / merged. Runtime binding → code. Agreed default → parameter. Override permission → decision. Field src: no §9 row names this field; the kind row is cited | 4 | software/cli/setting/config-file |
| then | §9 kinds, case: Merged. Automatic guarded outcome. Field then: The destination is no step or end of this flow and no converted flow; v3 names it `unknown`. | 1 | product/setup/workflow/init-repository |
| title | §9 kinds, actor: Kept. actor, including typed nature or unknown. Field title: No v3 kind has a title field: `says` and the id name an entry. | 1 | product/shared/actor/agent |
| title | §9 kinds, decision: Kept. decision with sparse alternatives and independent proposal. Field title: No v3 kind has a title field: `says` and the id name an entry. | 329 | product/capture/decision/agent-hooks |
| title | §9 kinds, decision: Kept. decision with sparse alternatives and independent proposal. Field title: The removal's own words are not in the content kept for it. | 12 | product/checks/decision/why-kb-checked-in-git |
| title | §9 kinds, rule: Merged. Applicable policy decision. Literal values → parameter. Field title: No v3 kind has a title field: `says` and the id name an entry. | 3 | software/storage/rule/layers-are-mandatory |
| type | §9 kinds, attribute: Merged. term.facts and read/write links. Scalar storage schema stays in code. Field type: §9 kinds, attribute: Scalar storage schema stays in code. | 13 | product/review/entity/review-round |
| type | §9 kinds, state: Merged. term.states. Field type: §9 kinds, attribute: Scalar storage schema stays in code. | 10 | product/capture/entity/entry/attr/says |
| unlike | §9 kinds, area: Kept. Placement independent of identity. Field unlike: An area's `unlike` text (what belongs in a neighbouring area) has no v3 field; `says` bounds the topic. | 17 | product/capture/area/capture |
| unlike | §9 kinds, area: Kept. Placement independent of identity. Field unlike: no §9 row names this field; the kind row is cited | 4 | software/checks/area/checks |
| uses | §9 kinds, handler: Cut. Code owns implementation. Optional `verify` declares a contract; its check is deferred. Field uses: no §9 row names this field; the kind row is cited | 8 | software/checks/handler/check |
| why | §9 kinds, principle: Merged. Settled decision in distinguished constitution area. Field why: A principle's why is text, or a reference beside its `because`; v3 `because` keeps the references of `because`. | 10 | constitution/principle/deterministic-first |
| word | §9 kinds, term: Kept. Canonical word is its id. Field word: In v3 the canonical word is the id; the v1 word differs from it. | 10 | product/shared/term/board-card |

## Built lines (a listed loss)

147 files under built/, 299 lines, are not carried.

## Readings the owner reviews in phase 4b

- 18 x a case's `order` is its position among the outcomes
- 5 x area of the same name in the other layer folded into one v3 area (the layers principle is open)
- 4 x dependency read as an outside actor (nature program); the §9 row also allows a cut
- 1 x its sentence is carried whole in the `says` of decision/actor-program, after `Merged rule:`
- 1 x its sentence is carried whole in the `says` of decision/avoided-word-named-in-decisions, after `Merged rule:`
- 1 x its sentence is carried whole in the `says` of decision/card-prints-delegates, after `Merged rule:`
- 1 x its sentence is carried whole in the `says` of decision/code-citation-pattern, after `Merged rule:`
- 1 x its sentence is carried whole in the `says` of decision/code-facts-are-read-by-area, after `Merged rule:`
- 1 x its sentence is carried whole in the `says` of decision/command-words-home, after `Merged rule:`
- 1 x its sentence is carried whole in the `says` of decision/decision-names-its-reasons, after `Merged rule:`
- 1 x its sentence is carried whole in the `says` of decision/dependency-declared-name, after `Merged rule:`
- 1 x its sentence is carried whole in the `says` of decision/deterministic-first, after `Merged principle:`
- 1 x its sentence is carried whole in the `says` of decision/error-first, after `Merged principle:`
- 1 x its sentence is carried whole in the `says` of decision/find-reads-avoid, after `Merged rule:`
- 1 x its sentence is carried whole in the `says` of decision/glossary-agreed-by-page, after `Merged rule:`
- 1 x its sentence is carried whole in the `says` of decision/hand-off-carries-sources, after `Merged rule:`
- 1 x its sentence is carried whole in the `says` of decision/init-adapts, after `Merged rule:`
- 1 x its sentence is carried whole in the `says` of decision/kind-guidance, after `Merged rule:`
- 1 x its sentence is carried whole in the `says` of decision/live-answer-is-in-force, after `Merged rule:`
- 1 x its sentence is carried whole in the `says` of decision/made-for-minds, after `Merged principle:`
- 1 x its sentence is carried whole in the `says` of decision/moved-citation-found, after `Merged rule:`
- 1 x its sentence is carried whole in the `says` of decision/moved-proof-found, after `Merged rule:`
- 1 x its sentence is carried whole in the `says` of decision/new-field-declared-and-linted, after `Merged rule:`
- 1 x its sentence is carried whole in the `says` of decision/no-n-keeps-the-sentence-built, after `Merged rule:`
- 1 x its sentence is carried whole in the `says` of decision/no-quote-marks, after `Merged rule:`
- 1 x its sentence is carried whole in the `says` of decision/no-why-command, after `Merged rule:`
- 1 x its sentence is carried whole in the `says` of decision/old-names-hang-on-a-term, after `Merged rule:`
- 1 x its sentence is carried whole in the `says` of decision/one-card-per-parent, after `Merged rule:`
- 1 x its sentence is carried whole in the `says` of decision/one-write-path, after `Merged rule:`
- 1 x its sentence is carried whole in the `says` of decision/option-effects-declared, after `Merged rule:`
- 1 x its sentence is carried whole in the `says` of decision/option-names-no-sibling, after `Merged rule:`
- 1 x its sentence is carried whole in the `says` of decision/options-set-different-values, after `Merged rule:`
- 1 x its sentence is carried whole in the `says` of decision/owner-words-cite-a-record, after `Merged rule:`
- 1 x its sentence is carried whole in the `says` of decision/owner-words-logged-first, after `Merged rule:`
- 1 x its sentence is carried whole in the `says` of decision/prevention-built-first, after `Merged rule:`
- 1 x its sentence is carried whole in the `says` of decision/proposed-word-blocks-its-change, after `Merged rule:`
- 1 x its sentence is carried whole in the `says` of decision/put-tries-changed-options, after `Merged rule:`
- 1 x its sentence is carried whole in the `says` of decision/re-ask-card-names-its-cause, after `Merged rule:`
- 1 x its sentence is carried whole in the `says` of decision/re-ask-card-shows-drops, after `Merged rule:`
- 1 x its sentence is carried whole in the `says` of decision/re-ask-cites-a-later-answer, after `Merged rule:`
- 1 x its sentence is carried whole in the `says` of decision/related-cards-side-by-side, after `Merged rule:`
- 1 x its sentence is carried whole in the `says` of decision/remove-needs-a-reason, after `Merged rule:`
- 1 x its sentence is carried whole in the `says` of decision/rigid-where-checked, after `Merged principle:`
- 1 x its sentence is carried whole in the `says` of decision/rigid-where-checked, after `Merged rule:`
- 1 x its sentence is carried whole in the `says` of decision/rule-decision-runs-its-check, after `Merged rule:`
- 1 x its sentence is carried whole in the `says` of decision/second-model-reads, after `Merged rule:`
- 1 x its sentence is carried whole in the `says` of decision/set-frozen-while-fixed, after `Merged rule:`
- 1 x its sentence is carried whole in the `says` of decision/starter-card-reason, after `Merged rule:`
- 1 x its sentence is carried whole in the `says` of decision/who-may-say-yes, after `Merged rule:`
- 1 x its sentence is carried whole in the `says` of decision/words-from-known-tools, after `Merged principle:`
- 1 x its sentence is carried whole in the `says` of term/decision, after `Merged term:`
- 1 x its sentence is carried whole in the `says` of term/entry, after `Merged term:`
- 1 x its sentence is carried whole in the `says` of term/review-round, after `Merged term:`
- 3 x recorded as the owner's; the paraphrase says delegated to Fable; the owner said on 2026-12-16 that he gave it himself (owner, 2026-12-16)
- 78 x rule became a decision whose says is the rule sentence; it has no options yet
- 1 x the agent answered areas-renamed under software/ontology/decision/v3-owner-inputs-delegation on 2026-12-16 (paraphrase: Fable: name the areas kind-model and principles; terms keep their words); v1 proposed areas-renamed, and the proposal's why, kept as written, explains that option, not areas-renamed
- 1 x the agent answered drop under software/ontology/decision/v3-owner-inputs-delegation on 2026-12-16 (paraphrase: Fable: repeat safety is not required in v3; the v1 obligation ends at the switch, the no-answer path stays); v1 proposed port, and the proposal's why, kept as written, explains that option, not drop
- 1 x the agent answered keep under software/ontology/decision/v3-owner-inputs-delegation on 2026-12-16 (paraphrase: Fable: withdraw keeps the empty mapping, as the v3 design says); v1 proposed keep, and the proposal's why, kept as written, explains that option, not keep
- 1 x the agent answered plain-decision under software/ontology/decision/v3-owner-inputs-delegation on 2026-12-16 (paraphrase: Fable: no inbox in v3; an unclear sentence is just a normal decision with its readings as options); v1 proposed plain-decision, and the proposal's why, kept as written, explains that option, not plain-decision

## Not read

- none

## Converted entries that v3 validation refuses

- none
