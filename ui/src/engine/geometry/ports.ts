import type { RouterBox, RouterInput, RouterPort, Side } from "../model/types";
import type { LinkSpec } from "../projections/workflow";
import { even } from "./blocks";
import { LANE_FIRST, LANE_PITCH } from "./columns";
import type { CardGeom, EdgeEnds, EndPort, PartGeom } from "./types";

// Ports: which part and side each end of a link attaches to, and where along the side (slot k, pitch 24, CONTRACT section 1).
// The router reads the result; it never decides an attachment.

const PITCH = 24;
const CORNER_KEEP = 20;
/** Bends sit at least this many band units from a port: head 10u, corner 8u, a run of 22u (measured to the tip) and slack. */
const STUB_UNITS = 34;

interface Request {
  readonly link: LinkSpec;
  readonly end: "from" | "to";
  readonly part: string;
  readonly side: Side;
  readonly other: number;
}

/** The fallback chain for a true end: its row if the table has one, else its slot, else the card. */
export function resolvePart(card: CardGeom, part: string): string {
  let id = part;
  while (id !== "card" && !card.parts[id]) {
    const cut = id.split("/");
    id = cut.length > 2 ? cut.slice(0, 2).join("/") : "card";
  }
  return id;
}

const slotIndex = (k: number): number => (k === 0 ? 0 : (k % 2 === 1 ? 1 : -1) * Math.ceil(k / 2));

interface Spread {
  /** The slot number k (0 is the anchor itself, then +1, -1, +2, ...). */
  readonly k: number;
  readonly off: number;
}

/** Slots for `n` edges on one side, ascending along the side. */
function offsets(n: number, extent: number): Spread[] {
  const ks = Array.from({ length: n }, (_, k) => k);
  const reach = Math.max(1, ...ks.map((k) => Math.abs(slotIndex(k))));
  const pitch = Math.min(PITCH, Math.max(2, Math.floor((extent / 2 - CORNER_KEEP / 2) / reach)));
  return ks.map((k) => ({ k, off: slotIndex(k) * pitch })).sort((a, b) => a.off - b.off);
}

function extentOf(part: PartGeom, side: Side): number {
  return side === "E" || side === "W" ? part.h : part.w;
}

export function assignEnds(
  card: CardGeom,
  node: string,
  origin: { x: number; y: number },
  links: readonly LinkSpec[],
): EdgeEnds[] {
  const requests: Request[] = [];
  const centreY = (part: string): number => {
    const rect = card.parts[part];
    return rect ? rect.y + rect.h / 2 : 0;
  };
  for (const link of links) {
    const from = resolvePart(card, link.fromPart);
    const to = resolvePart(card, link.toPart);
    requests.push({ link, end: "from", part: from, side: "E", other: centreY(to) });
    requests.push({ link, end: "to", part: to, side: "W", other: centreY(from) });
  }
  const groups = new Map<string, Request[]>();
  for (const request of requests) {
    const key = `${request.part}@${request.side}`;
    groups.set(key, [...(groups.get(key) ?? []), request]);
  }
  const placed = new Map<string, EndPort>();
  for (const group of groups.values()) {
    const first = group[0] as Request;
    const part = card.parts[first.part] as PartGeom;
    const anchor = card.ports[first.part]?.[first.side] ?? { x: part.x, y: part.y };
    const sorted = [...group].sort((a, b) => a.other - b.other || a.link.id.localeCompare(b.link.id));
    const spread = offsets(sorted.length, extentOf(part, first.side));
    // a slot with one link and a partner that stands within its span takes the partner's height: a straight run, no jog
    const lone = sorted.length === 1 && part.kind === "slot" && (first.side === "E" || first.side === "W");
    const level = lone
      ? Math.min(part.y + part.h - CORNER_KEEP, Math.max(part.y + CORNER_KEEP, (sorted[0] as Request).other))
      : anchor.y;
    sorted.forEach((request, i) => {
      const { off, k } = spread[i] as Spread;
      const horizontal = request.side === "E" || request.side === "W";
      const pt: [number, number] = horizontal ? [anchor.x, even(level + off)] : [even(anchor.x + off), anchor.y];
      placed.set(`${request.link.id}:${request.end}`, {
        node,
        part: first.part,
        side: request.side,
        slot: k,
        pt: [origin.x + pt[0], origin.y + pt[1]],
        box: part.box,
      });
    });
  }
  return links.map((link) => ({
    id: link.id,
    field: link.field,
    fromAddress: link.fromAddress,
    toAddress: link.toAddress,
    from: placed.get(`${link.id}:from`) as EndPort,
    to: placed.get(`${link.id}:to`) as EndPort,
  }));
}

/** The router's input for one card: slots as fixed boxes, the used ports on them, one edge per link. */
export function routerInput(
  card: CardGeom,
  origin: { x: number; y: number },
  ends: readonly EdgeEnds[],
  u: number,
): RouterInput {
  const ports = new Map<string, RouterPort[]>();
  const stub = Math.ceil(STUB_UNITS * u);
  for (const edge of ends) {
    for (const [kind, end] of [
      ["from", edge.from],
      ["to", edge.to],
    ] as const) {
      const box = card.parts[end.box];
      if (!box) continue;
      const port: RouterPort = { id: `${edge.id}:${kind}`, x: end.pt[0], y: end.pt[1], side: end.side };
      ports.set(end.box, [...(ports.get(end.box) ?? []), port]);
    }
  }
  const boxes: RouterBox[] = [...ports.entries()].map(([id, list]) => {
    const rect = card.parts[id] as PartGeom;
    return { id, x: origin.x + rect.x, y: origin.y + rect.y, w: rect.w, h: rect.h, ports: list };
  });
  return {
    boxes,
    edges: ends.map((edge) => ({ id: edge.id, from: `${edge.id}:from`, to: `${edge.id}:to`, hints: { stub } })),
    stub,
    unit: u,
    bounds: { x: origin.x, y: origin.y + card.bodyTop, w: card.w, h: card.h - card.bodyTop },
    lane: { first: LANE_FIRST, pitch: LANE_PITCH },
  };
}
