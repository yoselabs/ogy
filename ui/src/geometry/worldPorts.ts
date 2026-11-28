import type { Pt, Rect, RouterBox, RouterInput, RouterPort, Side } from "../model/types";
import { even } from "./blocks";
import type { EndPort } from "./types";

// Ports of the links between cards (and between areas): which side of which box each end attaches to, and the slot along
// the side (slot k at pitch 24, CONTRACT section 1). An end on a step or a row of a workflow card has a fixed place on the
// card's border (its join, see border.ts); the other ends take their slots around the side's anchor and keep clear of
// the joins. Links whose ends resolve alike merge into one roll-up route. The router reads the result; it never decides.

const PITCH = 24;
const CORNER_KEEP = 20;
/** Bends sit at least this many band units from a port: head 10u, corner 8u, a run of 22u measured to the tip, slack. */
const STUB_UNITS = 31;

export interface WorldLink {
  readonly id: string;
  readonly field: string;
  readonly tone: string;
  readonly fromAddress: string;
  readonly toAddress: string;
  readonly fromCard: string;
  readonly toCard: string;
}

/** What one end of a link is on a band: a card (or area), or a part of a card with its join on the border. */
export interface EndSpec {
  readonly node: string;
  /** The part on the Detail table: equal true parts are the same end (the roll-up key). */
  readonly truePart: string;
  /** The part this band's table shows for it. */
  readonly part: string;
  /** Border end: the fixed side and the world points of the join and of the part's port (null where not drawn). */
  readonly border: {
    readonly side: Side;
    readonly join: Pt;
    readonly inner: Pt | null;
    /** Bends of the inner piece between the part's port and the join, from the port; absent when it runs straight. */
    readonly via?: readonly Pt[];
  } | null;
}

/** One route of the world: a link, or the roll-up of the links whose ends are alike. */
export interface WorldRoute {
  readonly id: string;
  readonly fromNode: string;
  readonly toNode: string;
  /** The end on the card's side or border (the router's port). */
  readonly from: EndPort;
  readonly to: EndPort;
  /** The part ports inside a frame, where the band draws the part: an inner piece joins them to `from` / `to`. */
  readonly fromInner: EndPort | null;
  readonly toInner: EndPort | null;
  /** The bends of each inner piece from the part's port to the join (empty: straight). */
  readonly fromVia: readonly Pt[];
  readonly toVia: readonly Pt[];
  readonly members: readonly WorldLink[];
}

const opposite: Record<Side, Side> = { N: "S", S: "N", E: "W", W: "E" };

/** The side of a box that faces a point: east or west unless the point is clearly above or below (the cards stand in columns). */
function sideToward(rect: Rect, target: Pt): Side {
  const dx = target[0] - (rect.x + rect.w / 2);
  const dy = target[1] - (rect.y + rect.h / 2);
  if (
    Math.abs(dy) <= 1.5 * Math.abs(dx) ||
    (dx !== 0 && Math.abs(dx) > rect.w / 2 + 40 && Math.abs(dy) < 4 * Math.abs(dx))
  )
    return dx >= 0 ? "E" : "W";
  return dy >= 0 ? "S" : "N";
}

const centre = (r: Rect): Pt => [r.x + r.w / 2, r.y + r.h / 2];
const slotIndex = (k: number): number => (k === 0 ? 0 : (k % 2 === 1 ? 1 : -1) * Math.ceil(k / 2));

interface Pending {
  readonly route: string;
  readonly end: "from" | "to";
  readonly spec: EndSpec;
  readonly side: Side;
  readonly other: Pt;
}

function anchorOf(rect: Rect, side: Side): Pt {
  const cx = even(rect.x + rect.w / 2);
  const cy = even(rect.y + rect.h / 2);
  if (side === "E") return [rect.x + rect.w, cy];
  if (side === "W") return [rect.x, cy];
  return side === "S" ? [cx, rect.y + rect.h] : [cx, rect.y];
}

const keyOf = (spec: EndSpec): string => `${spec.node}|${spec.truePart}`;

