# UI front end: JavaScript libraries, web-platform features and patterns that would delete code

Prototype code, screenshots and check scripts under `docs/design/board/{labs,qa,shots}` were removed on 2026-12-25. Paths to them below are read at [commit 69a00dab8420](https://github.com/yoselabs/ogy/tree/69a00dab8420/docs/design/board).

Date: 2026-11-28. Read-only review by Opus. No code, KB entry, vendored file or tool pin was changed. The only file
written is this one.
Eval: untested. This is research, not an ontology, skill or checker change.

Scope:
- the production board, `src/ogy/web/static/**`: 70 authored ES modules, 4890 lines, no bundler. It vendors elkjs 0.12.1 and
  lit-html 3.3.3, uses Tailwind 4.1.11 standalone CSS (`assets/board/*.css`, 769 lines) and formats with biome 2.6.8;
- the lab30 renderer, `docs/design/board/labs/lab30/src/**`: about 258 KB of dense global-script JS and CSS, spliced into one
  standalone HTML by `build.mjs`.

This file builds on [2026-11-28-reuse-and-shelf-candidates.md](2026-11-28-reuse-and-shelf-candidates.md), called "the reuse
doc" below. It does not repeat the reuse doc's Python, server or pattern findings (P18 page lifecycle, P19 emitter and keymap,
P20 push, D1 to D9). Where this review reaches a different verdict on one of its libraries, §6 says so and gives the new fact.

## 0. Verdict in one screen

1. **Most of the deletable code goes by platform features and by finishing decisions already taken, not by new libraries.**
   - lit-html is vendored and imported by **0 files** (re-checked after the merge).
   - `h()` has **429 call sites** (my count; the reuse doc said 448).
   - `replaceChildren` appears **50 times**, and a signature or "seen" memo appears in **11 files**.
2. **The "bundler-free with an import map" option does not exist today.**
   - The shelf gate `static_page_check.import_problems` (`tests/test_web.py:110`) refuses every bare or absolute import specifier.
   - The CSP is `default-src 'self'` (`src/ogy/web/boundary.py:39`), so an inline `<script type="importmap">` is blocked
     unless it carries a hash or nonce.
   - So "no bundler" in practice means **single-file or relative-import vendored trees**. Any library with npm dependencies
     needs a one-off pre-bundle at vendoring time. Examples: d3-zoom (5 d3 packages), @floating-ui/dom (core and utils), @xyflow/system.
3. **The same CSP has three more consequences.** Every one of them is a rule for any port of lab30 into production.
   - Inline `style="…"` attributes are blocked. lab30 writes them into strings (`quicklook.js:6,22,26`), and a lit-html
     attribute binding on `style` would hit the same rule. **lit's `styleMap` does not avoid it.** In the 3.3.3 tarball,
     `directives/style-map.js` `update()` returns `this.render(…)`, a CSS string, on the first commit, so lit writes it as a
     `style` attribute. Only later updates go through `style.setProperty`.
     - Allowed: CSSOM writes (`el.style.setProperty`, as `views/flow/draw.js:80-93` does today), a `ref` callback that
       writes through the CSSOM, or a 10-line custom directive that always uses `setProperty`.
     - SVG geometry through presentation attributes (`x`, `y`, `transform="translate(…)"`) is not a style attribute.
     - Not verified in a browser: whether the CSP reports this first commit.
   - WebAssembly (libavoid-js, resvg, viz-js) needs `'wasm-unsafe-eval'` in `script-src`.
   - `data:` and `blob:` images are blocked by the `img-src` fallback, and SVG-to-PNG export uses them.
4. **ADOPT now: five items, none of them a new dependency.**
   - Platform CSS `light-dark()` for the theme.
   - The elkjs loader written once, and the bump to 0.12.2.
   - `pin_problems` from the shelf for the vendored files.
   - The biome linter, which is off today.
   - lit-html directives (vendored from the package we already pin, as decided).
5. **SPIKE.**
   - lit-html on the flow view, the hardest view, as the de-risking step before the reuse doc's bead 9 (§10).
   - The elkjs worker build (layout off the main thread).
   - tinykeys for the keymap (a new vendored-library option for the owner).
   - JSDoc with `tsc --checkJs`, which now means TypeScript 7.
   - Playwright or `node:test` for the first JS tests in the gate.
6. **REJECT, each for a concrete constraint.**
   - Component frameworks: Preact, Solid, Svelte, Alpine and Stimulus.
   - Shadow-DOM components: they break the global selectors in QA, mention and spotlight.
   - Graph frameworks: cytoscape, G6, X6, JointJS, sigma, Rete, litegraph, tldraw and excalidraw.
   - XState, Immer, navigo, morphdom, idiomorph, marked, data grids, virtual lists and charts.
   - In each case the code they would replace does not exist, or the library replaces our model rather than our code.
7. **Owner questions.**
   - Every library beyond elkjs and lit-html is a new option on `software/viewing/decision/frontend-vendored-libraries`
     (answered `layout-and-render`).
   - Which browsers the board must support is unrecorded, and several platform verdicts depend on it (§5).
