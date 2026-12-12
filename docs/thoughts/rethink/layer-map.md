# Ogy layer map

This is a reading of the 359 parts in [inventory.jsonl](../../../evals/A9-same-job-less/inventory/inventory.jsonl) and [inventory.md](../../../evals/A9-same-job-less/inventory/inventory.md), for the redesign brainstorm. It follows [README: What goes where](../../../README.md#what-goes-where) and the ontology printed by `uv run --frozen --no-sync python -I -m ogy kinds --map`. The inventory supplies the IDs and measurements; the current ontology supplies context.

Each ID has one assignment row. IDs in dependency cells and connections are references to those rows. Dependencies name the main inputs in strictly lower layers; same-layer links and operation wiring are omitted. These are conceptual dependencies, inferred where the inventory only names a module or records observed calls.

Use count sums the four samples: kind entries, entries with a field filled, or current affected-entry counts for check codes and work statuses. Counts describe each part separately and must not be added into a count of unique requirements. Commands, write steps, refusals and skill sections show "-" because calls, fires and file loads are not entry counts.

Optional syntax does not alone make a field an Extra. Links and qualifiers needed to express a requirement stay in Foundation: conditions, multiplicity, permitted actors, reasons, evidence and delegation scope. Optional titles, background explanations, area comparisons and beneficiary annotations go in Extras. Answer conditions stay in Foundation because omitting one changes what the person agreed to. Stamps and agreement records belong to Mechanisms because the operations maintain them.

The tables separate responsibilities, rather than claiming the existing implementation already has these boundaries. Generic readers and validators can accept optional Extra fields when present. For example, text limits can inspect background text without requiring that field for the rest of ogy to work. Dedicated printing commands are Extras; entry lookup, review, history and work inspection are Mechanisms.

## Foundation

The stored nouns and the facts and links that give them meaning. A rule entry describes a product rule; enforcing ogy's rules belongs in Behaviors.

| id | one-line job | depends on | use count |
|---|---|---|---|
| `kind:actor` | Represent a person, AI or program using the product. | - | 16 |
| `field:actor.nature` | Distinguish a person, AI or program. | - | 16 |
| `field:actor.says` | Describe who uses or operates the product. | - | 16 |
| `kind:answer` | Record an option chosen by a person or delegated agent. | - | 567 |
| `field:answer.at` | Record when the option was chosen. | - | 567 |
| `field:answer.chose` | Name the option chosen. | - | 567 |
| `field:answer.delegated` | Name the decision authorizing an agent to answer. | - | 36 |
| `field:answer.follow` | Name the decision promised by a follow-up. | - | 0 |
| `field:answer.note` | Keep a paraphrased condition or hedge on an answer. | - | 71 |
| `field:answer.said` | Keep a short paraphrase of the person's answer. | - | 567 |
| `field:answer.where` | Record the session where the answer was given. | - | 567 |
| `kind:area` | Describe one topic's boundaries within a layer. | - | 39 |
| `field:area.says` | Describe what an area covers. | - | 39 |
| `kind:attribute` | Represent one fact kept about an entity. | - | 24 |
| `field:attribute.derived` | Describe the facts used to compute an attribute. | - | 7 |
| `field:attribute.many` | Allow several values for an attribute. | - | 6 |
| `field:attribute.max` | Name the quantity limiting an attribute. | - | 2 |
| `field:attribute.of` | Name the kind of entry an attribute holds. | - | 6 |
| `field:attribute.optional` | Allow an attribute to have no value. | - | 3 |
| `field:attribute.says` | Describe a fact kept about an entity. | - | 15 |
| `field:attribute.type` | Choose the attribute's scalar value type. | - | 18 |
| `kind:capability` | Represent something the product can do. | - | 34 |
| `field:capability.realizes` | Link a capability to the goals it serves. | - | 34 |
| `field:capability.says` | Describe what the product can do. | - | 34 |
| `kind:case` | Represent a conditional continuation of a system or calling step. | - | 60 |
| `field:case.covers_ends` | Name the called workflow's outcomes handled by this case. | - | 6 |
| `field:case.order` | Set which matching case takes precedence. | - | 31 |
| `field:case.satisfies` | Name rules this case must satisfy. | - | 7 |
| `field:case.then` | Name where execution continues after this case. | - | 60 |
| `field:case.when` | State when this case applies. | - | 30 |
| `kind:choice` | Represent an action offered to an actor. | - | 38 |
| `field:choice.label` | Name the action offered to the actor. | - | 38 |
| `field:choice.satisfies` | Name rules this choice must satisfy. | - | 4 |
| `field:choice.then` | Name where execution continues after this choice. | - | 38 |
| `field:choice.when` | State when this choice is offered. | - | 1 |
| `kind:decision` | Keep a question, options, recommendation and answers. | - | 451 |
| `field:decision.changes` | Name earlier decisions this decision changes. | - | 0 |
| `field:decision.question` | State the question the owner must answer. | - | 451 |
| `kind:dependency` | Represent an outside library or service the product uses. | - | 11 |
| `field:dependency.pin` | Record the dependency version the product uses. | - | 6 |
| `field:dependency.realizes` | Link a dependency to the program actor it supplies. | - | 4 |
| `field:dependency.satisfies` | Name rules this dependency must satisfy. | - | 4 |
| `field:dependency.says` | Describe what an outside library or service provides. | - | 11 |
| `kind:effect` | Represent what a workflow row changes or tells. | - | 28 |
| `field:effect.do` | Choose whether an effect creates, deletes, writes, moves or tells. | - | 28 |
| `field:effect.on` | Name the thing an effect changes or tells. | - | 28 |
| `kind:end` | Represent one way a workflow finishes. | - | 55 |
| `field:end.result` | Distinguish successful and failed workflow outcomes. | - | 55 |
| `field:end.says` | Describe a workflow outcome. | - | 55 |
| `kind:entity` | Represent a thing the product keeps facts about. | - | 10 |
| `field:entity.says` | Describe a thing the product keeps facts about. | - | 10 |
| `kind:enum` | Represent a closed list of named values. | - | 10 |
| `field:enum.members` | List the allowed named values. | - | 10 |
| `field:enum.says` | Describe what the named values represent. | - | 10 |
| `kind:goal` | Represent a result the product exists to reach. | - | 21 |
| `field:goal.says` | Describe the result the product exists to reach. | - | 21 |
| `kind:handler` | Represent the code unit performing workflow effects. | - | 18 |
| `field:handler.performs` | Name the workflow rows implemented by a handler. | - | 18 |
| `field:handler.satisfies` | Name rules this handler must satisfy. | - | 14 |
| `field:handler.says` | Describe the code unit that performs effects. | - | 18 |
| `field:handler.uses` | Name dependencies used by a handler. | - | 14 |
| `kind:input` | Represent a value an actor supplies to an interface. | - | 45 |
| `field:input.of` | Name the stored fact carried by an input. | - | 14 |
| `field:input.optional` | Allow the actor to omit an input. | - | 18 |
| `field:input.says` | Describe a value supplied to an interface. | - | 45 |
| `kind:interface` | Represent a point where an actor reaches the product. | - | 44 |
| `field:interface.allows` | Name permitted actors when an interface serves no step. | - | 3 |
| `field:interface.form` | Identify how an actor reaches the interface. | - | 44 |
| `field:interface.includes` | Name interfaces contained within this interface. | - | 4 |
| `field:interface.invoked_as` | Record the exact command line or route. | - | 31 |
| `field:interface.offers` | Name choices offered through an interface. | - | 6 |
| `field:interface.satisfies` | Name rules this interface must satisfy. | - | 11 |
| `field:interface.says` | Describe where an actor reaches the product. | - | 44 |
| `field:interface.serves` | Name the workflow steps served by an interface. | - | 41 |
| `field:interface.shows` | Name stored facts displayed by an interface. | - | 11 |
| `kind:option` | Represent one possible answer and its effects. | - | 1342 |
| `field:option.declares` | Describe kind fields introduced by an option. | - | 1 |
| `field:option.delegates` | Name decisions or areas an agent may answer for. | - | 9 |
| `field:option.keeps` | Name existing decisions, rules or sources supporting unchanged behavior. | - | 19 |
| `field:option.label` | Describe one possible answer. | - | 1342 |
| `field:option.sets` | Specify the entry values or removals an option chooses. | - | 537 |
| `kind:pain` | Represent what goes wrong for people the product serves. | - | 24 |
| `field:pain.says` | Describe what goes wrong for the people served. | - | 24 |
| `kind:principle` | Represent a value used to judge decisions. | - | 13 |
| `field:principle.says` | State a value used to judge decisions. | - | 13 |
| `kind:proposal` | Represent the agent's recommended option and reason. | - | 451 |
| `field:proposal.chose` | Name the recommended option. | - | 451 |
| `field:proposal.heard` | Keep a paraphrase of the owner's words behind a proposal. | - | 182 |
| `field:proposal.why` | Explain why the agent recommends an option. | - | 451 |
| `kind:quantity` | Represent a decided number and its unit. | - | 27 |
| `field:quantity.is` | Store the decided numerical value. | - | 27 |
| `field:quantity.says` | Describe what the quantity measures. | - | 27 |
| `field:quantity.unit` | Name the unit of the numerical value. | - | 27 |
| `kind:rule` | Represent a statement that must remain true. | - | 127 |
| `field:rule.constrains` | Name facts governed by a rule. | - | 55 |
| `field:rule.says` | State what must remain true. | - | 127 |
| `kind:setting` | Represent a configuration value the product reads. | - | 7 |
| `field:setting.default` | Name the quantity or enum used when no setting is supplied. | - | 2 |
| `field:setting.name` | Record the setting's name in configuration. | - | 7 |
| `field:setting.says` | Describe a setting the product reads. | - | 7 |
| `kind:state` | Represent one state of an entity. | - | 16 |
| `field:state.says` | Describe one state of an entity. | - | 16 |
| `kind:step` | Represent one place where a workflow acts or waits. | - | 58 |
| `field:step.actor` | Name who may act at a step. | - | 31 |
| `field:step.calls` | Name a workflow called by this step. | - | 3 |
| `field:step.satisfies` | Name rules this step must satisfy. | - | 3 |
| `field:step.says` | Describe what happens at a workflow step. | - | 58 |
| `kind:term` | Represent a glossary word and its meaning. | - | 51 |
| `field:term.avoid` | List words that must not name this concept. | - | 17 |
| `field:term.says` | Define the glossary word. | - | 51 |
| `field:term.word` | Record the word people use. | - | 51 |
| `kind:timeout` | Represent a continuation after an actor does nothing. | - | 1 |
| `field:timeout.after` | Name the quantity defining how long to wait. | - | 1 |
| `field:timeout.satisfies` | Name rules this timeout must satisfy. | - | 1 |
| `field:timeout.then` | Name where execution continues when time runs out. | - | 1 |
| `kind:transition` | Represent an allowed move between entity states. | - | 16 |
| `field:transition.from` | Name states from which a transition may occur. | - | 13 |
| `field:transition.to` | Name the state reached by a transition. | - | 16 |
| `kind:workaround` | Represent a response to a dependency's unexpected behavior. | - | 3 |
| `field:workaround.says` | Describe how the product handles a dependency's unexpected behavior. | - | 3 |
| `field:workaround.when` | State when the dependency needs a workaround. | - | 3 |
| `kind:workflow` | Represent a result reached through linked steps. | - | 33 |
| `field:workflow.details` | Link a software workflow to the product step it implements. | - | 2 |
| `field:workflow.event` | Name the transition that starts a workflow. | - | 1 |
| `field:workflow.realizes` | Name capabilities delivered by a workflow. | - | 27 |
| `field:workflow.satisfies` | Name rules this workflow must satisfy. | - | 4 |
| `field:workflow.says` | Describe the result reached by a workflow. | - | 33 |
| `field:workflow.schedule` | Name the quantity defining when a workflow runs. | - | 2 |
| `field:workflow.start` | Name the first step. | - | 33 |
| `field:*.src` | Link a sentence to its code or document source. | - | 232 |
| `field:*.because` | Link an entry to its reason. | - | 249 |
| `field:*.proof` | Name tests proving an entry. | - | 68 |

Connections from Mechanisms:

- Entry writes: `command:put`, `step:put`, `command:move`, `step:move`, `command:remove` and `step:remove` operate on `kind:area` and stored entries.
- Choices and answers: `command:answer`, `step:answer`, `command:reply` and `step:reply` use `kind:decision`, `kind:option`, `kind:answer` and `field:option.sets`.
- Review: `command:review`, `step:review` and `step:round` read `field:decision.question`, `field:option.label` and `field:proposal.chose`.
- Agreement: `field:*.agreed` records agreement with `kind:decision`, `kind:option` and `kind:answer` as the review context.
- Reopening and wording: `field:proposal.at`, `field:option.decided` and `field:option.decided_of` use `field:answer.at`, `field:decision.question`, `field:option.label` and `field:option.sets`.
- Build records: `command:stamp` reads `field:*.proof` and `field:*.src`; `command:impact` follows `field:rule.constrains`, `field:handler.uses` and `field:interface.serves`.
- Inspection: `command:show`, `command:find`, `command:diff`, `command:status` and `command:work` read entries organized by `kind:area`.
- Integration and setup: `command:init` creates `kind:area` and `kind:actor` entries; `command:mcp` and `command:serve` expose operations described by `kind:interface`.

## Mechanisms

Operations for writing, reading and reviewing entries, plus fields maintained by those operations. Checking is a command here; its individual findings belong in Behaviors.

| id | one-line job | depends on | use count |
|---|---|---|---|
| `field:option.decided` | Keep one sentence combining the question and chosen answer. | `kind:option` | 816 |
| `field:option.decided_of` | Stamp which question, label and effects the decided sentence describes. | `kind:option`, `field:decision.question`, `field:option.label`, `field:option.sets` | 816 |
| `field:proposal.at` | Record when an answered decision was proposed again. | `kind:proposal`, `field:answer.at` | 72 |
| `field:*.agreed` | Record the person's agreement with the sentence shown in review. | `kind:decision`, `kind:answer`, `kind:option` | 288 |
| `command:agent-hook` | Run capture, startup, edit and stop actions for an agent session. | `kind:decision`, `kind:answer`, `field:*.src`, `field:*.because` | - |
| `command:answer` | Record a chosen decision option and paraphrased answer. | `kind:decision`, `kind:option`, `kind:answer`, `field:answer.chose`, `field:answer.said`, `field:answer.at`, `field:answer.where`, `field:option.sets` | - |
| `command:check` | Read the knowledge base and return its findings. | `kind:area`, `kind:decision`, `kind:workflow`, `field:*.because`, `field:*.src`, `field:*.proof` | - |
| `command:diff` | Read entry changes between revisions or the worktree. | `kind:area`, `field:*.because` | - |
| `command:dropped` | Read answers and notes no person has seen. | `kind:decision`, `kind:answer`, `field:answer.delegated`, `field:answer.note`, `field:answer.follow` | - |
| `command:find` | Search live and removed entries. | `kind:area` | - |
| `command:history` | Read an entry's changes and answers over time. | `kind:decision`, `kind:answer`, `field:answer.at`, `field:answer.chose` | - |
| `command:hook` | Run knowledge-base checks from a repository hook or gate. | `kind:area`, `field:*.src`, `field:*.because` | - |
| `command:impact` | Read what a change reaches and what depends on it. | `kind:rule`, `kind:handler`, `kind:interface`, `field:rule.constrains`, `field:handler.uses`, `field:interface.serves` | - |
| `command:init` | Create the configuration and files needed to start a knowledge base. | `kind:area`, `kind:actor` | - |
| `command:mcp` | Expose ogy commands as MCP tools. | `kind:interface` | - |
| `command:migrate` | Apply declared kind and field changes to stored entries. | `kind:area` | - |
| `command:move` | Change an entry's area or identifier while preserving its agreements. | `kind:area` | - |
| `command:put` | Add or update entries in one checked write. | `kind:area` | - |
| `command:remove` | Delete an entry and record why it was removed. | `kind:area`, `kind:decision`, `field:option.sets` | - |
| `command:reply` | Apply the owner's reply to the review round shown. | `kind:decision`, `kind:answer`, `field:answer.chose`, `field:answer.said` | - |
| `command:review` | Select and show the next review cards. | `kind:decision`, `kind:option`, `kind:proposal`, `field:decision.question`, `field:option.label`, `field:proposal.chose` | - |
| `command:serve` | Expose the board API and MCP through a local server. | `kind:interface` | - |
| `command:show` | Read an entry, its links, parts and current standing. | `kind:area` | - |
| `command:stamp` | Write built records from test evidence or an explicit statement. | `kind:handler`, `kind:rule`, `field:*.src`, `field:*.proof` | - |
| `command:status` | Read an overview of knowledge-base standing. | `kind:area` | - |
| `command:work` | Read knowledge-base and build work still owed. | `kind:area`, `kind:handler`, `kind:rule`, `field:*.proof` | - |
| `step:put` | Validate and write a batch of entry additions or updates together. | `kind:area` | - |
| `step:answer` | Append an answer and apply the chosen option's effects. | `kind:decision`, `kind:option`, `kind:answer`, `field:answer.chose`, `field:answer.said`, `field:answer.at`, `field:answer.where`, `field:option.sets` | - |
| `step:reply` | Resolve a reply against the cards and fingerprints the owner saw. | `kind:decision`, `kind:answer`, `field:answer.chose`, `field:answer.said`, `field:decision.question`, `field:option.label` | - |
| `step:review` | Compute cards from the knowledge base for the next review. | `kind:decision`, `kind:option`, `kind:proposal`, `field:decision.question`, `field:option.label`, `field:proposal.chose` | - |
| `step:round` | Save the cards shown so replies resolve against that review. | `kind:decision`, `kind:option`, `kind:proposal`, `field:decision.question`, `field:option.label`, `field:proposal.chose` | - |
| `step:move` | Rewrite an entry's address and every reference to it together. | `kind:area` | - |
| `step:remove` | Delete an entry and append its snapshot to the removed ledger. | `kind:area`, `kind:decision`, `field:option.sets` | - |
| `step:migrate` | Rewrite stored entries according to declared ontology changes. | `kind:area` | - |

Connections from Behaviors:

- Checked writes: `refusal:putneeds`, `refusal:changeslater`, `refusal:kindtrial` and `refusal:seen` constrain `step:put`.
- Answer freshness: `refusal:seen` constrains `step:answer` and `step:reply` using the entry shown by `command:show`.
- Decision wording: `code:outdated-decided`, `work:unstated` and `refusal:decidedstamp` read `field:option.decided` and `field:option.decided_of`.
- Renewed questions: `code:set-edited-no-answer`, `work:changed by a later decision` and `refusal:setsedit` read `field:proposal.at`.
- Owner agreement: `code:term-not-agreed`, `code:proposed-term` and `code:agreed-term-in-sets` read `field:*.agreed`.
- Removal records: `code:removed-unrecorded`, `code:id-reused`, `code:bad-removed`, `code:bad-snapshot` and `refusal:removal` depend on records maintained by `step:remove`.
- Moves and upgrades: `refusal:relocate` and `refusal:inbox` constrain `step:move`; `code:needs-migration` reports changes applied by `step:migrate`.
- Build standing: `work:changed`, `work:recheck`, `work:unbuilt` and `code:bad-built` read built records maintained by `command:stamp`.
- Capture standing: `work:citation not recorded`, `work:code changed since captured` and `work:receipt of an uncited place` compare sources with records maintained by `command:stamp`.

## Behaviors

Findings, refusals and work statuses computed from stored entries and operation records.

| id | one-line job | depends on | use count |
|---|---|---|---|
| `code:bad-yaml` | Report unreadable YAML or invalid text encoding. | `command:check`, `step:put` | 0 |
| `code:bad-path` | Report files stored outside the ontology's declared locations. | `kind:area`, `step:put` | 0 |
| `code:unknown-kind` | Reserve a diagnostic for an unknown kind; currently raised nowhere. | `kind:area` | 0 |
| `code:bad-shape` | Report a file whose structure disagrees with its kind. | `kind:entity`, `kind:actor` | 0 |
| `code:bad-name` | Report names that violate the required naming form. | `kind:area` | 0 |
| `code:duplicate-id` | Report an address defined more than once. | `kind:area` | 0 |
| `code:unknown-field` | Report fields the kind does not declare. | `step:put`, `step:migrate` | 0 |
| `code:missing-field` | Report a missing required field or identifier. | `field:decision.question`, `field:option.label` | 0 |
| `code:wrong-type` | Report values with the wrong field type. | `field:option.sets`, `field:actor.nature` | 0 |
| `code:bad-layer` | Report a kind stored in a forbidden knowledge-base layer. | `kind:area`, `kind:actor` | 0 |
| `code:layer-direction` | Report links pointing into a later knowledge-base layer. | `kind:area`, `field:workflow.details` | 0 |
| `code:bad-link` | Report text that is not a valid entry address. | `field:option.sets`, `field:proposal.chose` | 0 |
| `code:link-kind` | Report a link pointing to a forbidden kind. | `field:effect.on`, `field:answer.chose` | 0 |
| `code:dangling-link` | Report a link whose target does not exist. | `field:proposal.chose`, `field:rule.constrains` | 0 |
| `code:ambiguous-link` | Report a shortened link matching several entries. | `field:proposal.chose` | 0 |
| `code:missing-proof` | Report missing or invalid required test evidence. | `field:*.proof` | 2 |
| `code:no-evidence` | Report an entry without sufficient supporting evidence. | `field:*.src`, `field:*.because`, `field:*.agreed` | 0 |
| `code:one-of` | Report fields that violate an exclusive choice. | `field:attribute.type`, `field:attribute.of` | 0 |
| `code:unmet-requirement` | Report an entry that fails a declared requirement. | `kind:rule`, `kind:decision`, `kind:workflow` | 0 |
| `code:one-part` | Report the wrong number of required matching parts. | `kind:step`, `kind:case` | 0 |
| `code:step-shape` | Report workflow steps with incompatible actors and continuations. | `field:step.actor`, `field:step.calls`, `kind:case`, `kind:choice`, `kind:timeout` | 0 |
| `code:unreachable` | Report a step unreachable from the workflow's start. | `field:workflow.start`, `field:case.then`, `field:choice.then` | 0 |
| `code:no-path-to-end` | Report a step that cannot reach an end or handoff. | `kind:end`, `field:case.then`, `field:choice.then`, `field:timeout.then` | 0 |
| `code:end-unreached` | Report a workflow end reached by no step. | `kind:end`, `field:case.then`, `field:choice.then` | 0 |
| `code:uncovered-end` | Report a called workflow outcome without a handling case. | `field:step.calls`, `field:case.covers_ends` | 0 |
| `code:never-started` | Report a workflow without a reachable starting cause. | `field:step.actor`, `field:workflow.start`, `field:workflow.schedule`, `field:workflow.event`, `field:workflow.details` | 0 |
| `code:link-cycle` | Report a link chain that returns to its starting entry. | `field:interface.includes` | 0 |
| `code:unmatched-placeholder` | Report a command placeholder without a matching input. | `field:interface.invoked_as`, `kind:input` | 0 |
| `code:too-long` | Report text exceeding word limits or containing forbidden emoji. | `field:answer.said`, `field:answer.note`, `field:proposal.heard`, `field:decision.question`, `field:option.label` | 0 |
| `code:outdated-decided` | Report a decided sentence stamped against older decision content. | `field:option.decided`, `field:option.decided_of`, `field:decision.question`, `field:option.sets` | 0 |
| `code:set-edited-no-answer` | Report chosen effects changed without a newer answer. | `field:option.sets`, `field:answer.at`, `field:proposal.at` | 0 |
| `code:stored-state` | Report a computed status stored as if it were authored. | `command:show`, `command:stamp` | 0 |
| `code:bad-key` | Report keys containing a question mark. | `kind:area`, `kind:option` | 0 |
| `code:duplicate-says` | Report duplicate entry sentences. | `field:entity.says`, `field:rule.says` | 0 |
| `code:bad-built` | Report malformed or duplicate built records. | `command:stamp` | 0 |
| `code:bad-src` | Report source links that violate the required source format. | `field:*.src` | 24 |
| `code:missing-code` | Report a code source that cannot be found. | `field:*.src` | 63 |
| `code:missing-doc` | Report a document source missing at its cited revision. | `field:*.src` | 0 |
| `code:uneven-options` | Report options describing different sets of addresses or fields. | `field:option.sets` | 0 |
| `code:two-homes` | Report an entry settled by more than one decision. | `field:option.sets`, `kind:decision` | 0 |
| `code:reason-twice` | Report reasons owned both by an entry and its settling decision. | `field:option.sets`, `field:*.because` | 0 |
| `code:equal-at` | Report two answers with the same timestamp. | `field:answer.at` | 0 |
| `code:not-in-force` | Report an existing entry rejected by the option in force. | `field:answer.chose`, `field:option.sets` | 0 |
| `code:bad-delegation` | Report an agent answer without valid authority from a person. | `field:answer.delegated`, `field:option.delegates`, `field:answer.chose` | 0 |
| `code:no-proposal` | Report an unanswered decision with options but no recommendation. | `kind:proposal`, `kind:decision`, `kind:answer` | 0 |
| `code:word-clash` | Report the same glossary word defined twice. | `field:term.word` | 0 |
| `code:avoided-word` | Report use of a word the glossary says to avoid. | `field:term.avoid` | 0 |
| `code:named-bare` | Report an entry name written without its address. | `field:option.sets`, `kind:area` | 0 |
| `code:dangling-address` | Report text citing a decision that does not exist. | `kind:decision`, `step:remove` | 0 |
| `code:unknown-command` | Report a command mentioned in text that ogy does not know. | `command:show`, `command:put` | 0 |
| `code:typed-fact` | Report a structured fact repeated as prose. | `kind:quantity`, `kind:enum`, `kind:attribute` | 0 |
| `code:label-names-unset` | Report an option label naming an entry its effects omit. | `field:option.label`, `field:option.sets` | 0 |
| `code:names-sibling-option` | Report an option describing another option's effects. | `field:option.label`, `field:option.sets` | 0 |
| `code:term-too-long` | Report a glossary definition exceeding its word limit. | `field:term.says` | 0 |
| `code:term-not-agreed` | Report a term or principle without agreement or a proposal. | `kind:term`, `kind:principle`, `field:*.agreed`, `kind:proposal` | 0 |
| `code:proposed-term` | Report a term or principle supported only by an unanswered proposal. | `kind:term`, `kind:principle`, `kind:proposal`, `kind:answer` | 0 |
| `code:agreed-term-in-sets` | Report an option rewriting an agreed term or principle. | `kind:term`, `kind:principle`, `field:*.agreed`, `field:option.sets` | 0 |
| `code:edited-append-only` | Report existing append-only records changed or deleted. | `kind:answer`, `step:remove` | 0 |
| `code:removed-unrecorded` | Report an entry deleted without a removed-ledger record. | `step:remove` | 0 |
| `code:id-reused` | Report reuse of a removed identifier. | `step:remove`, `step:put` | 0 |
| `code:bad-removed` | Report a malformed removed ledger. | `step:remove` | 0 |
| `code:bad-snapshot` | Report an invalid snapshot in a removed record. | `step:remove` | 0 |
| `code:removed-without-why` | Report a removal whose stated decision reason does not exist. | `kind:decision`, `step:remove` | 0 |
| `code:link-to-removed` | Report a link ending at a permanently removed entry. | `step:remove`, `field:option.sets` | 0 |
| `code:trial-answer` | Report an answer carrying a trial mark. | `kind:answer`, `field:option.declares` | 0 |
| `code:product-area` | Report an area named after the product instead of a topic. | `kind:area` | 0 |
| `code:missing-entry` | Report an area missing an entry required by its kind. | `kind:area` | 0 |
| `code:shared-by-one` | Report a shared entry used by only one area. | `kind:area`, `kind:term`, `kind:enum` | 0 |
| `code:needs-migration` | Report stored entries needing declared ontology changes. | `step:migrate` | 0 |
| `work:answered since built` | Report code still citing an older decision answer. | `field:answer.chose`, `field:*.src`, `command:stamp` | 19 |
| `work:avoided word` | Report prose using a glossary word marked to avoid. | `field:term.avoid` | 1 |
| `work:bare word` | Report prose using an unmarked glossary word. | `field:term.word` | 43 |
| `work:changed` | Report a built entry whose own fields changed. | `command:stamp` | 7 |
| `work:changed by a later decision` | Report a decision superseded without a new proposal. | `field:decision.changes`, `field:proposal.at` | 0 |
| `work:citation not recorded` | Report a cited source missing from the built record. | `field:*.src`, `command:stamp` | 2 |
| `work:cited code gone` | Report a code citation whose target cannot be found. | `field:*.src` | 0 |
| `work:cited code moved` | Report a code citation found at a different location. | `field:*.src`, `command:stamp` | 0 |
| `work:cited code names several places` | Report a code citation matching several possible locations. | `field:*.src` | 0 |
| `work:cites a changed decision` | Report an entry relying on a decision changed later. | `field:*.because`, `field:decision.changes` | 0 |
| `work:code changed since captured` | Report cited code changed since capture. | `field:*.src`, `command:stamp` | 17 |
| `work:document changed since captured` | Report a cited document changed since capture. | `field:*.src`, `command:stamp` | 0 |
| `work:kind undeclared` | Report a kind missing tracking, link input or reason declarations. | `field:option.declares` | 0 |
| `work:label names an unset entry` | Report a label naming an entry absent from its option's effects. | `field:option.label`, `field:option.sets` | 39 |
| `work:links to an entry said no to` | Report a link to an entry rejected by an answer. | `field:answer.chose`, `field:option.sets` | 0 |
| `work:list in text` | Report a list embedded in prose. | `kind:enum` | 6 |
| `work:named bare` | Report an entry name written without its address. | `kind:area`, `field:option.sets` | 72 |
| `work:names a sibling option` | Report an option describing a sibling option's effects. | `field:option.label`, `field:option.sets` | 5 |
| `work:no-answer-path` | Report an outside call lacking a failure path or repeat policy. | `kind:timeout`, `kind:case`, `field:end.result`, `field:effect.on`, `kind:rule` | 1 |
| `work:no-capability` | Report a goal with no capability delivering it. | `kind:goal`, `field:capability.realizes` | 4 |
| `work:no-reason` | Report a goal or decision without its reason. | `field:*.because`, `kind:goal`, `kind:decision` | 276 |
| `work:no-workflow` | Report a capability with no workflow delivering it. | `kind:capability`, `field:workflow.realizes` | 11 |
| `work:number in text` | Report a number embedded in prose instead of a quantity. | `kind:quantity` | 4 |
| `work:reason outside option` | Report a reason kept outside the option that owns it. | `field:*.because`, `field:option.sets` | 2 |
| `work:receipt of an uncited place` | Report a built receipt for a source no longer cited. | `field:*.src`, `command:stamp` | 0 |
| `work:recheck` | Report a built entry needing checks after its dependencies or proofs changed. | `command:stamp`, `field:*.proof`, `field:rule.constrains`, `field:handler.uses` | 4 |
| `work:removed` | Report a removed entry whose built record remains. | `step:remove`, `command:stamp` | 1 |
| `work:sets nothing` | Report a proposal whose effects change nothing. | `kind:proposal`, `field:option.sets` | 19 |
| `work:typed fact` | Report a structured fact repeated in prose. | `kind:quantity`, `kind:enum`, `kind:attribute` | 12 |
| `work:unanswered` | Report a pain without a goal or decision answering it. | `kind:pain`, `field:*.because`, `kind:goal`, `kind:decision` | 1 |
| `work:unbuilt` | Report an entry with no built record. | `command:stamp` | 350 |
| `work:uncaptured` | Report code in a touched area that no entry cites. | `field:*.src`, `kind:area` | 0 |
| `work:uncited` | Report an answered decision with no effects or references. | `kind:decision`, `field:*.because`, `field:*.src`, `field:option.sets` | 52 |
| `work:unhandled` | Report workflow effects lacking handlers or required outside dependencies. | `kind:effect`, `field:handler.performs`, `field:handler.uses`, `field:dependency.realizes` | 5 |
| `work:unknown command` | Report text naming an unknown ogy command. | `command:show`, `command:put` | 10 |
| `work:unoffered` | Report a served step's choice missing from its interfaces. | `field:interface.offers`, `field:interface.serves`, `kind:choice` | 0 |
| `work:unread` | Report an attribute no display, condition or calculation reads. | `kind:attribute`, `field:interface.shows`, `field:attribute.derived`, `field:case.when`, `field:choice.when` | 12 |
| `work:unrealized` | Report a capability without a goal or a workflow without a purpose. | `field:capability.realizes`, `field:workflow.realizes`, `field:workflow.details`, `field:step.calls` | 2 |
| `work:unscoped` | Report a delegation without a defined scope. | `field:option.delegates`, `field:answer.delegated` | 1 |
| `work:unserved` | Report an actor step without an interface. | `field:step.actor`, `field:interface.serves` | 0 |
| `work:unstated` | Report a chosen option without a decided sentence. | `field:answer.chose`, `field:option.decided` | 4 |
| `work:unused` | Report a stored fact with no use in the requirement graph. | `kind:dependency`, `kind:enum`, `kind:quantity`, `kind:rule`, `kind:setting`, `kind:transition` | 39 |
| `work:unused term` | Report a glossary term unused in entries. | `field:term.word` | 2 |
| `work:unwritten` | Report an attribute neither computed, written nor supplied through input. | `kind:attribute`, `field:attribute.derived`, `field:effect.on`, `field:input.of` | 6 |
| `refusal:putneeds` | Refuse writes that fail requirements applied when entries are put. | `step:put`, `kind:rule` | - |
| `refusal:changeslater` | Refuse superseding decisions whose answer predates the decision they change. | `field:decision.changes`, `field:answer.at`, `step:put` | - |
| `refusal:kindtrial` | Refuse undeclared kind fields introduced by an option. | `field:option.declares`, `step:put` | - |
| `refusal:optionpairs` | Refuse options with identical effects. | `field:option.sets`, `field:option.declares` | - |
| `refusal:astoday` | Refuse keeping today's behavior without naming what supports it. | `field:option.keeps` | - |
| `refusal:delegation` | Refuse agent answers outside a person's granted scope. | `field:option.delegates`, `field:answer.delegated` | - |
| `refusal:followup` | Refuse a promised follow-up without its decision. | `field:answer.note`, `field:answer.follow` | - |
| `refusal:setsedit` | Refuse changed chosen effects without a new answer or renewed question. | `field:option.sets`, `field:answer.at`, `field:proposal.at` | - |
| `refusal:decidedstamp` | Refuse a decided sentence that describes older decision content. | `field:option.decided`, `field:option.decided_of` | - |
| `refusal:statement` | Refuse a build statement lacking the required evidence or authority. | `command:stamp`, `field:*.proof` | - |
| `refusal:removal` | Refuse removals that violate the removed-ledger contract. | `step:remove`, `field:option.sets` | - |
| `refusal:seen` | Refuse writes based on missing or outdated fingerprints. | `step:put`, `step:answer`, `step:reply`, `command:show` | - |
| `refusal:relocate` | Refuse moves that cannot preserve identity and agreements. | `step:move`, `field:*.agreed` | - |
| `refusal:inbox` | Refuse moving starter cards out of the inbox before they are answered. | `kind:area`, `kind:decision`, `kind:answer`, `step:move` | - |

Connections from Extras:

- Ending capture: `section:ogy-capture#8-check-hand-over-end-the-session` uses `code:term-not-agreed` to distinguish an owner wait from agent work.
- Migration guidance: `section:AGENTS.md#knowledge-base-ogy` and `section:AGENTS.md#kb-bullet-5` explain `code:needs-migration`.
- Hazard guidance: `section:ogy-capture#3-hazard-pass-untested-as-a-skill-step-p` helps a writer resolve `work:no-answer-path`, `work:unhandled` and `work:unwritten`.
- Build guidance: `section:ogy-build#2-the-loop` and `section:ogy-build#4-when-something-is-off` use `work:unbuilt`, `work:changed` and `work:recheck`.
- Answer guidance: `section:ogy-capture#5-live-capture-p1-untested` explains the freshness requirement enforced by `refusal:seen`.
- Proposal guidance: `section:ogy-capture#6-proposals-no-and-removals` helps avoid `code:uneven-options`, `code:two-homes` and `code:removed-unrecorded`.
- Delegation guidance: `section:AGENTS.md#kb-bullet-12` explains the boundaries enforced by `refusal:delegation` and `code:bad-delegation`.

## Extras

Guidance, dedicated printing commands and optional explanations. All inventoried skill sections stay here, including sections that describe required working practices.

| id | one-line job | depends on | use count |
|---|---|---|---|
| `field:area.unlike` | Name nearby areas with different responsibilities. | `kind:area` | 27 |
| `field:decision.context` | Explain why a question comes up. | `kind:decision` | 427 |
| `field:goal.for` | Name actors who benefit from a goal. | `kind:goal`, `kind:actor` | 18 |
| `field:principle.why` | Explain what a principle protects. | `kind:principle` | 10 |
| `field:*.title` | Provide a short display title. | `kind:entity`, `kind:decision` | 345 |
| `command:anchors` | Print a Markdown file's heading anchors. | - | - |
| `command:diagram` | Print a workflow as a Mermaid diagram. | `kind:workflow`, `kind:step`, `kind:case`, `kind:choice`, `kind:timeout`, `kind:end`, `field:workflow.start`, `field:case.then`, `field:choice.then`, `field:timeout.then` | - |
| `command:glossary` | Print principles and glossary terms. | `kind:term`, `kind:principle`, `field:term.word`, `field:term.says`, `field:term.avoid`, `field:principle.says` | - |
| `command:kinds` | Print the ontology or one kind's fields and guidance. | `kind:actor`, `kind:decision`, `kind:workflow` | - |
| `section:elicit#preamble` | Guide an interview from an idea to decisions and a read-back. | `kind:decision`, `kind:option`, `kind:answer` | - |
| `section:elicit#parameters` | Keep interview limits and starting values together. | `kind:decision`, `kind:option`, `kind:answer` | - |
| `section:elicit#entry` | Load the repository's storage adapter before capture. | `kind:decision`, `kind:option`, `kind:answer` | - |
| `section:elicit#binding-this-skill-covers-your-own-draft` | Apply the interview method to the agent's own drafts. | `kind:decision`, `kind:option`, `kind:answer` | - |
| `section:elicit#0-the-store-adapter-three-questions` | Ask the storage adapter how to search, store and review. | `kind:decision`, `kind:option`, `kind:answer` | - |
| `section:elicit#1-start-log-then-read-back-the-topics` | Record topics heard and read them back. | `kind:decision`, `kind:option`, `kind:answer` | - |
| `section:elicit#2-look-up-first-never-ask-facts` | Search earlier answers before asking the owner. | `kind:decision`, `kind:option`, `kind:answer` | - |
| `section:elicit#3-rival-readings-and-the-gate` | Compare plausible readings before proposing a decision. | `kind:decision`, `kind:option`, `kind:answer` | - |
| `section:elicit#4-research-each-reading-for-and-against` | Find evidence for and against each reading. | `kind:decision`, `kind:option`, `kind:answer` | - |
| `section:elicit#5-recognise-and-cue` | Suggest recognizable patterns and invite correction. | `kind:decision`, `kind:option`, `kind:answer` | - |
| `section:elicit#6-decisions-and-the-tree` | Group related gaps into decisions and order their dependencies. | `kind:decision`, `kind:option`, `kind:answer` | - |
| `section:elicit#7-rounds` | Ask grouped questions in bounded rounds. | `kind:decision`, `kind:option`, `kind:answer` | - |
| `section:elicit#8-the-card` | Present options and a recommendation in one review card. | `kind:decision`, `kind:option`, `kind:answer` | - |
| `section:elicit#9-answers-typed` | Interpret answers and confirm uncertain readings. | `kind:decision`, `kind:option`, `kind:answer` | - |
| `section:elicit#10-read-back-and-end` | Read back heard points, conclusions and proposals. | `kind:decision`, `kind:option`, `kind:answer` | - |
| `section:elicit#output` | State what the interview should leave behind. | `kind:decision`, `kind:option`, `kind:answer` | - |
| `section:ogy-build#preamble` | Guide implementation and proof from the knowledge base. | `command:work` | - |
| `section:ogy-build#1-what-built-means` | Explain built records and remaining work. | `command:check`, `command:work` | - |
| `section:ogy-build#2-the-loop` | Guide choosing, implementing and checking a work item. | `command:check`, `command:put`, `command:show`, `command:work` | - |
| `section:ogy-build#3-stamping` | Explain when and how to write built records. | `command:dropped`, `command:impact`, `command:stamp` | - |
| `section:ogy-build#4-when-something-is-off` | Guide repairs when implementation and requirements disagree. | `command:put`, `command:stamp`, `command:work` | - |
| `section:ogy-build#5-what-this-skill-does-not-do` | Describe the limits of the build skill. | `command:work` | - |
| `section:ogy-capture#preamble` | Guide capturing requirements from words, documents and code. | `command:check`, `command:put`, `kind:handler`, `kind:interface` | - |
| `section:ogy-capture#0-entry-load-elicit-first-untested-owner` | Load the interview method before capturing requirements. | - | - |
| `section:ogy-capture#1-glossary-first` | Read principles and glossary terms before capturing entries. | `command:find`, `kind:decision` | - |
| `section:ogy-capture#1a-every-sentence-is-a-starter-card-firs` | Interpret each new sentence through a starter decision. | `command:find`, `command:init`, `command:move`, `command:put`, `command:review`, `command:work`, `kind:pain` | - |
| `section:ogy-capture#1b-the-adapter-for-elicit-untested-owner` | Map interview operations to ogy search, write and review commands. | `command:answer`, `command:find`, `command:history`, `command:put`, `command:remove`, `command:reply`, `command:show`, `command:work`, `kind:pain`, `kind:quantity` | - |
| `section:ogy-capture#2-capture-evaluated-e8-e10` | Guide entry capture with evidence and prior searches. | `command:find`, `command:put`, `command:show` | - |
| `section:ogy-capture#3-hazard-pass-untested-as-a-skill-step-p` | Ask about failures, outside calls and missing recovery paths. | `command:work`, `kind:case`, `kind:effect`, `kind:timeout`, `kind:workaround` | - |
| `section:ogy-capture#4-decisions-ask-propose-hear` | Guide decision questions, proposals and listening to answers. | `kind:answer`, `kind:decision`, `kind:proposal` | - |
| `section:ogy-capture#5-live-capture-p1-untested` | Record answers immediately with paraphrases and current fingerprints. | `command:answer`, `command:reply`, `command:show`, `kind:answer` | - |
| `section:ogy-capture#6-proposals-no-and-removals` | Guide proposals, rejected options, moves and removals. | `command:find`, `command:history`, `command:move`, `command:put`, `command:remove` | - |
| `section:ogy-capture#7-read-back` | Read entries back through a saved review round. | `command:reply`, `command:review` | - |
| `section:ogy-capture#8-check-hand-over-end-the-session` | Check findings and report waiting work before ending. | `command:check`, `command:dropped`, `code:term-not-agreed` | - |
| `section:ogy-capture#9-hand-offs-second-reads-and-fixing-a-re` | Guide handoffs, second readings and corrections after review. | `command:init`, `command:review`, `command:show`, `command:work` | - |
| `section:ogy-capture#output` | List captured entries and review results at handoff. | `command:review` | - |
| `section:ogy-capture#judge-critically-owner-2026-11-17` | Judge imported knowledge before keeping it. | - | - |
| `section:AGENTS.md#preamble` | Summarize repository working and capture instructions. | `command:answer`, `command:check`, `command:dropped`, `command:find`, `command:history`, `command:migrate`, `command:move`, `command:put`, `command:remove`, `command:reply`, `command:review`, `command:show`, `kind:decision` | - |
| `section:AGENTS.md#beads-issue-tracker-1` | Explain the first Beads workflow and its commands. | - | - |
| `section:AGENTS.md#agent-context-profiles` | Explain authority limits for Beads workflow profiles. | - | - |
| `section:AGENTS.md#session-completion` | Describe issue handoff, validation and repository synchronization rules. | - | - |
| `section:AGENTS.md#beads-issue-tracker-2` | Explain the second Beads setup and its commands. | - | - |
| `section:AGENTS.md#knowledge-base-ogy` | Explain knowledge-base layout, capture, writes and owner review. | `command:answer`, `command:check`, `command:dropped`, `command:find`, `command:init`, `command:migrate`, `command:move`, `command:put`, `command:remove`, `command:reply`, `command:review`, `command:show`, `command:status`, `command:work`, `kind:pain`, `code:needs-migration` | - |
| `section:AGENTS.md#kb-bullet-1` | Require principles and glossary terms before reading or writing. | `command:find`, `command:show`, `command:status` | - |
| `section:AGENTS.md#kb-bullet-2` | Require reading a kind's fields before creating entries. | - | - |
| `section:AGENTS.md#kb-bullet-3` | Guide adding or revising principles through owner decisions. | `kind:principle`, `kind:decision` | - |
| `section:AGENTS.md#kb-bullet-4` | Explain atomic writes, fingerprints, answers and removals. | `command:answer`, `command:move`, `command:put`, `command:remove`, `command:reply`, `command:show` | - |
| `section:AGENTS.md#kb-bullet-5` | Explain declared ontology changes and migration. | `command:check`, `command:migrate`, `command:move`, `code:needs-migration` | - |
| `section:AGENTS.md#kb-bullet-6` | Explain worktree and revision reads. | `command:show` | - |
| `section:AGENTS.md#kb-bullet-7` | Guide handoffs between product and software work. | `command:work` | - |
| `section:AGENTS.md#kb-bullet-8` | Require fixing refused writes and checking before handoff. | `command:check` | - |
| `section:AGENTS.md#kb-bullet-9` | Explain area boundaries and canonical owner and agent actors. | `command:init`, `command:put` | - |
| `section:AGENTS.md#kb-bullet-10` | Guide starter decisions from a new sentence through owner review. | `command:find`, `command:move`, `command:put`, `command:review`, `kind:pain` | - |
| `section:AGENTS.md#kb-bullet-11` | Require paraphrased answers and show them in read-back. | `command:answer`, `command:reply`, `command:show` | - |
| `section:AGENTS.md#kb-bullet-12` | Limit delegated answers to authority granted by the owner. | `command:answer`, `command:dropped` | - |
| `section:AGENTS.md#repo-rules-that-moved-out-of-docs-agents` | Explain repository rules omitted from rendered agent documents. | `command:check`, `command:find`, `command:put`, `command:show`, `kind:answer`, `kind:decision` | - |
| `section:AGENTS.md#working-agreement-managed-by-blueprint-d` | State the repository's completion, validation and permission agreement. | - | - |

Connections:

- None: there is no layer above Extras.

## Unclear

None. Every inventory part has a placement. An unused or unraised part still has a classifiable job; missing use evidence does not make its layer unclear.

## Counts

| Layer | Parts | Zero in every sample | No entry-count measurement |
|---|---:|---:|---:|
| Foundation | 132 | 2 | 0 |
| Mechanisms | 34 | 0 | 30 |
| Behaviors | 127 | 78 | 14 |
| Extras | 66 | 0 | 61 |
| Unclear | 0 | 0 | 0 |
| Total | 359 | 80 | 105 |

| Inventory class | Foundation | Mechanisms | Behaviors | Extras | Total | Zero in every sample |
|---|---:|---:|---:|---:|---:|---:|
| kind | 31 | 0 | 0 | 0 | 31 | 0 |
| field | 101 | 4 | 0 | 5 | 110 | 2 |
| code | 0 | 0 | 69 | 0 | 69 | 66 |
| work-status | 0 | 0 | 44 | 0 | 44 | 12 |
| refusal | 0 | 0 | 14 | 0 | 14 | - |
| command | 0 | 22 | 0 | 4 | 26 | - |
| write-step | 0 | 8 | 0 | 0 | 8 | - |
| skill-section | 0 | 0 | 0 | 57 | 57 | - |

All 80 parts with zero use in every sample are marked 0 in their assignment rows: two fields, 66 check codes and 12 work statuses. The two fields are the follow-up decision link on an answer and the link naming decisions changed by a later decision. The 105 unmeasured parts are excluded from that count.

A zero check-code count means no affected entries in the sampled knowledge bases at inventory time. It does not mean the check never fired during writing. Refusal fire counts are unavailable; command calls and whole-file skill loads do not establish use by stored entries.

Validation: compare assignment IDs with the inventory, check uniqueness, check job lengths, recompute use totals and verify every dependency points into a lower layer. This document changes no ontology, checker or skill; no behavior eval was run.

Total written: 359 distinct parts.

