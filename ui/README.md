# ui: the board front end (TypeScript, pnpm)

Served by `ogy serve` at `/app/`, next to the existing board (`/`), which it does not replace yet. Vite builds it into
`src/ogy/web/static/app/`; that build is committed (like `board.css`) and ships as package data. Colours stay in CSS: the page
links `/board.css` and `src/app.css` maps each tone to one of its tokens. The CSP is `default-src 'self'`: no inline script or
style, no import map, no CDN; vendored libraries are bundled.

- `src/data`: valibot schemas of `/api/inspection` (schema 2) and `/api/standing`, conditional-GET loaders, `/api/events`
  `version` frames, `createLive` (reload inspection first, then standing). `derive.ts` checks entries against the document's own ontology.
- `src/graph`: `toGraph`, the one place relations resolve into nodes, edges and in/out indexes. Pure, no DOM.
- `src/registry`: kinds, fields (roles), icons, tones, hats and views as data; `resolve.ts` gives defaults and the "no view hint" mark.
- `src/store`: signals. `src/projections`: pure queries. `src/shell`: the minimal page. `src/index.ts`: the entry.

Commands (from the repo root; pnpm and node are pinned in `mise.toml`, no global install): `just ui-install`, `ui-build`,
`ui-test` (vitest, node, with the coverage floor in `vitest.config.ts`; it only rises), `ui-typecheck` (tsc strict), `ui-lint` (biome),
`ui-knip` (unused deps and exports), `ui-arch` (dependency-cruiser: layer edges, no cycles, no orphans), `ui-typos` (typos; domain terms in
the root `typos.toml`), `ui-build-check` (fails on a stale committed build). `just check` runs all of them; prek runs biome and typos on staged ui files. After changing a kind or field in the ontology, refresh the test documents with
`OGY_UI_FIXTURES=1 just test tests/test_ui_fixtures.py`.

Add by data, in `src/registry/`: a kind is a row in `kinds.ts` (icon, tone, family, rank); a field role is a row in `fields.ts`;
a hat is an entry of `HATS` and a view an entry of `VIEWS` in `hats.ts`; a tone needs a `.tone-<name>` rule in `src/app.css`.
Without a row a kind still renders, with the default view and a visible "no view hint" mark. Real-browser smoke check:
`node docs/design/board/qa/app-check.mjs` (needs a runnable Chromium; `CHROMIUM=<path>` overrides the default).
