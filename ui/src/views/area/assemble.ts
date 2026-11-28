import { BANDS, type BandName } from "../../bands/bands";
import { borderEnd, borderSide, truePartOf } from "../../geometry/border";
import { LAYOUTS } from "../../geometry/layouts";
import { type AreaFrame, productLayout, type WorldLayout } from "../../geometry/layout";
import { assignEnds, routerInput } from "../../geometry/ports";
import { buildNoteCard } from "../../geometry/recipes/note";
import type { CardBuild } from "../../geometry/recipes/types";
import { buildWorkflowCard } from "../../geometry/recipes/workflow";
import type { GeomTable } from "../../geometry/types";
import { buildWorldTables } from "../../geometry/world";
import {
  assignWorldRoutes,
  type EndSpec,
  type WorldLink,
  type WorldRoute,
  worldRouterInput,
} from "../../geometry/worldPorts";
import type { Measurer, Pt, Rect, RoutedEdge } from "../../model/types";
import type { BoardModel, PaintEdge, PaintLabel, PaintPiece } from "../../paint/board";
import { type BoardScene, boardOf, type CardScene } from "../../projections/cards";
import { workflowOf } from "../../projections/workflow";
import { RECIPES } from "../../registry/recipes";
import type { Registry } from "../../registry/resolve";
import { createGridRouter } from "../../router/grid";
import type { Router } from "../../router/types";
import type { ViewDeps } from "../types";

// The area board, assembled once: project the cards, build every card's recipe (one outer size, geometry per band), lay the
// world out, build the band tables, then route per band: the links between cards in one world request (the grid router),
// the `then` links inside each workflow in a request of its own (ELK, in the worker): a request per region, never one
// for the whole board. Nothing here runs again on a zoom, a pan, a hover or a selection (CONTRACT section 4).

export interface Counters {
  wrap: number;
  geom: number;
  layout: number;
  route: number;
  label: number;
  paint: number;
}

export interface AreaDeps extends ViewDeps {
  readonly registry: Registry;
  readonly statusOf: (address: string) => string | null;
  readonly kinds: Readonly<Record<string, { readonly parts?: readonly string[] }>>;
}

const LABEL_BANDS: ReadonlySet<BandName> = new Set(["map", "flow", "detail"]);
const INNER_BANDS: ReadonlySet<BandName> = new Set(["flow", "detail"]);

function labelOf(pts: readonly Pt[], text: string, u: number, measure: Measurer): PaintLabel | null {
  const w = measure(text, 11 * u, false) + 10 * u;
  const h = 17 * u;
  let bestLen = 0;
  let at: Pt | null = null;
  pts.slice(1).forEach((q, i) => {
    const p = pts[i] as Pt;
    const len = Math.abs(q[0] - p[0]) + Math.abs(q[1] - p[1]);
    // a label sits on a horizontal run (it reads left to right) and clear of both ends (stub, head and corner)
    if (p[1] === q[1] && len > bestLen && len >= w + 70 * u) {
      bestLen = len;
      at = [(p[0] + q[0]) / 2, p[1]];
    }
  });
  const found = at as Pt | null;
  return found ? { x: found[0], y: found[1], w, h, text } : null;
}

const straight = (kind: PaintPiece["kind"], a: Pt, b: Pt): PaintPiece => ({ kind, pts: [a, b], hops: [] });

function worldEdges(
  routes: readonly WorldRoute[],
  routed: ReadonlyMap<string, RoutedEdge>,
  band: BandName,
  u: number,
  measure: Measurer,
  registry: Registry,
): PaintEdge[] {
  return routes.flatMap((route) => {
    const hit = routed.get(route.id);
    if (!hit) return [];
    const first = route.members[0] as WorldLink;
    const fields = [...new Set(route.members.map((m) => registry.field(m.field).word ?? m.field))];
    const pieces: PaintPiece[] = [];
    if (route.fromInner) pieces.push(straight("inner", route.fromInner.pt, route.from.pt));
    pieces.push({ kind: "outer", pts: hit.pts, hops: hit.hops });
    if (route.toInner) pieces.push(straight("inner", route.to.pt, route.toInner.pt));
    return [
      {
        id: route.id,
        field: first.field,
        tone: registry.field(first.field).tone ?? "neutral",
        fromAddress: first.fromAddress,
        toAddress: first.toAddress,
        fromNode: route.fromNode,
        toNode: route.toNode,
        members:
          route.members.length > 1 ? route.members.map((m) => `${m.fromAddress}>${m.field}>${m.toAddress}`) : null,
        from: route.fromInner ?? route.from,
        to: route.toInner ?? route.to,
        join: route.toInner ? route.to : route.fromInner ? route.from : null,
        pieces,
        label: LABEL_BANDS.has(band) ? labelOf(hit.pts, fields.join(" · "), u, measure) : null,
      },
    ];
  });
}

async function routeWorld(
  rects: Readonly<Record<string, Rect>>,
  routes: readonly WorldRoute[],
  obstacles: readonly Rect[],
  u: number,
  router: Router,
): Promise<ReadonlyMap<string, RoutedEdge>> {
  const out = await router.route(worldRouterInput(rects, routes, obstacles, u));
  return new Map(out.routes.map((r) => [r.id, r]));
}

