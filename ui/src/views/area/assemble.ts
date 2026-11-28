import { BANDS, type BandName } from "../../bands/bands";
import { alignJoins, type BorderEnd, borderEnd, borderSide, truePartOf } from "../../geometry/border";
import { type AreaFrame, productLayout, type WorldLayout } from "../../geometry/layout";
import { LAYOUTS } from "../../geometry/layouts";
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
import type { Measurer, Pt, Rect, RoutedEdge, Side } from "../../model/types";
import type { BoardModel, PaintEdge, PaintLabel, PaintPiece } from "../../paint/board";
import { type BoardScene, boardOf, type CardScene } from "../../projections/cards";
import { workflowOf } from "../../projections/workflow";
import { RECIPES } from "../../registry/recipes";
import type { Registry } from "../../registry/resolve";
import { createGridRouter } from "../../router/grid";
import type { Router } from "../../router/types";
import type { ViewDeps } from "../types";
import { withBandHops } from "./crossings";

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

/** An inner piece: the points from `a` to `b`, with the bends the border end needs between them. */
const inner = (a: Pt, via: readonly Pt[], b: Pt): PaintPiece => ({ kind: "inner", pts: [a, ...via, b], hops: [] });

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
    if (route.fromInner) pieces.push(inner(route.fromInner.pt, route.fromVia, route.from.pt));
    pieces.push({ kind: "outer", pts: hit.pts, hops: hit.hops });
    if (route.toInner) pieces.push(inner(route.to.pt, [...route.toVia].reverse(), route.toInner.pt));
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

/** Ends side by side on a card keep their arrowheads (9u wide) apart where the card has the room; 24 at the least. */
const slotPitchOf = (u: number): number => Math.max(24, Math.ceil(9 * u));

const within = (r: Rect, x: number, y: number): boolean => x >= r.x && x <= r.x + r.w && y >= r.y && y <= r.y + r.h;
const frameRects = (areas: readonly AreaFrame[]): Record<string, Rect> =>
  Object.fromEntries(areas.map((area) => [area.id, area.rect]));
const plain = (node: string): EndSpec => ({ node, truePart: "card", part: "card", border: null });

interface Found {
  readonly node: string;
  readonly truePart: string;
  readonly side: Side;
  readonly end: BorderEnd;
}

/** The border ends of one band, by `node|truePart`: ends on one side of a card whose runs would stand close take one height. */
function bandEnds(
  tables: Readonly<Record<BandName, GeomTable>>,
  band: BandName,
  workflows: ReadonlySet<string>,
  links: readonly WorldLink[],
): Map<string, Found> {
  const found = new Map<string, Found>();
  for (const link of links) {
    for (const [node, address] of [
      [link.fromCard, link.fromAddress],
      [link.toCard, link.toAddress],
    ] as const) {
      const detail = tables.detail.cards[node];
      const here = tables[band].cards[node];
      if (!workflows.has(node) || !detail || !here) continue;
      const truePart = truePartOf(detail, node, address);
      if (truePart === "card" || found.has(`${node}|${truePart}`)) continue;
      const side = borderSide(
        [detail, tables.flow.cards[node], tables.map.cards[node]].filter((g): g is NonNullable<typeof g> => !!g),
        truePart,
      );
      found.set(`${node}|${truePart}`, { node, truePart, side, end: borderEnd(here, detail, truePart, side) });
    }
  }
  const sides = new Map<string, Found[]>();
  for (const item of found.values())
    sides.set(`${item.node}|${item.side}`, [...(sides.get(`${item.node}|${item.side}`) ?? []), item]);
  for (const group of sides.values()) {
    const moved = alignJoins(
      group.map((item) => item.end),
      24,
    );
    for (const item of group) {
      const end = moved.get(item.end);
      if (end) found.set(`${item.node}|${item.truePart}`, { ...item, end });
    }
  }
  return found;
}

