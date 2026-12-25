<!-- Fable (read-only advisor), 2026-11-28, answering the owner's call for a systematic rendering strategy; see docs/thoughts/owner-inputs.md -->

# Board rendering strategy: one geometry, ports, perspectives, checks

Prototype code, screenshots and check scripts under `docs/design/board/{labs,qa,shots}` were removed on 2026-12-25. Paths to them below are read at [commit 69a00dab8420](https://github.com/yoselabs/ogy/tree/69a00dab8420/docs/design/board).

Read-only design; nothing was written to the repo or the KB. Every design choice is a **proposal** for the owner (list in section 7).

How it was checked: I read the lab 29C and 29D sources and drove both standalone files in headless Chromium at nine zoom values (throwaway probes, not in the repo). "Measured" means that.

Words used here that the ontology does not define:
- **World space**: the board's own coordinates. Zoom only changes how many screen pixels one world unit takes.
- **Band**: a range of zoom in which a card shows the same content (today: Map, Flow, Detail).
- **Part**: a named piece of a card: its header, a step slot, a row.
- **Port**: a named point on the border of a card or part where an arrow may attach.
- **Geometry table**: for one band, the rectangle of every card, part and port. One table, read by both the drawing code and the arrow router.
- **Hop**: the small arc where one arrow jumps over another.
- **Hat**: a point of view (business, design, build, operate). A filter, never a permission (ontology-redesign M2).
- **Lens**: a question asked inside a hat (for example "what is not covered"). It recolours and highlights; it never moves cards.
- **Perspective**: hat + lens + band.
- **Roll-up**: an arrow between two parents that stands for real links between their children.
- **Scene**: a named, saved view (hat, lens, camera, selection) for review.

## 1. Root causes

| # | Owner's item | Cause in the code |
|---|---|---|
| 1 | Words break mid-word at Fit | `lines()` in `src/core.js` cuts a word letter by letter when it is wider than the line (`while(measureText(w).width>width…) w.slice(0,k)`). At 26% a card is 75 to 86px wide; ten titles have a word wider than that (measured: "members", "Reminder", "condition"). No wrap rule can fix that width; see 2.3. |
| 2 | Close loan, Remind, Notify are icons only | `workflowMap()` in `src/cards.js`: `if(W<150||H<56)` returns a filled rectangle with an icon. Measured at 26%: exactly those three. Also `frameHead()` draws both lines of a wrapped title at the same y (22), so a long workflow title would overprint itself. |
| 3 | No quick look | `ui.js`: hover shows `entryHtml()` (a text list, always built from Detail items); click fills `#card` with the same text. Neither uses the card renderer, neither follows zoom. |
| 4 | No hops | 29C `pathD()` in `src/route.js` has none. 29D added them (`computeHops` in `route2.js`), at a fixed world size, so they shrink to nothing when zoomed out. |
| 5 | Arrow does not touch its box | `noteSvg()` in `src/draw.js` draws a card's height as `min(H, content height)/scale`, which changes with zoom. `routeAll()` in `src/route.js` attaches arrows to the fixed model height `b.h`. Measured: the "Lend tools" card is drawn 76 to 194 units tall against a model height of 206; at 33% 22 of 84 arrow ends float off their box, at 134% 23 of 84. His arrow is the handler Lend to Borrow (`performs`): at 33% it starts 34 units below the drawn Lend box. Borrow to Lend tools floats by 37. 29D has the same defect (17 and 20 of 80). |
| 6 | "I would hate arrows recalculated on zoom" | Not a defect in the routes: `routeAll()` runs once at start; measured, the route points are identical at all nine zooms. What does change on every wheel tick is everything else: `draw()` rebuilds the whole SVG, re-wraps all text in screen pixels, re-hugs card heights, re-places edge labels (`placeLabels()`, 30 to 42 labels depending on zoom) and resizes arrowheads (`apply()`). The boxes move under still arrows. His instinct (boxes keep position and proportion) is the fix. |
| 7 | Hover an arrow: highlight, no dimming | 29C has no hover handler for arrows; highlight exists only on click through `select()`, which redraws everything and dims the rest. 29D hovers cards only (`mouseover` on `.blk`) and its `applyFocus()` always dims the others to 25%. |
| 8 | Line enters the side of the arrowhead | Arrowheads are SVG markers sized in screen pixels (`12/scale`, `apply()` in `draw.js`). The last straight piece of an in-frame arrow is 8 to 12 world units in Borrow (router `at()`, cell 6, pad 7). Below about 150% the head is longer than that piece, so the rounded corner sits inside the triangle. Seen in a 4x screenshot at 100%. |
| 9 | Rows compact at 134%, arrows keep old positions | In-frame arrows start at `bt.y`, the Detail row position computed in `src/model.js`. At Flow, `flowSlot()` in `src/detail.js` lays the rows again at a 22px screen pitch. Measured: at 80%, 100% and 134%, 10 to 12 of 12 row arrows start off their row, by up to 220px. At Detail, 0 of 12. |
| 10 | No strategy for perspectives | There is no perspective anywhere. Which kinds get a card (`addNote` calls), which links become arrows (an allow-list in `model.js`) and the area names (`'product/lending'` in the layout) are fixed in code. |

**The one cause behind 5, 6, 8 and 9.** Geometry is computed twice. The router reads one set of numbers (`b.h`, `bt.y`, world-sized last legs). The drawing code computes another set on every zoom tick (hugged heights, 22px rows, pixel-sized heads). Nothing forces the two to agree.

**Why the checks passed.** 29C's audit tests that an arrow does not go *into* a block (path points against block rectangles); no check in either lab tests that an arrow end *touches* its block or its row. 29D's new audits read route points from the model. Section 5 fixes the class: every check measures the drawn page against the geometry table.

Lab 29D already answers item 4 (apart from hop size) and half of item 7. No owner feedback on 29D is on file.

## 2. The rendering architecture

A pipeline of seven stages. Each stage is a pure function of the one before it, has one owner module and guarantees named invariants.

Model, perspective, card geometry (per band), layout, routes (per band), paint, interaction. Validation reads the painted page and the tables.

### 2.1 Data structures

```
Model        entries: Map<address, Entry>; links: [{from, field, to}] with real addresses (rows and
             steps too, never pre-merged to a block); computed: readiness, work left, review status.
PerspectiveSpec (data, not code)
             {hat, layout: 'product'|'joined', kinds: {kind: 'card'|'row'|'chip'|'hidden'},
              links: {field: 'arrow'|'rollup'|'chip'|'quicklook'}, cardItems: {kind: {band: [item ids]}},
              colourBy, greyWhen, lenses: [...]}
Scene        nodes: [{id, kind, parent}]; edges: [{id, from, to, field, facts: [...]}]
CardGeom[band][node]   LOCAL coordinates, world units:
             {w, h, parts: {partId: rect}, ports: {partId: {side: point}}, texts: [{src, lines, rect, px}]}
Layout[layoutId]       {rect: {node: {x, y, w, h}}, areas: [...]}          world coordinates
Routes[layoutId][band] {edge: {pts, from: {node, part, side}, to: {...}, hops, head, label}}
ViewState    {camera: {scale, tx, ty}, band, lens, hover, selection, pinned}
```

### 2.2 Stages and invariants

| Stage | Owner | Guarantees |
|---|---|---|
| Model | `model.js` | One entry, one identity. Links keep their true ends. |
| Perspective | `perspective.js` + spec tables | Output depends only on (model, hat). Every link is an arrow, a roll-up count, a chip or a line in the quick look; none vanishes. |
| Card geometry | `geom.js` (kind builders plug in) | `w` and `h` of a node are the same in every band. Every part and port is inside the card. Text never breaks inside a word; the title is present in every band. |
| Layout | `layout.js` | No overlap. Rectangles never depend on zoom, hover or selection. |
| Routes | `route.js` | Every arrow end is a port from the table. Last straight piece is at least head length + corner radius + 4. Every crossing has a hop. No arrow passes through a card or a text rectangle. |
| Paint | `draw.js` | Draws only what the tables say. Every drawn card, part and arrow end carries `data-node`, `data-part`, `data-port`. No measuring, no wrapping, no routing here. |
| Interaction | `ui.js` | Changes classes, the camera and the active band. Never geometry. |

### 2.3 Decisions, with reasons

**D1. Discrete bands; one geometry table per band.** Proposed bands: Areas (under 20%), Names (20 to 45%), Map (45 to 75%; 45% is where a card passes 140px, the labs' present limit for body text), Flow (75 to 135%), Detail (135% and up), with hysteresis so a threshold does not flicker: the band is a function of the scale and the band before (go up at threshold x 1.05, down at x 0.95). A finite set of states can be checked exhaustively. GraphMaps states the same goal: node positions and edge routes should not change between zoom levels, to keep the reader's mental map.

**D2. A card's world rectangle is fixed for all bands and all zooms. Content fits the box; the box never fits the content.** This is the owner's "retain position and ratio". Size is what the richest band needs (29C's `sizeBlocks()` already computes that); "cards hug their content" is dropped, because hugging is what detached the arrows. The cost is some empty space in a few cards at some bands. The item list fills by priority, so it is small.

**D3. Inside a band, content is laid out once and scales with zoom like a picture.** Text is wrapped at the band's lowest zoom at 11px, so it is never under 11px and grows to about 20px at the band's top (the bands span a factor of 1.7 to 2.2). Then nothing re-wraps and no row shifts while zooming; at a band threshold the content cross-fades (150ms) to the next band. This is why zoom can be a single `transform` change. The alternative, text at a constant pixel size, forces a re-wrap on every wheel tick (today's behaviour). This is my one question to the owner.

**D4. One layout per hat layout, not per band.** A layout per band would move boxes when zooming, which is the recalculation he rejects. Bands change what is *inside* a fixed box.

**D5. Routes are computed per (layout, band), all bands up front, and never on zoom.** Why zoom must not reroute: the picture stays a map he can remember; a wheel tick costs one transform, not a path search per arrow; the checks can cover every state. Card-to-card arrows attach to the card border, which D2 makes identical in all bands, so most routes are the same in every band. Only arrows to parts differ.

**D6. Arrows connect children, with a fallback chain: row, then step slot, then card.** An arrow whose true end is a row (`performs`, an effect, `then`) or a step (`serves`, `actor`) is routed in two pieces. The outer piece ends at a port on the workflow frame's border; that port is fixed for all bands. It sits where the centre of the part's step slot projects onto the nearest side of the frame, nudged to stay 12 units from other ports. The inner piece runs from the border port to the part, using that band's table, and is drawn only in bands where the part exists. At Map and Names the inner piece is not drawn and the arrow simply ends on the frame, in the same place. Arrows of several children that reach the same border port merge into one roll-up with a count. ELK calls this a hierarchical port; I take the idea, not the library.

**D7. Arrowheads, hops and label chips are sized in world units per band**, so they are 10 to 18px on screen across the band. The head is a triangle drawn by us at the port (tip on the border, shaft ends at the triangle's base), not an SVG marker. The router's minimum last piece (table above) makes item 8 impossible. Labels are placed once per (layout, band), not per redraw.

**D8. Names always win.** In every band every card and frame shows its title. In the Names band a card is title only: no icon, no kind word; kind is the fill colour. Wrapping is balanced: break only at spaces and after hyphens, use the fewest lines, then even out line lengths. A word is never carried over to the next line in pieces: geometry first lowers the title size to the 11px floor, and the layout widens the card to the longest title word at that size plus padding, up to a cap of 480 units. Last resort, for a word wider than the cap: the title ends in an ellipsis, marked `data-trunc`, full name on hover. Fit never zooms below the Names band's lower limit; a bigger board fits at the Areas band, where area frames carry names and counts.

**D9. Hover lights, click focuses.** Hover an arrow or a card: its arrows go full colour and thicker, labels show, nothing else changes (class toggle, no redraw). Click: the same, plus everything unrelated dims, and the quick look opens. Esc clears.

### 2.4 What is recomputed when

| Event | Model | Perspective | Card geometry | Layout | Routes | Paint |
|---|---|---|---|---|---|---|
| Wheel zoom inside a band | | | | | | transform only |
| Zoom crosses a band | | | | | pick the stored table | swap content, cross-fade |
| Pan | | | | | | transform only |
| Hover, select, pin | | | | | | classes only |
| Lens change (same hat) | | | | | | classes and colours |
| Hat change, same layout | | yes | changed cards | | changed arrows | animate |
| Hat change, other layout | | yes | yes | yes (cached per hat) | yes (cached) | animate |
| Window resize | | | | | | camera only |
| Data change | yes | yes | changed cards | yes; keep old positions where possible | yes | animate |

## 3. Perspectives

Two axes. **Level** answers "how much of each thing". **Hat** answers "which things, and what about them". Every hat has every level.

### 3.1 Levels (same for every hat)

| Band | Question | A card shows | A workflow shows | Arrows |
|---|---|---|---|---|
| Areas | Where is the part I need? | area frame: name, counts by kind, readiness bar | nothing inside | one roll-up per pair of areas, with count |
| Names | What is here? | title only, kind by colour, status dot | frame + title | card to card, no labels |
| Map | What is each thing? | CARD-SPEC Map column | title, starter, counts, ends | card to card, labelled |
| Flow | How does it work? | CARD-SPEC Flow column | steps, ends, row names | + to steps and rows |
| Detail | What exactly, and why? | CARD-SPEC Detail column | screens, rows, effects | same as Flow |

### 3.2 Hats

| Hat | Focus question | Kinds as cards | Arrows drawn | Rolled up or shown as a chip | Not on the canvas (links stay in quick look) | Emphasised on cards | Greyed | How layers join |
|---|---|---|---|---|---|---|---|---|
| **Business** (analyst, product owner) | What does the product do, for whom, and what waits for my answer? | goal, capability, actor, workflow, entity, quantity, enum, product rule, product decision | `realizes`, `for`, `calls`, `event`, effects, `sets` | `actor` and `constrains` as chips; "carried by n" count on a step | all software kinds, `src`, `proof`, work | `says`, gaps in business words, open questions | nothing; a waiting entry gets a status dot | software is not shown; one count chip per step |
| **Design** (solution architect) | What carries each step, what is not covered, which software decisions are open? | all business cards + interface, handler, dependency, setting, software rule, software decision | `serves`, `performs`, `uses`, `shows`, `accepts`, `realizes` (dependency to actor), `calls` | `satisfies`, `constrains`, `default` as chips | `because`, `src` (in quick look) | coverage gaps (red dashed hole), open software decisions | product parts that wait on a business decision, with the reason (computed readiness, M4) | aligned bands (layers-poc C): each software card sits under the step it serves |
| **Build** (software engineer) | For this slice: what do I build, with what, how is it proved? | interface, handler, dependency, setting, rule; the workflow they serve as context | `performs`, `uses`, `serves`, `satisfies` | product links as chips | goal, capability, business decisions | `invoked_as`, `src`, `proof`, work words (unbuilt, changed, unused) | product cards (context only); slices not ready | same layout as Design, emphasis reversed |
| **Operate** (AI-factory operator) | Which slices are ready, running, blocked? | areas and workflows only | roll-ups between areas | everything else as counts | card detail | readiness, work left count, waiting count | nothing | same layout as Design, opens at the Areas band |
| **All hats** (one person) | Everything, one hat at a time | the Design set | the Design set | | nothing is forbidden | hat switch on keys 1 to 4 | per current hat | Design layout |

Lenses inside a hat: Coverage (uncovered steps and rows), Waiting (what needs the owner), Work left, One workflow (an IcePanel-style flow: its steps light up in order with what carries them; nothing moves), Impact of a decision (`sets` targets lit).

### 3.3 Cheap and expensive switches

- **Lens change: cheap.** Colours and classes on the same layout. Instant, no animation beyond a 150ms colour fade.
- **Business to Design: the only expensive switch, made cheap by design.** I propose exactly two layouts. *Product*: 29D's left-to-right flow. *Joined*: the same product rows, with a software lane opened under each workflow row (layers-poc C; its finding was that C shows the gap without clicking, with 1 to 3 short vertical links). Product cards keep their x and their order; rows only move down. Design, Build, Operate and All hats share the Joined layout, so switching among them is data selection only.
- **Animation.** Arrows fade out (100ms); cards present in both layouts slide to their new place (300ms); new cards fade in; arrows of the new stored route table fade in. Routes are never animated. The selected card stays selected and stays under the same screen point; if the new hat does not show it, the selection moves to its nearest shown owner and the quick look says so.
- Software with no step (settings, shared rules) floated at the edge in the POC. Proposal: a "not tied to a step" lane at the right of each software band.

### 3.4 What to take from others

| Source | Take | Do not take |
|---|---|---|
| **IcePanel** (search summaries of its docs) | One model, many views. Tags as perspectives: colour, focus or hide by tag on the same diagram; hiding an object hides its connections. Flows drawn over the existing diagram. These are our lenses. | Hand-placed diagrams per level; software only, no product layer. |
| **ArchiMate** (from memory, not re-checked) | A viewpoint is a declared table: stakeholder, concern, allowed element and relation kinds. Our `PerspectiveSpec` is that table. The layered viewpoint is our Joined layout. A derived relation is valid only if a chain of real relations exists: our roll-up rule. | The fixed catalogue of some 25 viewpoints, its notation, its vocabulary (the ontology's words stay). |
| **C4** | A fixed, small set of named levels, each with one question; not every level is required. | Its level names and its software-only scope. Product and software are hats, not zoom levels (design-views 2.1 said the same). |

## 4. Quick look

One renderer serves the canvas, the hover card and the quick look panel. `CardGeom` is in local coordinates, so any entry can be drawn at any band anywhere, with its inner arrows.

- **Hover card.** After 300ms on a card or a chip, a floating card shows that entry **one band deeper** than the canvas (Names shows Map, Map shows Flow, Flow shows Detail). Read only. It never dims anything. It leaves with the pointer.
- **Quick look panel** (bottom right, about 420 by 360px, resizable). Click a card: the panel shows it one band deeper than the canvas, fitted to the panel. A workflow at Names or Map shows its steps and inner arrows.
- **It follows zoom.** Its level is always canvas band + 1. When the canvas reaches Detail, or the card on canvas is already larger than the panel, the panel switches to what the canvas cannot show: connections in and out, grouped by the ontology's field word (each one clickable), then answers, `because`, `src`, `proof`. So the panel never repeats the canvas.
- **Level stepper.** `-` and `+` in the panel look one band up or down without moving the canvas.
- **Zoom to this.** A button and the Enter key: the camera animates to fit the entry at the band the panel shows. Backspace returns to the previous camera (a camera history of 20).
- **Pin.** Keeps the panel on this entry; a second panel stacks above it for the next selection, to compare two. At most one pin.
- **Quick zoom (a lab trial).** Hold Space over a card: the canvas zooms to it; release: it returns.
- Clicking a part (a step, a row, an attribute) selects the part; the panel shows the part in its parent, parent dimmed.

## 5. Validation strategy

**The rule: a check measures the drawn page against the geometry table. Never model against model.** Paint tags everything (`data-node`, `data-part`, `data-port`, `data-edge`, `data-src` on wrapped text), so a check can ask the browser where a thing really is.

Every run covers: 5 bands, the hats built so far, 3 data sets (tool library; this repo's KB, 20 areas plus the constitution by `ogy status`, about 850 entries by the research note; a synthetic set of about 300 cards and 40 workflows with one-word titles, 30-letter words and 12-row steps), viewports 1440x1000 and 1024x700. Zoom sweep, up and then down: 20, 26, 33, 42, 48, 60, 70, 80, 100, 127, 143, 170% (both sides of each threshold, outside the hysteresis window), then a window resize, then again. Real mouse and wheel through CDP, as the labs do now.

| Check | How it is measured | Defect injected to prove it |
|---|---|---|
| C1 Arrow ends on its port | the head's tip, and the path's start (`getPointAtLength(0)`), within 1px of the `data-port` element's border, at every zoom | one card drawn 20 units shorter |
| C2 Arrow ends on the right part | the port belongs to the node and part named in `Routes` | rows re-laid at another pitch |
| C3 Shaft enters the head's base | last piece at least head + radius + 4; path end equals the base centre | last piece shortened to 6 |
| C4 Layout stability | screen rectangle of every card divided by scale is constant across the sweep inside a band (0.5px), and card outlines across all bands | one card hugging its content |
| C5 Route stability | hash of every path's `d` is equal inside a band | reroute on wheel |
| C6 No mid-word break | joined lines equal `data-src` after whitespace normalisation; every line ends at a space or hyphen of the source; rendered line width within its box; `data-trunc` allowed only when the word is wider than the cap | the old `lines()` |
| C7 Names present | every card and frame has a visible title of at least 11px in every band, fully inside its box | the icon-only branch |
| C8 Hops | every geometric crossing of two drawn paths has an arc on exactly one of them, at least 6px on screen | hops stripped |
| C9 No arrow through text or cards | path samples against text and card rectangles (29C's audit, kept) | a straight line through a block |
| C10 Hover | real mouse on an arrow: `on` class within 50ms, zero elements dimmed, zero nodes added or removed (mutation observer) | hover calling `draw()` |
| C11 Click focus | unrelated cards dimmed; Esc restores | |
| C12 Hat and lens switch | selection kept; no overlap after the animation; C1 to C9 pass in the new state | selection cleared |
| C13 Quick look | panel band = canvas band + 1 at each band; "Zoom to this" then Backspace restores the camera exactly | panel fixed at Detail |
| C14 Nothing lost | per hat: every model link is an arrow, a roll-up count, a chip or a quick look line | one field dropped from the spec |
| C15 No zoom-time work | call counters on wrap, geometry, layout and route stay at zero during a wheel sweep inside a band | |

Visual regression: screenshots of the six scenes below per data set against the last accepted set (over 0.5% pixel difference fails and shows both).

**What a machine cannot judge:** whether a card shows what he needs first, a layout reads well, the hues are calm, a hat fits a real analyst or architect, the animation feels right.

**How to put that in front of him cheaply: six named scenes**, each a link (`#scene=...`) and one row of a single contact-sheet page built on every run. He reads the sheet in a minute, then opens the lab for the stage's task.

1. *Whole board at Fit* (Names band).
2. *Lend, Borrow and Lend tools at 33%* (the arrow he reported).
3. *Borrow at 100%* (rows and inner arrows).
4. *Borrow at 127% and 143%* side by side (the threshold).
5. *Design hat, Coverage lens* (what carries Borrow; the holes).
6. *Loan selected at Fit* (quick look open).

## 6. Build plan

Each stage is a standalone HTML lab built from lab 29D's sources (hops, hues, the better layout, class-only focus), ending with a machine gate and a named owner task.

| Stage | Scope | Files | Machine gate | Owner's task |
|---|---|---|---|---|
| **30A Geometry core** | `CardGeom` per band (Map, Flow, Detail as today, plus a plain title-only stub under 45% so Fit stays readable), fixed boxes (D2), content scaling inside a band (D3), ports, two-piece routes to rows and steps (D6), own arrowheads (D7), hops in band units, labels per band, hover (D9). Tool-library data. | new `geom.js`; rewrite `route2.js`, `draw.js`; `cards.js` and `detail.js` builders return rectangles instead of drawing; `ui.js` hover | C1 to C5, C8 to C11, C15 with injections | "Zoom from Fit to 170% and back over Borrow, Lend and Lend tools. Tell me any arrow that leaves its box or its row, and whether text growing inside a level is fine." |
| **30B Names and wrapping** | balanced wrap, Names band, title in every band, frame titles, minimum widths, Fit floor (D8) | `wrap.js` (pure), `geom.js` title rules, `layout.js` minimum widths | C6, C7 on all three data sets | "At Fit, read every name aloud. Anything cut, missing or hard to read?" |
| **30C Quick look** | hover card, panel, stepper, zoom to this, back, pin, quick zoom trial | `quick.js`, `ui.js` | C13 | "Without zooming the canvas, tell me what the Otherwise case of Borrow changes. Then say whether you used hover, the panel or Space." |
| **30D Hats and lenses** | `PerspectiveSpec` tables, Business hat on the Product layout, lenses Coverage, Waiting, One workflow; hat switch animation | `perspective.js`, `specs/*.js`, `model.js` keeps true link ends | C12, C14 | "As the business person: which steps wait for an answer? Then switch a lens and say if you lost your place." |
| **30E Layers and scale** | Joined layout (aligned bands), Design, Build and Operate hats, Areas band, real KB and synthetic data | `layout-joined.js`, extractor from inspection v2, generator | the full matrix | "As the architect on the ogy KB: find three steps nothing carries, and say what carries `review`." |

**In order:** 30A first (everything stands on the tables), then 30B to 30E.

**In parallel, for Sonnet workers:**
- W1: `wrap.js` with unit tests (pure function), during 30A.
- W2: the check harness C1 to C15 with its injections, written against the `data-*` contract, during 30A. A second author is deliberate: the builder must not grade itself.
- W3: the real-KB extractor and the synthetic generator, any time before 30B's gate.
- W4: the perspective spec tables and the "nothing lost" check, as data, before 30D.
- W5: the contact-sheet page and scene links.

The `data-*` contract and the `CardGeom` / `Routes` shapes of section 2.1 must be frozen before W2 starts.

## 7. Risks, what I could not verify, and what to record

**Risks**
- D3 shows text from 11 to about 20px inside a band. If the owner dislikes that, the fallback is more, narrower bands (same architecture, more tables).
- D2 leaves empty space in some cards. Fallback: two card sizes (Names and Map; Flow and Detail), at the cost of a second layout and a slide at one threshold.
- Scale. The grid router is per arrow; five bands times two layouts on 850 entries is untested. Mitigations: route only the inner pieces per band, do it in a worker, draw only what is on screen.
- At 850 entries card-to-card arrows will be too many at Names and Map. Roll-ups per area pair are specified, not tested.
- Aligned bands were tested with one area and six steps. A software area that serves five product areas (`software/cli`) may not sit "under its step".
- The hats are my reading of the owner's words; no analyst or architect has seen them.

**Not verified**
- IcePanel, GraphMaps, ZMLT and ELK: search summaries only; I did not open the pages. IcePanel "implied connections at higher levels": from memory.
- ArchiMate viewpoints and derivation rules: from memory.
- `elkjs` not tested. It might replace the hand layout for Joined; unknown whether its routes can carry hops and per-band ports.
- Whether `/api/inspection` v2 and `view-contract.json` carry everything a lab needs (work left, review status). `docs/board-data.md` says the adapter keeps all fields; lab 29C's `extract.py` reads the fixture's YAML directly, which is not the route for the real KB. The restored `lab28-ogy` and `lab29-ogy` files show an export once existed; I did not find or run it.
- 29C's full QA script: I read only its edge audit.
- The arrowhead cause: from the code and one screenshot at 100%.
- `critique.md`, `action-plan.md`, `view-architecture.md`, `spotlight-*.md`: outlines only.

**For the caller to record as decisions with a proposal (the KB has no entry for hat, perspective or port; `product-map` is the nearest decision):**
1. Zoom bands are discrete, with one geometry table per band (D1).
2. A card keeps one world rectangle in all bands (D2).
3. Content scales inside a band (D3), or stays at one pixel size.
4. Arrows attach to named parts with the fallback row, step, card; routes are never recomputed on zoom (D5, D6).
5. Every band shows every name; Names band is title only (D8).
6. Hover lights without dimming; click dims (D9).
7. Two layouts, Product and Joined; hats select data; lenses recolour (3.3).
8. Quick look shows one band deeper than the canvas (4).

Sources:
- [IcePanel docs: perspective tags](https://docs.icepanel.io/visual-storytelling/perspective-tags)
- [IcePanel docs: modelling](https://docs.icepanel.io/features/modelling)
- [IcePanel academy: flows and tags](https://icepanel.io/academy/product/communicate-stories-with-flows-and-tags)
- [ELK reference: port constraints](https://eclipse.dev/elk/reference/options/org-eclipse-elk-portConstraints.html)
- [The Eclipse Layout Kernel (paper)](https://arxiv.org/pdf/2311.00533)
- [GraphMaps: browsing large graphs as interactive maps](https://arxiv.org/pdf/1506.06745)
- [Multi-level tree based approach for interactive graph visualization with semantic zoom (ZMLT)](https://arxiv.org/pdf/1906.05996)

**The one question for the owner**

Inside one level, may the text grow and shrink with the zoom like a picture (from 11 to about 20px), so that nothing inside a card moves until the next level snaps in? Or must text always stay one size on screen? Then the words and rows inside cards shift while you zoom, and an arrow to a row can only stay attached by ending on the row's step instead, or by being recalculated on zoom.