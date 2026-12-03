REVIEW FINDINGS (draft, change-detection-design.md) 2026-12-03

CASCADE (cost.py rerun on main: reproduces)
- rechecks/change over 370 entries: median 1, mean 2.87, max 59; 121 zero; 264 <=3. Hand items: 1.
- max 59 is actor `agent`, not `owner` (owner 21, entity entry 21, entity decision 20). Design mislabels.
- only 55 of 224 built entries have a proof item: rechecks landing on a reader with a test or place: mean 0.59 max 14. Rest clear on "green" with zero tests.
- not in cost.py: code-side: 28 of 100 src symbols shared, cli.py#_reads -> 9 `code changed` hand items per edit; reason class: pain agent-guesses-next-step 24 followers to re-read, goal 7; removal of a workflow = 12 removed items; N13 max 5 satisfiers.
- tracker.py makes one item per address in work left -> each recheck = a task (59) unless a card says no. No card.
- 22 carried entries (12 attributes) have no builder with test or code src: only a statement clears them.

WALKS
1 quantity rounds-kept 10->12: 1 changed, place=src=rounds.py#KEEP. holds. slips: any edit of symbol clears (even wrong number); edit before KB change counts (receipt vs old line, not time).
  cards-per-round 7->9: 6 rechecks, 3 of the 6 readers have no proof -> vacuous.
  names-band-from: set by decision band-thresholds: plain put refused not-in-force (ran) -> arrives via answer. ok.
2 rule bulk-reply-levels says: changed; cleared by touching either of 2 tests or 3 src symbols (shared levels.py) or agent statement. better than today; weak.
3 link retarget: handler.satisfies -> note, no own key, only recheck on rule (N13), green rerun clears; design table says K. FAIL (no hand item). because retarget: nothing by design.
4 move: line follows; tests naming address go red -> line deleted -> unbuilt. holds.
5 remove carried step (capture-entries/step/search): line names no place/test -> "clears when all gone" vacuous/unspecified; who deletes line unspecified. FAIL. rename a test also "gone".
6 kind field renamed with `renamed:` ok. Changed input pick in kind file (not new key) -> every entry of kind recheck, looks like entry change (G10 only half fixed).
7 test renamed: proof re-pointed = "proof item added" = touched evidence for any pending changed. FAIL (free pass).
8 code edited under src (MAX_CARDS 7->70): `code changed` hand item + proof-changed recheck; both cleared by next green stamp, no evidence (3.4 asks evidence only when own moved). KB still says 7. FAIL: same hole as G2 reversed. today same (stamping.py _line rewrites receipts).
carried `changed`: evidence = any receipt of any builder (agent actor: any of 59) -> near vacuous.
verified code claims: unstamp only stamping.py:126; covers written empty stamping.py:103.

DUPLICATES
- N12 vs branch software/ontology/decision/error-first (sets constitution/principle/error-first; same owner sentence as heard) and preventive-detection option fail-fast (sets fix-the-class). N12 as stated refused: dry run "not-in-force ... preventive-detection" (fix-the-class home), deterministic-first home = decision deterministic-first, earned-on-a-real-case home = judged-as-new. Reduced add/null passes. Two principles from one sentence not caught by checks (distinct addresses).
- N4 vs branch task-labelled option label-kb: sets product/inspection/enum/task-label members [kb] + rule task-label-is-a-value constrains it. Design addresses (enum/task-labels, rule/tracker-task-identity, decision/task-label, interface/beads-runner) do not exist / renamed tasks-runner.
- N14: already refused (ran): not-in-force + outdated-decided. Residual: sets+entry+decided edited together with no answer passes (ran).
- stamping-across-languages new option report-now = existing option junit-report (dry run accepts the duplicate).
- built-line-writer: rejected option agent-command ~ `ogy built --did`; owner note "maybe a separate agent seals". N10 same question.
- delivery-record: wrong home (question = code/tests/commits/task home; answered tracker-names-the-entry). Line format home: built-line-writer decided line ("build hash and src receipts") / storage receipts-in-built.
- archive-instead-of-remove: question archive vs remove; clearing removal != that question (receipts.py cites it though).
- done-is-rolled-up: consequence of N2.
- new-field-declared-and-linted: waiting on main; no new option needed.
- N11: rules belong to their cards; documented-only contradicts one-owner-per-fact; neighbour rule software/ontology/rule/rigid-where-checked ("a new kind or field names the check that reads it").
- N3: glossary terms proof ("A test ...; not evidence"), evidence ("src ...; not proof"), built record ("each entry's built hash"), work left -> term changes need owner's yes; neighbours band-thresholds (quantities + rule with proof), which-kinds options rule-and-quantity.
- work-brief vs branch task-body (what a task text opens with; brief = task text).
- N5 vs product/inspection/decision/work-classes (two classes) : recheck is a third.
- N9 baseline vs error-first ("nothing smoothed over").

WRITE CHECKS (ran in scratch clone, dry run)
- N1 as stated (options set nothing): accepted, then "sets nothing" agent work.
- a card setting a rule: refused unless rule linked or has proof in same call.
- re-ask of older decision: refused until every sibling option has `decided`.
- card citing a proposed principle in because: accepted.
- as-today without keeps: accepted.
