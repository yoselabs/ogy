# KB hole repair, 2026-12-17

What was repaired in `docs/kb` after the v3 switch, what was not, and why. Written through `ogy put` only (two batches, 29 patches to `because`).

## Counts (`just ogy check docs/kb`, exit 0 before and after)

| class | before | after | note |
|---|---|---|---|
| C4a known-reason | 333 | 304 | 29 reasons recovered from the entry's own text |
| C4b rooted-reason | 183 | 202 | rose: 29 entries now cite a reason, and their chain ends at an unanswered principle until the owner answers it |
| C1 entry-link | 168 | 172 | all inside option worlds of 8 unanswered decisions (below); the +4 are new reasons meeting the same nulled entries |
| C4c data-reason | 5 | 5 | each term needs a flow that reads it and has a rooted reason |
| C5a, C5c, C5d, C5f, C5g, C6b, C6c, C8a (owner) | 139 | 139 | "ask" items, below |
| C7a parameter consumer | 1 | 0 | |

Agent holes: 689 before, 683 after. The rest cannot be repaired without inventing a reason, so they are listed here. `to ask` 128, `waiting` 281 are unchanged; `settled` 41 to 46.

## Repaired, with the source of each reason

Rule: a reason is added only where the entry's own text (`proposal.why`, or the v1 `context` kept in `evals/convert/own-kb/loss-detail.md`) names the pain or principle as the reason, or, for a parameter, where an option of one decision sets it.

| entry | because | source |
|---|---|---|
| a-layer-commits-alone | layers-split-business-from-technical | proposal.why "(layers-split-business-from-technical)" |
| confirm-hedged-answers | pain/flooded-with-questions | proposal.why "(pain flooded-with-questions)" |
| decision-reads-plain | deterministic-first, pain/question-not-alone | proposal.why "(deterministic-first)", "pain question-not-alone" |
| delivery-record | one-owner-per-fact | proposal.why "(principle one-owner-per-fact)" |
| done-is-rolled-up | error-first | proposal.why names error-first |
| duplicate-decisions | deterministic-first, pain/design-errors-pass-checks | proposal.why "(principle deterministic-first)"; the goal it realizes answers that pain |
| infrastructure-view | earned-on-a-real-case | proposal.why "(principle earned-on-a-real-case)" |
| interface-shows-accepts | one-owner-per-fact | proposal.why "(one-owner-per-fact)" |
| kind-line-names-its-option | deterministic-first | proposal.why "(principle deterministic-first)" |
| kind-reasons | deterministic-first | proposal.why "(deterministic-first)" |
| mcp-starts-the-board | pain/copies-disagree | proposal.why "answers the pain copies-disagree" |
| no-n-keeps-the-sentence-built | pain/guesses-look-decided | proposal.why "(pain guesses-look-decided ...)" |
| program-actor-direction | one-owner-per-fact | proposal.why "(principle one-owner-per-fact)" |
| re-ask-conditions | one-owner-per-fact, intuitive-for-ai | proposal.why "(principles one-owner-per-fact, intuitive-for-ai ...)" |
| readiness-computed | pain/tasks-drift | proposal.why "(... pain tasks-drift)" |
| removal-waits-for-the-answer | pain/silent-drops | proposal.why "(... pain silent-drops)" |
| smaller-next-step | rigid-where-checked | proposal.why "Under rigid-where-checked ..." |
| unused-actor-entity-handler | fix-the-class | proposal.why "(fix-the-class)" |
| work-to-tracker | deterministic-first | proposal.why "(deterministic-first)" |
| lists-copied-from-shipped-files | one-owner-per-fact | v1 context "Principle one-owner-per-fact: a copy already disagrees with its owner" |
| rule-triage-delegation | pain/flooded-with-questions | v1 context "one review card each would flood the owner (pain flooded-with-questions)" |
| parameter/detail-band-from, flow-band-from, map-band-from, names-band-from | decision/band-thresholds | its options set each |
| parameter/pilot-commits | decision/slice-cut-proof | its options set it |
| parameter/service-idle-stop | decision/service-owner | its options set it |
| parameter/task-label | decision/task-labelled | its options set it |
| parameter/zoom-band | decision/zoom-bands | its options set it |

Named a principle in text but not cited, because the principle is the question asked, an alternative, or only "related", not the reason: fable-decides-minds, judged-as-new, language-agnostic, missing-is-computed, ogy-only-exceptions, preventive-detection, read-alike, shared-entries-home, options-say-what-they-change. service-owner reaches pains only through a goal chain, so it stays.

## Not repairable by an agent

### C4b: eight principles are unanswered (owner)