/** The end of a link on one band: the card, or for a step or a row of a workflow the card's border and the part's port. */
function specOf(
  tables: Readonly<Record<BandName, GeomTable>>,
  rects: Readonly<Record<string, Rect>>,
  band: BandName,
  workflows: ReadonlySet<string>,
  links: readonly WorldLink[],
): (link: WorldLink, end: "from" | "to") => EndSpec {
  // where the band draws no part (Names: the card is all there is) every end takes its own slot on the card's side
  const ends = band === "names" ? new Map<string, Found>() : bandEnds(tables, band, workflows, links);
  return (link, end) => {
    const [node, address] = end === "from" ? [link.fromCard, link.fromAddress] : [link.toCard, link.toAddress];
    const detail = tables.detail.cards[node];
    const rect = rects[node];
    if (!detail || !rect) return plain(node);
    const truePart = truePartOf(detail, node, address);
    const item = ends.get(`${node}|${truePart}`);
    if (!item) return plain(node);
    const at = (p: readonly [number, number]): Pt => [rect.x + p[0], rect.y + p[1]];
    return {
      node,
      truePart,
      part: item.end.part,
      border: {
        side: item.side,
        join: at(item.end.join),
        inner: item.end.inner ? at(item.end.inner) : null,
        via: item.end.via.map(at),
      },
    };
  };
}

