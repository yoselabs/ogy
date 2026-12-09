# ui: the board front end (TypeScript, pnpm)

The board front end: `ogy serve` serves it at `/`; there is no other front end. Vite builds it into the root of
`src/ogy/web/static/` (`index.html`, `assets/`, `icon.svg`); that build is committed and ships as package data. The chrome is React 19,
Tailwind v4 and shadcn-style components; the drawing engine under `src/engine/` is framework-free (its `paint/` draws the board SVG as React components) and mounted by one React component
(`features/area-board/BoardCanvas.tsx`). The layers and their rules are in [ARCHITECTURE.md](ARCHITECTURE.md) and enforced by `just ui-arch`.
Colours stay in CSS: `src/ui/theme.css` is the one owner of every colour (light and dark through `light-dark()`; the page follows the system,
the header toggle overrides it). The page keeps to `default-src 'self'` discipline: no inline script or style, no import map, no CDN; the
Inter font is self-hosted (Latin subset).

- `src/contracts`: Valibot schemas of `/api/inspection` (schema 2), `/api/standing` and the `/api/events` `version` frame, one file per endpoint,
  parsed at the API boundary only; `derive.ts` checks entries against the document's own ontology. Tested against `tests/fixtures/*.json`.
- `src/api`: conditional-GET loaders, the SSE watcher, `loadSnapshot` (inspection first, then the standing facts of the same version) and the
  TanStack Query `['snapshot']` query that `/api/events` frames invalidate.