/** Ends of the links between boxes `rects`, merged by their two ends; the ids of a roll-up are `r000`... */
export function assignWorldRoutes(
  rects: Readonly<Record<string, Rect>>,
  links: readonly WorldLink[],
  specOf: (link: WorldLink, end: "from" | "to") => EndSpec,
  slotPitch = PITCH,
): WorldRoute[] {
  const groups = new Map<string, { members: WorldLink[]; from: EndSpec; to: EndSpec }>();
  for (const link of links) {
    const [from, to] = [specOf(link, "from"), specOf(link, "to")];
    const key = `${keyOf(from)}>${keyOf(to)}`;
    const group = groups.get(key) ?? { members: [], from, to };
    group.members.push(link);
    groups.set(key, group);
  }
  const routes = [...groups.values()].map((group, index) => ({
    ...group,
    id: group.members.length > 1 ? `r${String(index).padStart(3, "0")}` : (group.members[0] as WorldLink).id,
  }));
  const pending: Pending[] = [];
  for (const route of routes) {
    const a = rects[route.from.node];
    const b = rects[route.to.node];
    if (!a || !b) continue;
    const toward = (spec: EndSpec, own: Rect, other: Rect, otherSpec: EndSpec): Side =>
      spec.border?.side ?? (otherSpec.border ? sideToward(own, otherSpec.border.join) : sideToward(own, centre(other)));
    const sa = toward(route.from, a, b, route.to);
    let sb = toward(route.to, b, a, route.from);
    // two plain ends face each other; a border end keeps its side
    if (!route.to.border && !route.from.border && sa !== opposite[sb]) sb = opposite[sa];
    pending.push({
      route: route.id,
      end: "from",
      spec: route.from,
      side: sa,
      other: route.to.border?.join ?? centre(b),
    });
    pending.push({ route: route.id, end: "to", spec: route.to, side: sb, other: route.from.border?.join ?? centre(a) });
  }
  const bySide = new Map<string, Pending[]>();
  for (const p of pending)
    bySide.set(`${p.spec.node}@${p.side}`, [...(bySide.get(`${p.spec.node}@${p.side}`) ?? []), p]);
  const placed = new Map<string, EndPort>();
  const inner = new Map<string, EndPort>();
  const via = new Map<string, readonly Pt[]>();
  for (const group of bySide.values()) {
    const first = group[0] as Pending;
    const rect = rects[first.spec.node] as Rect;
    const horizontal = first.side === "E" || first.side === "W";
    const axis = horizontal ? 1 : 0;
    const along = (p: Pending) => (horizontal ? p.other[1] : p.other[0]);
    const fixed = group.filter((p) => p.spec.border && p.spec.border.side === p.side);
    const plain = group
      .filter((p) => !fixed.includes(p))
      .sort((p, q) => along(p) - along(q) || p.route.localeCompare(q.route));
    for (const p of fixed) {
      const b = p.spec.border as NonNullable<EndSpec["border"]>;
      placed.set(`${p.route}:${p.end}`, {
        node: p.spec.node,
        part: "card",
        side: p.side,
        slot: 0,
        pt: b.join,
        box: "card",
      });
      if (b.inner) {
        via.set(`${p.route}:${p.end}`, b.via ?? []);
        inner.set(`${p.route}:${p.end}`, {
          node: p.spec.node,
          part: p.spec.part,
          side: p.side,
          slot: 0,
          pt: b.inner,
          box: p.spec.part,
        });
      }
    }
    const taken = fixed.map((p) => (p.spec.border as NonNullable<EndSpec["border"]>).join[axis] as number);
    const extent = horizontal ? rect.h : rect.w;
    const anchor = anchorOf(rect, first.side);
    const pitch = Math.min(slotPitch, Math.max(2, Math.floor((extent / 2 - CORNER_KEEP) / Math.max(1, plain.length))));
    const positions: { k: number; pos: number }[] = [];
    for (let k = 0; positions.length < plain.length && k < 4 * (plain.length + taken.length) + 4; k++) {
      const pos = even((anchor[axis] as number) + slotIndex(k) * pitch);
      const lo = (horizontal ? rect.y : rect.x) + CORNER_KEEP / 2;
      const hi = (horizontal ? rect.y + rect.h : rect.x + rect.w) - CORNER_KEEP / 2;
      if (pos < lo || pos > hi || taken.some((t) => Math.abs(t - pos) < PITCH - 1)) continue;
      positions.push({ k, pos });
    }
    positions.sort((a, b) => a.pos - b.pos);
    plain.forEach((p, i) => {
      const at = positions[i] ?? { k: i, pos: anchor[axis] as number };
      const pt: Pt = horizontal ? [anchor[0], at.pos] : [at.pos, anchor[1]];
      placed.set(`${p.route}:${p.end}`, { node: p.spec.node, part: "card", side: p.side, slot: at.k, pt, box: "card" });
    });
  }
  return routes.flatMap((route) => {
    const from = placed.get(`${route.id}:from`);
    const to = placed.get(`${route.id}:to`);
    if (!from || !to) return [];
    return [
      {
        id: route.id,
        fromNode: route.from.node,
        toNode: route.to.node,
        from,
        to,
        fromInner: inner.get(`${route.id}:from`) ?? null,
        toInner: inner.get(`${route.id}:to`) ?? null,
        fromVia: via.get(`${route.id}:from`) ?? [],
        toVia: via.get(`${route.id}:to`) ?? [],
        members: route.members,
      },
    ];
  });
}

/** The router's input for a set of boxes: every box is a wall, those with ends carry their ports. */
export function worldRouterInput(
  rects: Readonly<Record<string, Rect>>,
  routes: readonly WorldRoute[],
  obstacles: readonly Rect[],
  u: number,
): RouterInput {
  const ports = new Map<string, RouterPort[]>();
  for (const route of routes) {
    for (const [kind, end] of [
      ["from", route.from],
      ["to", route.to],
    ] as const) {
      const port: RouterPort = { id: `${route.id}:${kind}`, x: end.pt[0], y: end.pt[1], side: end.side };
      ports.set(end.node, [...(ports.get(end.node) ?? []), port]);
    }
  }
  const boxes: RouterBox[] = Object.entries(rects).map(([id, rect]) => ({ id, ...rect, ports: ports.get(id) ?? [] }));
  for (const [i, rect] of obstacles.entries()) boxes.push({ id: `obstacle${i}`, ...rect, ports: [] });
  const stub = Math.ceil(STUB_UNITS * u);
  const all = [...Object.values(rects), ...obstacles];
  const x0 = Math.min(...all.map((r) => r.x)) - 6 * stub;
  const y0 = Math.min(...all.map((r) => r.y)) - 6 * stub;
  const x1 = Math.max(...all.map((r) => r.x + r.w)) + 6 * stub;
  const y1 = Math.max(...all.map((r) => r.y + r.h)) + 6 * stub;
  return {
    boxes,
    edges: routes.map((route) => ({ id: route.id, from: `${route.id}:from`, to: `${route.id}:to`, hints: { stub } })),
    stub,
    unit: u,
    bounds: { x: x0, y: y0, w: x1 - x0, h: y1 - y0 },
    lane: { first: 0, pitch: 0 },
  };
}