A reason chain is rooted only at a pain or at an answered principle. 103 of the 135 real C4b entries end only at an unanswered principle, so their `because` is right and the owner's answer clears them: fix-the-class 41, one-owner-per-fact 29, earned-on-a-real-case 29, deterministic-first 16, layers-split-business-from-technical 16, intuitive-for-ai 12, words-from-known-tools 4, technology-agnostic 1 (an entry can sit under several). Their cards are in the 128 "to ask" of the check header. v1 held these as `agreed`, which the conversion left awaiting phase 4b (`evals/convert/own-kb/loss-report.md`); nothing was answered here. The other 32 end at a decision with no reason (zoom-bands 11, view-command-contract 3, interface-area 3, why-chain-on-board 3, and others) and clear when that decision gets one. 67 more C4b sit in the option worlds below.

### C4a: 304 with no traceable reason

Neither the v3 text, the v1 base (`git show 971cc26c^:docs/kb`), the v1 `context`, nor the owner's answer wording names a pain or principle as the reason. Of the 299 left after the text pass, 7 had a v1 link, all through a realized capability or a served interface, which is no pain. A reason here is the owner's, or comes from the session that wrote the decision.

- decision / capture (11): agent-hooks-print-what-is-owed, capabilities-realize-goals, code-is-an-entry, dont-know-answer, from-pain-to-built, intake-of-inputs, live-answer-is-in-force, measured-outcome, no-stored-words, pain-kind, supplied-requirements
- decision / checks (10): area-named-like-the-product-is-an-error, check-every-commit, glossary-agreed-by-page, glossary-keeps-only-distinctions, no-plugin-system, ogy-has-no-plugin-system, old-names-hang-on-a-term, one-check-workflow, pre-commit-realizes, proposed-word-blocks-its-change
- decision / cli (25): answer-and-reply-are-public, area-intro, area-map, board-replaces-list, cli-is-kept, fable-decides-citations, history-prints-turns, intro-prints-an-area, message-and-answer-are-public, no-views, no-why-command, output-is-condensed-for-agents, product-map-command, review-all-fills-the-round, serve-includes-mcp, show-area-is-a-map, trace-print, view-frontend-build, view-lock-model, view-server-substrate, view-topology, work-brief, work-by-cause, work-cause-reads-because, work-types
- decision / inspection (33): agent-points-owner, agent-session-view, answer-drawer, board-answers-in-v1, board-for-laptop, board-is-product, click-is-an-answer, decisions-off-the-canvas, derived-relations-declared, guided-agent, hover-lights-click-dims, human-decision-mode, inspect-without-workflow, inspection-steps-are-modelled, map-layers, map-modes, product-map, recheck-in-the-tracker, show-what-does-not-exist-yet, sync-logs-its-changes, task-follows-its-work, task-is-labelled, task-label-is-a-value, task-text-carries-the-work, text-rows-grouped, tracker-task-identity, tracker-written-from-main, two-layouts-hats-and-lenses, view-command-contract, view-delivery, viewer-is-an-interface, why-chain-on-board, zoom-bands
- decision / kind-model (122): actor-layers, actor-program, answer-agrees-shown, answer-where-ui, archive-instead-of-remove, area-entry, area-projection, area-unlike-links, as-today-names-what-holds, ask-an-answered-decision-again, attribute-of-actor, attribute-types, because-narrowed, by-on-every-kind, capability-realized-by-workflow, capability-realizes-goal, case-built-record, changed-decision-says-so, claim-names-what-was-shown, close-loan-fixture, command-inputs-are-accepted, constitution-home, context-form, context-names-entries, contexts-above-areas, create-on-a-lifecycle, create-writes-attributes, dates-and-round-ids-in-text, decision-raised-by-pain, decision-stands-alone, delegated-reason, dependency-actor-word, dependency-choice-is-a-decision, dependency-realizes-actor, derive-justification, design-reference, earned-entry-evidence, effect-value, empty-input-adds-nothing, engine-names-in-yaml, exits-on-rows, fable-decides-minds, file-shape, finding-names, five-effects, flexibility-needs-evidence, goal-realized-by-capability, goal-status-word, graph-rules-declared, guard-is-a-case, guide-kind, handler-performs-rows-without-effect, harm-names, heard-is-a-field, interface-allows, interface-area, interface-form, interface-includes, interface-kind, interface-layer, judged-as-new, kind-guidance, kind-likeness, language-agnostic, layer-direction, layer-placement-rule, lifecycle-grouping, list-attr-of, mainstream-field-names, mainstream-kind-names, missing-is-computed, never-written, new-decision-cites-what-it-changes, notes-hold-measurements, ogy-only-exceptions, ontology-by-reference, ontology-shipped-with-ogy, outside-contracts, own-part-contracts, pain-owes-a-follower, path-scheme, preventive-detection, principle-check-before-adding, principle-own-card, product-layer-name, proportion-home, proposal-history, proposal-sets, read-alike, reason-changed-is-work, reason-is-owed, reference-cases, repository-kinds, repository-names-its-ontology, rows-are-a-family, rule-constrains, rule-linked-by-follower, rule-proof-reach, rules-need-a-check, sets-and-parts, shipped-ontology-is-named-software, shows-unreserved, skill-is-an-interface, software-ontology-name, software-ontology-ships-with-ogy, software-workflow-start, stamping-across-languages, style-book-home, system-word, target-products, taskloop-fit-fixture, technical-refusal, term-names, trigger-computed, unserved-step-is-work, unused-is-work, view-contract, who-answered-computed, work-status-unserved, workflow-owes-capability, workflow-start-is-computed, zero-base-when
- decision / language (12): area-first-wording, area-word, audiences, because-term, glossary-is-in-the-ontology, glossary-per-layer, hat-and-lens, shared-entries-home, term-shape, term-sources, term-use-is-computed, terms-are-types
- decision / mcp (3): mcp-door-home, mcp-is-the-ogy-mcp-command, service-owner
- decision / packaging (3): ogy-holds-business-logic-only, one-package-now, technical-code-in-shelf
- decision / removal (2): remove-needs-a-reason, what-a-removal-records
- decision / review (18): agent-decides-these, ai-pick-on-business-questions, bulk-reply-levels, code-facts-are-read-by-area, decision-entity, hand-over-home, judgement-delegation, named-delegation, one-card-per-parent, one-decision-screen, options-say-what-they-change, question-waiting-line, review-delegation, review-round-says-once, signal-card-needs-its-own-yes, similar-decisions-strip, structural-delegation, why-own-letter
- decision / setup (2): init-adapts, init-hook-owner
- decision / storage (19): address-keeps-the-area, area-in-address, built-record-lives-under-built, code-constants, glossary-yaml-only, id-is-permanent, kb-is-docs-kb, layers-are-mandatory, move-keeps-history, moving-entries, no-axis-above-area, permanent-ids, questions-live-in-decisions, receipts-in-built, removed-id-is-recorded, removed-item-keeps-snapshot, removed-ledger-content, removed-ledger-store, rename-is-a-move
- decision / structure (1): slice-cut-is-measured
- decision / viewing (5): board-follows-agent-calls, board-follows-bands, frontend-vendored-libraries, staged-changes-home, view-state-store
- decision / work-flow (1): change-scatter
- decision / writes (14): agents-edit-only-through-ogy, agreement-lives-on-the-entry, answer-that-removes-used-entries, answered-sets-change-by-answer, capture-judgement, capture-judges-critically, edits-only-through-ogy, every-reply-is-a-message, no-restore-command, null-in-sets-is-no, null-means-no, one-write-path, removed-entry-is-restored-by-proposal, who-may-say-yes
- flow / capture (2): capture-entries, store-owner-words
- flow / checks (3): check, check-and-land, prove-built
- flow / inspection (2): inspect-kb, preview-requirement
- flow / mcp (1): call-a-tool
- flow / removal (1): remove-entry
- flow / review (2): hand-over, review-and-reply
- flow / setup (2): init-reads-its-files, init-repository
- flow / writes (1): write-under-the-lock
- parameter / evals (2): runs-per-arm, runs-per-arm-per-group
- parameter / mcp (1): exit-codes
- parameter / review (3): cards-per-page, cards-per-round, reply-items
- parameter / storage (3): history-limit, near-addresses, rounds-kept

