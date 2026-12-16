# Phase 4 rehearsal: ogy's own `docs/kb` converted to v3, nothing switched

Status: **rehearsal report** (2026-12-15, converter on main `71f2ccd2`; ogy-h4zr, ogy-f52eu). **Untested as an agent eval**: a deterministic run, counts only.
`docs/kb` was read, never written. The v3 base lives in a scratch git folder and is not committed; the evidence that is committed is
`evals/convert/own-kb/` (regenerated here: 657 entries, 2304 loss rows). The phase 4 plan is the [roadmap](roadmap.md) "Phase 4"; the owner
questions O2 to O7 are there, not repeated here.

## What was run

| Step | Result |
|---|---|
| `python -m ogy.convert docs/kb --check --out evals/convert/own-kb` | 14 s; 657 v3 entries, 0 invalid, 77 events with retained content, 41 rule/decision pairs merged, 14 id clashes refused (30 entries) |
| the same entries, events and content put into an empty scratch git base with `save_batch` | 96 s; saved (`can_save` true); 840 files |
| `ogy3 check` on that saved base | 12 s; exit 0; 1018 findings, all *holes* (work), none a shape error |

The counts below come from the real `ogy3 check` on the saved base; the converter's in-memory `--check` gives the same 1018 (so
ogy-6xiz did not bite: no entry was excluded). `check` exits 0 with holes; computed work: hole 940, to ask 117, waiting 444 (counts overlap).

## (a) The loss report

Full tables: [loss-report](../../evals/convert/own-kb/loss-report.md), [loss-detail](../../evals/convert/own-kb/loss-detail.md),
[identity-map](../../evals/convert/own-kb/identity-map.md). In numbers: 2304 loss rows, 1863 reviewed readings, 147 built files
(299 lines) not carried, 0 unaccounted values, 0 unread inputs. Identity rows: converted 2103, merged 125, removed 93, refused 48,
lost 44, folded 4. Fields: 1930 converted, 1111 lost, 347 partial, 145 refused, **595 awaiting 4b** (the answers).
**No owner answer is converted today**: 419 answers fields, 176 agreed fields, 916 nested agreements and 843 `decided_of` fingerprints wait (ogy-f52eu).

## (b) Answered v1 decisions whose meaning changed

