# v1 address to v3 identity

| v1 address | v3 identity | status | part | note |
|---|---|---|---|---|
| constitution | area/principles | converted |  | the v1 layer folder; v3 names its constitution area |
| constitution/principle/members-first | decision/members-first | converted |  |  |
| product/lending/actor/mail-relay | actor/mail-relay | converted |  |  |
| product/lending/actor/member | actor/member | converted |  |  |
| product/lending/actor/owner | actor/owner | converted |  |  |
| product/lending/actor/reminder-bot | actor/reminder-bot | converted |  |  |
| product/lending/area/lending | area/lending | converted |  |  |
| product/lending/capability/lend-tools | flow/lend-tools | converted |  |  |
| product/lending/decision/fee-details | decision/fee-details | converted |  |  |
| product/lending/decision/fee-details/option/no | decision/fee-details#options/no | converted | options |  |
| product/lending/decision/fee-details/option/yes | decision/fee-details#options/yes | converted | options |  |
| product/lending/decision/fee-rounding | decision/fee-rounding | converted |  |  |
| product/lending/decision/fee-rounding/option/down | decision/fee-rounding#options/down | converted | options |  |
| product/lending/decision/fee-rounding/option/up | decision/fee-rounding#options/up | converted | options |  |
| product/lending/decision/late-fee | - | refused |  | one id, several v1 entries; only a decision with a rule or a principle, an entity and a term, or an actor and a term of the very same id merge, so no entry is invented for the others |
| product/lending/decision/reply-wait | - | refused |  | one id, several v1 entries; only a decision with a rule or a principle, an entity and a term, or an actor and a term of the very same id merge, so no entry is invented for the others |
| product/lending/entity/loan | term/loan | converted |  |  |
| product/lending/entity/loan/attribute/condition | term/loan#facts/condition | converted | facts |  |
| product/lending/entity/loan/attribute/member | term/loan#facts/member | converted | facts |  |
| product/lending/entity/loan/attribute/renewals | term/loan#facts/renewals | converted | facts |  |
| product/lending/entity/loan/attribute/tool | term/loan#facts/tool | converted | facts |  |
| product/lending/entity/loan/state/open | term/loan#states/open | converted | states |  |
| product/lending/entity/loan/state/returned | term/loan#states/returned | converted | states |  |
| product/lending/entity/loan/transition/return | - | lost | transitions | moves on the outcomes that perform it |
| product/lending/entity/loan/transition/start | - | lost | transitions | moves on the outcomes that perform it |
| product/lending/entity/tool | term/tool | converted |  |  |
| product/lending/entity/tool/attribute/out | term/tool#facts/out | converted | facts |  |
| product/lending/entity/tool/attribute/parts | term/tool#facts/parts | converted | facts |  |
| product/lending/enum/tool-condition | parameter/tool-condition | converted |  |  |
| product/lending/goal/tools-reach-members | - | lost |  | no pain to host wanted |
| product/lending/interface/borrow-cli | flow/borrow#entries/borrow-cli | merged | entries | interaction entry on flow/borrow#steps/ask |
| product/lending/interface/borrow-page | flow/borrow#entries/borrow-page | merged | entries | interaction entry on flow/borrow#steps/ask |
| product/lending/interface/leave-button | flow/borrow#entries/leave-button | merged | entries | interaction entry on flow/borrow#steps/ask |
| product/lending/interface/loans-report | - | lost |  | serves no converted step |
| product/lending/pain/buying-rare-tools | pain/buying-rare-tools | converted |  |  |
| product/lending/quantity/late-fee | - | refused |  | one id, several v1 entries; only a decision with a rule or a principle, an entity and a term, or an actor and a term of the very same id merge, so no entry is invented for the others |
| product/lending/quantity/max-loans | parameter/max-loans | converted |  |  |
| product/lending/quantity/remind-every | parameter/remind-every | converted |  |  |
| product/lending/quantity/reply-wait | - | refused |  | one id, several v1 entries; only a decision with a rule or a principle, an entity and a term, or an actor and a term of the very same id merge, so no entry is invented for the others |
| product/lending/rule/agent-decides-fee-details | decision/agent-decides-fee-details | converted |  |  |
| product/lending/rule/at-most-max-loans | decision/at-most-max-loans | converted |  |  |
| product/lending/rule/fees-round-up | decision/fees-round-up | converted |  |  |
| product/lending/rule/late-fee-is-per-day | decision/late-fee-is-per-day | converted |  |  |
| product/lending/rule/old-reminder-rule | decision/old-reminder-rule | removed | removed |  |
| product/lending/rule/tools-are-checked-on-return | decision/tools-are-checked-on-return | converted |  |  |
| product/lending/workflow/borrow | flow/borrow | converted |  |  |
| product/lending/workflow/borrow | flow/borrow#entries/start | merged | entries | how the flow starts |
| product/lending/workflow/borrow/end/left | - | merged | ends | an end is the text of a `complete` destination |
| product/lending/workflow/borrow/end/lent | - | merged | ends | an end is the text of a `complete` destination |
| product/lending/workflow/borrow/end/refused | - | merged | ends | an end is the text of a `complete` destination |
| product/lending/workflow/borrow/step/ask | flow/borrow#steps/ask | converted | steps |  |
| product/lending/workflow/borrow/step/ask/choice/borrow | flow/borrow#outcomes/ask/borrow | converted | outcomes |  |
| product/lending/workflow/borrow/step/ask/choice/leave | flow/borrow#outcomes/ask/leave | converted | outcomes |  |
| product/lending/workflow/borrow/step/ask/timeout | flow/borrow#outcomes/ask/timeout | converted | outcomes |  |
| product/lending/workflow/borrow/step/record | flow/borrow#steps/record | converted | steps |  |
| product/lending/workflow/borrow/step/record/case/full | flow/borrow#outcomes/record/full | converted | outcomes |  |
| product/lending/workflow/borrow/step/record/case/otherwise | flow/borrow#outcomes/record/otherwise | converted | outcomes |  |
| product/lending/workflow/borrow/step/standing | flow/borrow#steps/standing | converted | steps |  |
| product/lending/workflow/borrow/step/standing/case/otherwise | flow/borrow#outcomes/standing/otherwise | converted | outcomes |  |
| product/lending/workflow/borrow/step/standing/case/owes | flow/borrow#outcomes/standing/owes | converted | outcomes |  |
| product/lending/workflow/close-loan | flow/close-loan | converted |  |  |
| product/lending/workflow/close-loan | flow/close-loan#entries/event | merged | entries | how the flow starts |
| product/lending/workflow/close-loan/end/closed | - | merged | ends | an end is the text of a `complete` destination |
| product/lending/workflow/close-loan/step/close | flow/close-loan#steps/close | converted | steps |  |
| product/lending/workflow/close-loan/step/close/case/otherwise | flow/close-loan#outcomes/close/otherwise | converted | outcomes |  |
| product/lending/workflow/notify | flow/notify | converted |  |  |
| product/lending/workflow/notify | flow/notify#entries/start | merged | entries | how the flow starts |
| product/lending/workflow/notify/end/failed | - | merged | ends | an end is the text of a `complete` destination |
| product/lending/workflow/notify/end/sent | - | merged | ends | an end is the text of a `complete` destination |
| product/lending/workflow/notify/step/send | flow/notify#steps/send | converted | steps |  |
| product/lending/workflow/notify/step/send/case/ok | flow/notify#outcomes/send/ok | converted | outcomes |  |
| product/lending/workflow/notify/step/send/case/otherwise | flow/notify#outcomes/send/otherwise | converted | outcomes |  |
| product/lending/workflow/remind | flow/remind | converted |  |  |
| product/lending/workflow/remind | flow/remind#entries/schedule | merged | entries | how the flow starts |
| product/lending/workflow/remind/end/done | - | merged | ends | an end is the text of a `complete` destination |
| product/lending/workflow/remind/step/call | flow/remind#steps/call | converted | steps |  |
| product/lending/workflow/remind/step/call/case/otherwise | flow/remind#outcomes/call/otherwise | converted | outcomes |  |
| product/lending/workflow/remind/step/call/case/sent | flow/remind#outcomes/call/sent | converted | outcomes |  |
| product/shared/area/shared | area/shared | converted |  |  |
| product/shared/term/loan | term/loan | merged |  | term merged into the entity of the same id |
| product/shared/term/member | actor/member | merged |  | term merged into the actor of the same id |
| software/lending/area/lending | area/lending | folded |  | area of the same name in the other layer |
| software/lending/decision/mailer | decision/mailer | converted |  |  |
| software/lending/decision/mailer/option/service | decision/mailer#options/service | converted | options |  |
| software/lending/decision/mailer/option/smtp | decision/mailer#options/smtp | converted | options |  |
| software/lending/dependency/mailer | - | lost |  | no v3 entry |
| software/lending/handler/lend | - | lost |  | no v3 entry |
| software/lending/handler/send-reminder | - | lost |  | no v3 entry |
| software/lending/rule/one-reminder-a-day | decision/one-reminder-a-day | converted |  |  |
| software/lending/setting/remind-every | - | lost |  | no v3 entry |
| software/lending/setting/smtp-host | - | lost |  | no v3 entry |