/** The links between areas: one roll-up per ordered pair of areas that have a link. */
function areaLinks(links: readonly WorldLink[], areaOf: (card: string) => string): WorldLink[] {
  return links.flatMap((link) => {
    const [from, to] = [areaOf(link.fromCard), areaOf(link.toCard)];
    return from === to ? [] : [{ ...link, fromCard: from, toCard: to }];
  });
}

const within = (r: Rect, x: number, y: number): boolean => x >= r.x && x <= r.x + r.w && y >= r.y && y <= r.y + r.h;
const frameRects = (areas: readonly AreaFrame[]): Record<string, Rect> =>
  Object.fromEntries(areas.map((area) => [area.id, area.rect]));
const plain = (node: string): EndSpec => ({ node, truePart: "card", part: "card", border: null });

/** The end of a link on one band: the card, or for a step or a row of a workflow the card's border and the part's port. */
function specOf(
  tables: Readonly<Record<BandName, GeomTable>>,
  rects: Readonly<Record<string, Rect>>,
  band: BandName,
  workflows: ReadonlySet<string>,
): (link: WorldLink, end: "from" | "to") => EndSpec {
  return (link, end) => {
    const [node, address] = end === "from" ? [link.fromCard, link.fromAddress] : [link.toCard, link.toAddress];
    const detail = tables.detail.cards[node];
    const here = tables[band].cards[node];
    const rect = rects[node];
    if (!workflows.has(node) || !detail || !here || !rect) return plain(node);
    const truePart = truePartOf(detail, node, address);
    if (truePart === "card") return plain(node);
    const side = borderSide(
      [detail, tables.flow.cards[node], tables.map.cards[node]].filter((g): g is NonNullable<typeof g> => !!g),
      truePart,
    );
    const found = borderEnd(here, detail, truePart, side);
    const at = (p: readonly [number, number]): Pt => [rect.x + p[0], rect.y + p[1]];
    return {
      node,
      truePart,
      part: found.part,
      border: { side, join: at(found.join), inner: found.inner ? at(found.inner) : null },
    };
  };
}

async function innerEdges(
  scene: BoardScene,
  deps: AreaDeps,
  layout: WorldLayout,
  table: GeomTable,
  base: number,
): Promise<PaintEdge[]> {
  const edges: PaintEdge[] = [];
  let next = base;
  for (const card of scene.cards.filter((c) => c.kind === "workflow")) {
    const flow = workflowOf(deps.graph, card.address, deps.partsOf);
    const geom = table.cards[card.address];
    const rect = layout.rect[card.address];
    if (!flow || !geom || !rect) continue;
    const links = flow.links.map((link) => ({ ...link, id: `e${String(next++).padStart(3, "0")}` }));
    const origin = { x: rect.x, y: rect.y };
    const ends = assignEnds(geom, card.address, origin, links);
    const out = await deps.router.route(routerInput(geom, origin, ends, table.u));
    const by = new Map(out.routes.map((r) => [r.id, r]));
    for (const end of ends) {
      const hit = by.get(end.id);
      if (!hit) continue;
      edges.push({
        id: end.id,
        field: end.field,
        tone: deps.registry.field(end.field).tone ?? "behaviour",
        fromAddress: end.fromAddress,
        toAddress: end.toAddress,
        fromNode: card.address,
        toNode: card.address,
        members: null,
        from: end.from,
        to: end.to,
        join: null,
        pieces: [{ kind: "inner", pts: hit.pts, hops: hit.hops }],
        label: null,
      });
    }
  }
  return edges;
}

/** The card recipes: one outer size per card, geometry per band, built once and shared by every layout. */
function buildCards(scene: BoardScene, deps: AreaDeps, counters: Counters): ReadonlyMap<string, CardBuild> {
  const builds = new Map<string, CardBuild>();
  for (const card of scene.cards) {
    const flow = card.kind === "workflow" ? workflowOf(deps.graph, card.address, deps.partsOf) : null;
    const make = flow
      ? buildWorkflowCard({ ...flow, status: card.status }, deps.measure, counters)
      : buildNoteCard(card, deps.measure, counters);
    builds.set(card.address, make);
  }
  counters.geom += 1;
  return builds;
}

/** One layout of the world: where the cards stand, the five band tables and the routes of every band. */
export interface LayoutBuild {
  readonly layout: WorldLayout;
  readonly tables: Readonly<Record<BandName, GeomTable>>;
  readonly models: Readonly<Record<BandName, BoardModel>>;
}

interface Shared {
  readonly scene: BoardScene;
  readonly deps: AreaDeps;
  readonly area: string;
  readonly counters: Counters;
  readonly builds: ReadonlyMap<string, CardBuild>;
  readonly router: Router;
}