429 v1 decisions carry an answer. **159** changed meaning in v3 (a decision counts once per class; 270 carry over with only the cosmetic cuts every decision gets: `title`, `context`, `proposal.at`).
Only these go to Fable for the delegated re-review (O2); the grouping is per v1 area (v3 has no layers; O3's grain is row and area, and
the row is the class below); O4 is already applied (owner's answer effective).

- **A** not converted: the id clashes with another entry (10 decisions, 3 in `product/inspection`, 7 in `software/ontology`); the answer has no home.
- **B** the effective answer's option effect lost: the owner's last answer chose an option whose `sets`, `keeps` or `delegates` has no v3 home (116; mostly rule patches with no v3 field), so the answer no longer does what it did.
- **C** an agent answered after the owner and chose differently (16, `actor-layers` among them: the control case): the owner's answer converts as effective, the agent's becomes a pending proposal (O4).
- **D** a `because` link lost (48): the reason points at something that did not convert.
- **E** the decision absorbed its rule of the same id (36): its sentence now carries the rule.

| v1 area (layer/area) | changed | A | B | C | D | E |
|---|---:|---:|---:|---:|---:|---:|
| software/ontology | 52 | 7 | 29 | 8 | 18 | 5 |
| product/review | 21 |  | 21 |  | 4 | 9 |
| software/writes | 16 |  | 13 |  | 8 | 10 |
| product/inspection | 15 | 3 | 6 |  | 7 |  |
| software/cli | 12 |  | 8 |  | 5 | 1 |
| product/capture | 10 |  | 9 |  | 1 | 5 |
| product/language | 10 |  | 9 | 5 | 1 |  |
| software/checks | 6 |  | 5 |  | 2 | 4 |
| software/storage | 4 |  | 3 | 2 | 1 |  |
| product/mcp | 2 |  | 2 |  |  |  |
| product/removal | 2 |  | 2 |  |  | 1 |
| software/setup | 2 |  | 2 |  |  | 1 |
| software/structure | 2 |  | 2 |  |  |  |
| product/ontology | 1 |  | 1 |  |  |  |
| product/work-flow | 1 |  | 1 |  | 1 |  |
| software/mcp | 1 |  | 1 |  |  |  |
| software/packaging | 1 |  | 1 | 1 |  |  |
| software/viewing | 1 |  | 1 |  |  |  |
| **all** | **159** | 10 | 116 | 16 | 48 | 36 |

The list (159 decisions, class letters) is the appendix.

## (c) What blocks a clean v3 check

Findings by root cause (agent: 889, owner: 129; each bead has acceptance criteria and `discovered-from` ogy-h4zr):

| Root cause | Findings | Who | Bead |
|---|---:|---|---|
| `area/ontology` refused (clash with the term `ontology`) and no `area/constitution` written | C1 210 (203 + 7) | agent, owner for the clash | ogy-ryebb |
| Decisions carry no `because` (all 349 have none at all; v1 never held one) | C4a 349, C4b 191 | agent | ogy-1dtfy |
| Option-set `because` links to entries the base lacks (guided-agent 48, judged-as-new 39, change-scatter 35, actor-layers 5, zoom-bands 3 …) | C1 137 | agent | ogy-bu2g0 |
| Decisions with no options (59 rules read as decisions, 7 more) | C8a 66 | owner | ogy-8ez34 |
| Flows: 25 with no start, 12 steps without action, 2 unreachable, call handling and timing of check-and-land and pre-commit-check | C5a 27, C5c 12, C5d 10 | owner | ogy-bxr60 |
| 11 parameters without a consumer, 2 terms without data reason, 1 pain without response | C6b 11, C4c 2, C7a 1 | owner / agent | ogy-tq57y |
| the answers are not issued as a v3 review (phase 4b write path) | not a finding | the 4b code | ogy-f52eu |
| the base is written by hand-rolled `save_batch`, not by the converter | not a finding | the 4b code | ogy-2n7dd |

None is a crash, a refused write or a lost entry. Everything is a hole the v3 check names as work.

## What the owner does, in the fewest steps

1. **One delegation card (v3 `ogy review`)**: a bounded grant (slice 26, #126) for Fable to re-review the 159 changed-meaning
   answers on the owner's behalf. The card needs the `ontology` area to exist first (ogy-ryebb): a grant binds an area, and
   188 of the 429 answered decisions (52 of the changed ones) sit there. I did not run slice 26, so I cannot confirm the grant refuses an area with no entry; check before the card.
2. **One sitting for the changed-meaning batch**: the 159 decisions in the 18 areas of the table (the three largest hold 89: `software/ontology`, `product/review`, `software/writes`), after Fable has passed them.
   Class A waits on the id-clash decision (`software/ontology/decision/v3-convert-id-clash-kinds`, proposed; README owner questions 1 and 2) and class C is a yes or no to the agent's pending proposal (O4 is answered: owner-wins).
3. **Not a card, but needed first**: the clash rule (proposed, unanswered). O5 is answered (reword) and the areas are renamed `kind-model` and `principles` (`v3-ontology-area-id`); the converter cannot issue the review until ogy-f52eu is built.

Assumption to confirm: the 270 unchanged answers are carried by the same delegation (Fable's one card); if each needs the owner's own yes, that is a third batch.

## Appendix: the changed-meaning decisions

- `product/capture/decision/agent-hooks`: B
- `product/capture/decision/capabilities-realize-goals`: B
- `product/capture/decision/hand-off-carries-sources`: B, E
- `product/capture/decision/live-answer-is-in-force`: B, E
- `product/capture/decision/no-quote-marks`: B, E
- `product/capture/decision/owner-words-logged-first`: B, E
- `product/capture/decision/plan-reads-per-session`: B
- `product/capture/decision/prevention-built-first`: B, E
- `product/capture/decision/put-dry-run`: B
- `product/capture/decision/write-plan`: D
- `product/inspection/decision/decision-statement`: D
- `product/inspection/decision/guided-agent`: B
- `product/inspection/decision/inspection-outcome`: B
- `product/inspection/decision/next-step-after-entry`: B
- `product/inspection/decision/overlap-read`: A
- `product/inspection/decision/preview-a-new-requirement`: A
- `product/inspection/decision/stage-views`: A
- `product/inspection/decision/sync-log`: D
- `product/inspection/decision/task-and-work-disagree`: D
- `product/inspection/decision/task-body`: D
- `product/inspection/decision/task-identity`: D
- `product/inspection/decision/task-labelled`: B, D
- `product/inspection/decision/tracker-written-from`: D
- `product/inspection/decision/view-delivery`: B
- `product/inspection/decision/zoom-bands`: B
- `product/language/decision/area-word`: B, C
- `product/language/decision/audiences`: B
- `product/language/decision/avoid-is-a-phrase`: D
- `product/language/decision/card-senses`: B
- `product/language/decision/glossary-is-in-the-ontology`: B, C
- `product/language/decision/glossary-per-layer`: B, C
- `product/language/decision/hat-and-lens`: B
- `product/language/decision/shared-entries-home`: B
- `product/language/decision/term-shape`: B, C
- `product/language/decision/terms-are-types`: B, C
- `product/mcp/decision/mcp-door-home`: B
- `product/mcp/decision/mcp-starts-the-board`: B
- `product/ontology/decision/target-products`: B
- `product/removal/decision/removal-end-line`: B
- `product/removal/decision/remove-needs-a-reason`: B, E
- `product/review/decision/a-reading-needs-its-own-yes`: B
- `product/review/decision/bulk-reply-one-table`: B
- `product/review/decision/card-prints-delegates`: B, D, E
- `product/review/decision/card-says-what-it-rests-on`: B
- `product/review/decision/code-facts-are-read-by-area`: B, E
- `product/review/decision/decision-entity`: B
- `product/review/decision/hand-over-home`: B
- `product/review/decision/judgement-delegation`: B
- `product/review/decision/language-rule-triage-delegation`: B
- `product/review/decision/no-n-keeps-the-sentence-built`: B, E
- `product/review/decision/one-card-per-parent`: B, E
- `product/review/decision/question-waiting-line`: B
- `product/review/decision/re-ask-card-names-its-cause`: B, D, E
- `product/review/decision/re-ask-card-shows-drops`: B, D, E
- `product/review/decision/related-cards-side-by-side`: B, D, E
- `product/review/decision/review-delegation`: B
- `product/review/decision/review-round-says-once`: B
- `product/review/decision/second-model-reads`: B, E
- `product/review/decision/set-frozen-while-fixed`: B, E
- `product/review/decision/signal-cards-asked-alone`: B
- `product/review/decision/structural-delegation`: B
- `product/work-flow/decision/change-scatter`: B, D
- `software/checks/decision/glossary-agreed-by-page`: B, E
- `software/checks/decision/glossary-keeps-only-distinctions`: B
- `software/checks/decision/moved-citation-found`: B, D, E
- `software/checks/decision/old-names-hang-on-a-term`: B, E
- `software/checks/decision/outdated-decided`: D
- `software/checks/decision/proposed-word-blocks-its-change`: B, E
- `software/cli/decision/answer-that-builds-nothing`: D
- `software/cli/decision/answered-uncited-is-work`: B, D
- `software/cli/decision/citations-outside-python`: D
- `software/cli/decision/decision-items-close`: B
- `software/cli/decision/fable-decides-citations`: B
- `software/cli/decision/no-views`: B
- `software/cli/decision/no-why-command`: B, E
- `software/cli/decision/output-for-agent-readers`: B
- `software/cli/decision/product-map-command`: B
- `software/cli/decision/proposal-sets-nothing`: D
- `software/cli/decision/where-a-code-answer-lands`: D
- `software/cli/decision/work-to-tracker`: B
- `software/mcp/decision/init-over-mcp`: B
- `software/ontology/decision/actor-layers`: B, C
- `software/ontology/decision/actor-program`: B, E
- `software/ontology/decision/agents-text-from-kinds`: D
- `software/ontology/decision/area-entry`: B, C
- `software/ontology/decision/built-line-writer`: D
- `software/ontology/decision/changed-by-is-shown`: B
- `software/ontology/decision/claims-name-what-was-shown`: B
- `software/ontology/decision/code-citation-pattern`: B, E
- `software/ontology/decision/constitution-budget`: A
- `software/ontology/decision/constitution-home`: B, C
- `software/ontology/decision/decision-names-its-reasons`: B, D, E
- `software/ontology/decision/deterministic-first`: A
- `software/ontology/decision/effect-do-words`: D
- `software/ontology/decision/error-first`: A
- `software/ontology/decision/first-lines-are-baseline`: D
- `software/ontology/decision/graph-rules-declared`: B, C
- `software/ontology/decision/guide-kind`: B, C
- `software/ontology/decision/harm-names`: B
- `software/ontology/decision/input-carries-fact`: D
- `software/ontology/decision/inputs-that-are-no-fact`: D
- `software/ontology/decision/judged-as-new`: B
- `software/ontology/decision/kind-groups`: D
- `software/ontology/decision/kind-guidance`: B, E
- `software/ontology/decision/language-agnostic`: B
- `software/ontology/decision/links-read-unless-reasoned`: D
- `software/ontology/decision/list-attr-of`: B, C
- `software/ontology/decision/made-for-minds`: A
- `software/ontology/decision/missing-is-computed`: B
- `software/ontology/decision/no-answer-path`: A
- `software/ontology/decision/note-facts-and-record-facts`: B, D
- `software/ontology/decision/one-word-each`: D
- `software/ontology/decision/one-word-each-terms`: B
- `software/ontology/decision/pain-owes-rival-answers`: B
- `software/ontology/decision/planning-choice-shows`: D
- `software/ontology/decision/proposal-sets`: B
- `software/ontology/decision/read-alike`: B
- `software/ontology/decision/readers-are-rechecked`: D
- `software/ontology/decision/repository-kinds`: B
- `software/ontology/decision/rigid-where-checked`: A
- `software/ontology/decision/rule-linked-by-follower`: B, C
- `software/ontology/decision/rule-triage-delegation`: B
- `software/ontology/decision/satisfier-reaches-its-rule`: D
- `software/ontology/decision/smaller-next-step`: B, C
- `software/ontology/decision/starter-card-reason`: B, E
- `software/ontology/decision/status-quo-names-what-holds`: B
- `software/ontology/decision/technical-refusal`: B
- `software/ontology/decision/v3-ready-unbuilt-checks`: D
- `software/ontology/decision/value-names-its-place`: D
- `software/ontology/decision/view-hint-fields`: D
- `software/ontology/decision/which-kinds-need-proof`: D
- `software/ontology/decision/wording-standard`: B
- `software/ontology/decision/words-from-known-tools`: A
- `software/packaging/decision/one-package-now`: B, C
- `software/setup/decision/init-adapts`: B, E
- `software/setup/decision/init-hook-owner`: B
- `software/storage/decision/code-constants`: B
- `software/storage/decision/glossary-yaml-only`: B, C
- `software/storage/decision/questions-live-in-decisions`: B, C
- `software/storage/decision/v3-entry-envelope`: D
- `software/structure/decision/slice-word`: B
- `software/structure/decision/vertical-slices`: B
- `software/viewing/decision/band-thresholds`: B
- `software/writes/decision/answer-needs-decided`: D
- `software/writes/decision/capture-judgement`: B
- `software/writes/decision/every-reply-is-a-message`: B
- `software/writes/decision/glossary-word-count`: D
- `software/writes/decision/new-field-declared-and-linted`: B, D, E
- `software/writes/decision/one-write-path`: B, E
- `software/writes/decision/option-effects-declared`: B, E
- `software/writes/decision/option-names-no-sibling`: B, E
- `software/writes/decision/options-set-different-values`: B, D, E
- `software/writes/decision/owner-words-cite-a-record`: B, E
- `software/writes/decision/put-tries-changed-options`: B, D, E
- `software/writes/decision/re-ask-cites-a-later-answer`: B, E
- `software/writes/decision/rule-decision-runs-its-check`: B, D, E
- `software/writes/decision/set-edited-with-no-answer`: B, D
- `software/writes/decision/who-may-say-yes`: B, E
- `software/writes/decision/word-limits-on-write`: D
