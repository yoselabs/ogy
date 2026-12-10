# Roadmap to "more or less good"

Updated 2026-12-10, branch tip `f392ac23` (not yet landed; `main` is at `c0ac685f`). Counts are from `ogy status` and
`ogy work` today. No calendar dates: the path is gated on the owner's answers, not on build time.

## "Good" is these six lines

| # | line | now |
|---|---|---|
| 1 | `ogy check` has 0 findings | 2 findings: the two parked re-asks (below) |
| 2 | `ogy review --all` empty, nothing held out | 34 decisions wait; 25 held out until rules 5 and 6 |
| 3 | 0 rows say "code changed since captured" | 15 |
| 4 | one real change walked end to end, gap list written (`ogy-yy9.83`) | not started |
| 5 | some capability done (`done capability`) | 0 of 26 |
| 6 | `just check` green | green at the last Sonnet run; red while line 1 is red |

## Done today
- Four slice decisions reworded to area; pushed to `main`.
- Four holding rules proved and stamped (rules 1 to 4 of 6).
- Proposals written for the owner: avoided words in decisions only (P-A), `ogy find` reads avoid (P-C), ids that say
  slice (`slice-ids-renamed`), holding rules 5 and 6 and the hold, set edits by effect.

## Gate 0: the owner answers (nothing below moves faster than this)
1. `software/writes/decision/set-edited-with-no-answer`, option `refused-by-effect`. Unblocks the two parked files
   (`answered-uncited-is-work`, `vertical-slices`) and clears line 1.
2. `rule-decision-runs-its-check` and `new-field-declared-and-linted`, new options. Unblock the builds that release the
   25 held decisions.
3. `avoided-word-named-in-decisions` (P-A), then `find-reads-avoid`, then `slice-ids-renamed`.

## Builds after the answers (Sonnet builds; Fable checks)
| step | needs | size |
|---|---|---|
| `_changed` compares effect, 2 tests | answer 1 | one function |
| rule 6 as a computed hold (`held.py`, `review.py`) | answer 2 | two modules, tests |
| rule 5 `declares` field plus `kindtrial.py` | answer 2 | one kind field, one new module |
| merge the two avoided-word checks; backticks; id renames; `slice` into `avoid` | answer 3 | one check merge, about 14 sentences, about 9 ids |
| the `ground-first` skill paragraphs, the "rests on this" row | none | small |

## Then the proof (the part that decides "good")
1. Re-capture the 15 changed rows.
2. One review sitting for the 17 delegated cards ("same answer, kept without its rule").
3. Walk one change end to end (`ogy-yy9.83`); write the gap list. This is the first real proof.
4. Run the 232 never-run baseline lines once; `done capability` rises from 0.

## On purpose later
The board (`ogy-ful`), P2 and P3, decomposition into layers, the Rust rewrite, the 17 interfaces with no recorded build,
the 261 `no-reason` rows (one policy decision, not 261 edits).

## Risks the counts do not show
0 findings means the base obeys its own rules, not that the rules are right. No one outside this sandbox has used ogy.
Beads are stale: 379 open, a mirror of the knowledge base. "Wave 2 and 3" and "stress-test round 2" have no document.

## When
Ready is gated by answers: the answers in Gate 0 take one sitting of `ogy review`. After them the builds are about four
Sonnet sessions, then the proof steps. Each proof step finds work, so the end is not a date I can promise.
