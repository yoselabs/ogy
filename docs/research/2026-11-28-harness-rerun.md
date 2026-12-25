# lab30 harness rerun against the current build (2026-11-28)

Prototype code, screenshots and check scripts under `docs/design/board/{labs,qa,shots}` were removed on 2026-12-25. Paths to them below are read at [commit 69a00dab8420](https://github.com/yoselabs/ogy/tree/69a00dab8420/docs/design/board).

Build: committed `src/ogy/web/static` (assets `index-DoRt1cJf.js`), tool-library fixture, board `lending`, viewports 1440x1000 and 1024x700,
defect injection on (`--expect-hooks`). Chromium 156. Harness not edited. Raw output: `/var/tmp/harness.out` (as run),
`/var/tmp/harness2.out` (diagnostic run on a copy of the build with `card-edge` renamed back to `outline`, `APP_DIR=/var/tmp/static-patched`, no defects, 1440x1000).
Screenshots: `docs/design/board/shots/react/harness/`.

## Result as the build stands (both viewports gave the same verdicts)

| check | verdict | evidence |
|---|---|---|
| C1 ports | FAIL | `no-part-rect` 2512, `no-join-port` 512, `nothing-measured`: "no drawn rect for software/lending / card" |
| C2 parts | pass | |
| C3 last run | pass | |
| C4 layout stability | FAIL | `nothing-measured`: outlines=0 |
| C5 route stability | pass | |
| C6 text wrap | FAIL | `line-too-wide` 67: e.g. "Member" 273.8 wide in inner width 90 at scale 0.08, band areas |
| C7 names | FAIL | `no-outline` 370 as built; with outline fixed `title-small` 37: 3.40 px on screen (font 68 world at scale 0.05), areas@lo |
| C8 hops | pass (tool library) | |
| C9 no line through card | pass; defect `line-through-card` INCONCLUSIVE (injector found nothing to mutate) | |
| C10 hover | pass | |
| C11 focus | FAIL | `nothing-measured`: cards clicked 0 |
| C12 hat/lens | ERROR | page eval `TypeError: Cannot read properties of undefined (reading 'startsWith')` in `Array.find` (node undefined: no outlines) |
| C13 quick look | FAIL | `no-card`: no card to select |
| C14 nothing lost | pass | |
| C15 no zoom work | FAIL | `counter-moved-on-wheel`: paint 2 -> 3 over 20 wheel ticks at 0.8 |

Injected-defect column of the as-built run says "caught" for C1-C8, C10, C13-C15, but for the checks that fail on the clean page that is
vacuous (clean already fails); it proves nothing. The defect run was not repeated on the diagnostic build (time box).

## Group 1: ONE NEW regression that breaks six checks (class `outline` renamed to `card-edge`)

Commit 23abc1e1 (names at every zoom, header clipped to the card) renamed the card's border rect class from `outline` to `card-edge`
(`ui/src/engine/board.css`, `ui/src/engine/paint/board.ts`). The harness reads `rect.outline` (`lib/dom.mjs` `outlines()`) and builds the card rect
from it. In the page: `outlines()` = 0 at every band (0.05, 0.12, 0.6, 1.0), while 37 cards and 37 part-rects are there. Cascade:
C1 (no card rect, joins unmeasured), C4, C7 `no-outline`, C11 (no card to click), C12 (node undefined, crash), C13, and C9's defect injector.
Area frames still carry `area-outline`, so area checks still work.
Diagnostic proof: the same build with `card-edge` renamed back to `outline`: C1, C4, C11, C13 pass; C12 no longer errors.
Fix is either to keep the class `outline` on the element (or add it next to `card-edge`) or to tell the harness owner the contract moved. Not fixed here.

## Group 2: NEW, from the recent changes, visible once Group 1 is out of the way

- C6 and C7 at the Areas band: names are now drawn on every card at every zoom (the harness contract arbitrated "no title on a 16 px mark at Areas").
  Card titles are 3.4 px on screen at 0.05 (C7 `title-small` 37) and wrap wider than the card (C6 `line-too-wide` 67, all at scale 0.08, band areas, all actor/
  small cards: "Reminder" 313.9 vs 122, "Owner" 218.2 vs 46). Screenshot `lending-scale-0_07.png`: the names are tiny but readable-ish and overflow narrow marks.
  This is the new "names at every zoom" behaviour against a check written for the opposite rule; the owner decides which wins.
- C12 (after Group 1 is out): `line-too-wide` 16, all one thing: the new area badge chip on decision cards, "software / lending", 213.3 wide in 212.4
  (scale 0.6) and 128.0 in 126.7 (scale 1), hat design/all, every lens. A 1 px overflow, but a real one from the layer/area badge change (42b4947c).
  Screenshot `decision-mailer.png`: the badge is drawn on the card and fits visually, text is flush with the pill edge.
- C15: not a counter leak. The new wheel (step 1/200, 2.5 times faster, eased) takes 20 ticks of -12 from 0.8 to 2.656, which is band detail, so the
  band change repaints (`C15: wheel run ended at scale 2.656 in band detail, not flow`). Probe with 5 ticks inside flow (0.8 -> 1.08): all six counters unchanged
  (`wrap 1816, geom 1, layout 2, route 10, label 0, paint 2` before and after). The check's tick budget assumes the old speed.
- Header clip radius: no check failure; screenshot `workflow-borrow.png` shows the header band clipped to the card corners.
- Branch labels: no check failure on the tool library. In `workflow-borrow.png` the pills "Leave" and "Timeout" sit right on each other and "Otherwise" sits on the card
  edge, so the earlier "chip pill overlaps" gap is still there.
- Decision "settles" arrows: not exercised by any check; the tool-library quick look lists "sets to / chose to Mailer" rows. Not verified drawn.

## Group 3: known earlier gaps

- C8 hop circles on the real inspection: C8 passes on the tool library (both viewports); not run on `--data=real`, so the gap is neither confirmed nor cleared.
- Chip pill overlaps, area title overlap, router fork: no check of this run flags them (C2, C3, C5, C9, C10, C14 pass); the chip overlap is visible by eye (above).

## Other three checks

- `app-check.mjs`: first run FAILED two lines (`standing totals equal /api/standing` ... `vs undefined`, and a console `400 Bad Request` on `/api/standing`).
  Rerun a few minutes later: all ok; `curl` of `/api/standing` on the repo KB returned 200 with totals. Treat as a transient (the repo KB changed or was locked
  during the first run), not reproduced.
- `waiting-check.mjs`: all ok (answers a copy of the tool library, not the repo KB).
- `search-check.mjs`: all ok (first search 22.1 ms and 13.5 ms).

## Notes

- The harness writes `docs/design/board/labs/lab30/qa/results/last.json` itself (gitignored); `git status` stays clean apart from this report and the screenshots
  `docs/design/board/shots/react/harness/*.png` (lending-scale-*.png, decision-mailer.png, workflow-borrow.png, cap-lendtools-0_3.png).
- Nothing was committed.