async function innerEdges(
  scene: BoardScene,
  deps: AreaDeps,
  layout: WorldLayout,
  table: GeomTable,
  base: number,
  grid: Router,
  note: (text: string) => void,
): Promise<PaintEdge[]> {
  let next = base;
  // ids are handed out in card order before any answer arrives: the requests then run side by side
  const jobs = scene.cards.flatMap((card) => {
    if (card.kind !== "workflow") return [];
    const flow = workflowOf(deps.graph, card.address, deps.partsOf);
    const geom = table.cards[card.address];
    const rect = layout.rect[card.address];
    if (!flow || !geom || !rect) return [];
    const links = flow.links.map((link) => ({ ...link, id: `e${String(next++).padStart(3, "0")}` }));
    const origin = { x: rect.x, y: rect.y };
    const ends = assignEnds(geom, card.address, origin, links);
    return [{ card: card.address, ends, input: routerInput(geom, origin, ends, table.u) }];
  });
  const routed = await Promise.all(
    jobs.map(async (job) => {
      // ELK refuses a card it cannot keep its boxes on (a box moved sideways, no room for a detour): that card is routed by the grid router, and says so
      const out = await deps.router.route(job.input).catch((failure: unknown) => {
        note(`elk:${job.card}:${failure instanceof Error ? failure.message : String(failure)}`);
        return grid.route(job.input);
      });
      return { ...job, by: new Map(out.routes.map((r) => [r.id, r])) };
    }),
  );
  const edges: PaintEdge[] = [];
  for (const job of routed) {
    for (const end of job.ends) {
      const hit = job.by.get(end.id);
      if (!hit) continue;
      edges.push({
        id: end.id,
        field: end.field,
        tone: deps.registry.field(end.field).tone ?? "behaviour",
        fromAddress: end.fromAddress,
        toAddress: end.toAddress,
        fromNode: job.card,
        toNode: job.card,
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
  /** The routes of each band, filled in as `band` finishes (all of them once `all` has). */
  readonly models: Readonly<Record<BandName, BoardModel>>;
  /** Routes one band (once; the second ask is the first's promise). The bands do not wait for one another. */
  band(name: BandName): Promise<void>;
  all(): Promise<void>;
}

interface Shared {
  readonly scene: BoardScene;
  readonly deps: AreaDeps;
  readonly area: string;
  readonly counters: Counters;
  readonly builds: ReadonlyMap<string, CardBuild>;
  readonly router: Router;
  readonly stats: { routeMs: number; routes: number; fallbacks: number; failed: string[]; edges: number };
}

async function buildLayout(id: string, shared: Shared): Promise<LayoutBuild> {
  const { scene, deps, area, counters, builds, router, stats } = shared;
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
  // the five bands do not depend on one another: they route side by side (the grid router runs in a worker pool on the page)
  const modelOf = async (band: (typeof BANDS)[number]): Promise<BoardModel> => {
    const table = tables[band.name];
    let edges: PaintEdge[];
    if (band.name === "areas") {
      const rects = frameRects(layout.areas);
      const routes = assignWorldRoutes(
        rects,
        areaLinks(links, frameOf),
        (link, end) => plain(end === "from" ? link.fromCard : link.toCard),
        slotPitchOf(band.u),
      );
      const routed = await routeWorld(rects, routes, [], band.u, router);
      edges = worldEdges(routes, routed, band.name, band.u, deps.measure, deps.registry);
    } else {
      // an area's title is a box its head part draws, as wide as the title: routes keep out of it, not out of the whole strip
      const titles = layout.areas.flatMap((a) => {
        const head = table.cards[a.id]?.parts.head;
        return head ? [{ x: a.rect.x + head.x, y: a.rect.y + head.y, w: head.w, h: head.h }] : [];
      });
      const routes = assignWorldRoutes(
        layout.rect,
        links,
        specOf(tables, layout.rect, band.name, workflows, links),
        slotPitchOf(band.u),
      );
      const routed = await routeWorld(layout.rect, routes, titles, band.u, router);
      edges = worldEdges(routes, routed, band.name, band.u, deps.measure, deps.registry);
      if (INNER_BANDS.has(band.name))
        edges.push(
          ...(await innerEdges(scene, deps, layout, table, scene.links.length, router, (text) =>
            stats.failed.push(text),
          )),
        );
    }
    counters.route += 1;
    const banded = withBandHops(edges, band.u);
    for (const miss of banded.missed)
      stats.failed.push(`hop:${id}:${band.name}:${miss.edges.join("x")}@${miss.at.map(Math.round)}`);
    return { table, edges: banded.edges };
  };
  const models = {} as Record<BandName, BoardModel>;
  const going = new Map<BandName, Promise<void>>();
  const band = (name: BandName): Promise<void> => {
    const have = going.get(name);
    if (have) return have;
    const def = BANDS.find((b) => b.name === name) as (typeof BANDS)[number];
    const made = modelOf(def).then((model) => {
      models[name] = model;
    });
    going.set(name, made);
    return made;
  };
  const all = async (): Promise<void> => {
    await Promise.all(BANDS.map((b) => band(b.name)));
  };
  return { layout, tables, models, band, all };
}

export interface AreaBoard {
  readonly scene: BoardScene;
  readonly cards: ReadonlyMap<string, CardScene>;
  /** The Product layout, built with the board (the three fields below are its tables and routes). */
  readonly layout: WorldLayout;
  readonly models: Readonly<Record<BandName, BoardModel>>;
  readonly tables: Readonly<Record<BandName, GeomTable>>;
  readonly bounds: Rect;
  readonly stats: { routeMs: number; routes: number; fallbacks: number; failed: readonly string[]; edges: number };
  /** The layouts built so far; `ensure` builds one once (the first switch to it is the slow one) and caches it. */
  readonly built: ReadonlyMap<string, LayoutBuild>;
  ensure(id: string): Promise<LayoutBuild>;
  /** The Product layout's routes of one band (a no-op once they are there), and of all of them: the bands warm in the background. */
  band(name: BandName): Promise<void>;
  warm(): Promise<void>;
  /** True when the band's routes are built (a band not built yet is not painted). */
  has(name: BandName): boolean;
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

/**
 * `first` (the board's frame in, the band to open on out) makes the board lazy: only that band is routed before this returns,
 * the others on `band` / `warm`. Without it every band is routed first (the tests and the harness read them all).
 */
export async function assembleArea(
  area: string,
  deps: AreaDeps,
  counters: Counters,
  first?: (bounds: Rect) => BandName,
): Promise<AreaBoard> {
  const scene = boardOf(deps.graph, deps.registry, deps.kinds, RECIPES, area, deps.statusOf);
  const cards = new Map(scene.cards.map((card) => [card.address, card]));
  // the grid router counts straight into the board's own stats (its fallbacks and the hops it could not place)
  const stats = { routeMs: 0, routes: 0, fallbacks: 0, failed: [] as string[], edges: scene.links.length };
  const shared: Shared = {
    scene,
    deps,
    area,
    counters,
    builds: buildCards(scene, deps, counters),
    router: deps.grid ? deps.grid(stats) : createGridRouter(stats),
    stats,
  };
  const t0 = performance.now();
  const product = await buildLayout("product", shared);
  const bounds = boundsOf(product.layout);
  if (first) await product.band(first(bounds));
  else await product.all();
  stats.routeMs = Math.round(performance.now() - t0);
  const built = new Map<string, LayoutBuild>([["product", product]]);
  const pending = new Map<string, Promise<LayoutBuild>>();
  return {
    scene,
    cards,
    layout: product.layout,
    models: product.models,
    tables: product.tables,
    bounds,
    stats,
    built,
    band: (name) => product.band(name),
    warm: () => product.all(),
    has: (name) => name in product.models,
    ensure(id) {
      const have = built.get(id);
      if (have) return Promise.resolve(have);
      const going =
        pending.get(id) ??
        buildLayout(id, shared).then(async (made) => {
          await made.all();
          built.set(id, made);
          return made;
        });
      pending.set(id, going);
      return going;
    },
  };
}