- `src/app`: the shell (header with breadcrumb and theme toggle, wouter history routes `/`, `/board/<area>[/<address>]`, `/board/*`,
  `/flow/<address>`, `/waiting`, `/decision/<address>`, `/entry/<address>`, `/walk/<workflow>`, not found) and `providers/` (query client, model, the zustand bridge of the board's view, theme).
- `src/features/<slice>`: `overview`, `area-board` (toolbar, lens panel, canvas), `quick-look`, `search` (the command palette: cmdk in a native `<dialog>`, a MiniSearch index per snapshot), `links` (not found), `entry`, `walk`, `waiting` (the owner's cards: what waits, one decision), `answer` (the answer form: `POST /api/answer`, read-back). A slice never imports another; `app/DecisionRoute.tsx` composes the card and the form. Component tests of the form run in happy-dom (`tests/answer.test.tsx`); `docs/design/board/qa/waiting-check.ts` answers a decision end to end in Chromium against a copy of the tool library.
  `entry` is the page of one entry (`/api/entry/<address>` through its own contract, `contracts/entry.ts`, and the `useEntry` query; the links in and out, the why-chain and the settling decisions come from the loaded document and the standing facts); `walk` steps through a workflow as a person would (`walker.ts` over the engine's `workflowOf` projection; its path is page state, not part of the URL). The quick look has an Open details link (and Walk it on a workflow). Component tests run in happy-dom (`// @vitest-environment happy-dom`, testing-library) over a stubbed `fetch` (`tests/support/app.tsx`).
- `src/ui`: the design system: theme tokens, fonts, Button, Badge, Card, Label, Textarea, RadioGroup, Tooltip, ToggleGroup and Toggle, a native-overflow ScrollArea.
- `src/engine` holds everything below (paths in the notes that follow are relative to it): `graph` (`toGraph`, the one place relations resolve into
  nodes, edges and in/out indexes; pure, no DOM), `registry` (kinds, fields, icons, tones, hats as data), `projections` (pure queries) and the
  drawing engine itself. The engine writes one `BoardView` into a small store and takes `BoardCommands` back; React never sets hat, lens,
  selection or camera.
- The flow view (second rendering slice: five bands of one workflow card, bead ogy-uvd.14; contract: `docs/design/board/labs/lab30/CONTRACT.md`).
  `model` (shared shapes), `bands` (band table, hysteresis) and `text/wrap` (balanced wrap, ported from lab30 with its tests) are leaves;
  `geometry` builds the per-band table as data once (`table.ts`: one table per band inside one outer rectangle that is the same in every band; `head.ts` and `slots.ts` are the recipes (Areas: a mark; Names: the name; Map: sentence, starter, counts, step blocks; Flow: rows; Detail: conditions, effect badges, handler chips); `blocks.ts`: text wrapped once, chips; `ports.ts`: which part and side each
  link end attaches to, slot k at pitch 24, and the router's input); `router` is the `Router` interface (boxes with ports in, orthogonal
  polylines with hops out) with an ELK implementation that runs in a Web Worker (`elkWorker.ts`, `workerRouter.ts`); `paint` is typed React SVG (keyed components, memoised per card and edge)
  that only reads the table and the routes (no style attribute); `camera` is d3-zoom as one transform on `#vp`; `views/area/board.ts` mounts them. dependency-cruiser enforces it: paint never imports the router, geometry never imports
  paint, the router sees only `model`. The camera range is the contract's 0.05 to 3.0; a band change (`bandOf`, hysteresis 1.05 up and 0.95 down) paints the new band's table as a layer that fades in over 150 ms by class (`views/layers.ts`), `settled()` resolves when the old layer is gone. Routes are computed once per linked band (Flow, Detail) at mount, never on a zoom. When `/api/standing` fails, the page keeps its structure and shows `standing unavailable: <reason>`.
- The area board (third slice, `/board/<area>`, `views/area/*`): every card of one area (both layers: product above software) in one world,
  five bands, arrows between cards. `projections/cards.ts` projects the cards and links (per-kind items from `registry/recipes.ts`, a status word
  from the standing facts); `geometry/recipes/*` is the per-kind card recipe (`note.ts` is the generic card, any kind without a row gets it with
  a visible "no view hint" mark; `workflow.ts` wraps the frame of `table.ts`): one outer size per card, geometry per band. `geometry/layout.ts` is
  the `Layout` interface with the Product layout (a second one, Joined, is another entry), `geometry/world.ts` the band tables of the whole
  layout (areas are nodes of kind `area`), `geometry/border.ts` the border ports of steps and rows, `geometry/worldPorts.ts` the ends, slots and
  roll-ups of the links. `router/grid.ts` is a second `Router` (orthogonal A* on a grid with walls and stub walls); the world is one request
  per band, each workflow's `then` links one ELK request in the worker. The search only chooses which corridors a route uses; channel routing
  then gives every interior run its own track (ported from lab30's `channels.js`): `router/runs.ts` (how far a run may slide: neighbours keep
  a corner, nothing meets a box or starts to cross one more end run, no crossing of an end run within 25u of its box), `tracks.ts` (exact
  packing of one line for a fixed order: leftmost and rightmost bounds, widest pitch 24u down to 6u), `channels.ts` (conflicting parallel
  runs chained into channels, ordered by where their legs turn, then packed), `tidy.ts` (jogs and spurs removed). `router/hops.ts` finds
  every crossing of two different edges across all pieces of a band (`views/area/crossings.ts` runs it over the outer and the inner pieces
  together): one hop per crossing spot, hosted by the run all the routes there cross, radius 6u cut to the room (>= 3u or the crossing is
  reported). A border end whose straight way to the border meets another slot in a band takes a dogleg through the gap after its slot
  (`geometry/border.ts`, `detour`); ends that would stand within 24 of each other on one side take one height (`alignJoins`). `views/area/assemble.ts` does all of it once; `focus.ts` (hover lights,
  click focuses and dims, Esc clears; classes only), `quicklook.ts` (a popover one band deeper than the canvas, zoom-to-this, Backspace, pin)
  and `api.ts` (`window.__board`) sit on it. `/flow/<workflow address>` is the board of that workflow's area with the workflow selected and centred (the single-workflow view of slices 1 and 2 is gone: the board covers it). `/board/*` is every area of every layer but the constitution on one board, the stress board. The area line under the toolbar names the area and shows the areas its area entries say it is unlike (`unlike`) as pills linking to their boards. A hat switch that moves the cards (Joined) moves the camera with them, so the selected card stays under the same screen point. The waiting lens marks a step that stands in the reach of what a waiting decision's options set (two directed closures over every link and the part-owner link, the same as `ogy impact`). `/` is the overview: every area with its counts and its waiting and owed standing, a link to its board (an area with no card says `no cards`), and `every area on one board`.
- Hats and lenses (fourth slice, bead ogy-uvd.14; the same board, `views/area/*`): a hat is a `PerspectiveSpec` in `registry/perspectives.ts` (data:
  per kind card, row, chip or hidden; per link field arrow, roll-up, chip, quick-look line or inner; the lab's tables, ported with their 14 tests in
  `tests/perspectives.test.ts`). `projections/perspective.ts` is the one place a link finds where it lands (an arrow a route of the layout carries, a
  chip on a card, a quick-look line: nothing lost, C14); `views/area/hatModel.ts` selects the hat's cards, the members of the routes that land, and
  the chips from tables already built, cached per (hat, layout, band). The hats are Business, Design, Build, Operate and All (keys 1 to 5); Design,
  Build and Operate stand on the Joined layout (`geometry/joined.ts`, a software lane under each row of workflows; another entry of
  `geometry/layouts.ts`), built once with its routes in the background after the first paint. A hat switch fades the new layer in by class, keeps the
  camera and the selection (a card the hat hides stays as a ghost with a `.ql-note`), and repaints no route. A lens (`projections/lenses.ts` for the
  facts, `lensMarks.ts` for the marks, `paint/lens.ts`) is a separate mark layer that recolours and moves nothing: coverage (steps nothing serves or
  performs), waiting (decisions the standing facts say wait, and what they set) and one workflow (its steps in order with their carriers); a lens
  whose data is absent is refused with a visible reason in the toolbar. `views/area/chrome.ts` is the toolbar (band, zoom, Fit, hats, lenses), the lens
  panel and the note. `?defect=clear-selection-on-hat` and `?defect=drop-field:<word>` are the hooks the harness uses against C12 and C14; `window.D`
  holds the area's links for C14. Scene `design-coverage` (`__board.scene` or `#scene=design-coverage`) is the Design hat with the Coverage lens at 0.5.
- Scale (bead ogy-uvd.14, `docs/design/board/qa/scale-*.ts`, numbers in the bead): the grid router runs in a pool of workers (`router/gridPool.ts`, `gridWorker.ts`; at most six, none on the page thread; `gridGraph.ts` is the grid itself, `grid.ts` the search over it; `views/area/edges.ts` and `ends.ts` are the band's arrows and where each ends) and the five bands of a layout route side by side. Only the band the board opens on is routed before the first paint (`assembleArea`'s `first`); the others warm in the background, and `__board.ready` is all of them plus the Joined layout. A zoom into a band whose routes are not there yet keeps the band it has and looks again when they are. The grid search runs in windows (the two ends, half their span and eight stubs of room, then three times that, then the whole grid; only on grids of more than 150000 cells), greedily on the large ones, with a heap on typed arrays, a cap of 400000 states per search and a time budget of 4 s per call: a route still open then takes the straight fallback and is counted (`stats.fallbacks`, `stats.failed`). ELK, for the `then` links inside a card, may refuse a card (a box moved sideways): that card is routed by the grid router and `elk:<card>` is listed in `stats.failed`. `findHops` finds crossings by bisection and groups them by spot.
- Prove it with the independent harness: `just ui::build`, then
  `QA_TMP=/var/tmp CHROME=<chromium> node docs/design/board/qa/lab30-adapter.ts -- --checks C1,C2,C3,C4,C5,C6,C7,C8,C9,C10,C11,C12,C13,C14,C15 --expect-hooks`
  (the adapter serves the committed build and the tool-library documents and opens the lending board, `[area]` picks another; `?defect=reroute-on-wheel`,
  `?defect=rewrap-on-wheel`, `?defect=hover-redraw`, `?defect=panel-fixed-detail`, `?defect=clear-selection-on-hat` and `?defect=drop-field:serves` are the behavioural defect hooks). `lab30-adapter.mjs --serve` only prints the URL, for a look. `--data=real` serves this repository's own knowledge base (read once with `ogy.web.serve` into `QA_TMP/ogyui`), `--data=synthetic` the lab's 300-card set turned into an inspection (`qa/kb-docs.ts`), `--data=tool` (default) the tool library; the area argument picks the board (`inspection`, `ontology`, `*`). `qa/scale-measure.ts <data> <area>...` prints boot, route and warm times and the cost of a wheel step, with screenshots at 12, 25, 50 and 100 percent (`--shots DIR`); `qa/scale-profile.ts` the page thread's top functions; `qa/scale-text.ts` what the page says.

Commands (from the repo root; pnpm and node are pinned in `.config/mise.toml`, no global install): `just ui::install` (the gate installs on its own), `just ui::build`,
`ui::test` (vitest, node, with the coverage floor in `vitest.config.ts`; it only rises), `ui::types` (tsc strict), `ui::lint` (biome),
`ui::deps` (unused deps and exports), `ui::arch` (dependency-cruiser: layer edges, no cycles, no orphans), `ui::spell` (typos; domain terms in
`.config/typos.toml`), `just ui::build-check` (fails on a stale committed build). `just check` runs all of them; prek runs biome and typos on staged ui files. After changing a kind or field in the ontology, refresh the test documents with
`OGY_UI_FIXTURES=1 just test tests/test_ui_fixtures.py`.

Add by data, in `src/engine/registry/`: a kind is a row in `kinds.ts` (icon, tone, family, rank); a field role is a row in `fields.ts`; a hat is an
entry of `perspectives.ts`; a tone needs a `--color-tone-<name>` token in `src/ui/theme.css`. Without a row a kind still renders, with the default
view and a visible "no view hint" mark. Search palette in a real browser (real keys and clicks, first-search timing, screenshots): `node docs/design/board/qa/search-check.ts`. The QA scripts in `docs/design/board/qa/` are TypeScript run by node's type stripping (`node file.ts`, no build step; only erasable syntax: no enums or parameter properties) and are type-checked by `just ui-typecheck` (`ui/tsconfig.json` includes them; the lab30 harness they call stays `.mjs`, imported with `allowJs`). Real-browser smoke check: `node docs/design/board/qa/app-check.ts` (needs a runnable Chromium;
`CHROMIUM=<path>` overrides the default).
