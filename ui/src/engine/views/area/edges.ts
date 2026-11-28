import type { BandName } from "../../bands/bands";
import type { GeomTable } from "../../geometry/types";
import type { WorldLayout } from "../../geometry/layout";
import { assignEnds, routerInput } from "../../geometry/ports";
import { type WorldLink, type WorldRoute, worldRouterInput } from "../../geometry/worldPorts";
import type { Measurer, Pt, Rect, RoutedEdge } from "../../model/types";
import type { PaintEdge, PaintLabel, PaintPiece } from "../../paint/board";
import type { BoardScene } from "../../projections/cards";
import { workflowOf } from "../../projections/workflow";
import type { Registry } from "../../registry/resolve";
import type { Router } from "../../router/types";
import type { ViewDeps } from "../types";
import { placeBranchLabels } from "./labelPlace";

// The edges of a band: the routes between cards as arrows with their labels, the roll-ups between areas, and the arrows inside
// each workflow card (ELK in the worker, the grid router for a card ELK refuses). Pure given the routers; no state.

type InnerDeps = Pick<ViewDeps, "graph" | "partsOf" | "router" | "measure"> & { readonly registry: Registry };

const LABEL_BANDS: ReadonlySet<BandName> = new Set(["map", "flow", "detail"]);

function labelOf(pts: readonly Pt[], text: string, u: number, measure: Measurer, clear = 70): PaintLabel | null {
  const w = measure(text, 11 * u, false) + 10 * u;
  const h = 17 * u;
  let bestLen = 0;
  let at: Pt | null = null;
  pts.slice(1).forEach((q, i) => {
    const p = pts[i] as Pt;
    const len = Math.abs(q[0] - p[0]) + Math.abs(q[1] - p[1]);
    // a label sits on a horizontal run (it reads left to right) and clear of both ends (stub, head and corner)
    if (p[1] === q[1] && len > bestLen && len >= w + clear * u) {
      bestLen = len;
      at = [(p[0] + q[0]) / 2, p[1]];
    }
  });
  const found = at as Pt | null;
  return found ? { x: found[0], y: found[1], w, h, text } : null;
}

/**
 * The label of an arrow that leaves a branch (a choice, a case, a timeout): the branch's own words, so a reader sees which option
 * leads where. A short arrow takes the label on its longest run, horizontal or not, never off the line.
 */
function branchLabel(pts: readonly Pt[], text: string, u: number, measure: Measurer): PaintLabel | null {
  const roomy = labelOf(pts, text, u, measure, 8);
  if (roomy) return roomy;
  const w = measure(text, 11 * u, false) + 10 * u;
  let best: { len: number; at: Pt } | null = null;
  pts.slice(1).forEach((q, i) => {
    const p = pts[i] as Pt;
    const len = Math.abs(q[0] - p[0]) + Math.abs(q[1] - p[1]);
    if (!best || len > best.len) best = { len, at: [(p[0] + q[0]) / 2, (p[1] + q[1]) / 2] };
  });
  const found = best as { len: number; at: Pt } | null;
  return found ? { x: found.at[0], y: found.at[1], w, h: 17 * u, text } : null;
}

/** An inner piece: the points from `a` to `b`, with the bends the border end needs between them. */
const inner = (a: Pt, via: readonly Pt[], b: Pt): PaintPiece => ({ kind: "inner", pts: [a, ...via, b], hops: [] });

export function worldEdges(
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

export async function routeWorld(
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
export function areaLinks(links: readonly WorldLink[], areaOf: (card: string) => string): WorldLink[] {
  return links.flatMap((link) => {
    const [from, to] = [areaOf(link.fromCard), areaOf(link.toCard)];
    return from === to ? [] : [{ ...link, fromCard: from, toCard: to }];
  });
}

const BRANCH_BANDS: ReadonlySet<BandName> = new Set(["flow", "detail"]);

interface CardJob {
  readonly ends: readonly { readonly id: string; readonly fromAddress: string }[];
  readonly branch: ReadonlyMap<string, string>;
  readonly by: ReadonlyMap<string, RoutedEdge>;
  readonly rect: Rect;
  /** The step boxes of the card, in world units: a label never sits on one. */
  readonly slots: readonly Rect[];
}

/** The labels of one card's arrows, placed together so no two overlap and none sits on the card's edge. */
function branchLabels(job: CardJob, table: GeomTable, deps: InnerDeps): Map<string, PaintLabel | null> {
  if (!BRANCH_BANDS.has(table.band)) return new Map();
  const asks = job.ends.flatMap((end) => {
    const text = job.branch.get(end.fromAddress);
    const hit = job.by.get(end.id);
    return text && hit
      ? [{ id: end.id, pts: hit.pts, text, first: branchLabel(hit.pts, text, table.u, deps.measure) }]
      : [];
  });
  const placed = placeBranchLabels(asks, job.rect, job.slots, table.u, deps.measure);
  return new Map(asks.map((ask, i) => [ask.id, placed[i] ?? null]));
}

export async function innerEdges(
  scene: BoardScene,
  deps: InnerDeps,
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
    const branch = new Map(flow.slots.flatMap((slot) => slot.rows.map((row) => [row.address, row.text] as const)));
    const slots = Object.values(geom.parts)
      .filter((part) => part.kind === "slot")
      .map((part) => ({ x: rect.x + part.x, y: rect.y + part.y, w: part.w, h: part.h }));
    return [{ card: card.address, rect, slots, ends, branch, input: routerInput(geom, origin, ends, table.u) }];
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
    const labels = branchLabels(job, table, deps);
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
        label: labels.get(end.id) ?? null,
      });
    }
  }
  return edges;
}