### C1 entry-link and the option-world C4b (owner)

All 172 C1 sit under the options of eight unanswered decisions: guided-agent (not-now and sharpen null the pain agent-guesses-next-step), judged-as-new (no, principle, skill-only), change-scatter (relayed and task null the pains), decision-entity (remove nulls term/decision), actor-layers (by-field), zoom-bands, language-agnostic, one-check-workflow. If the owner chooses such an option, entries that cite what it nulls dangle. Repairing means writing, for each alternative, where each citing entry goes: the owner's design.

One case looks like a conversion error: `actor-layers` option `by-field` nulls the constitution principle `layers-split-business-from-technical`; v1 targeted the removed rule `actors-split-by-layer` (identity-map: removed), which has no v3 entry. Deferred beads: ogy-5soj8 (this case), ogy-286t5 (the class), ogy-tad58 (`ogy review` too slow to read the cards).

### C4c, C5a, C5c, C5d, C5f, C5g, C6b, C6c, C8a (owner)

139 items read "ask: what choice should govern ...". 66 decisions are one sentence with no alternatives (converted v1 rules); 27 flows have no start; 12 steps no performer or action; 10 calls no results; 10 terms no initial state; 11 parameters no consumer. Each needs a fact only the owner or the author of the code holds, so nothing was drafted. The check header counts 128 "to ask". `ogy review docs/kb` did not finish in 25 minutes on this base, so the cards were not read; the coordinator should run it and see what an owner meets.
