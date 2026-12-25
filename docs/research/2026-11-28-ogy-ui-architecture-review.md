<!-- Opus reviewer (read-only on code), 2026-11-28, answering the owner's call: "ogy's ontology will grow and change; views will be added later; what we are really building is a visualization framework for ogy. What issues are in what we build in the ogy UI? We need to fix it all." -->

# The ogy UI as a visualization framework: architecture review and refactor plan

Prototype code, screenshots and check scripts under `docs/design/board/{labs,qa,shots}` were removed on 2026-12-25. Paths to them below are read at [commit 69a00dab8420](https://github.com/yoselabs/ogy/tree/69a00dab8420/docs/design/board).

This review is read-only. It changed no code, wrote nothing to the KB and created no beads. This file is the only file written. Every architecture choice below is a **proposal** for the owner; section 8 lists them so they can be recorded as decisions. Untested by the evals ledger: this is a design review, not an eval.

**Scope, and how deeply each part was read.** I list it so the depth of each claim is clear.
- **Read in full**, shipped: `main.js`, `state.js`, `api.js`, `shell/{router,live,theme,header,rail}.js`, `model/*`, `ui/*`, `views/map*`, `views/flow*` (all of `flow/`), `views/area/{data,parts}.js`, `views/lifecycle/diagram.js`, `views/search.js` and `views/search/index.js`, `graph/*`, `spotlight/{connection,highlight}.js`, `sketch/model.js`, `views/not-found.js`.
- **Read in part or grepped**, shipped: `views/{area,lifecycle,decision,waiting,owed}.js`, `decision/*`, `spotlight/{controller,agent-tab,memory}.js`, `sketch/view.js`.
- Server: `api.py`, `cache.py`, `serve.py` and `standing.py` in full; `boundary.py` (CSP), `spotlight.py` and `answers.py` by their routes.
- Also read: `assets/board/*.css` (grepped), `view-contract.json` (structure), `tests/test_web.py` and `tests/test_web_shell.py`, `justfile`.
- **Lab30, read in full**: `core.js`, `bands.js`, `gen.js`, `model.js`, `kinds.js`, `geom.js`, `layout.js`, `scene.js`, `paint.js`, `camera.js`, `board-api.js`, `ui.js`, `boot.js`, `icons.js`, `build.mjs`, `CONTRACT.md`, `README.md`, the head of `perspectives/perspectives.js` and `perspectives/README.md`, and the head of `data/extract.py`.
- **Lab30, grepped**: `hats.js`, `quicklook.js`, `lenses.js`, `joined.js`, `cards.js`, `routes.js`, `channels.js`, `qa/`.
- **Docs**: the strategy, `owner-inputs.md` (2026-11-24 to 2026-11-28) and `view-architecture.md` 1 and 2 in full. `design-views.md` 3, `critique.md` "Technical foundations", "Verdict" and "The alternative", and `action-plan.md` (a) and (b). `docs/board-data.md` by its headings only; the audiences note A1 only.
- **The KB decisions** `product-map`, `view-contract`, `view-hint-fields` and `map-modes`.

**Path shorthand.** `js/` means `src/ogy/web/static/js/`; `lab30/` means `docs/design/board/labs/lab30/`. All other paths are relative to the repository root.

**What was measured.** I built this repo's inspection document (`ogy.inspect.inspect`: 1626 entries, 285 parts, 911 relations, 2.67 MB of JSON) and timed the shipped model layer in Node on it and on 2x and 4x copies. I checked line numbers with `grep -n`. I did not drive a browser, run the lab30 harness or run a formatter on lab30. Formatted line counts for lab30 are estimates from statement counts, and the text marks them as estimates.

**Words used here that the ontology does not define** (the strategy's words are kept: band, part, port, hat, lens, perspective, roll-up, scene):
- **Core**: code that every view uses and that does not change when a kind, field, view or hat is added.
- **Plugin**: a unit registered with the core (a view, a layout, a lens, a data source). Adding one edits no core file.
- **Registry**: viewer-owned data that says how a kind or a field is shown, with a default for anything not listed.
- **Role**: what a link field means to a renderer ("next step in a flow", "realizes", "effect target"). Code asks for the role and never for the field word.
- **Projection**: a pure function from the graph to the data one view draws (a flow, a lifecycle, an area chain).
- **Measurer**: the one function that tells how wide a text is. The browser gives a canvas measurer; tests give a fixed-metric measurer.

## 1. Verdict

1. **There is no framework yet. There are two applications.** The shipped board (pages, ELK, DOM text, "levels change content, not size") and lab30 (a free canvas, a hand-written A* router, SVG text that scales inside a band) share no module, no data shape, no icon set, no colours and no tests. The KB's newest answer to `product/inspection/decision/product-map` is **pages** (2026-11-22). The labs since then build a **canvas**, and the owner engages with them. Nothing records how the two coexist (bead `ogy-uvd.13` is open).
2. **Adding a kind today means editing about 20 places in two code bases, and forgetting one fails silently.** The `pain` kind (commit `69057ee`, 2026-11-26) touched one UI file, `icons.js`, because a test forced it. Lab30 has never been built on the current KB; its committed data holds 0 pains. Its extractor run today yields 14 pains and 9 principles, and lab30's `addNote` would give none of them a card, without a word. On the shipped board, a mention of any kind without a page (about 240 entries of this KB: rules, terms, goals, capabilities, actors, pains, ...) leads to "Not found".
3. **The shipped board has a live-data bug.** It loads the inspection document once. After any write through the CLI or MCP it keeps the old entries and hides every standing mark until the page is reloaded.
4. **Lab30's extension mechanism is monkey patching in one global scope.** Later stages reassign earlier functions (`select`, `applyFocus`, `computeRoutes`, `applyCamera`), redefine `SCENE.edges` as a getter on global view state, probe with `typeof X === 'function'`, and are spliced into the build at string markers. Each new hat, lens or view makes this worse. Lab30 also cannot run under the board's own CSP. It does not scale either: by its own README the router needs minutes for 288 to 365 cards, and this KB has 1626 entries.
5. **No JavaScript test runs in the gate.** `just board-js` only formats. The checks that exist (CDP scripts, the lab30 harness, `perspectives/c14.test.mjs`, `wrap/wrap.test.mjs`) live under `docs/` and never run in `just check` or `just test`.

**What is worth keeping.** Shipped: plain data projections per view (`views/*/data.js`), the ETag client, one `mention()`, URL as view state, the icon-coverage test, the inspection v2 export with kind descriptors. Lab30: the pipeline idea (model, perspective, geometry table, layout, routes, paint, interaction), discrete bands with hysteresis, ports and two-piece routes, the `data-*` DOM contract, checks that measure the drawn page against the tables with injected defects, `wrap/wrap.js` (pure and tested), and `PerspectiveSpec` as data. The target architecture in section 4 keeps all of these. It rewrites how they are wired together.

**Findings**: 49. Severity: **blocks-growth** 17, **costly** 28, **cosmetic** 4.

## 2. The two code bases side by side

| | Shipped board (`src/ogy/web/static`) | Lab30 (`docs/design/board/labs/lab30`) |
|---|---|---|
| Paradigm | Pages: map, area, flow, lifecycle, decision, waiting, owed, sketch | One free canvas with 5 zoom bands, hats, lenses, quick look |
| Requirement behind it | `product-map` answered **pages** (2026-11-22); critique verdict "wipe the canvas"; action-plan principle 7 "levels change content, not size" | Owner feedback of 2026-11-24 and 2026-11-28 on canvas labs; owner answer "let the text scale inside a band" (D3) |
| Data in | `/api/inspection` v2 + `/api/standing`, adapted by `js/model/adapt.js` | `const D, XN, XE, X` inlined, made by a separate Python adapter `data/extract.py` |
| Modules | 70 ES modules, about 4,900 lines | 27 scripts concatenated into one global scope by `build.mjs`; 174 KB of logic in 1,529 physical lines (up to 573 characters per line) |
| Layout | ELK, from DOM-measured boxes | Hand-written layout, A* grid router, channel routing |
| Drawing | DOM elements plus one SVG layer for edges | Strings of SVG joined and set through `innerHTML` |
| Icons, colours | `js/model/icons.js`; CSS tokens plus hex values in `components-layout.css` | `ICON`, `KI`, `KC`, `NOTE_FILL`, `NOTE_EDGE` in JS |
| Tests in the gate | Python: routes, auth, icon coverage, 400-line cap, CSS budget. No JS is run | None |
| Tests outside the gate | `docs/design/board/qa/*.mjs` (24 CDP scripts) | `qa/run.mjs` C1 to C15, `perspectives/c14.test.mjs`, `wrap/wrap.test.mjs`; the only results in `qa/results/` are fixture runs and an errored lab29d run |

## 3. Findings

Each finding gives its severity, its evidence, the concrete change that triggers the pain, the fix and a rough size (S: under a day, M: 1 to 3 days, L: 3 to 7 days, XL: more). Paths are relative to the repository root. `lab30/` means `docs/design/board/labs/lab30/`.

### A. Paradigm and requirements

**A1. Two renderers on two contradictory sets of rules.** *blocks-growth*
- Evidence: `docs/design/board/action-plan.md` principle 7 cuts "free zoom, scaled text". `critique.md` "Verdict" drops "the pan-zoom canvas as the home". The KB answer `product-map` is `pages`. Lab30 does free zoom and scaled text by owner answer D3 (`docs/thoughts/owner-inputs.md`, 2026-11-28). Bead `ogy-uvd.13` ("decide how the winning lab lands in the real board") is open.
- Trigger: the next view. Nobody can say which stack it goes into, or which rules bind it.
- Fix: one core (data, graph, registry, projections, theme, shell) with two view families as plugins: page views (DOM) and canvas views (SVG). Ask `product-map` again with that as the proposal. Then each rule is scoped to a family: "levels change content, not size" binds page views, and D3 binds the canvas.
- Size: the decision S; the architecture XL (section 4).

**A2. The view registry was designed and never built.** *costly*
- Evidence: `design-views.md` 3.1 to 3.2 specify a registry keyed by `(kind, context, detail, mode)` with a context matrix and an "unsupported kind" inspector. `view-architecture.md` 1 chooses "kind recipes and context composition". Neither code base has one. Each shipped view hand-writes its own composition. Lab30 has one hand-written function per kind and band in `lab30/src/kinds.js` (dispatched by `VIEWS` at `kinds.js:129`). The matrix itself already lacks `pain`.
- Trigger: a new context such as a hover card, quick look, print or a spotlight card. Each one repeats the field choice for every kind.
- Fix: the registry of section 4.3, with defaults derived from the ontology descriptor.
- Size: M (part of R6).

### B. Data boundary and data sources

**B1. The board goes stale after any write: the inspection document is loaded once.** *blocks-growth (a live bug)*
- Evidence: `src/ogy/web/static/js/main.js:55` fetches `/api/inspection` once. `js/shell/live.js` polls `/api/version` and, when the version moves, refreshes only `/api/standing`. Five views then hide standing because the versions differ (`js/views/map.js:110`, `flow.js:89`, `area.js:79`, `lifecycle.js:68`, `decision.js:113`). Only the decision page fetches the inspection again, and only after its own answer (`decision.js:58`, through a fresh client with an empty ETag cache).
- Trigger: a second writer. It already exists: the CLI and MCP write while the board is open.
- Fix: one data manager that owns both documents and refetches both on a version change. It publishes one immutable snapshot `{version, inspection, standing}` that views read, so no view compares versions.
- Size: S to M.

**B2. No adapter boundary shared by both renderers; lab data is a stale side channel.** *blocks-growth*
- Evidence: shipped `js/model/adapt.js` produces one node shape. Lab30 consumes another (`{nodes, edges, areas}` plus `XN`, `XE`, `X`), made by a Python adapter (`lab30/data/extract.py`) and inlined as code (`lab30/src/data.js`, `extras.js`). `lab30/data/ogy.json` (last changed 2026-11-27) holds 1170 entries and 0 pains. Running `extract.py docs/kb` today (into the scratchpad) yields 1626 entries, 14 of them pains. The extractor does not filter pains; the committed data is simply stale, and nothing regenerates it.
- Trigger: any ontology change, or a second data source (history replay, a second KB, a draft overlay).
- Fix: one JavaScript adapter from inspection v2 plus standing to the graph. A standalone file inlines the same JSON documents the server serves and calls the same adapter. Retire `extract.py`, and have the synthetic generator emit inspection v2.
- Size: M.

**B3. Authored fields are spread onto the node and silently shadowed.** *costly*
- Evidence: `js/model/adapt.js:14` puts `...fields` first, then overwrites `id`, `address`, `key`, `kind`, `layer`, `area`, `parent`, `top`, `title`, `says`, `when`, `atype`, `invoked`, `reads`, `fx` and `detail`. A kind field named `key`, `area`, `parent`, `top`, `reads` or `detail` would be lost without a word. Lab-era aliases (`atype`, `invoked`, `fx`, `onid`) leak into the shipped model.
- Trigger: add a field whose name collides (for example `area` on an actor, or `top` on a quantity).
- Fix: keep `node.fields` as its own object and never spread it; drop the aliases.
- Size: S.

**B4. Every view reconciles two documents by hand.** *costly*
- Evidence: the same line `live.state.data?.version === model.snapshot.version ? ... : null` appears in five views (B1). Each view also keeps its own `signature` cache.
- Trigger: a third data source, such as the spotlight session or a draft.
- Fix: the view host passes a consistent snapshot (R9).
- Size: S, inside R2 and R9.

**B5. Three transports, and the push channel does not carry data changes.** *costly*
- Evidence: ETag fetch for the inspection (`js/api.js`); a 10-second version poll for standing (`js/shell/live.js`); server-sent events only for the spotlight (`src/ogy/web/spotlight.py:154`, `js/spotlight/connection.js`).
- Trigger: a live board for a second person, or a faster refresh.
- Fix: the server sends a `version` event on the same SSE stream; polling stays as the fallback.
- Size: S.

**B6. The renderer changes the data it draws.** *costly*
- Evidence: `lab30/src/model.js:4` writes a lab value into Borrow's `otherwise` row (`fx[0].set = {tool:..., renewals:'0'}`, "a lab example"). `model.js:3` merges `XN` and `XE` into `D` at load.
- Trigger: real data. The board would show a value the KB does not hold, against action-plan principle 2 ("the picture never says more than the KB").
- Fix: the graph is frozen after the adapter. Demo values go into a fixture KB.
- Size: S.

**B7. Interface wording travels as API data.** *cosmetic*
- Evidence: `src/ogy/web/standing.py:37` and the lines after it use English sentences as group keys ("proposal says no, nobody has seen it").
- Trigger: change the wording, or translate it.
- Fix: send codes; keep the words in the viewer's words file.
- Size: S.

**B8. Server reads cost O(files) per poll and O(entries) per lookup.** *costly*
- Evidence: `src/ogy/web/cache.py:82` stats every KB file under the lock on every `/api/version` call (each tab, every 10 s). `src/ogy/web/api.py:50` finds an entry by a linear scan. The 2.67 MB inspection document is sent uncompressed: no gzip appears in `src/ogy/web` or in the shelf service package.
- Trigger: a KB of 5,000 or more files, several tabs, or an agent polling.
- Fix: a cheaper change key (directory mtimes or the Git index), an address index, gzip.
- Size: S to M.

### C. Kind and field coupling

**C1. Kind names are hard-coded across both code bases.** *blocks-growth*
- Evidence, shipped:
  - `ROWS` is defined twice (`js/views/flow/data.js:6`, `js/views/flow/facts.js:3`).
  - `CHAIN` (`js/views/area/data.js:4`), `FIRST` (`js/views/map/data.js:4`), `KIND_ORDER` and `LAST` (`js/views/search/index.js:4`, `:19`).
  - `OWNERS` (`js/ui/landing.js:3`); `identity()` special-cases `choice`, `option` and `term` (`js/model/descriptor.js:32-33`); `ownerOf` (`js/views/flow/facts.js:19`).
  - The route patterns (`js/views/flow.js:13`, `lifecycle.js:11`, `decision.js:12`, `area.js:11`).
- Evidence, lab30:
  - `KC` and `KI` (`lab30/src/core.js:11`, `:13`); `NOTE_FILL`, `NOTE_EDGE` and `NOTE_W` (`model.js:88-90`); `VIEWS` (`kinds.js:129`).
  - The kind groups in the layout (`layout.js:33`, `:39`, `:44-45`); `KINDS` (`perspectives/perspectives.js`).
- Trigger: add, rename or split a kind. The kind files already support `renamed:`, `dropped:` and `was:` for `ogy migrate`; the UI has no counterpart, so a rename breaks the views silently.
- Fix: the registry (R6) and roles (C2); a lint rule that forbids kind string literals outside the registry.
- Size: M.

**C2. Field words are hard-coded, while the export already declares them.** *blocks-growth*
- Evidence: `lab30/src/model.js:108` keeps an allow-list of 20 fields that become arrows. `core.js:41` keeps a `FIELD` table, and `perspectives.js` keeps a hand-written `FIELDS` list. In the shipped code, `then` alone appears 34 times; `calls`, `covers_ends`, `serves`, `realizes`, `from`, `to`, `on` and `of` are scattered over six files. Meanwhile `src/ogy/inspect.py:58` already exports `link_fields` for every kind.
- Trigger: add or rename a link field (for example a new `measures`).
- Fix: a field registry with roles (`flow.next`, `call`, `realizes`, `effect.target`, `reference`, ...). Projections ask for roles. Fields with no entry take the default role `reference` and are drawn as a plain labelled link. The coverage test lists every defaulted field.
- Size: M.

**C3. A new kind is dropped without a word.** *blocks-growth*
- Evidence: `lab30/src/model.js:94` (`addNote`) returns when `NOTE_FILL` has no entry for the kind. On today's KB (14 pains, 9 principles merged in by `model.js:3`) neither `pain` nor `principle` would get a card. `principle` even has a colour and an icon (`core.js:11`, `:13`) but no fill, so it is half supported. An unlisted kind falls back to `'hidden'` in the hats (`lab30/src/hats.js:9`). `perspectives.js` `KINDS` lacks `pain`, `principle`, `answer` and `effect`. `pain` landed in `69057ee` and no lab file changed; the loss has not shown yet only because the lab's data was never regenerated (B2).
- Trigger: the next kind.
- Fix: an unknown kind gets the generic card from its descriptor and a visible "no view hint" mark. The gate test checks the registry against `inspection.ontology.kinds`, not against a hand-written list. The perspectives check (C14) runs on the ontology export, not on the links the data happens to hold.
- Size: S on top of R6.

**C4. Layers are hard-coded as `product|software`.** *costly*
- Evidence: four route patterns plus four `get layer()` getters (`flow.js:18`, `area.js:15`, `lifecycle.js:15`, `decision.js:17`); `LAYERS` in `js/shell/header.js:6-7`; the map routes `["", "software"]` (`js/views/map.js:13`). `constitution` has no page.
- Trigger: a new layer, or a page for the constitution.
- Fix: routes and tabs from `inspection.ontology.declared` layers.
- Size: S.

**C5. Only four kinds have a page, yet every mention links to `#/<address>`.** *blocks-growth*
- Evidence: `js/ui/mention.js:17` links every entry to `#/<address>`. The router (`js/main.js:28`) knows map, decision (and options), waiting, area, entity, owed, workflow and sketch; everything else falls to `js/views/not-found.js`. In this KB that is about 240 top-level entries (rule 75, term 34, interface 26, capability 22, pain 14, handler 11, goal 10, principle 9, quantity 9, enum 9, actor 8, dependency 6, setting 4), and a `proposal` part does not match the decision route either. `action-plan.md` (b) promised "`#/<address>` for any other entry: an entry page"; it was not built.
- Trigger: every new kind adds more dead links.
- Fix: a generic entry view as the fallback view (R10), plus a crawl test: every `a.mention` resolves to a view that is not "Not found".
- Size: M.

**C6. The viewer re-derives checker rules in its own words.** *costly*
- Evidence: `lab30/src/kinds.js` computes its own gaps ("a goal no capability realizes" in `goalCard`; "a row that tells a program actor has a handler that uses a dependency realizing it" in `actorCard`). The first is a word-for-word copy of the rule at `src/ogy/ontologies/software/kinds/goal.yml:11`. The copy has already drifted: `goal.yml:14` adds a second rule ("a goal cites its reason with because", from the pain work), and lab30 does not show that gap.
- Trigger: change a `requires` rule. The board then shows a gap the checker no longer reports, or misses a new one, as it already misses the `goal.yml:14` gap.
- Fix: gaps come only from ogy (`standing.work`, check findings). The viewer never evaluates a rule.
- Size: S to M.

### D. Geometry and layout

**D1. Shipped geometry can be computed only in a browser, and ELK is set up twice.** *costly*
- Evidence: boxes are measured from the DOM (`js/views/flow/draw.js` `measured()`; `js/views/lifecycle/diagram.js` `size()`). ELK is loaded by a script tag (`js/graph/elk-layout.js:8`) and also by a side-effect import (`js/views/lifecycle/diagram.js:1`). Two option sets (`elk-layout.js:20-48`, `diagram.js:103` onwards) drift apart.
- Trigger: a third graph view (for example a call graph or an area dependency graph), or a headless layout test.
- Fix: one layout service (R13) with a measurer interface; ELK loaded once, in a worker.
- Size: M.

**D2. Lab30 geometry is code, not data, and is fused with paint.** *blocks-growth*
- Evidence: card content per kind and band lives in `kinds.js`, `cards.js`, `frame.js` and `detail.js`, full of magic numbers (`model.js:21` `SW=190, GX=110, GY=20, PAD=90, HEAD0=156`; `layout.js:3` `G=1000, VG=480, ...`). Card size is found by running the whole renderer up to four times (`geom.js` `sizeNodes`). The geometry table stores rendered SVG strings (`geom.js:59`: `svg: g.svg, textSvg: g.texts`), so "paint draws the table" in fact means "paint inserts strings the geometry stage already made".
- Trigger: add a band, a card item or a kind; change a size; draw the same card in the quick look at another size.
- Fix: card recipes as data, built from a small set of item types; the geometry table holds rectangles and wrapped lines only; paint builds elements from it (R15, R16).
- Size: L.

**D3. The lab30 layout knows one product.** *blocks-growth*
- Evidence: `lab30/src/layout.js:49-50` creates the area frames `'product/lending'` and `'software/lending'` by name. Columns are kind lists (`layout.js:33-45`). The strategy reported this in its item 10, and it is still there.
- Trigger: the real KB (21 areas), or any second product.
- Fix: a layout plugin that reads the areas from the data and the column order from the registry (R18).
- Size: M.

**D4. The lab30 router and boot do not scale.** *blocks-growth*
- Evidence: `lab30/README.md:56`: "the A* router needs minutes on 288 to 365 cards". `README.md:63`: the Joined layout takes about 2.3 s on 37 cards. Routes for every (layout, band) are computed at boot (`boot.js:5`). The 37-card board is 11690 x 6035 world units and does not fit at Fit (README 30B).
- Trigger: the real KB, with 1626 entries and about 400 top-level cards.
- Fix (R19):
  - compute routes on demand per area and band, in a worker, with a cache;
  - draw area roll-ups at the low bands;
  - cull cards outside the viewport;
  - try ELK for the Joined layout before tuning the A* router.
- Size: XL.

**D5. Scenes are code tied to the tool library.** *costly*
- Evidence: `lab30/src/board-api.js:5-7` (`'software/lending/handler/lend'`, `'product/lending/workflow/borrow'`, ...). `CONTRACT.md` 1 and 7 fix tool-library coordinates as normative.
- Trigger: a second data set, or a scene for review on the real KB.
- Fix: scenes as JSON per data set, with a check that their addresses exist.
- Size: S.

### E. State, events, module structure

**E1. Shipped state lives in five places, and two of them disagree.** *costly*
- Evidence:
  - The five holders: `js/state.js`, `js/shell/live.js`, `js/spotlight/controller.js`, the URL, and the mutable `inspection = {error}` object (`js/main.js:24`), plus per-view closures.
  - `state.js` actions `select`, `pin`, `unpin`, `spotlight`, `clearSpotlight` and `camera` are never dispatched; only `applyDocument` is (`main.js:55`, `decision.js:58`).
  - Selection really lives in `?sel` (`flow.js:45`), so `state.selection` is a second truth.
  - `state.js:53` exports a second store that nothing imports.
- Trigger: a view that needs selection or pins (the quick look, compare-two).
- Fix: three owners only. The data manager owns data. The URL owns view state (route, selection, level, hat, lens, camera). The spotlight session owns the agent's state. Delete the dead store parts.
- Size: S to M.

**E2. Route metadata reads the global location.** *costly*
- Evidence: `get layer()` parses `location.hash` (the four lines in C4). A route cannot tell the layer of a path that is not the current one.
- Trigger: a breadcrumb or a search result for another layer; a test of routing.
- Fix: route descriptors that parse a path into parameters.
- Size: S.

**E3. Every view repeats the same mount boilerplate.** *costly*
- Evidence: error check, loading state, standing freshness, a signature cache and subscriptions to two stores are repeated in `map.js:94-137`, `flow.js:34-121`, `area.js`, `lifecycle.js` and `decision.js`.
- Trigger: each new view copies it, and each fix must be made N times.
- Fix: a view host that calls `view.render(host, props)` with a ready snapshot (R9).
- Size: M.

**E4. Keyboard handlers are global and unscoped.** *costly*
- Evidence:
  - Shipped: one handler is installed at module import (`js/views/waiting.js:168`), others on `document` (`js/views/search.js:144`) and on the rail (`js/shell/rail.js:85`).
  - Lab30: `ui.js:32`, `hats.js:107` (keys 1 to 5, no check for a text field) and `quicklook.js:75`.
- Trigger: the canvas inside the shell. Lab30's `1`-`5`, `f`, Enter and Backspace meet the shell's `/`, Ctrl K, `g w`, `j` and `k`.
- Fix: a command registry with scopes, a typing guard and a generated key help.
- Size: S to M.

**E5. Lab30 is one global script with a hidden load order.** *blocks-growth*
- Evidence:
  - `lab30/build.mjs:8` lists 27 files in an order that matters.
  - The globals `N`, `B`, `E`, `R`, `CX` (`gen.js:4`), `VIEW`, `COUNT`, `GEOM` and `ROUTES` hold all state.
  - Feature probes check whether a later stage exists: `typeof CX` (`core.js:26`), `typeof X` (`model.js:14`), `typeof PERSP` (`scene.js:4`), `typeof applyFocus` (`paint.js:43`), `typeof indexRoutes` (`boot.js:5`), `typeof qlSync` (`hats.js:109`).
  - The whole model is computed by top-level statements at load (`model.js:3-110`).
- Trigger: any new stage, hat, lens or view.
- Fix: ES modules with explicit imports; the pipeline as an object created by a function (R14).
- Size: L.

**E6. Lab30 is extended by monkey patching.** *blocks-growth*
- Evidence:
  - Reassigned functions: `hats.js:32` wraps `computeRoutes`; `hats.js:93-94` reassign `select` and `applyFocus`; `quicklook.js:64-67` reassign `applyFocus`, `select`, `clearAll` and `applyCamera`.
  - Redefined data: `hats.js:30` turns `SCENE.edges` into a getter that reads `VIEW.band` and a `_routing` flag; `quicklook.js:82` defines a property on `window.__board`.
  - Stage flags in core code: `paint.js:3` declares `var HATS_ON` and puts hat branches inside paint (`paint.js:33-43`).
  - Build splicing: `build.mjs:14-22` inserts code at the string markers `"const BOOT_MS"` and `"// ===== perspective stage"`.
- Trigger: a second lens panel, a third layout, a second consumer of `select`. Which wrapper runs first decides the behaviour.
- Fix: the core emits events (`selection`, `band`, `hat`, `lens`, `camera`); plugins subscribe and return class maps or overlay layers. The paint code has no hat branch.
- Size: L (inside R14 and R17).

**E7. The DOM is used as state.** *costly*
- Evidence, lab30:
  - Focus and hover find related cards by scanning the edge elements' datasets in the DOM (`lab30/src/ui.js:3-4`, `:11`: `vp.querySelectorAll('.edges.live .edge')` and `e.dataset.fromNode`), not the scene.
  - Hats ask the DOM which band a card is showing (`hasLive`, `lab30/src/hats.js:91`).
- Evidence, shipped:
  - The spotlight finds its targets by searching whatever the current view drew for `data-address`, `data-option` or `data-entry-id` (`js/spotlight/highlight.js:8-11`), marks them with `data-spot`/`data-dim`, and works out "present" from that.
  - Its timing is kept in `document.body.dataset` (`js/spotlight/controller.js:45`, `:103-104`).
  - Selection is applied by walking `[data-node]` (`js/views/flow.js:50`).
  - `j`/`k` find the list through `document.querySelectorAll("[data-waiting-list]")` (`js/views/waiting.js:182`).
  - The map's render cache checks whether tiles exist in the DOM (`js/views/map.js:112`).
- Trigger:
  - A new view that names addresses differently: the spotlight cannot find its targets there, and nothing says so.
  - The canvas, whose cards are SVG groups.
  - Two views on one page (the quick look beside a canvas).
- Fix:
  - Views declare which addresses they show (`view.present(): Set<address>` and `view.reveal(address)`); the spotlight talks to that interface.
  - Focus is computed from the scene, then applied as classes.
  - Keep the `data-*` attributes as an output contract for checks, never as input to logic.
- Size: M (inside R9 and R14).

### F. Rendering technique

**F1. Lab30 paints by string concatenation and cannot run under the board's CSP.** *blocks-growth*
- Evidence: markup strings are built by `TL()` and `ic()` (`lab30/src/gen.js`, `icons.js`) and set with `innerHTML` (`paint.js:27`, plus `hats.js`, `lenses.js`, `quicklook.js`). Escaping is by hand (`core.js:6`). Colours are inline `style="fill:#..."` values computed in JS. The board sends `default-src 'self'; frame-ancestors 'none'` (`src/ogy/web/boundary.py:39`), which blocks the lab's inline `<script>` and inline style attributes in parsed markup.
- Trigger: landing the canvas in `src/ogy/web` (bead `ogy-uvd.13`).
- Fix: build elements with `createElementNS` (or adopt the already vendored lit-html); colour through classes and CSS variables. A test loads the canvas under the real CSP and fails on any violation report.
- Size: L (R15).

**F2. Dead assets are shipped.** *costly*
- Evidence: `src/ogy/web/static/vendor/lit-html.js` is vendored and listed in `tests/test_web.py:24`; no module imports it. `src/ogy/web/static/view-contract.json` (3336 lines, `"status": "Stage 1 adapter; renderer migration is stages 3–8"`) is served (`api.py:76`); no module reads it. Its kind colours repeat lab30's `KC`. The CSS classes `.local-card` and `.compact-card` (`assets/board/components-layout.css:14-15`) are used by no module.
- Trigger: anyone who reads these as the contract.
- Fix: delete them, or generate `view-contract.json` from the registry (R8) and adopt lit-html as the one template helper.
- Size: S.

**F3. The card header exists five times.** *costly*
- Evidence: `js/ui/card-header.js` `cardHeader`; `js/views/flow/head.js` `nodeHeader` (with its own copy of the marks list at `:28`); `js/views/area/parts.js` `head`; the inline header in `js/views/map.js` `tileOf`; lab30 `mnSvg` and `mnHtml` (`lab30/src/core.js:35-39`). Action-plan principle 4 says "one component per thing".
- Trigger: add a status mark (for example "built"), or change the corner word.
- Fix: one identity token with an HTML and an SVG serializer (R12).
- Size: S.

### G. Mechanisms built twice, once per code base

**G1. The same semantics are written twice, and the copies differ.** *blocks-growth*

| Mechanism | Shipped | Lab30 | How they differ |
|---|---|---|---|
| Entry title | `identity()` (`js/model/descriptor.js:29-35`): `title`, then a choice/option label, then a term's word, then the humanized key, with CLI names kept lowercase | `title()` (`lab30/src/core.js:19`): `title`, then for rows and steps "Workflow · row", then `human(key)` | A step is "Ask" on a page and "Borrow · Ask" on the canvas; a term shows its key on the canvas |
| Step order in a workflow | breadth-first from `start` along `then` (`js/views/area/data.js:17`) | rank by breadth-first walk (`lab30/src/model.js:60`) | separate code; unreached steps are handled differently (sorted by key, or rank 0) |
| Lifecycle order | `lifecycleOf` (`js/views/area/data.js:38`) | `entityCard` `order` (`lab30/src/kinds.js:58`) | different start rule (states nothing enters, or the target of a transition with no `from`) |
| Effects of a row | `effectsOf`, `touchedBy` (`js/views/flow/facts.js:22`, `:66`) | `fxBadges` (`lab30/src/model.js:23`) | the lab merges a transition into a create badge; the shipped code does not |
| Edge roll-up | `rolledUp` (`js/views/flow/data.js:85`): same step, target and class | bundles per card pair (`lab30/src/model.js:105-110`) and route roll-ups (`lab30/src/routes.js:92`, `:110`) | three different grouping keys |
| Arrowheads, corners | SVG markers, radius 6 (`js/graph/edges.js:12`, `:34`) | own triangles sized in `u` | the strategy found markers wrong at low zoom (item 8); the shipped flow page still uses them |
| Text wrapping | the browser (CSS) | `wrap/wrap.js` | a page and the canvas break the same title differently |
| Names in prose | authored text is shown as written (`js/ui/authored.js`) | `prose()` swaps hyphenated keys in authored text for names (`lab30/src/model.js:48-49`) | `view-architecture.md` 2 forbids guessing links by replacing words in prose |
| Icons, colours, layout | H1, H2, D1 | H1, H2, D2 to D4 | see those findings |

- Trigger: the same entry seen on a page and on the canvas reads differently. Every rule change has to be made twice.
- Fix: these move into the projections layer (section 4) and are written once. Both view families import them, and node tests pin them down.
- Size: M (inside R3, R12 and R16).

### H. Theme, tokens, icons

**H1. Two icon sets that disagree.** *costly*
- Evidence: shipped `js/model/icons.js` (one glyph per kind, a distinctness test in `tests/test_web_shell.py`) against lab30 `ICON` and `KI` (`lab30/src/icons.js`, `core.js:13`). Goal is a star in one and a target in the other; capability is a hexagon in one and a bolt in the other. Lab30's capability bolt is close to the shipped glyphs for `pain` and `effect`.
- Trigger: landing the canvas; the owner's rule "one name, one icon".
- Fix: one `icons.json` used by the HTML and the SVG serializers and read by the tests.
- Size: S.

**H2. Kind colours are kept in five places.** *costly*
- Evidence: lab30 `KC` (`core.js:11`) and `NOTE_FILL`/`NOTE_EDGE` (`model.js:88-89`); `view-contract.json` `kinds.*.color`; `assets/board/components-layout.css:13-16` and `:48-50` (five kinds, with `!important`, 13 hex values); `assets/board/tokens.css:34-37` (three kinds). There is no light/dark pair for most kinds, and lab30 has no dark mode at all.
- Trigger: a new kind, a palette change, or dark mode on the canvas.
- Fix: a theme table (kind tone, status colours, light and dark) generated into `tokens.css`. Renderers use classes such as `tone-<name>`. Add a contrast check.
- Size: M.

**H3. Lab30 hues are computed at runtime.** *cosmetic*
- Evidence: `calmHue` searches a luminance on every load (`lab30/src/palette.js`).
- Trigger: none for growth; it only costs a few milliseconds.
- Fix: precompute the hues into the theme table.
- Size: S.

### I. Testability

**I1. No JavaScript test runs in the gate.** *blocks-growth*
- Evidence: `justfile:90-94` (`board-js` runs `biome format` only: no lint, no tests, no type check). `docs/design/board/qa/*.mjs` and `lab30/qa/` are not called by `just check` or `just test`. Bead `ogy-ful.31` ("stage 0: executable QA gate") is blocked. The pure modules (`adapt.js`, `views/*/data.js`, `views/search/index.js`, `lab30/wrap/wrap.js`, `lab30/perspectives/*.mjs`) already run in Node; I ran four of them.
- Trigger: every refactor in section 7. Without this gate none of them is safe.
- Fix: `node --test` over the pure layers in `just test`; biome lint in `just check`, plus a small checker for function length (biome has no lines-per-function rule); a Chromium tier (CDP checks, C1 to C15 on fixture data) in `just check-extra` or nightly.
- Size: M (R1).

**I2. Python tests parse JavaScript with a regular expression.** *costly*
- Evidence: `tests/test_web_shell.py:18` reads the `kinds`, `operations` and `marks` objects out of `icons.js` with `re.search`.
- Trigger: any reformat of `icons.js`, or moving glyphs to SVG.
- Fix: glyphs as JSON, read by both (R8).
- Size: S.

**I3. Geometry needs a browser.** *costly*
- Evidence: lab30 creates a canvas at load for `measureText` (`lab30/src/core.js:5`) and measures inside every builder. The shipped graphs measure DOM boxes (D1).
- Trigger: a unit test of a card recipe or a layout.
- Fix: a measurer interface. Node tests use fixed character widths, so geometry can be checked without a browser and only paint needs one.
- Size: S (inside R13 and R16).

### J. Caps (400 lines per file, 80 per function)

**J1. The caps are evaded or not enforced for JavaScript.** *costly*
- Evidence, lab30: the files stay under 400 lines by packing. There is 174 KB of logic in 1,529 lines; the longest line in `quicklook.js` is 573 characters; `extras.js` is 10 KB on one line. `kinds.js` holds about 330 statements in 129 lines. The top-level loop in `model.js:58-86` would be well over 80 lines once formatted (an estimate: no formatter was run).
- Evidence, shipped: the test checks file length only (`tests/test_web.py:118`). `mountSearch` is about 146 lines (`js/views/search.js:11`), `createSpotlight` about 146 (`js/spotlight/controller.js:12`) and `mountDecision` about 115 (`js/views/decision.js:29`).
- Also: the authored-asset budget is 100 KB (`tests/test_web.py:115`). Lab30's logic alone is 174 KB.
- Trigger: porting lab30; any new view written in closure style.
- Fix: biome lint (or a small checker in the gate) for function length and line width; split mount closures into host and view (R9). Revisit the budget only after the port shows what is really needed.
- Size: S for the gate, the rest inside R9 and R14.

### K. Performance at 1000+ entries

**K1. The adapter is quadratic.** *costly*
- Evidence: measured in Node on this repo's document: 171 ms for 1,911 nodes, 651 ms at 2x, 2,099 ms at 4x. The cause is `edges.find` and `nodes.filter` per node (`js/model/adapt.js:63`, `:65`, `:87`). It runs on the main thread on every document change.
- Trigger: a KB twice this size, or a refresh on every write once B1 is fixed.
- Fix: index once in O(N + E) (R3).
- Size: S.

**K2. Change detection serializes every node twice.** *costly*
- Evidence: `js/state.js:11` (`JSON.stringify` of each node, old and new): 21 ms, 46 ms and 75 ms at 1x, 2x and 4x.
- Trigger: frequent refresh.
- Fix: compare a hash per entry. The adapter can compute it once, or the export can carry the fingerprint `ogy show` prints (inspection v2 has none per entry today).
- Size: S.

**K3. View projections scan the whole graph inside loops.** *costly*
- Evidence: `factsOf().owed` filters all work rows on every call (`js/views/area/parts.js:14`); `workflowsOf` scans every workflow for each capability (`js/views/area/data.js:91-92`); `nodes.find` runs inside a loop in `js/views/flow/data.js:59`. All area pages together take 9 ms at 1x and 59 ms at 4x: fine today, superlinear tomorrow.
- Trigger: growth.
- Fix: projections read the indexed graph (R3).
- Size: S.

**K4. The lab30 paint has no culling and swaps everything on a band change.** *blocks-growth*
- Evidence: `paintBand` (`lab30/src/paint.js:33-43`) swaps the content of every card, the edge layer and the label layer. Every card of the board is in the DOM.
- Trigger: the real KB.
- Fix: paint only the cards in the viewport plus a margin; build geometry lazily per area (R19).
- Size: inside R19.

**K5. The whole document is reparsed on every change.** *costly*
- Evidence: 2.67 MB per load. Options (712) and proposals (253) are most of the entries.
- Trigger: a bigger KB, or a refresh on every write.
- Fix: gzip now. Later, if the measurements ask for it, split the document by area or send only the changes.
- Size: S for gzip, M for a split.

### L. Accessibility and keyboard

**L1. The canvas has no accessible structure and no keyboard.** *blocks-growth*
- Evidence: lab30's `src/body.html` is a div and an `svg`. There are no ARIA attributes in `src/` (the `role` in `gen.js` is a `data-role`), no focusable card, and no keyboard pan, zoom or select (only Esc and F). Neither the strategy nor `CONTRACT.md` has an accessibility check.
- Trigger: landing the canvas next to a shell that has tablists, a combobox and skip-level keys.
- Fix: an accessible outline (areas, then cards, then links, as nested lists) mirrored beside the SVG; a roving tabindex on cards; arrow keys to move between linked cards; +/- to zoom; focus equals selection. Add a check (R20).
- Size: M.

**L2. Graph meaning is visual only on the shipped flow and lifecycle pages.** *costly*
- Evidence: edges are `aria-hidden` (`js/graph/edges.js:32`, `js/views/lifecycle/diagram.js:78`). Critique finding 117 asked for "the flow as a list of steps with described edges".
- Trigger: any graph view.
- Fix: every graph view also renders the described-edges list, from the same projection.
- Size: S.

**L3. The hat keys fire while typing.** *cosmetic*
- Evidence: `lab30/src/hats.js:107` checks only the modifier keys.
- Trigger: a search field on the canvas.
- Fix: the command registry's typing guard (E4).
- Size: S.

### M. What the contract and the checks do not cover

**M1. The contract checks one lab on one data set.** *costly*
- Evidence: `lab30/CONTRACT.md` 6 (C1 to C15) covers geometry and interaction. Nothing checks:
  - ontology coverage: C14 uses the links present in the data, not the kinds and fields the ontology declares;
  - data freshness after a write;
  - CSP compliance;
  - accessibility and keyboard;
  - a performance budget at 1000+ entries;
  - dark mode and contrast;
  - parity with the shipped shell.
- Trigger: each of these failures reaches the owner first, as the arrow defects did before the strategy.
- Fix: add these checks (R22).
- Size: M.

**M2. Tool-library specifics are normative.** *cosmetic*
- Evidence: the worked example's coordinates, the scene cameras and "Borrow `record`" in `CONTRACT.md` 1, 4 and 7.
- Trigger: the contract is read as binding for the real KB.
- Fix: data-set-neutral rules; the examples move to a fixture appendix.
- Size: S.

### N. Views, hats, lenses, bands: where each kind of growth breaks today

| Change | Shipped board | Lab30 |
|---|---|---|
| Add a kind | `icons.js` (forced by a test). Optional, and silently missed: search rank, map order, area chain, landing, identity title, CSS tone. Mentions lead to "Not found" (C5) | `KC`, `KI`, `NOTE_FILL`, `NOTE_EDGE`, `NOTE_W`, the `addNote` rules (`model.js:96-102`), `VIEWS` plus a new builder, layout groups, `ICON`, perspective `KINDS` and 5 hat tables, `extract.py`, data regeneration. If one is missed, the kind is dropped (C3) |
| Add or rename a link field | Every projection that names it (`then` appears 34 times) | `model.js:108` allow-list, `FIELD`, perspective `FIELDS` and 5 hat tables, builder code that calls `to(id, 'field')` |
| Add a view | New route regex, a copy of the mount boilerplate (E3), new words file, header tab by hand | Code spliced into `build.mjs` at a marker, globals, wrappers around `select` and `applyFocus` (E6) |
| Add a hat | Not supported | One spec in `perspectives.js` (good). The landing rules, chips and quick-look lines live in `hats.js` as a getter on `SCENE` (E6). `cardItems` is not applied (`README.md` 30D), so a hat cannot change what a card shows |
| Add a lens | Not supported | Code in `lenses.js` (a layer and a panel per lens), no declared contract |
| Add a band | Not supported (page levels 1 to 3 in `views/flow/controls.js`) | The `BANDS` table is data (good). Card builders branch on `lv==='map'/'flow'` by name, so every builder changes |
| Add a layout | ELK only, twice configured (D1) | A function plus spliced code; Joined patches the routes index |
| Second data source | Not supported (B1, B5) | Inlined constants only |

## 4. Target architecture (proposal)

### 4.1 Layers

```
 ogy (Python)        /api/inspection v2 · /api/standing · /api/events (SSE: version, spotlight, sketch) · /api/answer
                     ─────────────────────────────────────────────────────────────────────────────────────────────
 1 Sources           Source plugins: {id, load(), version?}  · server source · standalone source (inlined JSON) · later: history, draft overlay
 2 Data manager      one immutable Snapshot {version, inspection, standing, overlays}; refetch on version event; emits "snapshot"
 3 Graph             toGraph(snapshot) -> Graph   (pure, O(N+E); fields kept, never spread; descriptors from inspection.ontology)
 4 Registry          kinds.json · fields.json (roles) · icons.json · theme.json   (viewer-owned data; defaults derived from descriptors)
 5 Projections       pure queries over Graph by role: flowOf, lifecycleOf, chainOf, tiles, searchIndex, perspective(spec) -> Scene
 6 Geometry          recipes (data) + item types (code) + Measurer -> CardGeom per band   (pure; node-testable)
 7 Layout, routes    plugins behind one interface, in a worker: elk-layered (pages), product, joined (canvas); router plugins
 8 Paint             serializers from tables: DOM (pages), SVG (canvas); one identity token, one header; no measuring, no strings
 9 Views             plugins: {id, route, needs, render(host, props) -> {update, destroy}, commands}; generic entry view is the fallback
10 Shell             router (URL = view state), view host, command registry, rail, search, spotlight; theme tokens
    Checks           node tests on 3–6 · DOM contract checks on 8–9 in Chromium · coverage test of 4 against the ontology export
```

Dependencies point down only. Layers 3 to 6 do not touch the DOM and run in Node. Layer 7 runs in a worker. The ontology reaches the viewer only through `inspection.ontology`, which `src/ogy/inspect.py` already exports: kinds, parts, `link_fields`, `sentence_field`, `layers`, the title role and `own_card`. That keeps the viewer-only hint table consistent with the answered `view-hint-fields` ("viewer-only for now, revisit after a stable web version"). The same tables can move into kind files later without changing the layers.

### 4.2 Interfaces between the layers

```js
// 2: Data manager
createData({ sources }) -> { snapshot(): Snapshot, subscribe(fn): off, refresh(): Promise }
Snapshot = { version, inspection, standing /* same version or null */, overlays: {sketch?} }

// 3: Graph (pure)
toGraph(snapshot) -> Graph
Graph = {
  node(address) , parts(owner, kind?) , owner(node),           // structure
  out(address, role|field) , in(address, role|field),          // links, indexed both ways
  kinds: Map<kind, Descriptor>, fieldsOf(kind): Descriptor[],  // from inspection.ontology
  facts(address) -> {source, changed, owed: [...], waiting},   // from standing, indexed
  version
}
Node = { address, kind, key, title, sentence, layer, area, parent, fields /* authored, untouched */ }

// 4: Registry (data + resolver)
kindView(kind)  -> {icon, tone, family: 'note'|'frame'|'table'|'decision'|'row'|'chip', titleFrom, recipe, rank, hint: 'declared'|'default'}
fieldView(field)-> {role: 'flow.next'|'flow.start'|'call'|'covers'|'realizes'|'effect.target'|'reference'|..., word, arrow: boolean, hint}

// 5: Projection (pure)
Projection = (graph, params) -> data   // speaks in roles: flowOf uses role 'flow.next', never the word 'then'

// 6: Geometry (pure given a measurer)
Measurer = (text, {px, weight, mono}) -> width
recipe = { map: [items], flow: [items], detail: [items] }  // item = {type: 'title'|'says'|'links'|'rows'|'pills'|'value'|'mono'|'gaps', role?, max?}
itemType = { measure(item, node, graph, width, measurer) -> {h, texts, parts} }
cardGeom(node, band, graph, measurer) -> {w, h, parts, ports, texts}   // rectangles and wrapped lines only

// 7: Layout and routes (worker)
Layout  = (scene, geoms, opts) -> {rect, areas}
Router  = (layout, geoms, band, region?) -> Routes     // ELK and the lab router are two implementations

// 9: View plugin
View = { id, family: 'page'|'canvas',
         route: {pattern: ':layer/:area/workflow/:id'} | {kind: 'workflow'} | {fallback: true},
         needs: ['flowOf'], title(params, graph), crumbs(params, graph),
         render(host, {graph, params, query, facts, commands}) -> {update(props), destroy()} }

// Canvas plugins (inside the canvas view)
Hat   = data {hat, layout, kinds: {kind: mode}, links: {field|role: mode}, cardItems, lenses}   // unlisted kind -> 'quicklook' + diagnostic
Lens  = { id, classify(graph, scene) -> Map<id, classes>, overlay?(geom) -> layerSpec }      // classes and overlays only, never geometry
Band  = data {id, lo, hi}
Events: 'selection' | 'hover' | 'band' | 'hat' | 'lens' | 'camera' | 'snapshot'             // plugins subscribe; nobody reassigns a function
```

### 4.3 What is core and what is a plugin

| Core (changes rarely; reviewed hard) | Plugin or data (added by declaring) |
|---|---|
| Data manager, source interface | Sources: server, standalone, later history and draft |
| Graph adapter and its indexes | Projections (one file each, pure) |
| Registry resolver and defaults from descriptors | `kinds.json`, `fields.json`, `icons.json`, `theme.json` entries |
| Measurer, geometry engine, item types | Card recipes per kind (data); a structural family (frame, table, decision) only when a kind truly has a new shape |
| Layout and router interfaces, worker host | Layouts (elk-layered, product, joined), routers |
| Paint serializers, identity token, header | — |
| Router, view host, command registry, theme tokens | Views, hats, lenses, bands, scenes (JSON) |
| Check harness, DOM contract | Checks per view, data sets |

**Rules that keep it cheap.**
1. No kind or field string literal outside the registry files: a lint rule enforces it.
2. An unknown kind or field always renders through its default and carries a visible "no view hint" mark; it is never hidden.
3. Gaps and readiness come from ogy, never from viewer code.
4. One identity token per entry, serialized to HTML or SVG.
5. Plugins communicate through events and returned data, never by reassigning functions.
6. View state lives in the URL.

### 4.4 Pages and canvas on one core

Both families read the same graph, registry, theme, identity token and generic entry content. The canvas's quick look is the generic entry view at one band deeper (strategy 4). The page views keep "levels change content" with DOM text. The canvas keeps D3 (text scales inside a band) with SVG text. A mention on the canvas and on a page leads to the same route. The product-map answer must be asked again with this as the proposal. Until the owner answers, the canvas lands at `#/canvas` beside the pages and does not replace the home.

## 5. Worked example: add a kind end to end

Take a hypothetical kind `metric` ("a number a goal is judged by": fields `says`, `unit`, `target`; link field `measures` to a goal; layer product; list shape).

**Today.** The kind file, the tool-library fixture and `tests/test_tool_library.py` are required by AGENTS.md and are not counted. Then:

| # | File | Edit | What happens if it is forgotten |
|---|---|---|---|
| 1 | `src/ogy/web/static/js/model/icons.js` | a glyph | test fails (the only guard) |
| 2 | `js/views/search/index.js:4` | a rank in `KIND_ORDER` | ranked 500 |
| 3 | `js/views/map/data.js:4` | an order in `FIRST` | sorted by count |
| 4 | `js/views/area/data.js` | the goal row in `chainOf` if a metric belongs to the why-chain | the metric is listed under "others" |
| 5 | `js/model/descriptor.js:29-35` | the title rule if not `title` or key | humanized key |
| 6 | new `js/views/metric.js`, `js/main.js:28` | a page, or nothing | every mention leads to "Not found" |
| 7 | `assets/board/components-layout.css`, `tokens.css` | a tone, light and dark | grey |
| 8 | `lab30/src/core.js:11`, `:13` | `KC`, `KI` | grey, no icon |
| 9 | `lab30/src/core.js:41` | `FIELD.measures` | raw word |
| 10 | `lab30/src/model.js:88-90` | `NOTE_FILL`, `NOTE_EDGE`, `NOTE_W` | **metric never gets a card** |
| 11 | `lab30/src/model.js:96-102` | an `addNote` rule (goal to metric) | not placed when not top |
| 12 | `lab30/src/model.js:108` | `measures` in the arrow allow-list | **no arrow** |
| 13 | `lab30/src/kinds.js` | `metricCard` for map, flow and detail, plus `VIEWS` | crash or empty card |
| 14 | `lab30/src/layout.js:39` | the column group | unplaced |
| 15 | `lab30/src/icons.js` | `ICON` | blank |
| 16 | `lab30/perspectives/perspectives.js` | `KINDS`, `FIELDS`, 5 hat tables | load error ("no entry for") or **hidden** |
| 17 | `lab30/data/extract.py` | `NODE_KEYS`/`X_FIELDS` for `unit`, `target` | values missing |
| 18 | `lab30/data/*.json`, `src/data.js`, `src/extras.js` | regenerate | stale board |
| 19 | `src/ogy/web/static/view-contract.json` | an entry | stale (nobody reads it) |
| 20 | `docs/design/board/design-views.md` 3.2 | a matrix row | stale |

That is 20 places in two code bases, with one guard (#1). Rows 10, 12 and 16 fail silently, as they did for `pain`.

**After the refactor.**

| # | File | Edit | Guard |
|---|---|---|---|
| 1 | `board/registry/kinds.json` | `"metric": {"icon": "metric", "tone": "quantity", "family": "note", "recipe": {"map": ["title","says","value"], "flow": ["title","says","value",{"links":"out:measures"}], "detail": ["title","says","value",{"links":"all"},"gaps"]}}` (optional: without it the default note recipe from the descriptor is used and the card shows "no view hint") | coverage test lists defaulted kinds |
| 2 | `board/registry/fields.json` | `"measures": {"role": "reference", "arrow": true}` (optional: the default is a labelled reference) | coverage test lists defaulted fields |
| 3 | `board/registry/icons.json` | `"metric": "<path>"` | distinctness and coverage test (reads JSON) |
| 4 | `board/registry/hats/*.json` | optional: `metric` as card in Business | unlisted means quick look, plus a diagnostic; C14 runs on the ontology export |
| 5 | `board/registry/theme.json` | only for a new tone | contrast check |

No view, projection, layout or paint file changes. The generic entry view renders `#/product/<area>/metric/<id>` from the descriptor. Search ranks it by the registry's `rank`, and the canvas places it by its family's column. A future `ogy migrate` rename of `measures` is one key rename in `fields.json`, and the coverage test catches it if forgotten.

**Adding a view after the refactor** means one file under `views/`, which exports a `View` (route, needs, render) and is registered in a list, plus a words file. **Adding a hat** is one JSON spec. **Adding a lens** is one module with `classify` (and optionally an `overlay`) plus its key in the hats that offer it. **Adding a band** is one row in `bands.json` plus, where a recipe wants different content there, one key in that recipe.

## 6. Owner-level consequences

- The canvas gets slower to show visible progress for about two to three weeks, because R14 and R15 rewrite its wiring without new features. The order below still lands the live-data fix (R2), every link landing (R10) and the gate (R1) first.
- Lab30's checks C1 to C15 survive the port unchanged; that is what makes the rewrite safe.
- Two owner questions are needed before R21 (section 8).

## 7. Refactor plan, ready for beads

Ordered. Each item names its dependencies. Sizes are rough. Items in the same phase without a dependency between them can run in parallel. Every item ends with `just check` and `just test` green and names its eval, or says it is untested.

**Phase 0: decisions and the safety net**

**R0. Ask again: pages and a canvas on one core; where lab30 lands.**
- Why: A1. `product-map` says pages; the labs build a canvas; `ogy-uvd.13` is open.
- Success: a decision entry with this proposal is answered by the owner, and `ogy-uvd.13` is closed or rescoped.
- Dependencies: none. Size: S.

**R1. JavaScript in the gate.**
- Why: I1, J1.
- Success:
  - `node --test` runs the pure modules (adapter, projections, search index, `wrap.js`, perspectives C14) in `just test`;
  - biome lint runs in `just check`, and a small checker enforces 80 lines per function and a line width;
  - one seeded failure fails each tier.
- Dependencies: none. Size: M.

**R2. Fix the stale board: a data manager.**
- Why: B1, B4, E1.
- Success:
  - a write through `cli.run(["put", ...])` shows on the board without a reload;
  - standing marks stay visible after a write;
  - a node test with a fake fetch covers a version change, a 304, an error and the order of the two documents.
- Dependencies: R1. Size: S to M.

**Phase 1: one data core**

**R3. Graph adapter v2.**
- Why: B3, K1, K2, K3.
- Success:
  - O(N + E): the 4x document adapts in under 200 ms in Node (2,099 ms today);
  - `fields` are not spread;
  - descriptors and standing facts are indexed;
  - all views read the graph API;
  - the bench is a test.
- Dependencies: R1. Size: M.

**R4. One adapter for every renderer.**
- Why: B2, B6.
- Success:
  - a lab or standalone build inlines inspection v2 plus standing JSON and runs the R3 adapter;
  - `extract.py` and `D`/`XN`/`XE`/`X` are gone;
  - the synthetic generator emits inspection v2;
  - the data cannot be mutated after the adapter (frozen in development).
- Dependencies: R3, R14 (or done inside R14). Size: M.

**R5. Push the version on the event stream.**
- Why: B5.
- Success: an SSE `version` event triggers the R2 refresh within 1 s of a write; polling runs only while the stream is down.
- Dependencies: R2. Size: S.

**Phase 2: registry and theme**

**R6. The view registry.**
- Why: A2, C1, C2, C3.
- Success:
  - `kinds.json` and `fields.json` with roles, and a resolver with defaults from descriptors;
  - a test resolves every kind and every link field of the packaged ontologies and of `tests/fixtures/tool-library`, and prints the defaulted ones;
  - an unknown kind renders a generic card with a "no view hint" mark (a node test).
- Dependencies: R3. Size: M.

**R7. Remove the kind and field literals from the shipped views.**
- Why: C1, C2, C4, C6.
- Success:
  - `ROWS`, `CHAIN`, `FIRST`, `KIND_ORDER`, `LAST`, `OWNERS`, the identity special cases, `ownerOf` and the layer patterns resolve through the registry or the ontology layers;
  - a lint or grep test fails on a kind word in a string literal outside `registry/`;
  - all CDP page checks still pass.
- Dependencies: R6, R9. Size: M.

**R8. Icons and theme as data.**
- Why: F2, H1, H2, H3, I2.
- Success:
  - one `icons.json` serves the HTML and SVG serializers;
  - `tokens.css` kind tones (light and dark) are generated from `theme.json`;
  - no hex value in `components-*.css` or in JS;
  - the test reads JSON, not a regular expression;
  - `view-contract.json` and `lit-html.js` are deleted, or adopted and used.
- Dependencies: R6. Size: M.

**Phase 3: shell and views**

**R9. The view host and route descriptors.**
- Why: E2, E3, C4, J1.
- Success:
  - views export `View` objects; loading, error and freshness are handled once;
  - no `location.hash` read outside the router;
  - layers and tabs come from the ontology;
  - no mount function is over 80 lines.
- Dependencies: R2, R6. Size: M.

**R10. The generic entry view.**
- Why: C5.
- Success:
  - every entry address renders a page (header, sentence, fields by descriptor, links grouped by field word in both directions, parts, facts);
  - a crawl test on the tool library and this repo finds no mention whose route is "Not found".
- Dependencies: R9, R6. Size: M.

**R11. One state model and a command registry.**
- Why: E1, E4, L3.
- Success:
  - the dead store actions and the second store are gone; selection lives only in the URL;
  - key bindings are declared per scope with a typing guard, and a key help is generated;
  - no `addEventListener("keydown")` outside the registry.
- Dependencies: R9. Size: M.

**R12. One identity token and one header.**
- Why: F3.
- Success:
  - `mention` and `cardHeader` have HTML and SVG serializers, and the other four header implementations are gone;
  - a DOM check finds `data-renderer` on every entry name, on pages and on the canvas.
- Dependencies: R8. Size: S.

**R13. One layout service and a measurer.**
- Why: D1, I3.
- Success:
  - ELK is loaded once, in a worker, with one options module;
  - the flow and lifecycle pages use it;
  - the measurer interface exists, with a fixed-metric measurer in node tests;
  - layout inputs (sizes, ports) are tested in Node.
- Dependencies: R1. Size: M.

**Phase 4: the canvas on the core (lab30 becomes modules)**

**R14. Port lab30 to ES modules with no change in behaviour.**
- Why: E5, E6, J1.
- Success:
  - no global state, no `typeof` probes, no reassigned functions, no build splicing (biome `noFunctionAssign` and `noGlobalAssign`, plus a small checker that flags `Object.defineProperty` and `typeof X === "function"` probes outside the core);
  - stages communicate through events;
  - C1 to C15 are green on the tool library, against results recorded before the port;
  - 400 lines per file and 80 per function.
- Dependencies: R1. Size: L to XL.

**R15. Separate geometry from paint, CSP-clean.**
- Why: D2, F1.
- Success:
  - `CardGeom` holds rectangles and wrapped lines only; paint builds elements (`createElementNS` or lit-html);
  - no `innerHTML` and no inline `style` attribute;
  - the canvas loads under `ogy serve`'s CSP with zero violation reports;
  - C1 to C15 stay green.
- Dependencies: R14, R8. Size: L.

**R16. Card recipes as data.**
- Why: D2, C6, I3.
- Success:
  - each kind's band content is a recipe in `kinds.json` built from item types;
  - kind-specific code remains only for the frame (workflow), table (entity) and decision families;
  - gaps come from `standing.work`;
  - geometry tests run in Node with the fixed-metric measurer;
  - a kind with no recipe renders the default note.
- Dependencies: R14, R6, R13. Size: L.

**R17. Perspectives checked against the ontology; lenses and hats as plugins.**
- Why: C3, E6, M1.
- Success:
  - `KINDS` and `FIELDS` come from the descriptor; an unlisted kind goes to the quick look with a diagnostic;
  - C14 runs on this repo's KB in Node;
  - lenses implement the `Lens` contract; paint has no hat branch;
  - `cardItems` is applied.
- Dependencies: R6, R14. Size: M.

**R18. Layouts and scenes driven by data.**
- Why: D3, D5, M2.
- Success:
  - areas come from the data (no area address in code); column order comes from the registry;
  - scenes are JSON per data set with an address check;
  - the product layout runs on this repo's 21 areas without overlap (C4 and C9).
- Dependencies: R14. Size: M.

**R19. Scale.**
- Why: D4, K4, K5.
- Success:
  - routes are computed on demand per region and band in a worker, with a cache;
  - area roll-ups appear at the low bands; cards outside the viewport are culled;
  - on this repo's KB: first paint under 2 s, a band switch under 150 ms, a wheel tick under 16 ms; at 4x synthetic, first paint under 5 s;
  - a performance check in the Chromium tier asserts these numbers.
- Dependencies: R18. Size: XL.

**R20. Canvas accessibility and keyboard.**
- Why: L1, L2.
- Success:
  - an accessible outline mirrors the canvas; cards can be focused; there are keys for pan, zoom and select;
  - flow and lifecycle pages render described edges;
  - an accessibility check (vendored axe-core or our own rules) is in the Chromium tier.
- Dependencies: R15, R11. Size: M.

**R21. Land the canvas as a view.**
- Why: A1.
- Success:
  - `#/canvas` in `src/ogy/web` shares the shell, data manager, registry, identity token and theme;
  - the quick look reuses the generic entry content;
  - lab30's standalone build is produced from the same modules;
  - the home follows R0's answer.
- Dependencies: R0, R9, R10, R15 to R20. Size: L.

**Cross-cutting (start any time after R1)**

**R22. Extend the checks.**
- Why: M1.
- Success: the Chromium tier covers:
  - ontology coverage on every view;
  - freshness (a write shows within 2 s);
  - CSP;
  - performance budgets;
  - dark-mode contrast;
  - keyboard paths.
- Every check has an injected defect that makes it fail.
- Dependencies: R1. Size: M.

**R23. Cheaper server reads.**
- Why: B7, B8.
- Success:
  - the `/api/version` cost does not grow with the file count (or is bounded by a directory-mtime key); `/api/entry` is O(1);
  - responses are gzipped; standing groups are codes;
  - `tests/test_web*.py` are updated.
- Dependencies: none. Size: S to M.

**R24. One framework document; a neutral contract.**
- Why: M2, A2.
- Success:
  - `CONTRACT.md` rules are data-set-neutral, with the tool-library numbers moved to an appendix;
  - `view-architecture.md` and `design-views.md` 3 point to the built registry and say what changed;
  - the stale parts of `docs/board-data.md` are corrected.
- Dependencies: R6, R14. Size: S.

**Suggested order:** R0, R1, R2, R3, R5, R6, R13, R9, R10, R8, R12, R11, R7, then R14, R4, R15, R16, R17, R18, R19, R20, R21. R22 to R24 run alongside. A beads epic would hold R1 to R24, with `ogy-uvd.13` linked to R0 and R21 and `ogy-ful.31` folded into R1.

## 8. For the caller to record as decisions with a proposal (nothing here is decided)

1. **The UI is a framework: one core and plugins** (section 4), with pages and a canvas as two view families on it. Ask again on `product/inspection/decision/product-map`: proposal "pages and a canvas, one core; the canvas lands at `#/canvas`; the home stays the Map until the owner sees both".
2. **A viewer-owned registry with defaults from the ontology descriptor** (`kinds.json`, `fields.json` with roles, `icons.json`, `theme.json`). It is consistent with `view-hint-fields` = viewer-only for now, and it is the form a later ontology hint block would take.
3. **Nothing is hidden for lack of a hint**: an unknown kind or field renders its default with a visible mark, and the gate lists every default.
4. **The viewer never evaluates a rule**: gaps come only from ogy.
5. **One data adapter for all renderers**: lab data shapes and `extract.py` are retired.
6. **JavaScript tests and lint are part of `just check` and `just test`**; the Chromium tier goes in `check-extra` or a nightly run (the owner chooses which).
7. **Lab30 is ported, not lifted**: ES modules, no monkey patching, CSP-clean, checks kept.
8. **A scale budget for the canvas** on this repo's KB (first paint under 2 s, band switch under 150 ms) before the canvas lands.

## 9. Risks and what I did not verify

- **Not verified in a browser.** I did not run the lab30 harness or the CDP page checks, so lab30's C1 to C15 status is taken from its README. Formatted line counts for lab30 are estimates (no formatter was available here).
- **The CSP finding is from the policy text**, not from a page load. Inline styles set through the CSSOM (as the shipped code does) are allowed, but style attributes in parsed markup and inline scripts are not.
- **The "about 240 entries" in C5 counts top-level entries** of kinds that have no route. Some appear only inside pages that link elsewhere, so the number of dead links a person actually meets may be lower.
- **The hypothetical `metric` kind is illustrative.** The touch list was checked by grepping each named table, not by implementing it.
- **R14 to R19 are the expensive part.** The cheapest safe order keeps lab30 frozen as the reference: record its check results before the port, and compare after.
- **The registry could grow into a second ontology.** Keep it to presentation (icon, tone, family, recipe, role) and never to meaning; meaning stays in kind files.
