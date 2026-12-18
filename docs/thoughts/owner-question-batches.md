# Owner question batches, 2026-12-18

Read-only prep for the owner's answering sessions. Nothing here is written to `docs/kb` and nothing is answered for the owner; a recommendation is the agent's reading, the owner decides. Source: `just ogy review docs/kb` (382 cards, all decisions: 316 with the AI's pick, 66 with no option) and `just ogy check docs/kb` (139 `responsible: owner` holes: C8a 66, C5a 27, C5c 12, C5d 10, C5g 10, C6b 11, C5f 2, C6c 1). Left out as ruled elsewhere: `fix-the-class`, `one-owner-per-fact`, `earned-on-a-real-case`, `intuitive-for-ai`, `technology-agnostic`, `layers-split-business-from-technical`, `deterministic-first`, `words-from-known-tools`, `actor-layers` and the seven other decisions whose options null an entry (`guided-agent`, `judged-as-new`, `change-scatter`, `decision-entity`, `zoom-bands`, `language-agnostic`, `one-check-workflow`). That leaves 366 of the 382 cards.

## The finding that shapes every batch

v1 held the owner's answers; the conversion could not carry them into v3 (`evals/convert/own-kb/answers.md`: 179 emitted, the rest listed because the question, option or proposal was edited after the answer, the decision was moved, or it was created in the answer's commit). I read each decision's v1 answers from the base before the switch (`git show 971cc26c^:docs/kb/<path>`, mapped by `evals/convert/own-kb/identity-map.md`) and compared the last v1 answer with the v3 proposal:

