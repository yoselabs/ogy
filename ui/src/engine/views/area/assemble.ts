import { BANDS, type BandName } from "../../bands/bands";
import { productLayout, type WorldLayout } from "../../geometry/layout";
import { LAYOUTS } from "../../geometry/layouts";
import { buildNoteCard } from "../../geometry/recipes/note";
import type { CardBuild } from "../../geometry/recipes/types";
import { buildWorkflowCard } from "../../geometry/recipes/workflow";
import type { GeomTable } from "../../geometry/types";
import { buildWorldTables } from "../../geometry/world";
import { assignWorldRoutes, type WorldLink } from "../../geometry/worldPorts";
import type { Rect } from "../../model/types";
import type { BoardModel, PaintEdge } from "../../paint/board";
import { type BoardScene, boardOf, type CardScene } from "../../projections/cards";
import { workflowOf } from "../../projections/workflow";
import { RECIPES } from "../../registry/recipes";
import type { Registry } from "../../registry/resolve";
import { createGridRouter } from "../../router/grid";
import type { Router } from "../../router/types";
import type { ViewDeps } from "../types";
import { withBandHops } from "./crossings";
import { areaLinks, innerEdges, routeWorld, worldEdges } from "./edges";
import { frameRects, plain, slotPitchOf, specOf, within } from "./ends";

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

const INNER_BANDS: ReadonlySet<BandName> = new Set(["flow", "detail"]);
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
    scene.cards.map((card) => ({
      id: card.address,
      kind: card.kind,
      tone: card.tone,
      unlinked: card.unlinked,
      build: size(card.address),
    })),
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
