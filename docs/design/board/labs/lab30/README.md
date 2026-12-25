# Lab 30A: geometry core (bead ogy-uvd.3)

Prototype code, screenshots and check scripts under `docs/design/board/{labs,qa,shots}` were removed on 2026-12-25. Paths to them below are read at [commit 69a00dab8420](https://github.com/yoselabs/ogy/tree/69a00dab8420/docs/design/board).

Stage 30A of the board rendering rebuild. Contract: [CONTRACT.md](CONTRACT.md) (frozen). Strategy: `docs/research/2026-11-28-board-rendering-strategy.md`.
Open `lab30a-standalone.html` in a browser (one file, tool-library data inline, no server). Rebuild: `node build.mjs --stage=A`.
Eval: untested by the evals ledger (a design lab; its gate is the independent harness of bead .5, not written here).

## What it does

One architectural change: geometry is computed once, and paint and router read the same table.

| Stage | File | Runs |
|---|---|---|
| Bands, sizes from `u` | `src/card/bands.js` | constants, hysteresis `bandOf(scale, prev)` |
| Wrap, text and shape emission | `src/card/core.js` (`wrapText`), `src/card/gen.js` | at table build only; every text is recorded in `CardGeom.texts` |
| Card content per band (layout px, scaled by `u`) | `src/card/cards.js`, `src/card/kinds.js`, `src/card/frame.js`, `src/card/detail.js` | at table build only |
| Geometry table `GEOM[band][node]`: sizes, parts, ports, border ports, texts, content | `src/card/geom.js` | once, before first paint |
| Layout `LAYOUTS.product` | `src/route/layout.js` (29D's, gaps raised) | once |
| Scene (`SPEC_ALL`, links -> `eNNN`) | `src/data/scene.js` | once |
| Ends, sides, slots, roll-ups, pieces, hops, heads, labels | `src/route/ports.js`, `route/route.js`, `route/paths.js`, `route/routes.js`, `card/labels.js` | once per (layout, band), at boot |
| Paint | `src/card/paint.js` | at boot and at a band change only; draws the table, measures nothing |
| Camera, interaction | `src/app/camera.js`, `src/app/ui.js` | zoom/pan = `#vp` transform; hover/focus = classes only |
| `window.__board`, `?defect=` | `src/app/board-api.js`, `src/app/defects.js` | |

- Zoom inside a band is one `transform` on `#vp`. Text is laid out at the band's lowest zoom with the 11 px floor (`11u` world) and scales with the zoom. A band change swaps `g.content` per card, the edge layer and the label layer with a 150 ms cross-fade (`settled()` resolves after it; one `.content.live` per card afterwards).
- A card keeps one world rectangle in all bands (the richest band decides its height; a word that cannot break widens the card, cap 480).
- Arrows attach to named ports with the chain row -> step slot -> card. Two-piece routes for in-frame targets: outer piece to the frame's border port (fixed, from the Detail table), inner piece from there to the part port, drawn only where the part exists. Own arrowheads (triangle at the port, shaft ends at its base). Hops, head, corner radius, chip height are `n * u` per band.
- Hover (arrow or card) and focus (click) change classes only; Esc clears.

## Measured (own probe, Chromium 156, 1440x1000, tool library)

`shots/selfcheck.mjs` (every arrow end against the drawn page, zooms 20, 33, 48, 80, 100, 127, 170 %):
head tip, path start and row spans: **max error 0.00 px at every zoom** (46 arrows at names and map, 60 at flow and detail, 26 row ends). The two reported failures (Lend handler arrow at 33 %, row arrows at 80 to 134 %) are gone. World rect of all 37 outlines identical in all five bands.

`shots/selfcheck2.mjs`: hysteresis steps at 0.475 up and 0.425 down; last piece >= 22u (min 21.95u at map, rounding of the port) and head 10u; route `d` hash identical over five scales and a pan; counters unchanged over 20 wheel ticks and a pan inside flow; hover on an arrow: `on` set, 0 `dim`, only class mutations; click focus and Esc as in C11; all `text.txt` tspans join to `data-src`; every text lies inside its card and its part (8 zoom values). `?defect=` hooks verified to change the quantity their check measures.

## Deviations from the contract, and why

1. **Layout gaps are larger than the contract minimum**: G 240, vertical 200, workflow gap 240, area gap 480 (was 190/120/480), frame padding 70, column gap 90. A route needs a straight stub of 22u at both ends; two facing ports that are not on one line need 44u between them (220 at Names). Ports that are on one line get a straight route (the far end is moved onto the line when it fits). This makes the board taller: at Fit (0.2, names lo) everything fits 1440x1000, but the three nodes of scene `lend-borrow-33` (handler Lend, Borrow, Lend tools) span 3450 world units, so that scene lowers the scale to what shows all three (about 0.26) instead of 0.33. Scene camera centres are the nodes' centres, not 29D's fixed numbers (the layout differs).
2. **Border port side**: nearest side by the **step slot's** centre (as the contract text says), N is taken only when no other side has a free corridor (the header strip is not crossed otherwise; Borrow `standing` is that case), the others by distance with a free straight corridor at the row's y; the port's position along the side is the row's own centre. For Borrow `record` that gives E (as the contract example) on a W-first layout.
3. **Areas band** (30B: see the section above; Borrow now shows its name): cards are drawn as outlines only (no title: 11u = 220 world cannot fit in a 330-wide card), the area frames carry the titles (`g.area`, `.txt[data-role=title]`, 11u = 220). So C7 ("every card has a title") cannot hold at the Areas band; it holds at Names, Map, Flow, Detail. Arrows at Areas: one roll-up per ordered pair of areas, between the area outlines (`from.node` is the area id). No label (the chip is wider than the route).
4. **Row ports are on the slot's border** (as in the contract example), not on the row rectangle (inset 8): the harness must compare a row end with the slot's `part-rect` side and the row's `part-rect` span. The `.port` marker of a join is `data-part="card"` (it lies on the frame outline).
5. **C3 run**: the last straight run is measured to the **tip** (last piece >= 22u = head 10u + corner 8u + 4u); the shaft path `d` ends at the head base, so measured to the base the run is 4u. Hops never sit inside a first or last piece (every other route is walled off the 22u stubs).
6. **Text in the Detail slots and in the flow rows is emitted one `text.txt` per paragraph or line**, with `data-src` the full paragraph where the source is a paragraph (titles, `says`, `when` labels) and the single line elsewhere (keywords, chips). A mid-word break would be caught only for paragraphs. All lines come from one `wrapText` (spaces; after a hyphen only when a word is too wide).
7. Link modes: `PerspectiveSpec.links` marks `start, because, to, from, of, offers, reads` as `chip` and `chose` as `quicklook` (they are not drawn in 30A; C14 is 30D). Effects of rows (`create, write, delete, tell, transition`) are links with the row as `from`. 31 of 92 links are not drawn as arrows for that reason or because an end has no card.
8. Edge ids are `e` + 3 digits of the index in the (s, f, t) sort of **all** links, drawn or not, so they are stable; a roll-up is `r000`...

## 30B: names and wrapping (bead ogy-uvd.7)

Build: `node build.mjs --stage=B` gives `lab30b-standalone.html` (stage A still builds the same tree). What 30B changed:

- **One wrap, the shelf-tested one.** `wrap/wrap.js` (balanced: fewest lines, then even lines; breaks only at spaces and after hyphens) is inlined by `build.mjs` as `WRAP`; `card/core.js` `wrapText` is a thin adapter over it (no font is lowered: `minPx = px`; a word wider than the line widens it up to 480 world; beyond that the word is ellipsised and the text carries `data-trunc="1"`). It runs at table build only (`COUNT.wrap`); the geometry hashes of `nodes()` and of the routes of all five bands are identical before and after the swap.
- **Names in every band.** Names band: title only at 11u (55 world, 11 px at 20 %), balanced; map, flow, detail: the card or frame header title (14 px layout, never cut). Every text on the page is >= 10.95 px at its band's lowest zoom (`shots/floor.mjs` lists the offenders; none).
- **Areas band rule (documented, not hidden).** Area frames carry their titles (11u = 220 world). A card shows its own name only if its title, wrapped at 220 world, fits inside the card with 8u side padding (`genAreas` in `card/geom.js`). Of 37 cards one (Borrow, 1270 x 536) does. A 330-wide card has 10 world units of inner width at that size; 11 px is the floor, so the other 36 are outlines with no name at the Areas band. **C7 therefore cannot pass at `areas@lo` and `areas@hi` for those 36 cards** without a smaller font, a title outside the outline, a wider card (C4) or dropping `g.card` at Areas; none of these is done. See the report of bead ogy-uvd.7.
- **Fit floor.** `fit()` and the scenes never go below the Names band's lo (0.20) and pick their band from the scale alone (no hysteresis memory), so Fit is `names`. The board is 11690 x 6035 world, 2338 x 1207 px at 0.20: it does not fit 1440 x 1000. An axis that does not fit starts at the board's top-left (the first area title is seen), so Fit shows about 60 % x 83 % of the board and the owner pans. The 30A claim that "everything fits at Fit" is stale. The strategy's other wish, a bigger board fitting at the Areas band, is not what Fit does here (contract scene 1: clamped to names lo).
- **First paint bug fixed** (found by C7): the `still` class of the first paint was removed when the settle timer fired, which restarted the fade-in at opacity 0 and left titles at half opacity at the first band. `still` now goes only when the content is swapped out.
- Not done in 30B: the real-KB and synthetic data sets were not built or run (the A* router needs minutes on 288 to 365 cards); `ogy-kb` and `synthetic` standalone files do not exist yet.

## 30D: hats and lenses (bead ogy-uvd.11)

Build: `node build.mjs --stage=D` gives `lab30d-standalone.html` (D includes B and C). New files: `src/app/hats.js` (hats, landing rule, chips, ghost, `__board` hooks), `src/app/joined.js` (Joined layout, route index), `src/app/lenses.js` (lenses, bar, panel), `src/page/style-hats.css`. `perspectives/perspectives.js` is inlined as `PERSP` (export stripped); it is the only source of the hats' kinds and links. Hooks in existing files are one-liners (`HATS_ON`, `LT`, `ROUTES[VIEW.layout]`, `hasLive`, `cardHtml`, `areaText`).

- **Hats** (buttons, keys 1 to 5, `__board.hat(name)`): `kinds` choose which top cards are drawn (removed from the DOM, not hidden); `links` choose how each link lands. One scene is routed for all hats (a field is routed when some hat draws it as arrow or roll-up); a hat shows the routes that carry at least one of its links, with `data-members` listing only its links. A link lands once: an `.edge` (or roll-up member), a `.link-chip` (a dot in a pill under the hosting card; hover names the other end), or a `.ql-link` (the quick look lists every link the canvas does not draw: it reads `SCENE.edges`, which the hat redefines as "drawn or chipped"). Links between areas (`unlike`) are chips under the area title. Rule: arrow, roll-up or inner with both cards drawn and a route: edge; same card or no route: chip (inner: quick look); chip mode with one card drawn: chip; otherwise quick look. `?defect=drop-field:serves` drops that field from edges, chips and quick look.
- **Layouts**: Product (as before) and Joined (software lane under each workflow row for the software that serves or performs its steps; the rest in a "not tied to a step" block under the product area). Each is built once with its five route tables. Product is built at boot; Joined at the first switch to design, build or operate (about 2.3 s, once; `__board.warm()` does it ahead). All of `all` and business use Product (my reading, below).
- **Switch**: old arrows fade out, new fade in (150 ms), cards present in both layouts slide (300 ms), new cards fade in; `settled()` resolves after 380 ms. The camera is kept, except that when the layout changes the selected card stays under the same screen point. The selection is kept: if the new hat does not draw the selected card it stays as a dashed ghost and `.ql-note` says so. `select(address)` of a step or row selects its card.
- **Lenses** (`__board.lens('coverage'|'waiting'|'workflow'|'workflow:<address>'|null)`): marks in their own layer over the cards, classes for dimming; nothing moves. Coverage: red dashed hole on a step nothing serves or performs (rows too when a sibling row is carried), green outline on carried ones. Waiting: a decision with no `chose` is open; what its `sets` target feeds (links into it, `reads`) is amber, down to the step and row; a panel lists the steps and the open questions. One workflow: the workflow's steps numbered by rank, carriers listed in the panel, other cards dim. A lens a hat does not offer, or `work` and `impact` (no data in the tool library), is refused and `state().lens` stays.
- Scene `design-coverage` is wired (hat design, lens coverage, 0.50 at 2000,1150: the contract's numbers, on the Joined layout).

My readings, not the contract's: `all` uses Product, not the Joined layout the perspectives table gives it, because the default board and its scenes were checked on Product; the area frame rectangle carries the class `outline` only at the Areas band (C1 reads it there as the border of the area roll-ups) and `area-outline` alone at the other bands, because C12 counts a card inside its area frame as an overlap (a harness misreading: `product/lending` 0,0,11690,7576 against `workflow/borrow` 2770,470,1270,536); card chips are not drawn at Names and Areas, so those links land in the quick look there; `start` lands as a quick-look line (inner route not built); effect words (create, write, delete, tell, transition) are arrows in every hat; card items per hat (`cardItems`) are not applied; hops stay where the full route table put them (an arc may cross an edge the hat does not draw); the roll-up label keeps the words of all members.

## Not done / known gaps

- **Lane assignment is channel routing** (`src/route/channels.js`, replaces the old nudge): A* picks the corridors, then every interior run gets a track (pitch 24u, down to 12u when the corridor is tight); joins on a frame side are one per part, in the order of their ports; ports on one side keep max(24, 12u) apart; twin inner pieces share one shape. Where a corridor could not hold its runs the layout gaps were raised (G 1000, WFGAP 800). C8 passes on the tool library at 1440x1000 and 1024x700.
- Roll-up labels at Names are not drawn (the contract says no labels there); labels are placed once per (layout, band) but a few routes get none (no free straight stretch).
- Routes are not pretty in dense places (the left margin of Borrow carries a bundle); crossings are minimised only by A* costs.
- The `product` layout only; hats other than `all`, lenses, quick look, `joined` layout, real-KB and synthetic data sets, the `qa/` harness: stages 30B to 30E and bead .5.
- `?defect=panel-fixed-detail` is accepted but does nothing in 30A (no quick look yet); `clear-selection-on-hat` only acts through `__board.hat()`.
- Not tested at 1024x700, nor with a window resize (camera is not touched on resize).

## Files

`build.mjs`, `src/` (modules above, `page/body.html`, `page/head.html`, `page/style.base.css`, `page/style.29d.css`, `page/style.css`, `data/data.js` and `data/extras.js` from lab 29D), `shots/` (`cdp.mjs`, `selfcheck.mjs`, `selfcheck2.mjs`, `snap.mjs`, `dbg.mjs` are the builder's probes; `current/*.png` are the screenshots looked at: Fit, Lend/Borrow/Lend tools at about 26 %, Borrow at 100 %, 127 %, 134 % and 143 %, Areas).
