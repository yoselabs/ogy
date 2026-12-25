# Board rendering rebuild: frozen contract (stages 30A to 30E)

Prototype code, screenshots and check scripts under `docs/design/board/{labs,qa,shots}` were removed on 2026-12-25. Paths to them below are read at [commit 69a00dab8420](https://github.com/yoselabs/ogy/tree/69a00dab8420/docs/design/board).

Bead ogy-uvd.2. Source: `docs/research/2026-11-28-board-rendering-strategy.md` (the "strategy"), the owner's answer "let the text scale inside a band" (D3 decided), and lab 29D (`docs/design/board/labs/lab29d/src/`). Two authors work in parallel from this file alone: the renderer builder (30A) and the check-harness builder (W2). If the two disagree, this file wins; change it only by the owner's word. Items marked **DECIDED BY CONTRACT AUTHOR** are listed again in section 10.

Conventions. All lengths are **world units** unless written `px`. A screen length is world length times `scale`. `u` is the band unit (section 2): world units per layout pixel. "Local" coordinates have their origin at the card's top-left; "world" coordinates are the board's. Every address is the KB address as in the data (`product/lending/workflow/borrow`).

## 1. Data shapes

**Model-in** (already embedded by the labs as `const D`): `{nodes, edges, areas}`.
- `nodes[]`: `{id, kind, key, says, area, layer: 'product'|'software', parent: address|null, top: bool, result, label, when, order, reads: [], nature, fx: [{do: 'create'|'write'|'delete'|'tell'|'transition', on: key, onid: address, set?: {}}], form, invoked, atype, of, optional, members}`. No `title` field exists yet: the title is the key humanized (`human(key)`, "lend-tools" gives "Lend tools"). A row or step title is prefixed by its workflow when shown alone (29D `title()`).
- `edges[]`: `{s, t, f}` (from address, to address, field word). The ends are true ends: rows and steps are never merged into their card here.
- `areas[]`: area address strings.
- Node id of a **card** = address of a `top: true` node. **Part id** = the entry's address minus the card address and the slash: `step/ask`, `step/record/case/otherwise`; the card itself is `card`, its header is `head`.

**PerspectiveSpec** (data, one per hat; 30A ships only `all`):
```json
{"hat":"all","layout":"product",
 "kinds":{"workflow":"card","capability":"card","handler":"card","step":"row","case":"row","option":"hidden"},
 "links":{"realizes":"arrow","performs":"arrow","serves":"arrow","then":"inner","satisfies":"arrow","constrains":"arrow","chose":"quicklook"},
 "cardItems":{"capability":{"map":["says","rel:realizes"],"flow":["says","rel:realizes","rel:for"],"detail":["says","rel:realizes","rel:for","gaps"]}},
 "colourBy":"kind","greyWhen":null,"lenses":["coverage","waiting"]}
```
`kinds` values: `card|row|chip|hidden`. `links` values: `arrow|rollup|chip|quicklook|inner`. Every field that occurs in `D.edges` has an entry (C14 fails on a missing one). `inner` means: drawn only inside a frame, at Flow and Detail.

**Scene** (output of the perspective stage; internal to the builder, the checker never reads it: it uses `__board.nodes()` and the DOM):
`{nodes:[{id, kind, parent: areaId}], edges:[{id, from, to, field, fromNode, toNode, facts:[{s,t,f}]}]}`. One Scene edge per true link whose mode is `arrow|rollup|inner`. `id` = `"e"` + 3-digit index of the link sorted by `(s, f, t)` (`e017`): stable for a data set. `from`/`to` are true addresses.

**CardGeom[band][node]** (local coordinates, world units; the same `w`,`h` in every band):
```json
{"w":330,"h":206,
 "parts":{"card":{"x":0,"y":0,"w":330,"h":206},"head":{"x":0,"y":0,"w":330,"h":64}},
 "ports":{"card":{"N":{"x":164,"y":0},"E":{"x":330,"y":102},"S":{"x":164,"y":206},"W":{"x":0,"y":102}}},
 "borderPorts":{},
 "texts":[{"part":"head","role":"title","src":"Lend tools","lines":["Lend","tools"],"x":20,"y":50,"lineH":69,"px":55,"rect":{"x":20,"y":4,"w":126,"h":138},"trunc":false}]}
```
`ports[part][side]` is the anchor of that side, snapped to even integers. Edges sharing a side attach at slot k: anchor shifted along the side by `(k odd ? +1 : -1) * ceil(k/2) * 24`, slot 0 = anchor, keeping 20 from the corners. Allowed sides: `card` N E S W; step slot (`step/x`, `end/x`) N E S W; **row** W and E only, where the port x is the **slot's** side x and the y is the row's vertical centre. `borderPorts` (frames only): `{partId: {side, x, y}}` the frame-border port of each step or row, computed once from the Detail table and copied unchanged into every band. `texts[].px` is the world font size, `role` is `title|says|row|chip|...`.

**Layout[layoutId]** (world): `{rect:{node:{x,y,w,h}}, areas:[{id,x,y,w,h,title}]}`; layout ids `product` (30A to 30D) and `joined` (30E).

**Routes[layoutId][band]**: `{[routeId]: {pieces, from, to, join, head, label, rollup}}`:
```json
{"e041":{"pieces":[{"kind":"outer","pts":[[1975,2010],[1975,1500],[2150,1500],[2150,454],[2062,454]],"hops":[]},
                   {"kind":"inner","pts":[[2062,454],[1788,454]],"hops":[]}],
 "from":{"node":"software/lending/handler/lend","part":"card","side":"N","slot":0,"pt":[1975,2010]},
 "to":{"node":"product/lending/workflow/borrow","part":"step/record/case/otherwise","side":"E","slot":0,"pt":[1788,454]},
 "join":{"node":"product/lending/workflow/borrow","part":"step/record/case/otherwise","side":"E","pt":[2062,454]},
 "head":{"tip":[1788,454],"base":[1801.3,454],"len":13.3,"halfW":3.0,"dir":"W"},
 "label":{"x":1832,"y":1120,"w":116,"h":22.7,"text":"performs"},"rollup":null}}
```
`pts` are world, orthogonal, before corner rounding. `hops`: `[{seg, at:[x,y]}]` (segment index, crossing point). `join` is null for card-to-card routes and for bands without parts. `rollup`: `{count, members:[edgeId...]}` for a merged route (key `r` + 3 digits; label = member field words joined by ` · `). **DECIDED BY CONTRACT AUTHOR:** links whose resolved ends (node, part, side, slot) are equal in a band merge into one rollup route; the Scene keeps them separate.

**ViewState**: `{camera:{scale,tx,ty}, band, hat, lens, hover: address|edgeId|null, selection: address|null, pinned: address|null}`. Screen = world * scale + (tx,ty), measured from the top-left of `#stage`. Lens is `null|'coverage'|'waiting'|'work'|'workflow:<address>'|'impact:<address>'`; hat is `business|design|build|operate|all`.

**Worked example** (tool library, 29D layout numbers; text lines illustrative, rectangles normative for the example). Borrow frame: world `{x:1070,y:200,w:992,h:413}`. Lend tools card: `{x:50,y:304,w:330,h:206}`. Lend handler: `{x:1810,y:2010,w:330,h:248}`. Step slot `record` in Borrow: local `{x:528,y:104,w:190,h:211}`; its row `case/otherwise`: local `{x:536,y:204,w:174,h:101}` (Detail).
- `realizes` Borrow to Lend tools: from Borrow `card` W slot 0 (local (0,206), world (1070,406)) to Lend tools `card` E (local (330,102), world (380,406)); Map band `pts [[1070,406],[380,406]]`, head tip (380,406), length 22.2 (Map `u` = 2.22).
- `performs` Lend handler to Borrow row `record/case/otherwise`: chain row then step then card; at Detail the row exists. The border port is E: the nearest side by distance is S (203) but the `refused` slot sits under `record`, so the corridor is blocked; E is free (see 4). Outer piece ends at (2062,454); inner piece (2062,454) to (1788,454) on the slot's E border at the row's centre (254 local plus 200). At Map the arrow is the outer piece only, tip at (2062,454).

## 2. Bands

`band(scale, previous)`: stay unless `scale >= hi*1.05` (go up one) or `scale < lo*0.95` (go down one), repeated until stable; no previous band: use the nominal `lo`/`hi`. Camera clamp 0.05 to 3.0 (wheel: `scale *= exp(-deltaY/500)`).

| Band | lo | hi | Layout scale L (=lo) | u = 1/L | text px (world) = 11u | text on screen at lo / at hi |
|---|---|---|---|---|---|---|
| areas | 0.05 | 0.20 | 0.05 | 20 | 220 | 11 / 44 |
| names | 0.20 | 0.45 | 0.20 | 5 | 55 | 11 / 24.8 |
| map | 0.45 | 0.75 | 0.45 | 2.222 | 24.4 | 11 / 18.3 |
| flow | 0.75 | 1.35 | 0.75 | 1.333 | 14.7 | 11 / 19.8 |
| detail | 1.35 | 3.00 | 1.35 | 0.741 | 8.15 | 11 / 24.4 |

Content of a band is laid out once at L with a text floor of 11 px (so world text size = 11u) and scales with zoom (D3, decided by the owner). At a band change the new content fades in over 150 ms; after `settled()` exactly one `.content.live` exists per card and no outgoing content. Padding inside a card is `8u`. Sizes derived from `u` (all bands): head length `10u`, head half-width `4.5u`, corner radius `8u`, hop radius `6u`, **minimum last piece `22u` (= head 10u + corner 8u + 4u)**, label chip height `17u` with text `11u` and side padding `5u`, border-port pitch 24 world (fixed, not scaled). **DECIDED BY CONTRACT AUTHOR:** layout gaps must be at least the Names minimum last piece (110): horizontal gap G >= 190, vertical gap >= 120 (29D uses 56), area gap >= 480.

## 3. DOM contract (painter MUST emit; checker reads)

One root `svg#stage-svg > g#vp[data-band][data-scale]`, `transform="translate(tx,ty) scale(scale)"` on `#vp` only; everything inside is in world units. Strokes use `vector-effect="non-scaling-stroke"`.

| Role | Element and attributes | Checker reads |
|---|---|---|
| Card or frame | `g.card[data-node][data-kind]` with `transform="translate(x,y)"` (world); a frame also has class `frame` | position and `data-kind` |
| Outline | `rect.outline[data-node][data-part="card"]` in local 0,0,w,h | drawn border of the card |
| Part rectangle | `rect.part-rect[data-node][data-part="<partId>"]` (head, step slots, rows) | drawn border of a part |
| Content group | `g.content[data-band]`, class `live` on the visible one | band shown |
| Wrapped text | `text.txt[data-node][data-part][data-role][data-src="<full source string>"][data-lines="n"]` with one `tspan` per line; `data-trunc="1"` only when ellipsised; `font-size` in world units | lines, `getComputedTextLength`, bbox |
| Area frame | `g.area[data-area]` with its own `text.txt[data-role="title"]` | title |
| Edge group | `g.edge[data-edge][data-from][data-to][data-field][data-from-node][data-to-node]`; a rollup also `data-members="s>f>t,s>f>t"`; classes `on`, `dim`, `sel` toggled here | ends, field |
| Arrow body | `path.edge-body[data-edge][data-piece="outer\|inner"][data-pts="x,y x,y ..."]` (`d` has rounded corners and hop arcs; `data-pts` is the unrounded skeleton) | `d` via `getPointAtLength`, skeleton |
| Arrowhead | `path.edge-head[data-edge]`, a closed triangle whose first point `M` is the **tip**; not an SVG marker | tip, base, length |
| Hop | `path.edge-body` carries the arc (`A` command); plus an invisible `circle.edge-hop[data-edge][data-over][cx][cy][r]` | hop centre and radius |
| Port marker | `circle.port[data-node][data-part][data-port="N\|E\|S\|W"][data-edge][data-end="from\|to\|join"]` at the attachment point, r 0.5; **identity only, never position truth** | which part and side the painter claims |
| Hit area | `path.edge-hit[data-edge]` wide transparent | mouse target |
| Label chip | `g.label[data-edge]` with `rect.chip` and `text.chip-text` | text, rect |
| Quick look | `#quicklook[data-node][data-band]` (panel), `.ql-hover` (hover card), `.ql-step[data-dir="-1\|1"]`, `.ql-zoom`, `.ql-pin`; inside it a `svg` with the same `.card` markup; `.ql-link[data-link]` lines | 30C |
| Link chip | `.link-chip[data-link]` on a card | 30D |

`data-link` and `data-members` keys are `from>field>to` with true addresses. Hover: class `on` on `.edge`, `.label` (and `.card` for a hovered card); never `dim`. Focus (click): `sel` on the target, `on` on its related, `dim` on every other `.card`, `.edge`, `.label`. Dim opacity <= 0.3. Hover and focus change classes only: no node added or removed, no attribute but `class`.

## 4. Ports, fallback, routes

Port name = `<partId>@<side>#<slot>` (for logs). Resolution of an edge end, per band, on the **band's** table: true end entry, then its row part (if it has a rect), then its step slot, then the card. At names/map/areas only `card` exists, so every end resolves to the card.

Arrow to a part of a frame is two pieces. **Outer** piece: from the source port to the target frame's **border port** for that part (`borderPorts`). **Inner** piece: from that border port to the part port, drawn only where the part exists (flow, detail). The two share the point `join`; outer carries no head when an inner piece exists; the head sits on the last piece. Border-port rule: the centre of the part's step slot (Detail table) is projected on the frame sides in order of distance; take the nearest side whose straight corridor to the slot crosses no other slot and no header text; snap to even integers; spread at 24 pitch. **DECIDED BY CONTRACT AUTHOR** (the strategy says "nearest side"; the Borrow `record` slot shows the nearest side can be blocked). Routes are orthogonal. Every route starts and ends with a straight run of at least `22u` perpendicular to the border; the head's base centre is the end of the shaft. Pieces never run through a card, a text rectangle or an area header (own frame: only through the gap to its own target part). All routes of a band are computed once, before first paint, for every (layout, band); none on zoom, pan, hover, select, resize.

## 5. Camera and test hook (every lab exposes `window.__board`)

```
__board = {
  version: 1, stage: '30A', ready: Promise,           // resolves after first paint
  setScale(s, wx?, wy?)  // synchronous, no rAF debounce; scales about world point (default stage centre); returns band
  setCamera({scale,tx,ty}) ; getCamera()
  band() ; bands (the table of section 2) ; settled() // Promise, resolves when cross-fade done
  nodes()   // [{id, kind, parent, rect:{x,y,w,h}}]  world, from Layout
  routes()  // Routes[currentLayout][currentBand]
  geom(band?) // CardGeom[band]
  scene(name) // applies a named scene (section 7), returns ViewState, or {pending:'30D'} if the stage is not built
  hat(h?) ; lens(l?) ; select(addr|null) ; state() // ViewState
  counters: {wrap, geom, layout, route, label, paint} // monotonic ints, +1 each time that stage runs (paint: full repaint, not transform)
}
```
Wheel, mouse, Esc, Enter, Backspace work as in the UI through real events. `?defect=<name>` (section 6) enables a behavioural defect; absent in normal use. Data sets: `lab30<x>-standalone.html` (tool library), `lab30<x>-ogy-kb.html`, `lab30<x>-synthetic.html`.

## 6. Checks

Common. **Zoom sweep S** (both sides of every threshold, outside every hysteresis window): 0.12, 0.17, 0.23, 0.26, 0.33, 0.42, 0.48, 0.60, 0.70, 0.80, 1.00, 1.27, 1.43, 1.70; run up then down, then after a 1440x1000 to 1024x700 resize, then again. **DECIDED BY CONTRACT AUTHOR:** 20% of the strategy sits inside the 0.19 to 0.21 window, so it becomes 0.17 and 0.23. Viewports 1440x1000 and 1024x700. Data: tool library (30A), plus ogy-kb and synthetic (from 30B). Zoom by `setScale`, once per check also by real CDP wheel. Measuring: world = (client rect minus `#stage` origin minus (tx,ty)) / scale. `px` tolerances are screen px. "Defect" is injected by the harness by DOM mutation (**DOM**) or by `?defect=` (**HOOK**, builder implements); the check must fail on it naming the node or edge, and pass clean. The run passes only when every clean run passes and every defect run fails.

| # | Quantity measured | Tolerance and selectors | Sweep, data | Defect |
|---|---|---|---|---|
| C1 | For each `.edge` end: head tip (`.edge-head` first point) for `to`, `getPointAtLength(0)` of the first piece for `from`, versus the drawn border of `.part-rect`/`.outline[data-node][data-part]` on side `.port[data-end]@data-port`; also tip on that side's extent; join point equal for outer end and inner start | 1 px (join 0.5 px) | all S, both viewports | DOM: Lend tools `outline` height minus 20 |
| C2 | The `.port` identifies (node, part) that equal the harness's own resolution of the true end by the fallback chain on `geom(band)`; the tip lies inside the row's span along the side | exact ids; 1 px | all S; Borrow rows at 0.80, 1.00, 1.27 | DOM: shift each `rect.part-rect` row y by 7 per row |
| C3 | Last straight run of the final piece (parse `d`: from last `Q`/`A` end to final `L`) >= `22u`; head length = `10u` +-0.5 px; shaft end = head base centre | 0.5 px | all S | DOM: set last run to 6 |
| C4 | World rect of every `.outline` is constant across S inside a band, and equal across all five bands; hysteresis: stepping 0.01 from 0.40 up the band becomes `map` only at >= 0.4725, stepping down from 0.50 it returns to `names` only below 0.4275 (same at the other thresholds) | 0.5 world | all S, hysteresis at 4 thresholds | DOM: one card height set to its content in one band |
| C5 | Hash of every `.edge-body`/`.edge-head` `d` is equal across S inside a band, after pan and after resize | exact | S per band, 30 real wheel ticks | HOOK `reroute-on-wheel` |
| C6 | For each `.txt[data-src]`: joined tspans (whitespace-normalised) equal `data-src`; each break sits at a space or after a hyphen of the source; `getComputedTextLength` of each line <= its part's inner width; `data-trunc` only for a word wider than 480 | 0.5 world | all bands, all data sets (synthetic has 30-letter words) | DOM: re-split lines at letters |
| C7 | Every `.card`, `.frame` and `.area` has a `.txt[data-role="title"]` visible after `settled()`, font size * scale >= 10.95 px, bbox inside its outline | 0.5 world | every band at its lo and hi | DOM: delete titles of Close loan, Remind, Notify |
| C8 | Crossings of the `data-pts` skeletons of different edges (proper interior crossings): exactly one `.edge-hop` within 1 world of it, on one of the two edges, `d` has the matching `A`; hop width `12u*scale` >= 6 px | 1 world | all S | DOM: remove arcs and hop circles |
| C9 | Skeleton sampled every 2 world: no sample inside any `.outline` or `.txt` bbox except the edge's own node, own target part and its own border (2 inward) | 2 world | all S | DOM: replace one `d` with a straight line through a card |
| C10 | Real mouse onto an `.edge-hit` midpoint: `.edge.on` within 50 ms; count of `.dim` = 0; MutationObserver on `#vp`: 0 added or removed nodes, only `class` attribute records | 50 ms | 0.33, 1.00 | HOOK `hover-redraw` |
| C11 | Click a card: `.sel` on it, `.dim` exactly on every `.card`, `.edge`, `.label` that is not it or incident; Esc removes all `sel`, `on`, `dim` and leaves the camera equal | exact | Borrow, Lend tools, Loan | none |
| C12 | `hat()`/`lens()` switch: `state().selection` kept (or the nearest shown owner, then `.ql-note` says so), no two `.outline` overlap after 500 ms, C1 to C9 pass again (30D) | 0 overlap area | each hat x lens | HOOK `clear-selection-on-hat` |
| C13 | `#quicklook[data-band]` = canvas band + 1 at each band (names to map, map to flow, flow to detail, detail to `facts`); `.ql-zoom` or Enter then Backspace restores camera (30C) | 1e-6 | each band | HOOK `panel-fixed-detail` |
| C14 | Per hat: every `D.edges` link key is found as one `.edge[data-from][data-to][data-field]`, a rollup `data-members`, a `.link-chip[data-link]` or a `.ql-link[data-link]` (after selecting its node); `inner` links checked at flow and detail only (30D) | exact | each hat, all data sets | HOOK `drop-field:serves` |
| C15 | `__board.counters` wrap, geom, layout, route, label, paint unchanged over 20 real wheel ticks 0.80 to 1.30 and over a pan; `#vp` transform changed | exact 0 | inside flow, tool library | HOOK `rewrap-on-wheel` |

Visual regression: the scenes of section 7, per data set, against the last accepted set in `shots/<stage>/accepted/`: over 0.5% differing pixels fails and writes both images. `qa/run.mjs` exits 0 only if the whole matrix is green.

## 7. Named scenes

URLs are `lab30<x>-standalone.html#scene=<name>`; viewport 1440x1000; camera is `{scale, cx, cy}` (stage centre on world point).

| Scene | `#scene=` | Camera | Hat, lens, selection | Expect |
|---|---|---|---|---|
| 1 Whole board at Fit | `fit` | fit all cards with 60 padding (clamped to names lo) | all, none, none | band `names` |
| 2 Lend, Borrow, Lend tools | `lend-borrow-33` | 0.33, (1100, 1150) | all, none, none | band `names`; handler, Borrow, Lend tools all visible |
| 3 Borrow rows | `borrow-100` | 1.00, (1566, 406) | all, none, none | band `flow` |
| 4 Threshold | `borrow-127`, `borrow-143` | 1.27 / 1.43, (1566, 406) | all, none, none | `flow` / `detail` |
| 5 Coverage | `design-coverage` | 0.50, (2000, 1150) | design, coverage, none | 30D; `{pending:'30D'}` before |
| 6 Loan selected | `loan-selected` | fit | all, none, `product/lending/entity/loan`, quick look open | 30C; pending before |

## 8. Files (`docs/design/board/labs/lab30/`)

`src/`: `head.html body.html style.css data.js model.js perspective.js specs/<hat>.js geom.js kinds/<kind>.js wrap.js layout.js route.js paint.js ui.js camera.js board-api.js defects.js quick.js` (each JS file <= 400 lines, function <= 80). `build.mjs --stage=A..E` builds `lab30<x>-standalone.html` (+ `-ogy-kb`, `-synthetic` from 30B) with data inline, no server. `qa/`: `run.mjs` (CDP driver), `harness.mjs` (launch, mouse, wheel, sweep), `checks/c01.mjs` to `c15.mjs`, `inject.mjs`, `scenes.mjs`, `sheet.mjs` (contact sheet), `results/<stage>.json`. `shots/<stage>/` (`accepted/`, `current/`, `contact-sheet.html`). `data/` generated KB and synthetic sets. The harness author never imports from `src/`.

## 9. Not frozen here

Router algorithm, hues and palette, icons and card item priority (CARD-SPEC), area layout inside `product`, Names widening (D8: widen to longest title word at 11px, cap 480), perspective tables of hats other than `all`.

## 10. Decisions taken by the contract author (veto list)

1. Areas band lo 0.05, hi 0.20 with layout scale 0.05 (text 220 world): keeps one rule for all bands; its text grows 4x inside the band.
2. Part ids are address suffixes; ports are `<part>@<side>#<slot>`; anchors snapped to even integers, slot pitch 24 world: gives the checker a unique name and a fixed grid.
3. Rows have only W and E ports, at the slot's border at the row centre: matches 29D's inner arrows.
4. Border port takes the nearest side with a free corridor, not just the nearest (Borrow `record` has `refused` below it).
5. Routes with equal resolved ends merge into one rollup route; Scene edges stay per link.
6. Sizes are pixel values times `u` per band (head 10, corner 8, hop 6, chip 17, last piece 22 px at the band's lo): arrows are 10 to 18 px at Flow.
7. Layout gaps raised: G >= 190, vertical >= 120, area >= 480, so a last piece of 22u fits at Names and Areas.
8. Sweep values 0.17 and 0.23 replace 20%, which lies inside a hysteresis window.
9. Port markers are identity only; position truth is the drawn outline or part rectangle (a marker made from the same table would hide the defect).
10. Defects: eight by DOM mutation in the harness, six behavioural through `?defect=` implemented by the builder.
11. Edge ids `eNNN` by sort order; link keys `from>field>to`; `inner` links (`then`) are checked at flow and detail only.
12. One data set per standalone file (no fetch under `file://`); one `src/` tree for all stages, selected by `--stage`.
13. Scene 4 is two URLs; scenes 5 and 6 report `{pending}` until 30D and 30C.
14. Wheel zoom `exp(-deltaY/500)`, camera clamp 0.05 to 3.0.

## Amendment 2026-11-28 (arbitrated while closing 30B)
- C7 at the Areas band: area frames must show titles; a card there is a mark and is exempt unless it shows a title (11u title cannot fit a 16 px card while C4 keeps outlines constant). Names of cards are required in Names, Map, Flow, Detail.
- Scenes `fit` and `lend-borrow-33` land in the Areas band on this board (not Names).
- Pieces are in travel order (from end first). Areas are listed in `nodes()`/`geom()`. A row is any part below a step slot (`step/x/case/y` or `step/x/timeout`). C9 ignores area outlines.
