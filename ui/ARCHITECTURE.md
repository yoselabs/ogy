# ui architecture

Vertical slices on top of horizontal layers, enforced by `just ui-arch` (dependency-cruiser, `.dependency-cruiser.cjs`).

```
src/
  contracts/   Valibot schemas, one file per endpoint (inspection, standing, events), inferred types. Imports nothing.
  api/         fetch loaders, the SSE watcher, TanStack Query keys and hooks. Imports contracts.
  engine/      the drawing engine: geometry, router, paint, camera, bands, text, graph, registry, projections, views.
               Uses React (paint/ draws the board SVG as typed, keyed components); no router, state or query library; knows no slice, no api, no ui.
  ui/          the design system: theme tokens (theme.css), fonts, shadcn-style components. Imports nothing of ours.
  features/    one folder per slice: overview, area-board, quick-look, search, links, entry, walk, waiting, answer, review. Imports contracts, api, engine, ui and
               app/providers; never another slice.
  app/         the shell (App, Header, routes) and providers/ (query client, model, board bridge, theme).
  main.tsx     the entry.
```

## Rules

- Parse at the boundary: a payload is parsed by its contract in `api/`, once; everything after it is a typed value.
- The engine is framework-free. It writes one `BoardView` into a tiny store and takes `BoardCommands`; `app/providers/board.ts`
  mirrors the store into zustand and the slices read it. React never sets hat, lens, selection or camera; the engine owns them.
- Server data is TanStack Query (one `snapshot` query: the inspection, then the standing facts of the same version). `/api/events`
  `version` frames invalidate it when the version differs from the one held. Client state is zustand (the board view, the theme).
- Routing is wouter with the browser-history location (clean paths; the server answers every non-API GET with the page; an old `/path` URL is rewritten to `/path` at load; a click on an in-app link moves the router): `/`, `/board/<area>`, `/board/<area>/<address>`, `/board/*`, `/flow/<address>`,
  `/waiting`, `/review`, `/decision/<address>`, `/entry/<address>` (the page of one entry), `/walk/<workflow>` (a walk through a workflow).
  Every address is a real `<a href>`.
- Colours live in `ui/theme.css` only (`light-dark()` tokens, `data-theme` overrides the system); the board's SVG reads them as CSS variables.
  No inline style or script (the page keeps to `default-src 'self'`).
- A slice is a folder of components; no empty folders, no barrel files.

## Search

`features/search/`: the command palette (`/` or Ctrl/Cmd+K, or the header button; cmdk inside a native modal `<dialog>` from `ui/command.tsx`,
so the browser traps the focus, closes on Escape and restores it; Radix Dialog is not used because its scroll lock injects a `<style>`).
`searchIndex.ts` builds one MiniSearch index per graph (a memo on the snapshot's graph, never per keystroke): every entry that has an area, by
address, kind, sentence and title, all words must hit (like `ogy find`), word starts and one slip from five letters. Results group by kind with the
registry's icon and tone and are real `<a href>` built by `engine/model/links.ts` (`hrefOf`, already a shared layer, so no helper moved).
The header (app layer) composes `SearchPalette`; the slice imports no other slice. Real-browser check: `docs/design/board/qa/search-check.ts`.

## Answering

Only a person's click answers. `features/waiting` shows what waits (`/waiting`) and one decision (`/decision/<address>`) as an owner card
that reads alone: why it comes up, the question, EVERY option with what it makes true, the proposal. `features/answer` is the form: no option
is selected until picked, the paraphrase (`said`) is pre-filled with the option's label and editable, and what the server recorded is shown
back. The two slices meet in `app/DecisionRoute.tsx`. `contracts/answer.ts` is the request and reply of `POST /api/answer` (the server
adds `where: ui:board/<token>`); `api/client.ts` posts it and `useAnswer` invalidates the snapshot. A refusal (409 stale, 400) is shown and
nothing is written.

## Review deck

`features/review/` is Design A of `docs/research/2026-11-28-decision-ux.md`: `/review` shows the waiting decisions one at a time
(next, back, later, a progress count, keys 1-9 / arrows / U / P / ?, undo of the last answer of the sitting). The proposal stays
behind a button; every option has the same fields; there is no key that answers for the owner or answers all. It answers through the
same `POST /api/answer` as the form. The server has no un-answer, so undo reopens the decision and a new answer is recorded after
the old one (the record keeps both). The slice imports no sibling: `app/ReviewRoute.tsx` hands it the owner cards, the area badge
and the option sketch of `features/waiting`. Every default the research left open is one constant in `features/review/config.ts`.
A local timing log (`timing.ts`: memory and localStorage, nothing reads it) keeps answer time and changed-from-proposal.
Beside the open card a "Similar decisions" strip (`SimilarStrip.tsx`, switch `SIMILAR_STRIP`) lists up to 3 decisions the pure scorer
`similar.ts` ranks above `SIMILAR_THRESHOLD`: shared `settles` targets, the same source note (bead id, doc path or the opening note of
the context), rare glossary words, the same area (research section 3). Each stays its own decision: an open one jumps to it in the
deck, an answered one shows "You answered earlier" with its option and `said`; the strip is hidden when nothing scores, and there is no
way to answer several at once. `app/ReviewRoute.tsx` builds the scorer's input from the graph.
Real-browser check: `docs/design/board/qa/review-check.ts`.

## Add a slice

Create `features/<slice>/`, import only the layers above, add its route in `app/routes.tsx`. `just ui-arch` fails on a slice that reaches a sibling.