async function buildLayout(id: string, shared: Shared): Promise<LayoutBuild> {
  const { scene, deps, area, counters, builds, router } = shared;
  const size = (card: string) => builds.get(card) as CardBuild;
  const layout = (LAYOUTS[id] ?? productLayout).build(
    scene.cards.map((card) => ({
      id: card.address,
      kind: card.kind,
      layer: card.layer,
      w: size(card.address).w,
      h: size(card.address).h,
    })),
    scene.links.map((link) => ({ from: link.fromCard, to: link.toCard, field: link.field })),
    area,
  );
  counters.layout += 1;
  const tables = buildWorldTables(
    scene.cards.map((card) => ({ id: card.address, kind: card.kind, tone: card.tone, build: size(card.address) })),
    layout,
    deps.measure,
  );
  const links: WorldLink[] = scene.links.map((link) => ({ ...link }));
  const workflows = new Set(scene.cards.filter((c) => c.kind === "workflow").map((c) => c.address));
  // the frame a card stands in: by where it stands (Joined puts software under the workflows it serves), not by its layer
  const frameOf = (card: string): string => {
    const r = layout.rect[card];
    const at = r && layout.areas.find((a) => within(a.rect, r.x + r.w / 2, r.y + r.h / 2));
    return at?.id ?? card;
  };
  const models: Partial<Record<BandName, BoardModel>> = {};
  for (const band of BANDS) {
    const table = tables[band.name];
    let edges: PaintEdge[];
    if (band.name === "areas") {
      const rects = frameRects(layout.areas);
      const routes = assignWorldRoutes(rects, areaLinks(links, frameOf), (link, end) =>
        plain(end === "from" ? link.fromCard : link.toCard),
      );
      const routed = await routeWorld(rects, routes, [], band.u, router);
      edges = worldEdges(routes, routed, band.name, band.u, deps.measure, deps.registry);
    } else {
      const titles = layout.areas.map((a) => ({
        x: a.rect.x,
        y: a.rect.y,
        w: Math.min(a.rect.w, 900),
        h: 11 * band.u * 1.25 + 16 * band.u,
      }));
      const routes = assignWorldRoutes(layout.rect, links, specOf(tables, layout.rect, band.name, workflows));
      const routed = await routeWorld(layout.rect, routes, titles, band.u, router);
      edges = worldEdges(routes, routed, band.name, band.u, deps.measure, deps.registry);
      if (INNER_BANDS.has(band.name)) edges.push(...(await innerEdges(scene, deps, layout, table, scene.links.length)));
    }
    counters.route += 1;
    models[band.name] = { table, edges };
  }
  return { layout, tables, models: models as Record<BandName, BoardModel> };
}

export interface AreaBoard {
  readonly scene: BoardScene;
  readonly cards: ReadonlyMap<string, CardScene>;
  /** The Product layout, built with the board (the other fields below are its tables and routes). */
  readonly layout: WorldLayout;
  readonly models: Readonly<Record<BandName, BoardModel>>;
  readonly tables: Readonly<Record<BandName, GeomTable>>;
  readonly bounds: Rect;
  readonly stats: { routeMs: number; fallbacks: number; failed: readonly string[]; edges: number };
  /** The layouts built so far; `ensure` builds one once (the first switch to it is the slow one) and caches it. */
  readonly built: ReadonlyMap<string, LayoutBuild>;
  ensure(id: string): Promise<LayoutBuild>;
}

const boundsOf = (layout: WorldLayout): Rect => {
  const all = layout.areas.map((a) => a.rect);
  const x0 = Math.min(...all.map((r) => r.x));
  const y0 = Math.min(...all.map((r) => r.y));
  return {
    x: x0,
    y: y0,
    w: Math.max(...all.map((r) => r.x + r.w)) - x0,
    h: Math.max(...all.map((r) => r.y + r.h)) - y0,
  };
};

export async function assembleArea(area: string, deps: AreaDeps, counters: Counters): Promise<AreaBoard> {
  const scene = boardOf(deps.graph, deps.registry, deps.kinds, RECIPES, area, deps.statusOf);
  const cards = new Map(scene.cards.map((card) => [card.address, card]));
  const grid = { routes: 0, fallbacks: 0, failed: [] as string[] };
  const shared: Shared = {
    scene,
    deps,
    area,
    counters,
    builds: buildCards(scene, deps, counters),
    router: createGridRouter(grid),
  };
  const t0 = performance.now();
  const product = await buildLayout("product", shared);
  const stats = {
    routeMs: Math.round(performance.now() - t0),
    fallbacks: grid.fallbacks,
    failed: grid.failed,
    edges: scene.links.length,
  };
  const built = new Map<string, LayoutBuild>([["product", product]]);
  const pending = new Map<string, Promise<LayoutBuild>>();
  return {
    scene,
    cards,
    layout: product.layout,
    models: product.models,
    tables: product.tables,
    bounds: boundsOf(product.layout),
    stats,
    built,
    ensure(id) {
      const have = built.get(id);
      if (have) return Promise.resolve(have);
      const going =
        pending.get(id) ??
        buildLayout(id, shared).then((made) => {
          built.set(id, made);
          return made;
        });
      pending.set(id, going);
      return going;
    },
  };
}