| of the 366 cards | count | meaning |
|---|---|---|
| v1 owner answer equals the v3 proposal | 238 | a re-confirm; the evidence is the owner's own v1 answer, dated |
| v1 owner answer differs from the v3 proposal | 36 | a real choice; the v1 option still exists on each card (checked) |
| no v1 answer | 32 | new questions |
| no option at all (v1 rules) | 60 | 41 had a v1 `agreed` (owner's yes to the sentence), 18 had none, 1 is a principle |

So most of the owner's time is confirming what they already said. A `*` after an id marks a v1 answer worded as a hedge or a bulk yes ("All a", "Ok to Fable's pick", "Yes to all of round 2"): confirm those with the card in front of the owner, not by trust. Minutes are my estimate, not measured. Order is holes cleared (or cards answered) per owner minute.

## Batch 1. Same sentences, still yours? (60 option-less rules)

- Cards: the 60 `C8a` decisions (not in the excluded list). 41 with a v1 `agreed`: agent-hooks-print-what-is-owed, ogy-has-no-plugin-system, intro-prints-an-area, output-is-condensed-for-agents, agent-inspection-parity, inspection-preserves-declarations, recheck-in-the-tracker, reverse-links-by-field-word, sync-logs-its-changes, task-follows-its-work, task-is-labelled, task-label-is-a-value, task-text-carries-the-work, tracker-task-identity, tracker-written-from-main, mcp-is-the-ogy-mcp-command, as-today-names-what-holds, changed-decision-says-so, claim-names-what-was-shown, constitution-fits-its-budget, dates-and-round-ids-in-text, new-decision-cites-what-it-changes, notes-hold-measurements, repository-names-its-ontology, shipped-ontology-is-named-software, software-ontology-ships-with-ogy, ogy-holds-business-logic-only, bulk-reply-levels, signal-card-needs-its-own-yes, built-record-lives-under-built, id-is-permanent, removed-id-is-recorded, removed-item-keeps-snapshot, board-follows-bands, context-composition, ontology-derived-detail, projection-contract, typed-reasons, answered-sets-change-by-answer, capture-judges-critically, null-in-sets-is-no. 18 with none: no-stored-words, area-named-like-the-product-is-an-error, answer-and-reply-are-public, show-area-is-a-map, term-use-is-computed, init-and-mcp-are-no-tools, workflow-start-is-computed, address-keeps-the-area, kb-is-docs-kb, layers-are-mandatory, move-keeps-history, rename-is-a-move, slice-cut-is-measured, one-mention-path, agents-edit-only-through-ogy, agreement-lives-on-the-entry, removed-entry-is-restored-by-proposal, write-is-put-back-on-a-new-error. Plus `storage-is-a-projection` (principle, see Batch 15).
- Question: do you still stand by this sentence as written?
- Options to offer (one agent write first, as a proposal): keep as written; drop (a `null` option, "not now" kept as an option per AGENTS.md).
- Recommend, 41 agreed ones: keep. Reason: you agreed each in v1 (dates 2026-11-17 to 2026-12-10, stored in the v1 `agreed` field with your words); v1 `agreed` is the one thing the conversion left awaiting phase 4b (`loss-report.md`, "awaiting phase 4b", 186 agreed).
- Recommend, 18 never agreed: ask one by one, keep when a test or code backs it, because there the v1 text is the only evidence. Backed by a proof or code cite in v1: area-named-like-the-product-is-an-error, answer-and-reply-are-public, term-use-is-computed, init-and-mcp-are-no-tools, workflow-start-is-computed, kb-is-docs-kb, layers-are-mandatory, move-keeps-history, rename-is-a-move, one-mention-path, agents-edit-only-through-ogy (src `init.py#_deny`), agreement-lives-on-the-entry, write-is-put-back-on-a-new-error, no-stored-words. No recommendation, nothing backs them beyond the sentence: address-keeps-the-area, show-area-is-a-map, slice-cut-is-measured, removed-entry-is-restored-by-proposal (the owner must say whether it still wants it).
- Unlocks: 60 C8a holes, the largest block of owner holes; also `removed-entry-is-restored-by-proposal` and `no-restore-command` (Batch 6) say the same thing twice, answer them together.
- Est. 10 minutes: three yeses plus 18 short ones.

## Batch 2. Who starts each flow? (27 flows, C5a FLOW_START)

- Cards: answer-under-delegation, apply-a-reply, ask-the-owner, check-a-land, check-the-kb, doctor, eval-suite, init-reads-its-files, inspect, list-dropped, name-the-next-step, one-process-serves-all, page-captured-facts, remove-with-reason, see-the-product-map, see-what-limits-the-product, set-up-a-repository, show-rival-answers, store-words, test-run-writes-built, tools-over-mcp, walk-the-product, work-as-tracker-items, write-entries, write-under-the-lock, plus the unreachable steps `init-reads-its-files#read`, `write-under-the-lock#lock`.
- Question: which actor, event or caller starts this flow? The actors that exist: owner, agent, committer, mcp-client, git, claude-code, uv.
- Options: an actor (start kind `start`/`interaction`); a schedule or event; "called by another flow" (internal).
- Recommend, from the flow's own sentence (`docs/kb/entries/flow/<id>.yml`): agent starts answer-under-delegation, check-the-kb, inspect, remove-with-reason, store-words, write-entries, name-the-next-step and show-rival-answers (the last two as an event after a put: "After every put", "When a goal or decision cites a pain"); owner starts apply-a-reply, ask-the-owner, list-dropped, page-captured-facts, see-the-product-map, walk-the-product, set-up-a-repository ("A person sets a repository up"), doctor; mcp-client starts tools-over-mcp; the agent starts check-a-land (nothing in its sentence names who; `check-and-land` says the agent runs `--landing` before a land). Called from another flow, not started: init-reads-its-files (by `init-repository`), write-under-the-lock (by `write-entries`). Reason: the same flow's `says` names who acts; no principle needed.
- No recommendation, owner supplies the fact: who runs eval-suite (no developer actor exists), test-run-writes-built (the test runner is not an actor), work-as-tracker-items (`just tasks`), see-what-limits-the-product, one-process-serves-all (agent over stdio or a person in a terminal: two starters, which one is the entry?). Each needs: is there an actor for the person who builds ogy, or is it the owner?
- Unlocks: up to 27 C5a plus 2 STEP_REACHABILITY holes.
- Est. 6 minutes.

## Batch 3. Parameter consumers and state moves (22 small facts)

- Cards: C6b parameters cards-per-page, cards-per-round, history-limit, near-addresses, reply-items, rounds-kept, runs-per-arm, runs-per-arm-per-group, service-idle-stop, exit-codes (held by option `mcp-door-home/remove`), zoom-band (held by option `band-thresholds/code-only`); C5g terms `term/decision`, `term/entry`; the review-round fact `everything` (C6c).
- Question: which flow or decision reads this value, and which outcome moves this state?
- Recommend, consumers: cards-per-round and rounds-kept to ask-the-owner; cards-per-page to page-captured-facts; reply-items to apply-a-reply; runs-per-arm and runs-per-arm-per-group to eval-suite (its `says` names both); service-idle-stop to one-process-serves-all; exit-codes to call-a-tool (the parameter text is about MCP codes); zoom-band to `band-thresholds`. Reason: each parameter's `says` and the flow's `says` name the same thing. No recommendation: history-limit and near-addresses (no flow in the base reads `ogy history` or a miss suggestion; owner must name the flow or approve a new one).
- Recommend, states: initial state of decision is question-waiting, of entry is nobody-agreed; apply-a-reply moves nobody-agreed to decided-by-you and a decided-by-you entry to changed-since-agreed on a put that edits the sentence; store-owner-words moves question-waiting to answered; review-round `everything` is written by ask-the-owner (`review --all`). Reason: each state's own `says` ("The owner agreed to the sentence now on the entry", "The owner ... chose an option"). Confirm the entry-changed move: no flow names it today.
- Unlocks: 11 C6b, 10 C5g, 1 C6c.
- Est. 4 minutes.

## Batch 4. May an agent decide for you? (delegation grants, 11 + 1)

- Cards: fable-decides-citations, fable-decides-minds, judgement-delegation, language-rule-triage-delegation, named-delegation*, review-delegation, rule-triage-delegation, structural-delegation, v3-cheap-detail-grant, v3-convert-agent-changes, v3-owner-inputs-delegation, agent-decides-these.
- Question: for each, does the owner decide, or does the agent or Fable decide with a recorded delegation and a veto?
- Recommend: the proposed pick on each card, which equals your v1 answer on all 11. Reason: AGENTS.md allows an answer under a grant only with `--delegated <event>` and the read-back lists it, so a yes here costs nothing in veto. `agent-decides-these` has no v1 answer; its pick keeps your veto and records the delegation, which fits the AGENTS.md rule.
- Unlocks: 12 cards; a grant also lets the agent answer related cards under `--delegated`, listed in the read-back for your veto, if you want that for later batches.
- Est. 4 minutes. Worth answering before Batches 5 to 12, since it says how much you want to read yourself.

## Batch 5. Re-confirm: command line, MCP, storage, checks (31 cards)

- Cards: answer-that-builds-nothing, area-in-address, area-intro, area-map, board-replaces-list, check-every-commit*, glossary-keeps-only-distinctions, inbox-empties, lists-copied-from-shipped-files, mcp-door-home, mcp-is-a-subcommand, mcp-starts-the-board, message-and-answer-are-public, moved-citation-found, no-axis-above-area, no-plugin-system, no-views, permanent-ids, pre-commit-realizes, product-map-command, receipts-in-built, removed-ledger-content, removed-ledger-store, reply-names-a-card, review-all-fills-the-round, service-owner, technical-code-in-shelf, view-topology, where-a-code-answer-lands, work-by-cause, work-to-tracker
- Question: do you confirm your v1 answer, which equals the AI's pick?
- Recommend: yes to all, one yes per batch with the starred card read first. Reason: your v1 answer is the same option on each (dates 2026-11-17 to 2026-12-14); the v3 pick adds nothing new.
- Unlocks: 31 waiting cards; `service-owner` and `mcp-starts-the-board` hold parameter `service-idle-stop`, so its C4b clears with them.
- Est. 6 minutes.

## Batch 6. Re-confirm: writing, reviewing and capturing (52 cards)

- Cards: answer-agrees-shown*, answer-that-removes-used-entries*, ask-an-answered-decision-again, capture-judgement, card-prints-delegates, card-says-what-it-rests-on, challenged-ground-asked-first, code-is-an-entry, confirm-hedged-answers, every-reply-is-a-message, goal-reason-in-option, hand-off-carries-sources, hand-over-home, init-adapts, init-hook-owner, live-answer-is-in-force, named-entries-are-links, new-field-declared-and-linted, no-n-keeps-the-sentence-built, no-quote-marks, no-restore-command, null-means-no, one-card-per-parent, one-write-path, option-effects-declared, option-names-no-sibling, options-set-different-values, owner-words-cite-a-record, owner-words-logged-first, pain-kind, prevention-built-first, principle-own-card, proposal-history, proposal-is-written, put-tries-changed-options, re-ask-card-names-its-cause, re-ask-card-shows-drops, re-ask-cites-a-later-answer, re-ask-conditions, recommendation-judges-the-end-state, related-cards-side-by-side, removal-cost-on-card, removal-waits-for-the-answer, rule-decision-runs-its-check, second-model-reads, set-edited-with-no-answer, set-frozen-while-fixed, starter-card-reason, what-a-removal-records, who-answered-computed*, who-may-say-yes, why-own-letter
- Question and recommendation: as Batch 5. Reason: the same evidence; dates 2026-11-17 to 2026-12-10.
- Care: `confirm-hedged-answers` is the card that asks whether the 13 hedged answers stand; its pick is `hedges-stand`; answer it before the starred ones (answer-agrees-shown, answer-that-removes-used-entries, who-answered-computed).
- Unlocks: 52 waiting cards, plus the C4b chains that end at these decisions.
- Est. 8 minutes.

## Batch 7. Re-confirm: kinds for flows, interfaces and attributes (36 cards)

- Cards: a-layer-commits-alone, actor-program, archive-instead-of-remove, attribute-of-actor, attribute-types, command-inputs-are-accepted, create-on-a-lifecycle, create-writes-attributes, dependency-realizes-actor, effect-do-words, exits-on-rows*, file-shape, five-effects*, guard-is-a-case*, infrastructure-view, input-carries-fact, inputs-that-are-no-fact, interface-allows, interface-form, interface-includes, interface-kind, interface-layer, interface-shows-accepts, layer-direction, layer-placement-rule, never-written, program-actor-direction, rows-are-a-family*, shows-unreserved, skill-is-an-interface*, software-workflow-start*, system-word, trigger-computed, unserved-step-is-work, unused-actor-entity-handler, work-status-unserved
- Question and recommendation: as Batch 5. Reason: the same evidence; dates 2026-11-17 to 2026-12-16.
- Care: `actor-program` and `program-actor-direction` sit next to the ruled-out `actor-layers`; answer them after that lane lands, or the coordinator may take them together. `a-layer-commits-alone` is cited by `actor-layers`'s option and may need the same wait.
- Unlocks: 36 waiting cards; `software-workflow-start` and `trigger-computed` are what Batch 2's start entries rest on.
- Est. 7 minutes.

## Batch 8. Re-confirm: reasons, rules, naming, ontology shape (49 cards)

- Cards: because-narrowed, checks-fault-landing-work, code-citation-pattern, context-form, decision-names-its-reasons, decision-reads-plain, delivery-record, derive-justification, done-is-rolled-up, duplicate-decisions, earned-entry-evidence, engine-names-in-yaml*, finding-names, flexibility-needs-evidence, heard-is-a-field, instructions-one-home, kind-guidance, kind-likeness, kind-line-names-its-option, kind-reasons, mainstream-field-names, mainstream-kind-names, new-decision-meets-its-neighbours, note-facts-and-record-facts, ogy-only-exceptions, one-word-each, one-word-each-terms, ontology-by-reference, ontology-shipped-with-ogy, pain-owes-rival-answers, path-scheme, planning-choice-shows, product-layer-name, readiness-computed, reason-is-owed*, repository-kinds, rule-constrains, rules-need-a-check, software-ontology-name, split-the-ontology-area, status-quo-names-what-holds, style-book-home, sweep-findings-rewritten, taskloop-fit-fixture, view-contract, what-a-new-kb-starts-with, withdraw-keeps-empty-mapping, word-senses, wording-standard
- Question and recommendation: as Batch 5. Reason: the same evidence; dates 2026-11-17 to 2026-12-16.
- Care: `ogy-only-exceptions`, `flexibility-needs-evidence`, `wording-standard` read like principles; the constitution may only grow by replacing or sharpening a named principle (AGENTS.md), so ask the owner for those three whether each adds, replaces or sharpens.
- Unlocks: those cards.
- Est. 8 minutes.

## Batch 9. Re-confirm: board, views, tracker sync (40 cards)

- Cards: answer-drawer, arrows-attach-to-parts, band-thresholds, board-at-zero, board-is-product*, board-read-model-home, capture-before-why, card-area, card-keeps-one-rectangle, click-is-an-answer, contextual-view-structure, decision-statement, derived-relations-declared, design-waits-in-do-now, detail-sentence, do-now, every-band-shows-names, frontend-vendored-libraries, hover-lights-click-dims, human-decision-mode, inspect-without-workflow, inspection-outcome*, inspection-steps-are-modelled, map-layers, next-step-after-entry, pain-with-goal, reason-of-a-product-entry, relayed-reason-wait, relayed-why, staged-changes-home, starter-card*, task-identity, task-labelled, text-rows-grouped, text-scales-inside-a-band, view-command-contract, view-delivery, view-state-store, viewer-is-an-interface, why-chain-on-board*
- Question and recommendation: as Batch 5. Reason: the same evidence; dates 2026-11-19 to 2026-12-08.
- Unlocks: 40 waiting cards, and the C4b chains that end at `view-command-contract` (3) and `why-chain-on-board` (3), and at `band-thresholds` for the four band parameters (`kb-hole-repair.md`).
- Est. 7 minutes.

## Batch 10. Re-confirm: the v3 switch (12 cards)

- Cards: v3-convert-review-grain, v3-entry-envelope, v3-history-layout, v3-ontology-area-id, v3-parameter-line*, v3-proposed-sections, v3-ready-unbuilt-checks, v3-repeat-safety, v3-reservation-evidence, v3-retire-sync-board, v3-starter-card, v3-working-copy-accounts
- Question and recommendation: as Batch 5; your v1 answers are dated 2026-12-14 to 2026-12-16. Reason: the same evidence. `v3-layers-principle` is left out: it rewords the principle of the ruled-out layers lane (pick `reword`, your v1 answer equals it).
- Care: the bead memory `ogy-ai-factory-waits-v3` says the switch is revised by `v3-switch-slices` (start-after-answer), the v1 answer, not the proposal `narrow`: see Batch 11.
- Est. 2 minutes.

## Batch 11. Your v1 answer is not the AI's pick (36 cards)

- Question: keep your v1 answer, or take the new pick? The v1 option still exists on every card.
- Recommend, 15 cards where your v1 answer was the `no-rule` option ("same answer, kept without its rule", 2026-12-09): area-entry, area-word, constitution-home, glossary-is-in-the-ontology, glossary-per-layer, glossary-yaml-only, graph-rules-declared, guide-kind, list-attr-of, one-package-now, questions-live-in-decisions, rule-linked-by-follower, smaller-next-step, term-shape, terms-are-types . Take `no-rule`. Reason: it is your own v1 answer; the AI's pick is the same answer with a rule attached, and the rule is exactly what you removed.
- Recommend, 21 others, take your v1 answer (v1 option, date, your words in short): agent-view-projection (no, 11-22: no separate view data for the agent); answered-uncited-is-work (computed, 11-28: A on all thirteen); audiences (not-now, 11-28: no new audience actors); board-answers-in-v1 (with-answers, 11-22: answers in a web page, not commands); citations-outside-python (entry-or-declared-file, 12-01); code-constants (knobs-only, 11-19: the three trims); code-facts-are-read-by-area (review-by-area, 11-18); map-modes (walk, 11-21: history replay deferred); moving-entries (move-by-kind-and-id, 11-19); product-map (pages, 11-22: pages to dive through, not a free canvas); reference-cases (start-small, 11-24: task loop and a pet shop); review-round-says-once (fold, 11-19); shared-entries-home (kind-guidance-owns, 11-28); slice-word (use-area, 12-10: one word, area); technical-refusal (software-home, 11-20); v3-answer-speaker (explicit-owner, 12-15); v3-convert-v1-answers (fable-reviews, 12-15); v3-switch-slices (start-after-answer, 12-15); vertical-slices (adopt, 12-05); view-hint-fields (viewer-only-for-now, 11-22); zero-base-when (trial-then-monthly, 11-24).
- Mark: for these 21 the AI re-asked deliberately in v3, often after a later decision changed the context, so the owner must say if the later context changes the v1 answer; nothing in the base says it did. Three look later-answered: `slice-word` and `vertical-slices` (2026-12-05 to 12-10) interact with the ruled-out `change-scatter`, and `v3-switch-slices` is the 12-15 answer the bead memory already follows.
- Unlocks: 36 cards.
- Est. 8 minutes (reading each).

## Batch 12. New questions, no v1 answer (32 cards)

Each card has an AI pick; the reason is the pick's own `why`.

- Language and the screen: agent-decides-these, ai-pick-on-business-questions (hide for business: the pick would anchor the owner's judgement), area-first-wording (area first: "The owner's topic is the area"), one-decision-screen, similar-decisions-strip (rename: overlap is for the program to compute once), board-for-laptop (laptop board, phone answers), decisions-off-the-canvas (mark on target: a decision is not a part of the product). Recommend: take each pick; each card's reason is the pick's own `why`.
- Rules and checks: avoided-word-named-in-decisions, old-names-hang-on-a-term (drop), find-reads-avoid, glossary-agreed-by-page, no-why-command ("No real use has asked for it yet"), options-say-what-they-change, remove-needs-a-reason, proposed-word-blocks-its-change, moved-proof-found, edits-only-through-ogy, term-sources (computed: "stored sources are a second copy of that fact"). Recommend: take the pick; the reason is the pick's own `why` (quoted above where short).
- Structure and kinds: clean-architecture (evaluate first: "Adopting without evidence repeats the mistake made with the code folders"), library-is-a-target-product (not-now), command-words-home, dependency-declared-name, exposure-on-a-generic-interface, form-variation-how-written, new-form-owes-written-interfaces, product-area-cut, software-area-name-held, shared-files-merge-apart, slice-cut-proof, slice-ids-renamed, slice-owns-its-interfaces, surface-shares-changes-or-all (not-now). Recommend: take the pick for all but the four `slice-*` and `surface-shares-changes-or-all`, which depend on the ruled-out `change-scatter` (Batch 13).
- Unlocks: 32 cards. Est. 9 minutes.

## Batch 13. The slice decisions (3 + 4, wait for `change-scatter`)

- Cards: slice-border-held, slice-folder-holds, slice-is-an-area (v1 answers match, 2026-12-08), plus from Batch 11 and 12: slice-word, vertical-slices, slice-cut-proof, slice-ids-renamed, slice-owns-its-interfaces, surface-shares-changes-or-all, shared-files-merge-apart.
- Question: is ogy cut into one folder per area (slices), and how is it held?
- Recommend: hold this batch until the coordinator rules on `change-scatter`; its `task` and `relayed` options null the pains these cards cite (check header: C1 on `slice-cut-proof`, `vertical-slices`, `slice-border-held`, `slice-folder-holds`, `slice-owns-its-interfaces`, `product-area-cut`). Answering first risks answering into a base that changes.
- Unlocks: 10 cards and the C1 repair of change-scatter.

## Batch 14. Performers and failure handling of "ogy does" steps (22 holes, no recommendation yet)

- Cards C5c (12): call-a-tool#run, capture-entries#check, check#judge, check-and-land#judge, init-reads-its-files#read, init-repository#write, init-repository#report, pre-commit-check#check, remove-entry#check, review-and-reply#apply, store-owner-words#keep, write-under-the-lock#lock; C5d (10) and C5f (2) on check-and-land#judge and pre-commit-check#check.
- Question 1: every one of these steps is "ogy does X" and has `who: unknown`; the check wants a performer. What is the performer of a step ogy itself performs?
- Options: a new actor for ogy (nature program); the step is folded into the calling step's outcome so only outside actors perform steps; mode `automatic` accepted without an actor (needs a check change, not an owner answer).
- No recommendation. The facts needed: the actor term says "who uses or operates the product ... never a dependency", and `actor-layers` (another lane) is deciding whether all actors sit outside the product. This question is that one's sibling; answer after it.
- Question 2 (C5d/C5f): for flow `check`'s results (findings, otherwise), failure and caller silence in check-and-land and pre-commit-check, what happens next, and how long may the caller stay silent? Evidence: pre-commit-check says "Every commit is made only when ogy check passes", so findings means the commit is refused; check-and-land has `blocked`. Owner must supply: a silence duration (or "none: the hook waits") and the handling of a crashed check.
- Unlocks: up to 22 holes; the 4 C5d/C5f on one-check-workflow's `keep` option move with that ruled-out decision.

## Batch 15. Constitution words (4 cards, ask one at a time)

- Cards: error-first (add, worded wide), made-for-minds, rigid-where-checked (how-only-not-seeded), storage-is-a-projection (no options).
- Question: does each become a principle, and which existing principle does it replace or sharpen? AGENTS.md: the constitution never only grows.
- Recommend: error-first, made-for-minds, rigid-where-checked: confirm your v1 answers (2026-11-29 to 2026-12-03, equal to the pick; each answer is in v1 `answers`). storage-is-a-projection: no recommendation: the card has no option; owner supplies whether it is a principle or a rule.
- Unlocks: several entries cite these in `because` (`kb-hole-repair.md`: error-first, rigid-where-checked), so a yes roots those chains.

## What this leaves

After batches 1 to 12 (about 80 minutes by my estimate) 299 of the 366 cards are answered; Batches 13 to 15 and the lanes ruled elsewhere hold the rest. C4a (304, "no traceable reason") is not touched by any answer here: `kb-hole-repair.md` says a reason is the owner's, so the owner supplies the pain or principle per entry; that is a separate question.

## Evidence limits

- A v1 answer is "your yes in the old tool", read from the v1 base; v3 will not carry it without a card that showed you the question, so each re-confirm is still a v3 answer you give.
- 18 cards where the v1 answer equals the pick carry a hedge; they are starred, never skipped. Some options null entries (the review lists them: task-labelled, slice-cut-proof, service-owner, mcp-door-home, band-thresholds and others), so an answer there can add C1 holes the way the eight excluded decisions do.
- Holes cleared are counted from the check header, not simulated; answering can add findings elsewhere.
- Eval: untested (a prep doc; no ontology, skill or checker change).