8. **Lab31 (the owner's follow-up: a real TypeScript lab with npm libraries, built with pnpm) is in §11.**
   - Tooling: pnpm 12.21.0 and node 24.22.2, both pinned in mise; TypeScript 7.0.2 (strict, ESM) and Vite 8.4.0.
   - Rendering and state: lit-html 3.3.3 and @preact/signals-core 1.14.5.
   - Layout and routing: elkjs 0.12.2 in a worker; libavoid-js 0.5.0 as a fixed-box router with its nudging off. Measured
     (§11.4): on a grid, 600 boxes route in 6.3 s without nudging. On the synthetic board's real placement it did not finish
     in 15 min (nudging off) or 20 min (nudging on). So libavoid is for regions only until that is explained. Whether ELK
     chooses the positions is a fork for the owner.
   - Interaction: d3-zoom 3.0.1, Popover + @floating-ui/dom 1.8.0, tinykeys 4.0.1.
   - Data: valibot 1.5.0, with types generated from `inspection.ontology`.
   - Checks: vitest 5.1.2 with browser mode, @playwright/test 1.65.1, and biome from mise.
   - §11.4 gives measured layout and routing timings on lab30's synthetic set.
   - In a lab, constraints C1, C3 and C5 fall away. C2 (the CSP) and C7 (light DOM) stay, so the code can come back to production.

## 1. Method and evidence

- Read: `AGENTS.md`, `docs/agents/{architecture,constitution,testing,gate}.md`, the reuse doc, `docs/design/board/{view-architecture,
  design-views §2-3,action-plan}.md`, `docs/research/2026-11-28-board-rendering-strategy.md §1-4`, `docs/serve-hardening.md`, the
  front-end sources named below, lab30 `README.md`, `build.mjs`, `camera.js`, `ui.js`, `quicklook.js`, `hats.js` (parts), and the
  installed shelf package `static_page_check`.
- Library facts come from the npm registry on 2026-11-28 (latest dist-tag, its publish date, licence). For every ADOPT or
  SPIKE candidate, and for several others, I downloaded the tarball and measured the actual file: raw bytes, gzip -9 bytes,
  and bare versus relative imports.
  - Sizes marked "unpacked" are npm's whole-package `unpackedSize`, which is not what a page loads.
  - Where the registry disagreed with my memory, I trusted the registry and noted it. Examples: Preact 11.2.0, Solid 2.0.4,
    Vitest 5.1.2, TypeScript 7.0.2, elkjs 0.12.2, and libavoid-js 0.5.0 now shipping a separate `.wasm`.
- Platform support comes from `web-features` 3.48.0 (`data.json`, the Baseline source MDN uses). I could not run a browser
  here: the Playwright Chromium in `~/.cache/ms-playwright` is missing `libglib`, and the Chromium path in
  `docs/design/board/qa/cdp.mjs:6` does not exist on this machine. **Every platform verdict is therefore "per web-features
  3.48.0, unverified in our browser".** The probe page I wrote for it (feature tests plus an SVG `<g>` as a CSS anchor) is in
  the session scratchpad; §10 step 0 runs it.
- Biome: I ran the linter with `recommended` rules from a scratch config. That run touched no repo file.
- Line counts are `wc -l`. For lab30, sizes are bytes or nLOC (bytes/40), as in the reuse doc.
- File and line citations refer to this branch at merge `a09bd30`. The integration branch has since moved to `29121e9`
  ("drop the dead store actions and adapter detail fields"), which rewrote `state.js` and `model/adapt.js`. Citations of
  those two files, and the emitter line numbers in `state.js`, may be off by now.

## 2. Constraints that decide the verdicts

| # | Constraint | Where | Consequence for libraries |
|---|---|---|---|
| C1 | Imports must be relative; no bare or absolute specifier | shelf `static_page_check.import_problems`, called at `tests/test_web.py:110` | An import map would need a shelf change *and* a CSP hash. A vendored library must be one file, or a tree whose files import each other relatively (lit-html's directives do: `../lit-html.js`, `../directive.js`), or a pre-bundle. |
| C2 | CSP `default-src 'self'; frame-ancestors 'none'` | `boundary.py:39` | No inline scripts, import maps, inline `style=` attributes, `eval`, WASM, or `data:`/`blob:` images without a policy change. Alpine's standard build and Vue's runtime template compiler need `unsafe-eval`, so they are out. A Web Worker from `/vendor/` is allowed (`worker-src` falls back to `'self'`). |
| C3 | Authored static assets ≤ 100 KB gzip, vendor excluded | `tests/test_web.py:113-115` (`budget_problems`) | A vendored file costs nothing against the budget, but it must be listed in `VENDORED` (`tests/test_web.py:24`) and `vendor/VENDORED.txt`. |
| C4 | Owner decision `frontend-vendored-libraries = layout-and-render` | `docs/kb/software/viewing/decision/frontend-vendored-libraries.yml` | Only elkjs and lit-html are allowed. Anything else is a new option for the owner, put through `ogy put` as a proposal, never acted on before his answer. |
| C5 | No `package.json`; tools come as mise binaries pinned in `mise.lock` | `mise.toml`, `docs/agents/gate.md:101` | Playwright, Vitest, web-test-runner and tsc (npm) would bring the repo's first `package.json` and `node_modules`. Node itself is not pinned in `mise.toml`; the QA scripts use whatever `node` is on the path. |
| C6 | No automated JS gate | `biome.json` (`"linter": {"enabled": false}`); `just board-js` only formats; `tests/test_web_shell.py` regex-parses `icons.js`; `docs/design/board/qa/*.mjs` (2329 lines) is not in `just check` | The cheapest wins are turning on the checks we already have before buying new ones. |
| C7 | Light DOM only | the QA overlap script (`action-plan.md` §(d)), `data-renderer="mention"`, `spotlight/highlight.js:8-12` and lab30's `qa/` all use document-wide `querySelector` | Shadow-DOM web components (lit's `LitElement` default, Shoelace/Web Awesome, ninja-keys) would hide the elements those checks read. A component model must render into light DOM. |
| C8 | Two renderers | production: HTML DOM plus ELK (`graph/elk-layout.js`, `views/flow/draw.js`); lab30: SVG strings plus a hand router, one standalone `file://` page (contract decision 12) | Verdicts are given per target. lab30 has no CSP (`file://`), so its constraints differ until it is ported. |
| C9 | Browser support is unrecorded | no KB entry found | The owner tests in Chromium; principle 10 of `action-plan.md` asks for a phone column, which on iOS means Safari. Platform features newer than Baseline "low" are WATCH until he answers. |

## 3. What the front end hand-writes today (facts the candidates are judged against)

| Concern | Code | Size | Notes |
|---|---|---|---|
| DOM building | `ui/dom.js:4-14` `h()`; 429 call sites; 50 `replaceChildren` | whole tree | Every view rebuilds its subtree; memo signatures (`flow.js:92-94`, `waiting.js:124-129`, `rail.js:68-69`, …) stop needless rebuilds. This is lit-html's job (decided). |
| Emitters | `state.js:5,47,50`, `router.js:14,31-33`, `live.js:4-9,35`, `spotlight/controller.js:25,30-32,151` | about 20 lines | Reuse doc P19. |
| Keyboard | `search.js:144-151` (Ctrl/⌘K and `/`), `waiting.js:165-190` (`g w` chord with a 1200 ms timer, `j`/`k`), `rail.js:85-91` (tab arrows), three "is typing" predicates (`search.js:7`, `waiting.js:165`, `controller.js:7`) | about 45 lines | |
| Routing | `shell/router.js` 47 lines: hash parse/format, a Back index kept in `history.state` | 47 | Reuse doc: keep. |
| Live data | `shell/live.js` 42 lines of polling; `spotlight/connection.js` 46 lines, an EventSource with a poll fallback | 88 | Reuse doc P20 (push). |
| Layout loading | `graph/elk-layout.js:4-18` injects a classic `<script>` with an **absolute** `/vendor/elk.bundled.js`; `views/lifecycle/diagram.js:1` *also* imports the same file as an ES module side effect and uses `window.ELK` (`:44`) | 15 lines, two loading paths | One file, loaded two ways. Both run 1.6 MB of GWT output on the main thread. |
| Two ELK option sets | `elk-layout.js:20-48` and `lifecycle/diagram.js:39-60` | about 45 lines | Same algorithm, different spacing numbers |
| SVG edges | `graph/edges.js` 75 lines: rounded orthogonal path, two markers | 75 | Reuse doc: keep. |
| Theme | `shell/theme.js` 9 lines; `assets/board/tokens.css:40-97`, the same 26 dark tokens written twice (a media-query block and a `[data-theme=dark]` block) | 9 JS + about 28 CSS | `light-dark()` removes both (§5). |
| Search | `views/search.js` 156 lines on a native `<dialog>` with `showModal()` (good); combobox ARIA by hand (`:55-64`, `:109-129`); match marking `search/render.js:7-15` | | |
| Tooltips | `title=` attributes only (`card-header.js:24`, `header.js:19`, `area/parts.js:22,39`, `flow/badges.js:11`, …) | | No hand-written tooltip code to delete in production. |
| Spotlight dimming | `spotlight/highlight.js:31-65` walks ancestors and marks siblings with `data-dim`; a MutationObserver repaints (`:68-80`) | 80 | |
| Relative time | `waiting.js:35-46` on `Intl.RelativeTimeFormat` | 12 | Already the platform |
| Lifecycle scale-to-fit | `lifecycle/diagram.js:102-124`, measured once per render; no ResizeObserver | | |
| lab30 camera and interaction | `camera.js` (2.3 KB), `ui.js:21-34` mouse-only wheel/drag/hover (no pointer or touch events), `applyFocus` class loops (`ui.js:7-17`) | about 140 nLOC | Wheel fixed at `exp(-deltaY/500)` by the contract |
| lab30 quick look | `quicklook.js` (9.2 KB) string HTML with inline `style=`; placement `qlPlace` `:33-38` | about 230 nLOC | |
| lab30 text | `core.js:5,21` canvas `measureText`; `wrap/wrap.js` 89 lines of a balanced-wrap DP, tested with `node:test` | | Reuse doc: keep the wrap. |
| lab30 build | `build.mjs` string splicing, 4 stage outputs | | |
| Tests for JS | `lab30/wrap/wrap.test.mjs` and `perspectives/c14.test.mjs` use **`node:test`** (zero dependencies); nothing in production | | `node:test` is the zero-cost baseline for unit tests |

Nothing in either renderer renders Markdown, a data table, a chart, drag and drop, or an image export. Candidates in those
areas have **nothing to replace**. I grepped for `markdown`, `<table`, `chart`, `toDataURL` and `download` across both trees and
found none.

## 4. Candidates by area

Columns:
- **Now**: latest version, its publish date and licence, from the registry on 2026-11-28.
- **Size**: the measured file, raw / gzip, unless marked "unpacked".
- **ESM**: whether it loads as a plain relative ES module under C1/C2.
- **Replaces**: the code it would delete, with net lines.
- **Fit**: fit with the visualization-framework goal of views, hats, lenses and kinds added by declaring data.

### 4.1 Component model

| Candidate | Now | Size | ESM | Replaces | Fit | Cost / risk | Verdict |
|---|---|---|---|---|---|---|---|
| **lit-html** (vendored) | 3.3.3, 2026-05-14, BSD-3 | `lit-html.js` 7309 / 3235; directives `repeat` 1606, `keyed` 467, `class-map` 1011, `style-map` 1102, `ref` 996, `live` 919, `when` 181, `map` 212, plus `directive.js` 481, `directive-helpers.js` 1272, `async-directive.js` 1389 | Yes: the directives import `../lit-html.js` etc. relatively | `h()` and its 429 sites, the 11 memo signatures and generation counters, most of the 50 `replaceChildren`. Reuse doc estimate about 500 lines with P18 first. | Template functions keyed by `(kind, context, detail, mode)` *are* the registry of `design-views.md` §3.1; a kind added by data needs a recipe function, not a class. | Owner already decided; the cost is the conversion (reuse doc bead 9). Risks in §10. | **ADOPT** (as decided), vendoring the directive files above except `style-map` (its first commit writes a `style` attribute, §0 item 3) |
| `lit` / `LitElement` | 3.3.3, BSD-3 | lit 103 KB unpacked; adds `@lit/reactive-element`, `lit-element` | Needs a pre-bundle or a vendored relative tree | Little beyond lit-html. Reactive properties duplicate the store. | Shadow DOM by default breaks C7. `createRenderRoot(){return this}` works but loses the reason to use it. | New vendored option | **REJECT** |
| Autonomous custom elements, light DOM, no library | Platform, Baseline high | 0 | Yes | Could host `connectedCallback`/`disconnectedCallback` as the unmount that P18 writes by hand (`flow.js:114-120`) | A `customElements` registry is a natural kind registry, but kinds would be classes, not data | Lifecycle quirks (upgrade order, `connectedCallback` re-entry) | **WATCH**: only if P18's `page()` proves awkward |
| Preact + htm | 11.2.0, 2026-11-06, MIT; htm 3.1.1 (2022), Apache-2.0 | 11970 / 4997 + 1207 / 660 | Yes | The same as lit-html, with a VDOM | A second renderer beside a decided one | New option; a VDOM over ELK-placed nodes adds a reconciliation layer that the measure-then-place step (`draw.js:33-61`) must fight | **REJECT** |
| Solid | 2.0.4, 2026-11-25 (a major only days old), MIT | 855 KB unpacked; deps `@solidjs/signals`, `seroval` | JSX needs a compiler; tagged templates exist | | | A build step and a brand-new major | **REJECT** |
| Svelte | 5.59.2, MIT | compiler, 15 deps | No (compiler) | | | A build step | **REJECT** |
| Alpine.js | 3.17.5, MIT | 675 KB unpacked; `@vue/reactivity` | The standard build evaluates attribute strings (CSP: `unsafe-eval`); the CSP build is restricted | | Behaviour in HTML attributes suits server-rendered pages, not a JSON-driven graph | | **REJECT** |
| Stimulus | 3.2.2, 2023-08-07, MIT | 262 KB unpacked | Yes | | Controllers over server HTML; we render from JSON | | **REJECT** |
| VanJS, uhtml, Arrow | van 1.6.2 (5005 / 1779), uhtml 5.0.9, @arrow-js/core 1.0.6 | small | Yes | Same as lit-html | Smaller communities, a second renderer | | **REJECT** (lit-html is decided) |
| htmx | 2.0.11, 0BSD | 879 KB unpacked | Yes | | Server HTML fragments; our server returns JSON | | **REJECT** (reuse doc agrees) |

### 4.2 State, store and event flow

| Candidate | Now | Size | ESM | Replaces | Fit | Cost / risk | Verdict |
|---|---|---|---|---|---|---|---|
| @preact/signals-core | 1.14.5, 2026-10-27, MIT | 5756 / 2109, no imports | Yes | The 4 emitters, and the "subscribe to live, store, router, then render" skeleton of each view (`flow.js:106-113`) | `effect(() => render(view(model.value, route.value)))` is a clean presentation-model loop, and a lens or hat is a `computed` | New option; would also have to go through lit-html (`@lit-labs/signals` 0.3.0 exists but pulls `signal-polyfill`) | **WATCH**: the reuse doc's P19 emitter first; revisit if P18 still needs manual dependency tracking |
| TC39 Signals (`signal-polyfill`) | 0.2.3, Apache-2.0 | 159 KB unpacked | Yes | as above | The standard is still Stage 1 (from memory) | Polyfill churn | **WATCH** |
| nanostores | 1.5.5, MIT | 704 B entry, 11 relative files | Yes | The emitters; `atom`/`map` stores | Same as signals, less general | New option | **REJECT** (P19's 12 lines are enough) |
| @xstate/store, XState | store 4.3.0; xstate 5.33.4, MIT | xstate esm 19108 / 5975 + 7 relative chunks, one `from 'xstate'` self-import that needs a pre-bundle | No (bare self-import) | The spotlight controller's implicit states (`controller.js:74-108`: `request`, `sketchRequest`, `busy()`), lab30's band hysteresis (`bands.js`), the hat switch (`hats.js:83-92`) | A statechart *documents* view, hat and lens transitions well and could be checked exhaustively | Adds code: 157 lines of controller would become a machine plus actions of similar size; the reuse doc keeps `bands.js` as already a state machine | **REJECT** now. Draw the spotlight states as a table in the bead instead. |
| Immer, Mutative | 11.2.13, 2.0.2, MIT | | Yes | Nothing: `state.js:14-23` is one spread | | | **REJECT** |
| valtio, zustand | 2.3.2, 5.1.0 | CommonJS (`type=commonjs`) | Needs a pre-bundle | | | | **REJECT** |

### 4.3 Routing

| Candidate | Now | Size | ESM | Replaces | Fit | Verdict |
|---|---|---|---|---|---|---|
| navigo | 8.11.1, **2021-04-23**, MIT | 437 KB unpacked | Yes | `router.js` (47) | Unmaintained for five years | **REJECT** (confirms the reuse doc) |
| `URLPattern` | Platform; Baseline low 2025-09-15 (Firefox 142, Safari 26) | 0 | Yes | Each route's hand regex (`flow.js:13` and siblings), the `get layer()` getters re-parsing `location.hash` (`flow.js:18-21`, repeated in about 7 routes) | `new URLPattern({hash: "/:layer(product\|software)/:area/workflow/:id"})` gives named groups, so a route table becomes data. About −25 lines. | **SPIKE** within P18. It is Baseline, so no polyfill (the polyfill `urlpattern-polyfill` 10.1.0 would be a new vendor). The reuse doc rejected it before it was Baseline everywhere; the new fact is Safari 26 and Firefox 142. |
| Navigation API | Platform; Baseline low 2026-01-13 (Firefox 147, Safari 26.2) | 0 | Yes | The Back index in `history.state` (`router.js:15,34-45`), `canGoBack()`: `navigation.entries()` and `navigation.currentEntry.index` give it natively; `navigation.canGoBack` exists | Fewer moving parts. Hash routing still works. | **WATCH**: Baseline is only 10 months old; Safari 26.2 is needed on the phone (C9). About −10 lines. |
| @lit-labs/router | 0.1.4, 2025-02, BSD-3 | | Bare `lit` imports | Requires LitElement | | **REJECT** |

### 4.4 Rendering and DOM update

| Candidate | Now | Size | Replaces | Fit | Verdict |
|---|---|---|---|---|---|
| lit-html `svg` templates for lab30's dynamic layers | in the vendored file | — | `hats.js:62-74` (`syncCards`, enter and exit by hand), `quicklook.js`, the lens panel (`lenses.js:50-67`); reuse doc L5, about −190 nLOC | The static band paint stays string-built (fast, already hashed by the checks). Port with geometry as SVG presentation attributes (`transform`, `x`, `y`); never `style=${…}` or `styleMap` (C2, §0 item 3). | **SPIKE after the router decision** (reuse doc order) |
| morphdom | 2.7.8, MIT | 28936 / 7165 | Would let views keep `h()` and diff into the old tree | A second update model beside lit-html | **REJECT** |
| idiomorph | 0.8.0, 0BSD | 53363 / 13100 | as morphdom | as morphdom | **REJECT** |
| SVG.js | 3.2.8, MIT | 2181 KB unpacked | `edges.js`'s 9-line `svg()` helper | Nothing to gain | **REJECT** |
| d3-selection | 3.0.1, ISC | 82 KB unpacked | as SVG.js | A second data-join model | **REJECT** |
| `Element.moveBefore` | Chrome 133, Firefox 144, no Safari (not Baseline) | 0 | Would keep focus and state when lit or a keyed list moves a node | | **WATCH** |

### 4.5 Graph layout, routing and diagram frameworks

| Candidate | Now | Size | ESM | Replaces / for | Fit | Cost / risk | Verdict |
|---|---|---|---|---|---|---|---|
| **elkjs 0.12.2** | 2026-11-25, EPL-2.0 OR GPL-3.0+ (used under EPL) | `elk.bundled.js` 1,649,276 (gzip about 480 KB); `elk-api.js` 9,782 plus `elk-worker.min.js` 1,634,903 | Classic script (sets `ELK`) | Bump from 0.12.1. One loader for both views (`elk-layout.js:4-18` and `lifecycle/diagram.js:1,44`), one options builder (about −25 lines). | Production layout stays ELK, as decided | Re-run the flow and lifecycle checks; changelog not read | **ADOPT** (bump plus one loader) |
| elkjs **worker** build (`elk-api.js` + `elk-worker.min.js` via `new ELK({workerUrl})`) | same | as above | `elk-api.js` is CommonJS/UMD; it loads as a classic script; the worker URL is same-origin (`worker-src` → `'self'`) | Layout off the main thread: the 5000-entry synthetic set and lab30's minutes-long routes no longer freeze input | Same results, async already (`await new ELK().layout`) | Two files instead of one; terminate on unmount | **SPIKE** (half a day, measure first-paint on the synthetic set) |
| elkjs for lab30 (layered, ORTHOGONAL, FIXED ports, INCLUDE_CHILDREN) | | | | lab30's `layout.js`, `route.js`, `channels.js`, most of `joined.js` | | | **SPIKE** (reuse doc bead 7, unchanged) |
| libavoid-js | **0.5.0, 2026-11-26**, LGPL-2.1+ | `index.js` 60,329 + **separate `libavoid.wasm` 476,036**, loaded by `new URL("libavoid.wasm", import.meta.url)` and `instantiateStreaming` | Yes (relative wasm) | lab30 A* and nudging (`route.js`, `channels.js`) | Has incremental `moveShape` | **New facts against the reuse doc:** the WASM is no longer inlined base64 (0.5.0, two days old, has a migration guide from 0.4.x). Production would need `'wasm-unsafe-eval'` (C2). LGPL in one standalone HTML file: replacing the library means replacing the inlined bytes, so keep it a separate, replaceable file in `vendor/`. | **SPIKE, per region.** Measured in §11.4. On a grid without nudging, 600 boxes take 6.3 s; with nudging, 300 boxes take 22 to 32 s. On the synthetic board's real placement it did not finish in 15 min (nudging off) or 20 min (nudging on). Pin 0.4.5 or 0.5.0 deliberately. |
| @dagrejs/dagre | 3.1.4, 2026-11-24, MIT (revived; the old `dagre` 0.8.5 is from 2019) | 48980 / 17080, no imports | Yes | Nothing: no ports, no orthogonal routing | | | **REJECT** |
| d3-dag | 2.0.0, 2026-11-23, MIT | | Bare deps (`javascript-lp-solver`, `quadprog`) | | Sugiyama without ports | | **REJECT** |
| WebCola | 3.4.0, **2019**, MIT | | | VPSC for `spread1d` (reuse doc L1) | | Unmaintained | **REJECT** (confirms the reuse doc) |
| Graphviz WASM (`@viz-js/viz` 3.31.0 MIT, `@hpcc-js/wasm-graphviz` 1.30.0 Apache-2.0) | | 4877 KB / 2034 KB unpacked | WASM (C2) | dot layout with splines or ortho | `ortho` in Graphviz ignores ports and labels (from memory) | | **REJECT** |
| d3-force | 3.0.1, ISC | 53 KB unpacked | Bare d3 deps | Nothing: the owner rejected free canvas positions (`action-plan.md` question 1) | | | **REJECT** |
| cytoscape (+ cytoscape-elk) | 3.35.0, MIT | 5677 KB unpacked | ESM build exists | Would replace all of our rendering with its canvas renderer | Its node styling is a stylesheet, not our cards; DOM checks (overlap, mention, spotlight) cannot read a canvas | | **REJECT** |
| sigma + graphology | 4.0.6 / 0.26.0, MIT | WebGL | | Large-graph WebGL browsing | Same canvas problem; not our scale (hundreds of cards) | | **REJECT** |
| AntV G6 5.1.1 / X6 3.1.8 | MIT | 7.4 / 8.4 MB unpacked, many deps | Pre-bundle | Whole frameworks | Replace our model, not our code | | **REJECT** |
| @joint/core | 4.3.4, **MPL-2.0** | 6114 KB unpacked | | `manhattan`/`metro` routers | Reuse doc rejected it already | MPL file-level copyleft | **REJECT** |
| @maxgraph/core | 0.25.2, Apache-2.0 | 7028 KB unpacked | ESM | mxGraph successor, orthogonal edge styles | A whole editor framework, pre-1.0 | | **REJECT** |
| @xyflow/system | 1.0.1, 2026-11-23, MIT | 145206 / 35375 plus d3-drag, d3-zoom, d3-selection, d3-interpolate (bare) | Pre-bundle | The framework-agnostic core of React Flow and Svelte Flow: pan-zoom, handles, edge-path helpers. No renderer. | Pan and zoom only (see 4.6); our edges come from ELK | | **REJECT** |
| Rete 2.0.6 / litegraph.js 0.7.18 (2024) / @comfyorg/litegraph 0.17.2 (**deprecated**) | MIT | | | Node-editor UIs | We do not edit graphs | | **REJECT** |
| tldraw 5.6.2 | "SEE LICENSE IN LICENSE.md" (the tldraw licence, not open source; production use needs a licence key, from memory) | 15 MB unpacked, React | | Infinite canvas | Licence, React, and a free-canvas paradigm the owner moved away from | | **REJECT** |
| @excalidraw/excalidraw 0.18.1 | MIT | 45 MB unpacked, React | | | as tldraw | | **REJECT** |
| jsPlumb (`@jsplumb/browser-ui` 6.2.10, 2023) | MIT OR GPL-2.0 | | | | Stale | | **REJECT** |

### 4.6 Zoom, pan and gesture

Production has no free zoom: the levels change content, not size (`action-plan.md` principle 7). This area is lab30 only.

| Candidate | Now | Size | ESM | Replaces | Fit | Verdict |
|---|---|---|---|---|---|---|
| d3-zoom | 3.0.1, ISC | `d3-zoom.min.js` 9887 / 3404 (UMD that expects `d3-*` globals); the ESM imports 5 d3 packages | Pre-bundle needed | `camera.js` (2.3 KB) and `ui.js:21-29` wheel and drag; it adds pinch, touch and inertia-free double-tap; `wheelDelta(e => -e.deltaY/500)` keeps the contract's `exp(-deltaY/500)` | Its transform is the `VIEW.camera`; band hysteresis stays ours | **WATCH**: only when lab30 needs touch. Reuse doc said no; I agree for mouse-only. |
| @panzoom/panzoom | 4.6.2, MIT | 26822 / 6747, no imports | Yes | as d3-zoom | Pans CSS-transformed elements, not an SVG `<g>` `transform` attribute | **REJECT** |
| @use-gesture/vanilla | 10.3.1, **2024-03**, MIT | | `@use-gesture/core` bare | pinch and drag recognisers | Stale | **REJECT** |
| Pointer Events + `touch-action: none` | Platform, Baseline high | 0 | — | Replace `mousedown/mousemove/mouseup` (`ui.js:23-27`) with `pointerdown/move/up` and `setPointerCapture`: the same lines, and pen and touch work | | **ADOPT** in lab30 when it is next touched (net 0 lines, gains touch pan) |

### 4.7 Text measurement and wrapping

| Candidate | Now | Replaces | Verdict |
|---|---|---|---|
| `canvas.measureText` (in use, `core.js:5,21`) | Platform | — | **Keep** |
| `Intl.Segmenter` | Baseline high 2024-04 | `wrap.js` breaks "at spaces and after hyphens" by regex; the segmenter gives UAX-29 word boundaries (for CJK or emoji titles, which ogy does not have) | **WATCH**: no current need |
| CSS `text-wrap: balance` / `pretty` | balance Baseline high; pretty not Baseline (no Firefox) | HTML text in production only (titles in `card-header`): `text-wrap: balance` on `.title` is free; it does not apply to SVG `tspan`, so lab30 keeps `wrap.js` | **ADOPT** `balance` for production headings (CSS only) |
| @chenglou/pretext | 1.0.0, 2026-10-14, MIT | lab30 wrap | **REJECT** (confirms the reuse doc: greedy CSS wrap, not balanced) |
| tex-linebreak 0.9.0, `linebreak` 2.0.0 (UAX-14, MIT), `hyphen` 1.14.1 | | Knuth-Plass, UAX-14, hyphenation | **REJECT**: `wrap.js` is a tested minimum-raggedness DP that already meets C6 |

### 4.8 Popovers, tooltips, positioning, dialogs

| Candidate | Now | Size | Replaces | Fit | Verdict |
|---|---|---|---|---|---|
| `<dialog>` + `showModal()` | Baseline high 2022 | 0 | Already used for search (`search.js:38,137`) | | **Keep** |
| `<dialog closedby="any">` | Chrome 134, Firefox 141, **no Safari** | 0 | `search.js:131` (backdrop click closes) | | **WATCH** (one line) |
| Popover API (`popover`, `popovertarget`) | Baseline low 2025-01-27 | 0 | The phone rail as a bottom sheet (`rail.js:30,47`, `data-open` and its CSS) could be `popover="manual"` with top-layer stacking and light dismiss; lab30's quick look (`quicklook.js:6`, an appended `div` toggled with `style.display`) and lens panel | Top layer removes z-index fights with the canvas | **SPIKE** in the stage that next touches the rail; lab30 at L5 |
| Invoker commands (`commandfor`/`command`) | Baseline low 2025-12-12 | 0 | `onclick` handlers that only open or close a dialog or popover (search close, `search.js:24`; rail tabs) | Declarative, no JS | **WATCH** (one year of Baseline; C9) |
| Interest invokers (`interestfor`, hover popovers) | Chrome 149 only | 0 | The 300 ms hover card of the strategy doc (§4) | | **WATCH** |
| CSS anchor positioning | **not Baseline**: web-features gives Chrome 157 and Safari 27 for the current spec, no Firefox (Chrome has shipped an earlier form since 125) | 0 | `qlPlace` (`quicklook.js:33-38`: right of the card, else left, else bottom right, clamped) is `position-try-fallbacks: flip-inline` | Whether an SVG `<g>` can be an anchor is **unverified** (§10 step 0 probes it); lab30 cards are `<g>` in a transformed `<svg>` | **WATCH** |
| @floating-ui/dom | 1.8.0, 2026-07-11, MIT | `floating-ui.dom.browser.min.mjs` 9855 / 4020, but imports bare `@floating-ui/core`: pre-bundle (about 6 KB gzip all in) | `qlPlace` (5 dense lines, about 15 nLOC) with `flip`/`shift` and a virtual element from the card's screen rect | Works on SVG and transformed content | **REJECT** for 15 nLOC; reconsider if production gains hover cards |
| @oddbird/popover-polyfill 0.7.3, css-anchor-positioning polyfill 0.10.2 (BSD-3) | | 26631 / 5889; 3 MB unpacked | Polyfills | | **REJECT** (the popover is Baseline; the anchor polyfill is heavy) |
| Zag.js popover 1.49.0 | MIT | 10 `@zag-js/*` deps | | State-machine widgets; pre-bundle | **REJECT** |

### 4.9 Keyboard, command palette

| Candidate | Now | Size | ESM | Replaces | Fit | Verdict |
|---|---|---|---|---|---|---|
| **tinykeys** | 4.0.1, 2026-09-25, MIT | `dist/tinykeys.mjs` 6440 / 2426, no imports (the two `from "../src…"` strings are in JSDoc comments) | Yes | `waiting.js:165-190` (the `g w` chord timer becomes `"g w"`), `search.js:144-151` (`"$mod+k"`, `"/"`), and the 3 "is typing" predicates behind one guard; about −30 lines net, plus one keymap table that a help screen (stage 13) can print | A keymap as data: hats on keys 1 to 5 (strategy §3.2), lenses and levels are rows, not listeners | **SPIKE**: a new vendored-library option for the owner. The alternative is P19's hand keymap, about the same size without the chord parser. |
| hotkeys-js | 4.1.4, MIT | 5 MB unpacked | Yes | as tinykeys | Global scopes, larger | **REJECT** |
| @github/hotkey | 3.1.4, MIT | 11938 / 3363 | Yes | Declarative `data-hotkey` attributes on the controls | Nice for buttons; chords supported | **WATCH** (tinykeys covers it) |
| ninja-keys | 1.2.2, **2022**, MIT | | lit + shadow DOM | Command palette | C7, stale | **REJECT** |
| cmdk | 1.1.1, React | | | | | **REJECT** |
| @github/combobox-nav | 3.0.2, MIT | 8331 / 1838 | Yes | The listbox walking in `search.js:55-64,109-129` (about −25 lines): arrow keys, `aria-activedescendant`, Enter, wrap-around | Exactly our search dialog's pattern | **WATCH**: a third new option for a 25-line win; take it only together with tinykeys |

### 4.10 Virtual lists

Search pages 20 rows per group (`search/render.js:5`); the waiting and owed lists are short. On the 5000-entry set the
cost is building the index, not the DOM.

| Candidate | Verdict |
|---|---|
| CSS `content-visibility: auto` with `contain-intrinsic-size` (Baseline low 2025-09-15) | **ADOPT if** a long list is ever measured slow: CSS only, zero JS |
| @tanstack/virtual-core 3.19.13 (64792 / 14386), virtua 0.56.0, @lit-labs/virtualizer 2.1.1 (bare `lit` imports) | **REJECT**: nothing to replace |

### 4.11 Tables, 4.12 Markdown, 4.13 Icons

| Area | Candidates checked | Finding | Verdict |
|---|---|---|---|
| Tables | @tanstack/table-core 9.3.1 (MIT), ag-grid-community 36.3.0 (MIT core, 21 MB unpacked), tabulator 6.7.1, gridjs 6.2.0 (2024, Preact) | The why-chain "table" in `views/area/chain.js` is a few columns of mentions; there is no sorting or filtering to delete | **REJECT** |
| Markdown | marked 18.3.0 (54651 / 16479), markdown-it 15.0.3, micromark 4.0.3 (17 deps), snarkdown 2.0.0 (2020); DOMPurify 3.5.0 (MPL-2.0 OR Apache-2.0) | KB text is plain text in `data-authored` elements (`ui/authored.js`); rendering Markdown would change what an authored sentence means and needs sanitising | **REJECT** (an owner question if KB text is ever Markdown) |
| Icons | lucide 1.82.0 (ISC), @phosphor-icons/core 2.1.1 (2024) | `model/icons.js` (64 lines) holds one hand glyph per ontology kind, effect and mark, and `tests/test_web_shell.py` proves no two share a path (design principle 4). A stock set would not keep that one-to-one rule. | **REJECT**; a lucide glyph may be *copied* (ISC) into `icons.js` when a new kind needs one |

### 4.14 Theming and design tokens

| Candidate | Now | Replaces | Verdict |
|---|---|---|---|
| **CSS `light-dark()` + `color-scheme: light dark`** | Baseline high 2024-05 | `tokens.css:40-97`: one declaration per token, `--bg: light-dark(#…, #1d1f27)`, and a `:root[data-theme=dark]{color-scheme:dark}` / `[data-theme=light]{color-scheme:light}` pair for the forced theme. `shell/theme.js` (9 lines) and its call (`main.js:8,32`) go: the CDP harness already forces the theme with `Emulation.setEmulatedMedia` (`docs/design/board/qa/cdp.mjs`). About −35 CSS lines, −11 JS lines. | **ADOPT**. Check first that no QA script sets `data-theme` itself. |
| `@property` (Baseline low 2024-07) | | Typed tokens animate (the 150 ms colour fade of lenses, strategy §3.3) | **ADOPT when** a token is animated |
| Container queries (Baseline high 2023) | | The flow's `matchMedia("(max-width: 720px)")` (`flow.js:14,39`, `sketch/view.js:69`) asks the *viewport*; the graph's direction should follow its *container*. A style query cannot set a JS layout direction, so JS still reads `scroll.clientWidth`; CSS gets `@container` for the card internals. | **SPIKE** with the next flow work (net about 0 JS lines; better phone and rail behaviour) |
| Tailwind v4 CSS-first (in use) | pinned 4.1.11; latest **4.3.5** (2026-11-06), MIT | Already CSS-first: `@theme`, `@source`, no `tailwind.config.js`, no preflight (`assets/board/board.css`). 0 `@apply`. | **Keep**; bump with `mise lock`. Changelog not read. |
| Open Props 1.7.23 (MIT) | | Our tokens are lab28 neutrals and status colours with measured contrast | **REJECT** |
| daisyUI 5.8.3 (MIT) | | Component classes with their own colour semantics, against principle 8 (colour is for status only) | **REJECT** |
| Style Dictionary 5.8.0 (Apache-2.0, 13 deps) | | One consumer, one CSS file | **REJECT** |

### 4.15 Accessibility helpers

| Candidate | Now | Replaces | Verdict |
|---|---|---|---|
| `inert` (Baseline high 2023) | Platform | Spotlight dimming marks every non-target sibling (`highlight.js:45-54`); `inert` is wrong there (dimmed content must stay usable) | **REJECT** for spotlight; use it for the phone rail sheet when it is open |
| focus-trap 8.2.6 / tabbable 6.5.2 (MIT) | | `<dialog>.showModal()` already traps focus | **REJECT** |
| axe-core 4.14.1 (**MPL-2.0**) | 3.3 MB unpacked | A test tool, not shipped: run inside the QA page (`Runtime.evaluate` after injecting `axe.min.js` from a scratch folder) to catch ARIA mistakes in the hand combobox and tabs | **SPIKE** in QA only (never vendored into `static/`); MPL applies only if we modify and ship it |

### 4.16 Drag and drop, 4.17 Charts, 4.18 Export

| Area | Candidates | Finding | Verdict |
|---|---|---|---|
| Drag and drop | SortableJS 1.15.7 (MIT), @atlaskit/pragmatic-drag-and-drop 4.0.0 (Apache-2.0) | The owner's question 8 recommends removing drag; nothing drags today | **REJECT** |
| Charts for metrics | uPlot 1.6.32 (145423 / 41650), Chart.js 4.6.2, ECharts 6.1.0 (Apache-2.0, 59 MB unpacked), @observablehq/plot 0.6.19 (all of d3) | No chart exists. `evals/metrics.md` is Markdown. A readiness bar (strategy §3.1) is one `<meter>` or a CSS width. | **REJECT**; if metrics ever go on the board, `<meter>` and CSS first, uPlot second |
| SVG/HTML to PNG | modern-screenshot 4.7.0 (54773 / 13866), html-to-image 1.11.13 (2025), @resvg/resvg-wasm 2.6.2 (**MPL-2.0**, WASM) | No export feature exists. All of them draw through `data:`/`blob:` URLs or WASM, which C2 blocks. QA screenshots come from CDP `Page.captureScreenshot`. | **REJECT** (an export feature would start with serialising the edge SVG, `XMLSerializer`, as a `.svg` download) |

### 4.19 Testing

| Candidate | Now | Fit with us | Cost | Verdict |
|---|---|---|---|---|
| `node:test` (built in) | Node 22+ (from memory) | Already used by lab30 (`wrap.test.mjs`, `c14.test.mjs`); pure modules in production (`router.parse/format`, `search/index.js` ranking, `model/adapt.js`, `views/*/data.js`) can be tested with no package | Pin `node` in `mise.toml`; add `node --test` to `just check` | **ADOPT** for pure modules. Note `testing.md` (scenarios first): pure-function tables count as unit tests. |
| Our CDP harness | `docs/design/board/qa/cdp.mjs` 42 lines, `run.mjs`, 2329 lines of checks; lab30 `qa/lib/cdp.mjs` 53 plus a third client in `shots/cdp.mjs` (reuse doc D2) | Real input (`Input.dispatchMouseEvent`) as principle 9 demands; it hard-codes a nix Chromium path (`cdp.mjs:6`) that does not exist on this machine | Not in the gate | **Keep**, make it one client and put it in the gate (§9 item 6) |
| Playwright | playwright-core 1.65.1, 2026-11-13, Apache-2.0 (13.6 MB unpacked plus the browser download) | Real mouse via `page.mouse`, auto-waiting, traces, `toHaveScreenshot` with a pixel diff | The first `package.json` (C5) and a browser download; it replaces about 140 nLOC of CDP glue, not the checks | **SPIKE** only if the CDP harness keeps breaking on browser paths. Reuse doc: "not now"; I agree. |
| Vitest browser mode | vitest 5.1.2, @vitest/browser 5.1.2 (2026-11-25), MIT | Component tests in a real browser, but through Vite's dev server with its module graph, not our served `static/` and CSP | Vite (`vite` 8.4.0), a `package.json`, a second module resolution | **REJECT** |
| @web/test-runner | 1.0.1, 2026-11-10, MIT | Serves plain ES modules; mocha in Chrome | 15 deps, `package.json` | **REJECT** (no unique win over `node:test` plus the CDP harness) |
| pixelmatch 8.0.0 (ISC, requires pngjs), odiff-bin 4.5.0 (MIT, native binary) | | Visual regression for `lab30/sheet/compare.mjs` | | **REJECT** (confirms reuse doc L2: decode in the headless page) |

### 4.20 Linting, formatting, type checking

| Candidate | Now | Finding | Verdict |
|---|---|---|---|
| **biome linter** (we pin 2.6.8; latest 2.6.9, MIT OR Apache-2.0) | `biome.json` has `"linter": {"enabled": false}` | `recommended` rules on `static/js`: **8 errors, 14 warnings**. Most are style (`noAssignInExpressions` ×6 and `noCommaOperator` ×9, from the `(listeners.add(l), () => …)` subscribe idiom). Real ones: `noUnusedVariables` at `views/flow/data.js:6`; unused parameters at `sketch/view.js:44` and `waiting.js:48`; `noShadowRestrictedNames` at `spotlight/highlight.js:5` (`escape`); `noThenProperty` at `views/flow/facts.js:46` (an object with a `then` key is treated as a thenable by `await`). On lab30 `src/`: 32 errors, 148 warnings. | **ADOPT** for production: enable `recommended`, turn off the two style rules with a one-line reason each (constitution 8), fix the 5 real findings, add `biome lint` to `just board-js`. lab30 stays out. |
| ESLint, Prettier | | biome covers both | **REJECT** |
| JSDoc + `tsc --checkJs --noEmit` | TypeScript **7.0.2** (2026-07-08, the native Go compiler), Apache-2.0 | TS 7 rewrote JS checking: `@enum` and `@constructor` are gone and `Object` no longer means `any` (Microsoft's announcement; secondary sources for the details). Our code is plain functions and objects, which is the supported case. It needs a `jsconfig.json`, types for the vendored libraries (lit-html ships `.d.ts`; elkjs has `elk-api.d.ts`) and an npm install (C5). | **SPIKE**: one day on `model/` and `graph/` with `// @ts-check`, measure findings, then decide. A lighter first step is `@ts-check` comments read by editors only. |
| `@types/*`, Trusted Types | | lit-html supports Trusted Types; the CSP could add `require-trusted-types-for 'script'` once `glyph()`'s `innerHTML` (`ui/dom.js:16-20`) and the lifecycle's (`lifecycle/diagram.js`) go through lit's `svg` or `unsafeSVG` | **WATCH** (a hardening step after lit-html) |

### 4.21 Developer experience and build

| Candidate | Now | Finding | Verdict |
|---|---|---|---|
| Hot reload over SSE | | The spotlight hub already pushes SSE (`spotlight/connection.js`), and P20 adds a `version` event from `watchfiles`. A dev-only `assets` event when `static/` changes, answered by `location.reload()` (or a CSS-only swap of `board.css`), is about 10 lines on each side. | **SPIKE** after P20, behind `ogy serve --dev`; never on by default |
| esbuild | 0.28.2, 2026-08-08, MIT; native binary, npm distribution | The one-off **pre-bundler at vendoring time** for any library with bare imports (C1): `esbuild --bundle --format=esm --minify` writes one file into `static/vendor/`, recorded in `VENDORED.txt` with the command. Not a runtime build step. Distribution through mise is unverified (`mise registry` lists no esbuild; an `npm:` or `aqua:` backend may work). | **ADOPT as a vendoring tool only when** a library with dependencies is accepted. No build step for our own code. |
| Vite | 8.4.0, MIT | Dev server, HMR, Rolldown build | A second server beside `ogy serve` with its token boundary; our code needs no transform | **REJECT** |
| es-module-shims | 2.8.4, MIT | Import maps for old browsers | C1, C2 | **REJECT** |
| `<link rel=modulepreload>` (Baseline high 2023) | | 70 modules load as a waterfall from `main.js`; preloading the first two levels in `index.html` cuts round trips on a cold load. Loopback makes it cheap, so measure first. | **WATCH** |
| jsDelivr `/+esm` bundles | | A ready ESM bundle of any npm package | Built by a third party and not reproducible from our repo | **REJECT** as a source; use esbuild ourselves |

## 5. Web-platform features that remove JavaScript we wrote

Status from `web-features` 3.48.0; unverified in our browser (§1). "Low" means newly Baseline, in every major engine for
less than 30 months.

| Feature | Status | Removes | Lines | Verdict |
|---|---|---|---|---|
| `light-dark()`, `color-scheme` | high, 2024-05 | `theme.js`, the duplicated dark block in `tokens.css:40-97` | −11 JS, about −35 CSS | **ADOPT** |
| `<dialog>` + `showModal()` | high | already in use for search | — | keep |
| Popover API | low, 2025-01 | the phone rail's open state (`rail.js:16,30,47`) and its z-index CSS; lab30's quick look `display` toggling (`quicklook.js:6`) | about −10 | **SPIKE** |
| Invoker commands | low, 2025-12 | `onclick` handlers that only open or close (search close `search.js:24`) | small | WATCH (C9) |
| `dialog closedby` | not Baseline (no Safari) | `search.js:131` | −1 | WATCH |
| CSS anchor positioning | not Baseline (no Firefox; current spec Chrome 157) | `qlPlace` (`quicklook.js:33-38`) | about −15 nLOC | WATCH; SVG anchors unverified |
| Container queries | high, 2023 | `matchMedia` phone switches for internals (`flow.js:14,39`, `sketch/view.js:69`) where only CSS needs to change | about 0 | SPIKE |
| View transitions (same-document) | low, 2025-10 | lab30's hat switch: the hand slide `el.animate([...])` (`hats.js:68`), the settle timer and `.out` removal (`hats.js:76-78`, `armSettle`), the 150 ms cross-fade on band change (README "30A"); production: the route change in `main.js:44-49` | lab30 about −30 nLOC | **SPIKE** in lab30 L3/L5. The strategy says arrows must not animate: give them `view-transition-name: none`. |
| `URLPattern` | low, 2025-09 | per-route regexes and the 7 `get layer()` re-parsers | about −25 | SPIKE (with P18) |
| Navigation API | low, 2026-01 | the Back index (`router.js:15,34-45`) | about −10 | WATCH |
| Import maps | high, 2023 | nothing: blocked by C1 and C2 | — | not usable |
| `ResizeObserver` | high, 2020 | nothing deleted; it fixes the lifecycle's scale-to-fit, measured only on render (`lifecycle/diagram.js:102-121`), and would let the flow pick its direction from its container (above) | +5 | ADOPT when the lifecycle is next touched (a fix, not a deletion) |
| `@property` | low, 2024-07 | — (enables token transitions) | 0 | when needed |
| `:has()` | high, 2023 | part of spotlight dimming: CSS such as `main[data-spotlight] :is(.block,.row):not([data-spot], :has([data-spot]))` dims without walking ancestors (`highlight.js:45-54`) | about −10 | **SPIKE**: measure style-recalc cost on the 5000-entry set first |
| CSS Custom Highlight API | low, 2026-03 (Firefox 149) | search match marking without rewriting the title node (`search/render.js:7-15`) | about 0 (keeps the mention node intact, which the one-mention rule wants) | WATCH |
| `content-visibility` | low, 2025-09 | virtual lists, if ever needed | — | when needed |
| `text-wrap: balance` | high, 2024-05 | — (better HTML titles; lab30's SVG keeps `wrap.js`) | 0 | ADOPT (CSS) |
| `Intl.RelativeTimeFormat`, `Map.groupBy`, `Set` methods, iterator helpers | high / low | `waiting.js:20-33` (grouping by hand), `adapt.js`'s O(n²) `enrich` (reuse doc D4 already names `Map.groupBy`) | about −10 | ADOPT with D4 |
| Pointer events, `touch-action` | high | lab30 mouse handlers (`ui.js:23-27`) with touch support for free | 0 | ADOPT in lab30 |
| `scheduler.yield()` | not Baseline (no Safari) | would split the 5000-entry index build | — | WATCH |
| `moveBefore` | not Baseline | keeps focus on keyed moves | — | WATCH |

## 6. The reuse doc's front-end verdicts, rechecked

| Reuse doc | Its verdict | Mine | New fact |
|---|---|---|---|
| @preact/signals-core | Not now | Confirm (WATCH) | 1.14.5, 2109 B gzip, no imports: still a clean single file if ever wanted |
| minisearch / fuse.js | No | Confirm | — |
| navigo / URLPattern | No | **Navigo confirm; URLPattern disagree → SPIKE** | URLPattern is Baseline since 2025-09 (Safari 26, Firefox 142), so no polyfill; the route regexes and `layer` getters are repeated per view |
| htmx, lit web components | No | Confirm | Shadow DOM breaks C7 |
| libavoid-js | Spike, 1 day | Confirm the spike, **correct the risks** | 0.5.0 ships `libavoid.wasm` as a separate 476 KB file (no inline base64); production use needs `'wasm-unsafe-eval'`; LGPL is easier to honour with a separate, replaceable file |
| elkjs layered + ports for lab30 | Spike alternative | Confirm | 0.12.2 released 2026-11-25; the worker build moves layout off the main thread |
| JointJS, maxGraph, dagre, yFiles, PathFinding, ngraph.path | No | Confirm | dagre is revived as @dagrejs/dagre 3.1.4 (MIT, 2026-11-24), still without ports or orthogonal routing |
| @chenglou/pretext | No | Confirm | — |
| tex-linebreak, `text-wrap: balance` | No for lab30 | Confirm for SVG; **ADOPT `balance` for production HTML titles** | — |
| d3-zoom, @panzoom/panzoom | No | Confirm for mouse; WATCH d3-zoom for touch | d3-zoom ESM needs a pre-bundle of 5 packages (C1) |
| yoga-layout | No | Confirm | — |
| playwright-core | Not now | Confirm | 1.65.1 (2026-11-13). The live problem is a hard-coded Chromium path that is missing here |
| pixelmatch + pngjs | No | Confirm | pixelmatch 8.0.0 still requires pngjs |
| esbuild | Low priority | **Refine:** a vendoring tool only | C1 makes it the way to vendor any library with dependencies |

## 7. Licences

| Licence | Packages named here | Note |
|---|---|---|
| EPL-2.0 OR GPL-3.0+ | elkjs (vendored, used under EPL-2.0) | EPL is weak copyleft per file: modifications to the vendored file must be offered as source. We ship it unmodified (`VENDORED.txt`). |
| LGPL-2.1+ | libavoid-js | Ship it as a separate, replaceable file with its licence and source link; never inline it into an authored file. In lab30's single-file standalone this needs care (contract decision 12). |
| MPL-2.0 | @joint/core, axe-core, @resvg/resvg-wasm; DOMPurify (MPL-2.0 OR Apache-2.0) | File-level copyleft; none is recommended for `static/`. axe-core in QA only. |
| Non-SPDX | tldraw ("SEE LICENSE IN LICENSE.md"; the tldraw licence restricts production use, from memory, not re-read) | Rejected |
| MIT OR GPL-2.0 | @jsplumb/browser-ui | Rejected |
| Permissive (MIT, ISC, BSD-3, Apache-2.0, 0BSD) | everything else | — |

## 8. Ranked order

Score = lines deleted × confidence ÷ days, as in the reuse doc. The order also weighs bugs, existing owner decisions and
prerequisites.

| Rank | Item | Lines | Conf | Days | Needs the owner | Why here |
|---|---|---|---|---|---|---|
| 1 | Enable the biome linter, fix 5 real findings | 0 net (finds dead code) | 0.9 | 0.25 | — | Free gate (C6); `noThenProperty` is a latent `await` trap |
| 2 | `light-dark()` theme, delete `theme.js` and the duplicate dark block | about 46 | 0.85 | 0.5 | — | Platform, Baseline high |
| 3 | One elkjs loader and one options builder; bump to 0.12.2; pin vendored files with `pin_problems` | about 25 | 0.8 | 0.5 | — (bump within the decided library) | Two loading paths for one 1.6 MB file |
| 4 | `node:test` in `just check` for pure front-end modules; pin `node` in mise | +tests | 0.8 | 1 | — | The first automated JS gate; precondition for the lit-html conversion |
| 5 | **lit-html spike on the flow view** (§10) | about 60 in `flow.js` + `draw.js` | 0.6 | 1 | — (decided) | De-risks bead 9: the measure probe, spotlight marks, CSP |
| 6 | Reuse doc P18 page lifecycle, with `URLPattern` route tables | 165 + 25 | 0.7 | 3 | — | Shrinks what lit-html converts |
| 7 | Reuse doc bead 9: lit-html across the board, vendoring the directives (no `style-map`) | about 500 | 0.5 | 6 | — (decided) | The biggest deletion |
| 8 | elkjs worker build | 0 | 0.6 | 0.5 | — | Responsiveness on the 5000-entry set |
| 9 | Keymap: tinykeys (+ combobox-nav) **or** the P19 hand keymap | about 30 (+25) | 0.7 | 1 | **yes**: new options on `frontend-vendored-libraries` | Hats and lenses on keys need a keymap table either way |
| 10 | Popover API for the phone rail; `:has()` spotlight dimming | about 20 | 0.5 | 1.5 | — | Measure `:has()` first |
| 11 | lab30: pointer events, view transitions for the hat switch, lit-html `svg` for dynamic layers | about 220 nLOC | 0.4 | 3 | — | After the router spike (reuse doc bead 7) |
| 12 | JSDoc + TS 7 `checkJs` spike | 0 | 0.4 | 1 | yes (the first `package.json`) | Type safety for the presentation model |
| 13 | Dev reload over SSE | +20 | 0.6 | 0.5 | — | After P20 |

## 9. Beads-ready items

Each item also requires `just check` green. Proposals for the owner go in through `ogy put` as decision options and are not
acted on before he answers.
- The success lines below are inputs for the planner. `docs/agents/testing.md` asks for acceptance as scenario text
  (Given/When/Then), written when the bead is created with `bd create … --acceptance`.
- A group of items becomes an epic with child tickets (`docs/agents/issue-tracker.md`).

1. **Turn on the biome linter for the board's JS.**
   - Why: there is no JS lint today (C6). The `recommended` rules find an unused variable (`views/flow/data.js:6`), unused
     parameters, a shadowed `escape` and a `then` key on a plain object (`views/flow/facts.js:46`).
   - Success:
     - `biome.json` enables `recommended`. `noAssignInExpressions` and `noCommaOperator` are off, each with a one-line reason.
     - The 5 real findings are fixed.
     - `just board-js` runs `biome lint` and fails on a planted unused variable (seen red).
   - Depends on: nothing.
2. **Theme by `light-dark()`.**
   - Why: `tokens.css:40-97` writes every dark token twice, and `theme.js` mirrors the media query in JS.
   - Success:
     - Each colour token is declared once with `light-dark()`.
     - `data-theme` forces `color-scheme` only.
     - `shell/theme.js` and its call are deleted.
     - The QA contrast measure passes in both themes through `Emulation.setEmulatedMedia`.
   - Depends on: nothing.
3. **One layout loader; elkjs 0.12.2; vendored files pinned.**
   - Why:
     - `graph/elk-layout.js:4-18` loads `/vendor/elk.bundled.js` by an absolute script URL.
     - `views/lifecycle/diagram.js:1` imports the same file as a module.
     - The two ELK option sets drift.
   - Success:
     - The lifecycle calls `layoutGraph` (or one shared `elkOptions(kind)`).
     - The file is loaded one way only.
     - `VENDORED.txt` says 0.12.2.
     - `test_web.py` calls the shelf's `pin_problems` with each vendored file's sha256.
     - The flow and lifecycle checks in `docs/design/board/qa` pass on the three data sets.
   - Depends on: nothing.
4. **The first JS tests in the gate.**
   - Why: none of the 70 modules has a test that runs in `just check`.
   - Success:
     - `node` is pinned in `mise.toml`.
     - `just check` runs `node --test` over table tests for `shell/router.js` `parse`/`format`, `views/search/index.js`
       ranking and `model/adapt.js`.
     - One planted bug is seen red.
   - Depends on: nothing. It blocks items 5 and 7.
5. **lit-html spike on the flow view.**
   - Why: §10.
   - Success: §10's acceptance.
   - Depends on: item 4 (optional), item 3.
6. **One CDP client, found by mise.**
   - Why: three CDP clients exist (`docs/design/board/qa/cdp.mjs`, lab30 `qa/lib/cdp.mjs`, `shots/cdp.mjs`). The first one
     hard-codes a nix Chromium path (`cdp.mjs:6`) that does not exist on this machine.
   - Success:
     - One client reads the browser from an environment variable, or from a mise-pinned Chromium.
     - The board QA `run.mjs` and lab30 `qa/run.mjs` both use it.
     - Reuse doc D2 deletes `shots/`.
   - Depends on: nothing.
7. **Page lifecycle with `URLPattern` routes** (extends reuse doc bead 8).
   - Why: every route re-parses `location.hash` for its layer (`flow.js:18-21` and about 6 siblings) and owns a regex.
   - Success:
     - Routes are a table of `URLPattern`s with named groups.
     - The `get layer()` getters are gone.
     - Back and the crumbs behave the same in the shell checks.
   - Depends on: reuse doc bead 1 (push).
8. **Proposed decision: the board's keymap library.**
   - Why: the `g w` chord timer (`waiting.js:165-190`) and the Ctrl/⌘K handler (`search.js:144-151`); hats and lenses on
     keys 1 to 5 (strategy §3.2).
   - Options on `frontend-vendored-libraries`, or a new decision:
     - (a) the P19 hand keymap, no library;
     - (b) tinykeys 4.0.1 (MIT, 2.4 KB gzip, one file);
     - (c) tinykeys plus @github/combobox-nav 3.0.2 (MIT, 1.8 KB gzip) for the search listbox.
   - Success: the decision is put as a proposal; nothing is vendored before his answer.
   - Depends on: nothing.
9. **Proposed decision: which browsers the board supports.**
   - Why: Popover, URLPattern, Navigation API, view transitions and invoker commands are Baseline "low" (§5); the phone
     column implies iOS Safari.
   - Options:
     - (a) current Chromium only;
     - (b) Baseline "widely available";
     - (c) Baseline "newly available" (latest Chrome, Firefox and Safari).
   - Success: the decision is put; §5's WATCH rows are re-read against the answer.
   - Depends on: nothing.
10. **elkjs in a worker.**
    - Why: 1.6 MB of layout runs on the main thread. lab30's routes take minutes on 288 to 365 cards; production does flow
      layout on every render.
    - Success:
      - `new ELK({workerUrl: "../vendor/elk-worker.min.js"})` (relative, C1) is created once and terminated on unmount.
      - The first paint of the largest workflow of the 5000-entry set is measured before and after.
      - A wheel or keypress during layout is handled within 50 ms.
    - Depends on: item 3.
11. **Phone rail as a popover; spotlight dimming by `:has()`.**
    - Why: `rail.js` toggles `data-open` and the CSS stacks it by hand. `highlight.js:45-54` walks ancestors.
    - Success:
      - The rail sheet is `popover="manual"` at ≤720 px.
      - The overlap script reads zero at 390×844.
      - Spotlight dimming is CSS, and style recalc on the 5000-entry set stays under 16 ms per change (measured).
      - `spotlight-check.mjs` passes.
    - Depends on: item 9 (Popover is Baseline low).
12. **lab30 interaction on the platform.**
    - Why:
      - mouse-only handlers (`ui.js:23-27`);
      - hand slide and settle timers in the hat switch (`hats.js:68,76-78`);
      - inline `style=` strings that production's CSP would block.
    - Success:
      - pointer events with `touch-action: none`;
      - the hat switch through `document.startViewTransition`, with arrows excluded from it;
      - no `style="` in any string lab30 emits (grep in its qa);
      - C1 to C15 green.
    - Depends on: reuse doc bead 7 (the router spike).
13. **Dev reload.**
    - Why: editing JS or CSS needs a manual reload against a token-gated server.
    - Success:
      - `ogy serve --dev` publishes an `assets` SSE event when `static/` changes; the page reloads.
      - The flag is absent from `--help`'s default path and off by default.
      - A test shows that without `--dev` no watcher starts.
    - Depends on: reuse doc bead 1 (P20, watchfiles).
14. **Spike: `checkJs` with TypeScript 7.**
    - Why: the presentation-model contract (`design-views.md` §3.1) is a type; today nothing checks it.
    - Success:
      - On `model/` and `graph/` with `// @ts-check` and JSDoc typedefs, the finding count and the false positives are recorded.
      - A proposed decision is put on whether to add the repo's first `package.json`.
    - Depends on: item 4.

## 10. Worked spike plan: lit-html on the flow view

**Why this one.**
- It is the largest verified deletion (about 500 lines by the reuse doc, 429 `h()` sites by my count).
- The owner has already decided for it, so it needs no new answer.
- Its template functions are the registry of `design-views.md` §3.1: a kind, context or level added by data becomes one
  more recipe function.
- The flow view is the hardest view: it measures DOM before ELK places it, draws an SVG layer, and is a spotlight target.
  Doing it first finds the blockers before bead 9 converts eight views.
- This spike is the first step of bead 9, not a duplicate of it. It converts one view and records what the others need.

**Time box:** one day. **Branch:** a worktree; nothing is committed without the owner's word.

**Step 0. Probe the platform (30 min).**
- Run the scratchpad probe page through the board QA's CDP client, in the browser the QA uses. It tests Popover, anchor
  positioning, an SVG `<g>` as an anchor, URLPattern, Navigation, view transitions and `light-dark()`.
- Record the results in the bead. This also turns §5's "unverified" into measured facts.

**Step 1. Vendor the directives (30 min).**
- Copy these files unmodified from the `lit-html@3.3.3` tarball into `static/vendor/lit-html/`, keeping the package's
  relative layout: `lit-html.js`, `directive.js`, `directive-helpers.js`, `async-directive.js`, and `directives/{repeat,keyed,
  class-map,ref,live}.js`. About 15 KB raw. Leave `style-map` out (§0 item 3).
- Move the existing `vendor/lit-html.js` into that folder.
- Add every file to `VENDORED` (`tests/test_web.py:24`) and `VENDORED.txt`, and pin their sha256 with `pin_problems`.
- `import_problems` must stay green: every specifier is relative.

**Step 2. Convert `views/flow/node.js`, `views/flow/draw.js`'s label, and `views/flow.js`'s head to templates (3 h).**
- `nodeTemplate(item, options)` returns `html\`<div class="flow-node" data-node=${item.id} …>${cardHeader…}</div>\``.
- The mention path stays one function, which now returns a template: `data-renderer="mention"` stays on every mention.
- **The measure probe.** ELK needs real sizes before it places the nodes (`draw.js:33-61`).
  1. Render the templates into the hidden `.flow-measure` element with `render(nodes, probe)`.
  2. Read `offsetWidth`/`offsetHeight`.
  3. Lay out.
  4. Render again into the canvas, setting positions through a `ref` callback, or a small `cssProps` directive, that calls
     `el.style.setProperty`. Never write `style="left:${x}px"`, and do not use `styleMap` either: its first commit writes a
     `style` attribute (§0 item 3), which C2 blocks. The check below counts CSP violations to prove it.
  - Alternatives to measure: render once into the canvas with `visibility:hidden` and move the same nodes, so no second
    render is needed. Use `repeat(nodes, n => n.id, …)` so a re-layout keeps the DOM nodes.
- The edge layer stays `graph/edges.js` for now, or becomes an `svg\`\`` template with `repeat` keyed by edge id. Either
  way `.edge-layer path` stays the QA selector.

**Step 3. Remove the memo and generation counters (1 h).**
- `flow.js:92-94` `signature` and `:41,59,67,115` `drawing`: lit's diffing makes the "skip if unchanged" memo unnecessary for
  the DOM.
- The ELK call still needs a guard against a stale layout. Keep one `AbortController`, or one turn counter, inside
  `drawFlow`, and say why in a comment.

**Step 4. The spotlight marks (1 h).**
- **Risk:** `highlight.js` writes `data-spot`, `data-dim` and `data-spot-current` straight onto view elements. Before,
  `replaceChildren` wiped them on every redraw and the MutationObserver repainted them. lit *keeps* nodes, so a stale
  `data-dim` can survive a redraw on a node that lit did not touch. Meanwhile the observer still fires for the parts lit
  did change.
- Test both orders:
  - spotlight first, then a level change;
  - a level change, then the spotlight.
- If marks go stale, `paintSpotlight` must clear before it marks, which it already does (`highlight.js:14-21,32`). Confirm
  that a lit commit never re-adds a removed attribute: lit only writes the attributes bound in the template, so it does not.
- Write the finding into the bead for the other views.

**Step 5. Acceptance (2 h).** Machine checks: the existing ones, unchanged. Run on all three data sets, 1440 and 390, light
and dark:
- `docs/design/board/qa/flow-check.mjs`, `flow-levels-check.mjs` and `spotlight-check.mjs` pass;
- the overlap measure reads `blockOverlaps=0 textRunsCrossedByEdge=0 blocksEnteredByEdge=0 labelsOnBlocks=0`;
- the stability measure holds: selecting a step changes no other element's rect;
- the forbidden-words gate passes;
- no `style=` attribute is in the served DOM (CSP violation count 0 in the console);
- `import_problems`, `page_problems` and `budget_problems` stay green;
- `grep -c '\bh(' views/flow*.js views/flow/*.js` is 0;
- the converted files are smaller.

**Record:**
- lines before and after in each converted file;
- the measure approach chosen (two renders, or one hidden render);
- the spotlight finding;
- whether `keyed` or `ref` was needed;
- a list of what every other view needs (directives, gotchas).

**Stop rule:** if ELK sizes or positions differ from today's for the same data (compare `page.dataset.size`, `flow.js:69`,
and the edge `d` attributes), stop and report. Do not patch the layout to match.

**What would make me drop it:** the measure step needs two full renders and doubles first-paint time on the 5000-entry set.
Then the flow view keeps `h()` for measured nodes only, and lit-html converts the other seven views (bead 9 without flow).

## 11. Lab31 stack: a real TypeScript project with npm libraries, built with pnpm

The owner's follow-up: "build lab with real typescript and libs, and consider which libs we may need", and "use pnpm".
- Lab31 lives in `docs/design/board/labs/lab31/`. It is a lab, so §2's constraints C1 (relative imports), C3 (the vendored
  list) and C5 (no `package.json`) do not bind it. A bundler resolves bare imports.
- C2 (the CSP) still binds anything meant to reach `ogy serve` later, so the lab keeps to it from day one: no inline
  `style=` attributes, no `eval`, and WASM only behind a named, replaceable file.
- C7 (light DOM, global selectors) stays: lab30's checks C1 to C15 and the board QA read the DOM.
- The layer plan is §4 of `docs/research/2026-11-28-ogy-ui-architecture-review.md` ("the architecture review" below).
  That file is not on this branch yet. I read it in the integration checkout
  (`/home/iorlas/Workspaces/ogy-e7ef37fafaf0a2b7/ontology-graph-visualization-87d2a9/docs/research/`).
- Everything here is a proposal for the builders. Nothing was installed.

### 11.1 Toolchain on this machine (checked)

- `which node pnpm`: both are mise shims (`~/.local/share/mise/shims/`).
- `mise ls`:
  - node 24.22.2 (from `/etc/mise/config.toml`, `lts`) and 24.21.0;
  - pnpm 12.21.0 (`/etc/mise/config.toml`, `latest`);
  - corepack 0.36.0 ships with that node.
- The repo's `mise.toml` pins neither node nor pnpm.
- npm `latest` today: pnpm 12.23.0 (2026-11-22).

**Pin plan:**
1. Add `node = "24.22.2"` and `pnpm = "12.21.0"` to the repo's `mise.toml` and run `mise lock`. Pin the version already
   installed here, so nothing downloads; bumping to 12.23.0 is a later commit.
   - This makes `pnpm` and `node` resolve to exact versions for every recipe, the same way biome and tailwind are pinned today.
2. In `lab31/package.json`, set `"packageManager": "pnpm@12.21.0"` and `"engines": {"node": "24.22.2"}`. In
   `lab31/.npmrc`, set `engine-strict=true`. pnpm itself checks `packageManager`: it refuses or switches on a mismatch
   (pnpm's `manage-package-manager-versions` and `package-manager-strict` settings; from memory, check against pnpm 12's docs).
3. **Corepack without `corepack enable`.** The coordinator asked for `packageManager` plus corepack.
   - `corepack enable` writes `pnpm`/`yarn` shims into the node installation. That is the global install the owner forbids,
     and the shims would shadow mise's.
   - Two ways honour the field with no global shims. Recipes choose one; this file proposes (a).
     - (a) mise's pinned `pnpm`. It is the same version as `packageManager`, and pnpm itself checks the field.
     - (b) `corepack pnpm install --frozen-lockfile` in each recipe. Corepack then fetches exactly the `packageManager`
       version into its own cache (`~/.cache/node/corepack`), and nothing is enabled.
   - (b) makes `packageManager` the single source of the pnpm version. Its cost is one corepack download per version, and
     it relies on corepack shipping with node: it ships with node 24 (0.36.0 here), but Node 25 and later no longer bundle
     it (from memory).
4. Commit `lab31/pnpm-lock.yaml`. Every recipe installs with `pnpm install --frozen-lockfile` and never updates the lock
   implicitly. `pnpm-workspace.yaml` is not needed for one package.
   - Optional: set `store-dir` inside the repo's `.cache/`, so the store does not land in `~/.local/share/pnpm`. That
     store is per user, not global, so it is acceptable as it is.
5. Add just recipes in the repo `justfile`, all with `--dir docs/design/board/labs/lab31`:

   | Recipe | Runs |
   |---|---|
   | `lab31-install` | `pnpm install --frozen-lockfile` |
   | `lab31-dev` | `pnpm exec vite` |
   | `lab31-build` | `pnpm exec vite build` |
   | `lab31-test` | `pnpm exec vitest run` |
   | `lab31-e2e` | `pnpm exec playwright test` |
   | `lab31-check` | `tsc --noEmit`, `biome check`, `vitest run` |

   - `lab31-check` goes into `check-extra` only when the owner says so (architecture review §8 item 6).
   - Every recipe first asserts `pnpm --version` equals the pin, mirroring the `command -v` guards in `justfile:76,93`.
6. Biome: use the repo's mise pin (2.6.8, `mise.toml:10`), not a second copy from npm. `lab31/biome.json` is its own
   config (lint on, `recommended`). One biome version for the whole repo.

### 11.2 The pinned stack

Versions are the npm `latest` on 2026-11-28 unless noted. Licences are from the registry.

| Concern | Package @ exact version | Licence | Why this one |
|---|---|---|---|
| Language | `typescript@7.0.2` (2026-07-08; the native compiler, bin `tsc`) | Apache-2.0 | Type-checks only (`tsc --noEmit`); Vite transpiles. Fast enough to run in `lab31-check`. Fallback if TS 7 trips on a library's `.d.ts`: `typescript@6.0.3` (2026-04-16, the last JS-based compiler). |
| tsconfig | — | — | `strict`, `noUncheckedIndexedAccess`, `exactOptionalPropertyTypes`, `noImplicitOverride`, `verbatimModuleSyntax`, `isolatedModules`, `module: "ESNext"`, `moduleResolution: "bundler"`, `target: "ES2024"`, `lib: ["ES2024","DOM","DOM.Iterable","WebWorker"]`, `resolveJsonModule` (registry JSON), `types: ["vite/client"]`. `"type": "module"` in `package.json`. |
| Bundler and dev server | `vite@8.4.0` (2026-11-26; Rolldown inside) | MIT | Dev server with HMR; module workers out of the box (`new Worker(new URL("./layout/worker.ts", import.meta.url), {type: "module"})`); `?url` imports for `libavoid.wasm`; `vite build` emits a static `dist/` that `ogy serve` could later serve. It needs Node `^20.19 \|\| >=22.12`; 24.22.2 is fine. esbuild alone has no dev server or HMR and would need hand-written worker and wasm handling. |
| Rendering (DOM and SVG) | `lit-html@3.3.3` (directives `repeat`, `keyed`, `class-map`, `ref`, `live`) | BSD-3-Clause | The same renderer production decided on (C4), so lab31 code ports back without a rewrite. `svg` templates for scenes and `html` for pages; light DOM; no compiler. Positions go through SVG attributes or a `setProperty` directive; not `styleMap`, whose first commit is a `style` attribute (C2, §0 item 3). Not `lit`/`LitElement`: shadow DOM (C7). |
| View state | `@preact/signals-core@1.14.5` | MIT | The architecture review's events (`selection`, `hover`, `band`, `hat`, `lens`, `camera`, `snapshot`) become signals. A hat or lens becomes a `computed` over the graph. One `effect` per view calls `render()`. 2.1 KB gzip, no imports. It replaces monkey-patching (`hats.js:93-94`, `quicklook.js:64-67`) with subscriptions, which is the review's rule 5. |
| State machines | none at first; `xstate@5.33.4` (MIT) only if a machine outgrows a typed reducer | MIT | Band hysteresis (`bands.js`) is a two-threshold function. The spotlight's idle/typing/request rule is three states. Write each as a typed `switch` over a discriminated union and test it as a table. Bring in XState when a machine needs parallel or history states (a hat switch during a band cross-fade during a quick-look pin is the likely first). |
| Graph layout (pages and per workflow) | `elkjs@0.12.2` (2026-11-25), run in a module worker | EPL-2.0 (chosen from "EPL-2.0 OR GPL-3.0-or-later") | Production's layout; ports with `FIXED_SIDE`, ORTHOGONAL edges, labels. In a worker through `elk-api.js` with `workerUrl`, or by importing `elk.bundled.js` inside our own worker (simpler under Vite). Spike timings in §11.4. |
| Orthogonal routing | Two routers behind the review's `Router` interface: ELK's own ORTHOGONAL routes (fork a, ELK places); and `libavoid-js@0.5.0` (2026-11-26) **per region**, nudging off, plus our own track pass (fork b, our layouts place). | EPL-2.0; LGPL-2.1-or-later | Measured in §11.4. ELK places and routes the whole synthetic board in 8.5 s. On a grid, libavoid routes 600 fixed boxes and 1800 connectors in 6.3 s with nudging off, while with nudging on 300 boxes take 22 to 32 s. On the board's real placement it did not finish in 15 or 20 min. Incremental re-routing costs about as much as a full run. libavoid is two days old: pin it exactly, keep `0.4.5` as the fallback, and load `libavoid.wasm` as a separate asset (LGPL replaceability). Production would need `'wasm-unsafe-eval'` (C2). |
| Zoom and pan | `d3-zoom@3.0.1` + `d3-selection@3.0.1` (+ `@types/d3-zoom@3.0.9`) | ISC (types MIT) | Wheel, drag, pinch and touch, with `wheelDelta(e => -e.deltaY / 500)` to keep the contract's `exp(-deltaY/500)`. `scaleExtent` handles the clamps. The transform maps onto `ViewState.camera`. The bundler resolves its five d3 dependencies, which C1 blocked in production. |
| Text measurement | the platform: `OffscreenCanvas` + `measureText` inside the geometry worker | — | Geometry (layer 6) runs in Node tests through an injected `Measurer`. In the browser it runs where layout runs, so the main thread never measures. Port lab30's `wrap/wrap.js` (balanced DP) to TypeScript with its `node:test` table moved to vitest. No library: pretext predicts greedy CSS wrap (rejected, §4.7). |
| Popovers and quick look | the Popover API (`popover="manual"`) + `@floating-ui/dom@1.8.0` | MIT | The quick look goes in the top layer, placed beside an SVG card through a virtual reference built from the card's `getBoundingClientRect()`, with `flip` and `shift`. That replaces `qlPlace` (`quicklook.js:33-38`). CSS anchor positioning is not Baseline, and SVG anchors are unverified (§4.8). |
| Keyboard | `tinykeys@4.0.1` | MIT | One keymap table as data: hats on keys 1 to 5, lenses, band stepper, `g w`, `$mod+k`, Esc. Sequences built in. 2.4 KB gzip. The help screen prints the same table. |
| Search listbox | `@github/combobox-nav@3.0.2` | MIT | The ARIA combobox walking that `search.js:55-64,109-129` writes by hand |
| Routing (URL = view state) | the platform `URLPattern` (Baseline 2025-09) | — | View plugins declare `route: {pattern}`. The router matches the hash against the plugins' patterns; no library. |
| Schema of the ogy export | `valibot@1.5.0` | MIT | Validates the transport envelope at the data manager (`/api/inspection` schema 2, `/api/standing`, SSE frames) and reports a precise path on a mismatch. Tree-shakable, so the shell pays only for the schemas it uses. `zod@4.6.7` is the alternative (§11.5). |
| Types from the ontology export | a codegen script in the lab: `scripts/gen-ontology.ts`, run with Node 24's built-in TypeScript type stripping (`node scripts/gen-ontology.ts`, no tsx) | — | It reads `inspection.ontology` (kinds, parts, `link_fields`, `sentence_field`, layers; `src/ogy/inspect.py`) from a saved export and writes `src/generated/ontology.ts`. That file holds a `Kind` string union, per-kind field interfaces and `LinkField` unions, plus a valibot schema per kind. `lab31-check` regenerates it into a temp file and diffs it, so a kind change in ogy fails the lab until it is regenerated (the review's coverage rule). Registry JSON (`kinds.json`, `fields.json`) is typed by `satisfies Record<Kind, KindView>`, so a missing or misspelt kind is a type error. |
| Unit and property tests (layers 3 to 7) | `vitest@5.1.2`, Node environment | MIT | Pure modules: the graph adapter, projections, geometry with a fake measurer, layout and router contracts. It shares Vite's config and TS transform. |
| DOM contract tests (layers 8 and 9) | `@vitest/browser@5.1.2` + `@vitest/browser-playwright@5.1.2` + `playwright@1.65.1` | MIT / Apache-2.0 | Renders a view into real Chromium and asserts the DOM contract: `data-node`, `data-port` and `data-renderer="mention"`, no `style=`, overlap counts. |
| End-to-end, real input, visual regression | `@playwright/test@1.65.1` | Apache-2.0 | `page.mouse` and `page.keyboard` satisfy principle 9 (real input). `expect(page).toHaveScreenshot()` gives per-scene pixel baselines (its own diff, so no pixelmatch). It runs lab30's C1 to C15 rewritten as fixtures. Trace on failure. |
| Lint and format | biome 2.6.8 from mise (repo pin) | MIT OR Apache-2.0 | Lint on, `recommended`. Plus one custom rule for the review's rule 1: no kind or field string literals outside `src/registry/`, as a `noRestrictedSyntax`-style check or a 20-line vitest that scans `src/`. Biome's plugin support for such a rule is unverified; the test is the fallback. |

Not in the stack: Preact, Solid, Svelte, React and everything built on React (React Flow, tldraw, excalidraw); cytoscape,
G6, X6, JointJS and sigma (§4.5); Immer; a CSS framework beyond the board's own tokens. The CSS is plain CSS files with
`light-dark()` tokens, imported through Vite. Tailwind is optional: the production board uses it, but the lab's cards are
SVG, where utilities do not apply.

### 11.3 Module layout, mapped to the architecture review's layers

```
docs/design/board/labs/lab31/
  package.json  pnpm-lock.yaml  .npmrc  tsconfig.json  vite.config.ts  vitest.config.ts  playwright.config.ts  biome.json
  scripts/gen-ontology.ts            # ontology export -> src/generated/ontology.ts (types + valibot schemas)
  data/                              # saved exports: tool, ogy, synthetic (one adapter; lab30's shapes retired)
  src/
    sources/      server.ts standalone.ts          # 1 Sources: fetch + EventSource, standalone JSON; valibot at the edge
    data/         manager.ts snapshot.ts           # 2 Data manager: one immutable Snapshot; signals-core signal; refetch on SSE version
    schema/       envelope.ts                      #   valibot schemas of inspection v2, standing, SSE frames
    generated/    ontology.ts                      #   codegen output, committed, diff-checked
    graph/        toGraph.ts indexes.ts            # 3 Graph adapter: pure, O(N+E), out/in indexes; no library (graphology rejected: our queries are by role)
    registry/     kinds.json fields.json icons.json theme.json bands.json hats/*.json resolve.ts
                                                   # 4 Registry: viewer-owned data, typed by satisfies Record<Kind,…>; defaults from descriptors
    projections/  flowOf.ts lifecycleOf.ts chainOf.ts tiles.ts searchIndex.ts perspective.ts
                                                   # 5 Projections: pure queries by role, one file each
    geometry/     measurer.ts wrap.ts recipes.ts items/*.ts cardGeom.ts
                                                   # 6 Geometry: OffscreenCanvas measurer (injected), balanced wrap, recipes as data
    layout/       worker.ts protocol.ts elkLayered.ts (fork a) productLayout.ts joinedLayout.ts (fork b)
                  routers/elk.ts routers/avoid.ts routers/tracks.ts
                                                   # 7 Layout + routes in a module worker: elkjs, libavoid-js (no nudging) + own track pass
    paint/        identity.ts svgScene.ts domPage.ts heads.ts
                                                   # 8 Paint: lit-html svg/html templates from tables; one identity token; no style attributes (CSSOM or SVG attributes only)
    views/        entry.ts flow.ts lifecycle.ts area.ts map.ts waiting.ts decision.ts canvas/
                    canvas/ view.ts camera.ts (d3-zoom) bands.ts hats.ts lenses/*.ts quicklook.ts (Popover + floating-ui)
                                                   # 9 Views as plugins: {id, family, route, needs, render -> {update, destroy}}
    shell/        main.ts router.ts (URLPattern) host.ts commands.ts (tinykeys) rail.ts search.ts (combobox-nav) spotlight.ts
                                                   # 10 Shell: URL = view state, view host, command registry
    styles/       tokens.css (light-dark) base.css views/*.css
  tests/
    unit/         *.test.ts                        # vitest node: layers 3-7, table tests, registry coverage vs generated/ontology.ts
    dom/          *.browser.test.ts                # vitest browser (Playwright provider): DOM contract of paint and views
    e2e/          c01..c15.spec.ts scenes.spec.ts  # @playwright/test: lab30 C1-C15 ported, real mouse, toHaveScreenshot
```

- Dependencies point downward, as in the review: layers 3 to 6 import no DOM type. The test is a tsconfig per layer group,
  or `lib` without `DOM` for `src/graph`, `src/projections` and `src/geometry`, so a stray DOM use fails `tsc`.
- Layer 7 imports only 3 to 6 plus elkjs and libavoid-js.

| Module | Libraries |
|---|---|
| `sources/`, `schema/` | valibot |
| `data/` | @preact/signals-core |
| `graph/`, `projections/`, `registry/` | none (`generated/ontology.ts` types) |
| `geometry/` | none (platform `OffscreenCanvas`) |
| `layout/` | elkjs, libavoid-js |
| `paint/` | lit-html |
| `views/canvas/` | d3-zoom, d3-selection, @floating-ui/dom |
| `shell/` | tinykeys, @github/combobox-nav, `URLPattern` |
| tests | vitest, @vitest/browser-playwright, @playwright/test |

### 11.4 Spike: elkjs and libavoid-js on lab30's synthetic set (measured)

Setup:
- Data: `docs/design/board/labs/lab30/data/synthetic.json`. It holds 1564 nodes and 2046 edges: 40 workflows, 200 steps,
  104 ends, 300 top cards and 5 product areas, plus `platform` and `constitution`.
- Tools: node 24.22.2, with elkjs 0.12.2 and libavoid-js 0.5.0 run from their npm tarballs in the session scratchpad. Nothing
  was installed.
- Boxes have fixed sizes: step 180×80, end 120×40, card 240×140.
- Each edge end maps to its nearest step, end or top card. Self links and duplicates are dropped.
- Scripts: `route.mjs`, `route2.mjs`, `route2-nonudge.mjs`, `scale.mjs`, `scale-local.mjs` and `scale-var*.mjs` in the scratchpad. They are throwaway probes, not lab
  code.
- Machine: aarch64, 14 cores. Two probes sometimes ran at the same time; each run is single-threaded.

| Run | Input | Wall time |
|---|---|---|
| ELK per workflow (what a page view does) | 40 separate graphs: steps and ends, a port per edge end, `FIXED_SIDE`, ORTHOGONAL | **835 to 947 ms for all 40**, worst single workflow **113 to 154 ms** (two runs) |
| ELK over the top cards | 288 cards (workflows as boxes sized from the run above), 826 links rolled up to cards, ports, ORTHOGONAL | **1.09 to 1.30 s**; result 20074 × 27149 world units |
| ELK over everything, hierarchical | area frames > workflow frames > steps and ends, plus the other cards: 552 leaves, 1666 links, `INCLUDE_CHILDREN`, ports, ORTHOGONAL | **8.5 s**; result 14238 × 34435 |
| libavoid scaling, random far pairs, its nudging on (`idealNudgingDistance` 10, `nudgeOrthogonalSegmentsConnectedToShapes`, `nudgeSharedPathsWithCommonEndPoint`) | N boxes on a grid, 3N connectors between random boxes, one shared non-exclusive pin per side | N=50: **7.1 s**; N=100: **43.6 s**; N=200 stopped after 3 min. Moving one box and re-routing: 6.3 s and 36.1 s. |
| the same, near pairs (each connector to an adjacent box) | | N=100, M=300: 2.6 to 5.0 s (two runs, the second with another probe running); N=300, M=900: 22.5 to 32.4 s |
| the same, near pairs, **nudging off** (`idealNudgingDistance` 0, the nudging options off) | | N=100: **0.18 s**; N=300: **1.7 s**; N=600, M=1800: **6.3 s**. Moving one box: 0.16 s, 1.5 s, 6.9 s. |
| the same, random far pairs, nudging off | | N=100: **0.72 s** |
| the same, near pairs, a distinct point end per connector instead of a shared pin (like ELK's one port per edge end) | | N=100, nudging on: 2.2 s; nudging off: 0.30 s. Pins are not the cost. |
| libavoid over the synthetic placement, nudging on | 552 boxes, placed by the flat top-card ELK run plus the per-workflow runs (not the hierarchical one), 1549 connectors (many are `serves` links from `platform` to all five product areas) | **did not finish in 1200 s** (killed by `timeout`; the ELK phases before it took about 2 s) |
| the same, nudging off | | **did not finish in 900 s** (killed by `timeout`). The grid result above does not carry over to this placement. The cause is not diagnosed. Candidates: the long cross-area `serves` links over a 20074 × 27149 board, and steps packed edge to edge inside their workflow box. |

What the numbers say:
1. **elkjs is fast enough for lab31, in a worker, when ELK also chooses the positions.**
   - A page's workflow lays out in under 160 ms.
   - The top cards lay out in 0.9 to 1.3 s, which fits the architecture review's 2 s first-paint budget.
   - The whole board, hierarchical with ports, takes 8.5 s, which misses that budget cold. It needs a cache keyed by snapshot
     version, or the flat run first and the hierarchical run after.
   - For comparison: lab29D's grid router took 281 s on this set (lab30 data README), and lab30's A* "needs minutes".
2. **libavoid on a grid: its routing is fast and its nudging is not. On the real placement: neither finished.**
   - On a grid with nudging off, 600 boxes and 1800 near connectors route in 6.3 s. Pins versus point ends make little
     difference.
   - On the synthetic board's real placement (552 boxes, 1549 connectors), it did not finish in 900 s with nudging off, nor
     in 1200 s with nudging on. The grid numbers do not predict the real board. Diagnose the cause before relying on
     libavoid beyond one region: route per area first, then add the cross-area links.
   - With nudging on, the cost grows much faster than the size. On near pairs, 3× the boxes took about 8× the time; random
     far pairs grew worse still.
   - Nudging is what separates parallel segments that share a corridor. Without it, lines lie on top of each other, which
     is what lab30's `channels.js` (track assignment) exists to prevent.
   - `moveShape` re-routing costs about as much as a full run in every configuration tried. Incremental routing does not
     make a hat switch cheap.
   - Directional pins are exclusive by default, one connector each. Shared pins need `setExclusive(false)`: the first run
     hit hundreds of "has no pins with class id" warnings until that was set.
3. **The two tools answer different questions, and the choice between them is a fork for the owner.**
   - **(a) ELK places and routes.** Layered layout with ports, in a worker. It is fast and needs no hand router. But ELK
     chooses the positions, and the reuse doc notes that ELK's `fixed` mode does not route. So the hand reading order of
     lab30's Product and Joined layouts (strategy §3.3) would have to come from ELK partitions and model order. That is an
     owner question on the answered `card-keeps-one-rectangle` and `arrows-attach-to-parts` decisions, and on the
     strategy's two layouts.
   - **(b) Our layout places, a fixed-box router routes.** It keeps Product and Joined as designed, but **no measured
     router does it at board scale yet**. Candidates:
     - libavoid per region (one area or one Joined lane): ≤ 100 boxes without nudging took 0.2 to 0.7 s on a grid;
     - the cross-area links rolled up to one route per pair of areas (strategy §3.1, the Areas band);
     - a track pass for parallel lines: lab30's `channels.js` rewritten as real left-edge assignment (reuse doc L6), or
       libavoid's nudging per region.
   - Strategy D5 routes per (layout, band). The reuse doc found that the 22u stub differs per band, so routes are **not**
     shared across bands. In (b), routing cost is per band: about 5 × 6 s cold for the whole board without nudging, so it
     must be cached, and the real-placement result above says to measure per region first.
4. **Recommendation for lab31.** Build both behind the review's `Layout` and `Router` interfaces. Do not pick one before C1
   to C15 run on both.
   - `layout/elkLayered.ts`: fork (a), with layout and routes.
   - `layout/productLayout.ts` and `layout/joinedLayout.ts` with `routers/avoid.ts` (per region, nudging off) plus
     `routers/tracks.ts`: fork (b). Its first task is the real-placement diagnosis above.
   - C8 and C9 then decide on real output. Lab30's hand A* (`route.js`) is retired in either case.
5. **Not measured.** The quality of the routes: crossings, C8 hop room and C9 no pass-through. Neither probe drew anything.


### 11.5 Alternatives considered

| Concern | Chosen | Alternatives and why not (now) |
|---|---|---|
| Package manager | pnpm 12.21.0 via mise | npm (no strict store, the owner asked for pnpm); corepack-managed pnpm (writes global shims) |
| Bundler | Vite 8.4.0 | esbuild 0.28.2 alone (no dev server or HMR, hand worker and wasm plumbing); Rolldown directly (Vite wraps it); Parcel; Bun's bundler (not in mise here, a second runtime) |
| Rendering | lit-html 3.3.3 | Preact 11.2.0 + `@preact/signals` (a VDOM, JSX via the bundler; viable, but production decided lit-html, so code would not port back); Solid 2.0.4 (a major only days old; needs its JSX compiler); Svelte 5 (a compiler, its own file format); hand SVG strings (what lab30 does; C2 and the monkey patches) |
| State | @preact/signals-core 1.14.5 | nanostores 1.5.5 (similar, less general); `signal-polyfill` 0.2.3 (TC39 proposal, still early); XState 5.33.4 (later, per machine); Redux-style reducer only (no derived values) |
| Layout | elkjs 0.12.2 | @dagrejs/dagre 3.1.4 (no ports, no orthogonal routing); d3-dag 2.0.0 (no ports); Graphviz WASM (ortho ignores ports) |
| Routing | ELK ORTHOGONAL (fork a) and libavoid-js 0.5.0 without nudging plus a track pass (fork b), both built (§11.4) | libavoid over the whole board (measured: super-linear with nudging on a grid, and no result in 15 to 20 min on the real placement); lab30's hand A* (`route.js`; 29D's grid router took 281 s at this scale); JointJS `@joint/router-avoid` (wraps the same libavoid, adds JointJS); `@mr_mint/elkjs-libavoid` (ELK JSON plus libavoid; unread, worth a look) |
| Zoom | d3-zoom 3.0.1 | lab30's `camera.js` (mouse only); @panzoom/panzoom 4.6.2 (CSS transforms, not an SVG `transform`); @use-gesture (stale since 2024); @xyflow/system 1.0.1 (pulls d3 anyway and React-Flow-shaped types) |
| Text | OffscreenCanvas + ported `wrap.ts` | @chenglou/pretext 1.0.0 (greedy, not balanced); tex-linebreak 0.9.0 (a different objective) |
| Positioning | Popover + @floating-ui/dom 1.8.0 | CSS anchor positioning (not Baseline; SVG anchors unverified); hand `qlPlace` |
| Keyboard | tinykeys 4.0.1 | hotkeys-js 4.1.4 (heavier, global scopes); @github/hotkey 3.1.4 (declarative attributes; good for buttons, weaker as one table) |
| Schema | valibot 1.5.0 + codegen | zod 4.6.7 (bigger community, larger bundle, `z.toJSONSchema`); typebox 1.4.7 (JSON-Schema-native: the better choice if ogy itself ships JSON Schema for the export through pydantic `model_json_schema()`, which the reuse doc calls a cheap win); arktype 2.2.10; quicktype or json-schema-to-typescript 16.0.0 (only once a JSON Schema exists) |
| Unit tests | vitest 5.1.2 | `node:test` (zero deps, but no TS transform or Vite config sharing); web-test-runner 1.0.1 |
| E2E and visual | @playwright/test 1.65.1 | our CDP harness (keep it as the reference for production until it is ported); pixelmatch 8.0.0 or odiff 4.5.0 (Playwright's own screenshot diff suffices) |
| Lint | biome 2.6.8 (mise) | ESLint + typescript-eslint (two tools, slower; only if a type-aware rule is needed); `@biomejs/biome` from npm (a second biome version in the repo) |
| Worker RPC | a typed `postMessage` protocol (`layout/protocol.ts`, discriminated unions) | comlink 4.4.2 (Apache-2.0, last release 2024-11; fine, but the protocol is three messages) |

### 11.6 Risks

1. **Playwright's Chromium does not start on this machine.** `~/.cache/ms-playwright/chromium-1254/chrome-linux-arm64/chrome`
   fails with "libglib-2.0.so.0: cannot open shared object file" (aarch64, OrbStack). The board QA's nix Chromium path
   (`docs/design/board/qa/cdp.mjs:6`) is absent too.
   - Before anything else, a builder must find a runnable Chromium: install the system libraries, use a nix chromium via
     `launchOptions.executablePath`, or run Playwright in its Docker image.
   - Without that, the DOM and e2e tiers cannot run here.
2. **TypeScript 7 is a rewrite.** Its JS/JSDoc checking changed (we write TS, so that matters less), and a library's
   `.d.ts` may expose a checker difference. Fallback: `typescript@6.0.3`.
3. **libavoid-js 0.5.0 is two days old**, LGPL, and WASM.
   - Pin it exactly; keep 0.4.5 as the fallback; ship `libavoid.wasm` as a separate asset.
   - Production adoption needs `'wasm-unsafe-eval'` in the CSP (a server change in `boundary.py:39`) and an owner answer on
     `frontend-vendored-libraries`.
4. **A lab that ports back.** Production is bundler-free (C1). Code written against bare imports and Vite features
   (`import.meta.url` assets, `?url`, JSON imports) does not drop into `static/js`. Two ways out, an owner choice:
   - production adopts a Vite build whose `dist/` the Python package ships, which changes `view-frontend-build`, the
     budget check and the import check;
   - or lab31 stays a lab, and the ports back are by hand.
   Ask before lab31 grows past the spike.
5. **lit-html plus signals.** An `effect` that renders on every signal change can thrash during wheel zoom. The camera must
   be a transform-only path outside lit (strategy §2.4: zoom inside a band is a transform only). Rule: views read
   `camera` only in `canvas/camera.ts`, never in a template.
6. **The registry turns into a second ontology** (the review's own risk). Generated types make it easy to add meaning in
   TS. Rule: `src/registry` holds only icon, tone, family, recipe, role and rank, and a test fails on any other key.
7. **pnpm 12 settings from memory.** `manage-package-manager-versions` and `package-manager-strict` are named from pnpm
   9 and 10 docs. Verify them against pnpm 12 before relying on them.
8. **Node type stripping for the codegen script** is on by default in Node 24 (from memory). If not, run it with
   `--experimental-strip-types`.
9. **`vite build` output and the CSP.** Vite may inline small assets as `data:` URLs (`build.assetsInlineLimit`). Set it
   to `0`, so nothing depends on `img-src data:`.
10. **Scale.** Geometry for 300 cards at five bands, plus routing per band (strategy D5), multiplies the §11.4 timings by
    the number of bands. The worker keeps the page responsive, but the first paint of the canvas is the budget the review
    asks for (§8 item 8: under 2 s).
    - Measured: the flat top-card ELK run (0.9 to 1.3 s) fits that budget.
    - The hierarchical run (8.5 s) does not fit cold, and fixed-box routing of the whole board did not finish at all
      (§11.4).
    - So the first paint uses the flat routes or a cached table keyed by snapshot version. The full tables are computed in
      the worker after first paint.
11. **The fork in §11.4 item 3 is an owner question.** Either ELK chooses positions, or our Product and Joined layouts
    keep them and a fixed-box router routes. Builders should build both behind the interfaces and not settle it in code.

## 12. Unverified, and what I could not check

- Every platform verdict in §5 comes from `web-features` 3.48.0, not from our browser. No Chromium would start here: the
  Playwright build is missing `libglib`, and the QA's nix path is absent.
- Whether an SVG `<g>` can be a CSS anchor: not run.
- The CSP consequences in §0 item 3 and §2 C2 are read from the policy text and the spec, not from a page load:
  - WASM needs `'wasm-unsafe-eval'`;
  - `data:` and `blob:` images are blocked by `img-src`;
  - an inline import map needs a hash or nonce;
  - `styleMap`'s first commit writes a `style` attribute (read in the lit-html source).
- The elkjs 0.12.1 → 0.12.2 changelog: not read.
- Tailwind 4.1.11 → 4.3.5 changes: not read.
- TypeScript 7's exact JSDoc changes: the announcement exists (2026-07-08); details are from secondary sources.
- tldraw's licence terms: from memory; the tarball's `LICENSE.md` was not read.
- Whether esbuild installs through mise: `mise registry` lists no esbuild; other backends were not tried.
- The `:has()` dimming cost and the elkjs worker gain: not measured.
- TC39 Signals stage: from memory.
- Lab31:
  - pnpm 12's `packageManager` handling (`manage-package-manager-versions`, `package-manager-strict`) and Node 24's default
    type stripping are from memory.
  - The quality of the spike's routes (crossings, C8, C9) was not measured; only timings were.
  - The libavoid timings use a grid placement, not the board's real one, except the full run.
  - Biome's support for a custom "no kind literal" rule is unverified.
- Node's minimum version for `node:test`: from memory.

## Sources

- npm registry metadata and tarballs, fetched 2026-11-28 (`https://registry.npmjs.org/<package>`), for every version, date,
  licence and measured size above.
- `web-features` 3.48.0, `https://unpkg.com/web-features/data.json`, for Baseline status.
- [Announcing TypeScript 7.0](https://devblogs.microsoft.com/typescript/announcing-typescript-7-0/) (2026-07-08); JSDoc
  details from [ithome](https://www.ithome.com.tw/news/172670) and other secondary reports.
- CSP and import maps: [MDN script-src](https://developer.mozilla.org/docs/Web/HTTP/Headers/Content-Security-Policy/script-src),
  [CSP Level 3](https://www.w3.org/TR/2026/WD-CSP3-20260505/).
- libavoid-js 0.5.0 README (in the tarball): separate `libavoid.wasm`, `AvoidLib.load()`, migration guide from 0.4.x.
- Repository files cited inline by path and line.
