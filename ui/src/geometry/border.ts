import type { Side } from "../model/types";
import { resolvePart } from "./ports";
import type { CardGeom, PartGeom } from "./types";

// Border ports (CONTRACT section 4): an arrow to a step or a row of a workflow card ends in two pieces. The OUTER piece
// runs to the card's border at the side that is nearest to the step's slot and whose straight corridor to the slot crosses
// no other slot and no header; the INNER piece runs from there to the part's own port, straight. The side is read once from
// the Detail table (the card's fullest band) and holds in every band.

const slotOf = (part: string): string => part.split("/").slice(0, 2).join("/");
const CORRIDOR = 2;

const hits = (a: { x0: number; y0: number; x1: number; y1: number }, p: PartGeom): boolean =>
  a.x1 > p.x + 0.5 && a.x0 < p.x + p.w - 0.5 && a.y1 > p.y + 0.5 && a.y0 < p.y + p.h - 0.5;

/** The part a true address names on its card, by the fallback chain row, slot, card on the Detail table. */
export const truePartOf = (detail: CardGeom, cardAddress: string, address: string): string =>
  address === cardAddress ? "card" : resolvePart(detail, address.slice(cardAddress.length + 1));

type Area = { x0: number; y0: number; x1: number; y1: number };

/** The corridor from a part to one side of the card, in one band's geometry; null for the header's side. */
function corridor(geom: CardGeom, part: string, side: Side): Area | null {
  const slot = geom.parts[slotOf(part)];
  const own = geom.parts[part] ?? slot;
  if (!slot || !own) return null;
  const cx = slot.x + slot.w / 2;
  const cy = own.kind === "row" ? own.y + own.h / 2 : slot.y + slot.h / 2;
  if (side === "E") return { x0: slot.x + slot.w, x1: geom.w, y0: cy - CORRIDOR, y1: cy + CORRIDOR };
  if (side === "W") return { x0: 0, x1: slot.x, y0: cy - CORRIDOR, y1: cy + CORRIDOR };
  if (side === "S") return { x0: cx - CORRIDOR, x1: cx + CORRIDOR, y0: slot.y + slot.h, y1: geom.h };
  return null;
}

const isFree = (geom: CardGeom, part: string, side: Side): boolean => {
  const area = corridor(geom, part, side);
  if (!area) return false;
  return !Object.entries(geom.parts).some(([id, p]) => p.kind === "slot" && id !== slotOf(part) && hits(area, p));
};

/**
 * The border side of a part (a slot or a row): the nearest side, by the Detail table, whose corridor is free in every band
 * that draws the card's slots (the slots stand at other heights in other bands, and the straight inner piece must stay
 * clear in each). `bands` has the Detail table first; where no side is free in all of them, the Detail table decides.
 */
export function borderSide(bands: readonly CardGeom[], part: string): Side {
  const detail = bands[0];
  const slot = detail?.parts[slotOf(part)];
  const own = detail?.parts[part];
  if (!detail || !slot || !own) return "E";
  const dist: Record<Side, number> = {
    E: detail.w - (slot.x + slot.w),
    W: slot.x,
    S: detail.h - (slot.y + slot.h),
    N: slot.y + 1e6,
  };
  // a row has a port on its west or east side only (CONTRACT section 1)
  const allowed = (["E", "W", "S", "N"] as const)
    .filter((side) => own.kind !== "row" || side === "E" || side === "W")
    .sort((a, b) => dist[a] - dist[b]);
  const drawn = bands.filter((geom) => geom.parts[slotOf(part)]);
  return (
    allowed.find((side) => drawn.every((geom) => isFree(geom, part, side))) ??
    allowed.find((side) => isFree(detail, part, side)) ??
    allowed[0] ??
    "E"
  );
}

export interface BorderEnd {
  readonly side: Side;
  /** The point on the card's border, card-local. */
  readonly join: readonly [number, number];
  /** The part's own port, card-local: on the slot's side, in line with the join. */
  readonly inner: readonly [number, number] | null;
  /** The part the band's table shows for this end (a row, a slot or the card). */
  readonly part: string;
  /** Bends of the inner piece between the part's port and the join (card-local, from the port): empty when it runs straight. */
  readonly via: readonly (readonly [number, number])[];
  /** The stretch of the border side the part's own extent allows its join and port to take (inside the part, 4 from its edges). */
  readonly span: readonly [number, number];
}

const snap = (n: number): number => Math.round(n / 2) * 2;

/** Does a straight run at height `y` from the slot to the card's border meet no other slot? */
function runFree(band: CardGeom, part: string, slot: PartGeom, side: Side, y: number): boolean {
  const area = {
    x0: side === "E" ? slot.x + slot.w : 0,
    x1: side === "E" ? band.w : slot.x,
    y0: y - CORRIDOR,
    y1: y + CORRIDOR,
  };
  return !Object.entries(band.parts).some(([id, p]) => p.kind === "slot" && id !== slotOf(part) && hits(area, p));
}

const KEEP = 8;
const JOG_MIN = 24;

/**
 * A part whose straight run to the border meets another slot (the slots of other columns stand at other heights in this
 * band): the inner piece leaves into the gap that follows its slot, runs along it to the nearest height where the way to
 * the border is free, and goes on. The join sits at that height; the part's port stays on its row.
 */
function detour(
  band: CardGeom,
  part: string,
  slot: PartGeom,
  side: Side,
  y: number,
): { level: number; via: readonly (readonly [number, number])[] } | null {
  const others = Object.entries(band.parts).filter(([id, p]) => p.kind === "slot" && id !== slotOf(part));
  const east = side === "E";
  const edge = east ? slot.x + slot.w : slot.x;
  const beyond = others
    .map(([, p]) => (east ? p.x : p.x + p.w))
    .filter((x) => (east ? x >= edge - 0.5 : x <= edge + 0.5));
  if (beyond.length === 0) return null;
  const wall = east ? Math.min(...beyond) : Math.max(...beyond);
  if (Math.abs(wall - edge) < 2 * JOG_MIN) return null;
  const gx = snap((edge + wall) / 2);
  const clear = (x0: number, x1: number, y0: number, y1: number) =>
    !others.some(([, p]) => hits({ x0, x1, y0, y1 }, p));
  for (let d = JOG_MIN; d <= band.h; d += 4) {
    for (const level of [snap(y - d), snap(y + d)]) {
      if (level < KEEP || level > band.h - KEEP) continue;
      const [lo, hi] = [Math.min(y, level), Math.max(y, level)];
      const way = east ? [gx, band.w] : [0, gx];
      if (
        clear(gx - CORRIDOR, gx + CORRIDOR, lo, hi) &&
        clear(way[0] as number, way[1] as number, level - KEEP, level + KEEP)
      )
        return {
          level,
          via: [
            [gx, y],
            [gx, level],
          ],
        };
    }
  }
  return null;
}

/** The row's centre, or the nearest height inside the row (4 from its edges) whose straight run to the border meets no other slot. */
function clearRun(band: CardGeom, part: string, ref: PartGeom, slot: PartGeom, side: Side): number {
  const free = (y: number): boolean => {
    const area = {
      x0: side === "E" ? slot.x + slot.w : 0,
      x1: side === "E" ? band.w : slot.x,
      y0: y - CORRIDOR,
      y1: y + CORRIDOR,
    };
    return !Object.entries(band.parts).some(([id, p]) => p.kind === "slot" && id !== slotOf(part) && hits(area, p));
  };
  const centre = snap(ref.y + ref.h / 2);
  if (free(centre)) return centre;
  for (let d = 4; d <= ref.h / 2 - 4; d += 4) {
    for (const y of [centre - d, centre + d]) if (free(y)) return snap(y);
  }
  return centre;
}

/** Where a border end sits in one band: the join on the border, the part port when the band draws the part. */
export function borderEnd(band: CardGeom, detail: CardGeom, truePart: string, side: Side): BorderEnd {
  const part = resolvePart(band, truePart);
  const shown = part !== "card" ? band.parts[part] : undefined;
  const ref = shown ?? detail.parts[truePart] ?? detail.parts[slotOf(truePart)];
  const slot = shown ? band.parts[slotOf(part)] : detail.parts[slotOf(truePart)];
  if (!ref || !slot) return { side, join: [detail.w, snap(detail.h / 2)], inner: null, part, via: [], span: [0, 0] };
  const vertical = side === "N" || side === "S";
  const along = vertical ? snap(ref.x + ref.w / 2) : clearRun(band, part, ref, slot, side);
  const edge = side === "E" ? band.w : side === "W" ? 0 : side === "S" ? band.h : 0;
  const join: [number, number] = vertical ? [along, edge] : [edge, along];
  const span = vertical ? ([ref.x + 4, ref.x + ref.w - 4] as const) : ([ref.y + 4, ref.y + ref.h - 4] as const);
  if (!shown) return { side, join, inner: null, part, via: [], span };
  const inner: [number, number] =
    side === "E"
      ? [slot.x + slot.w, along]
      : side === "W"
        ? [slot.x, along]
        : side === "S"
          ? [along, slot.y + slot.h]
          : [along, slot.y];
  const jog = !vertical && !runFree(band, part, slot, side, along) ? detour(band, part, slot, side, along) : null;
  if (jog) return { side, join: [edge, jog.level], inner, part, via: jog.via, span };
  return { side, join, inner, part, via: [], span };
}

/**
 * Ends on one side of one card whose straight runs would stand less than `pitch` apart: a vertical route that turns into
 * one of them would cross the next a few units from its corner, where no hop fits. Such ends take one height that lies in
 * every one of their parts, so their runs overlap instead of standing side by side. Returns the ends by identity.
 */
export function alignJoins(ends: readonly BorderEnd[], pitch: number): Map<BorderEnd, BorderEnd> {
  const out = new Map<BorderEnd, BorderEnd>();
  const straight = ends
    .filter((e) => (e.side === "E" || e.side === "W") && e.inner && e.via.length === 0)
    .sort((a, b) => a.join[1] - b.join[1]);
  let group: BorderEnd[] = [];
  let [lo, hi] = [Number.NEGATIVE_INFINITY, Number.POSITIVE_INFINITY];
  const flush = (): void => {
    if (group.length > 1) {
      const mean = group.reduce((sum, e) => sum + e.join[1], 0) / group.length;
      const level = snap(Math.min(hi, Math.max(lo, mean)));
      for (const e of group) {
        out.set(e, { ...e, join: [e.join[0], level], inner: e.inner ? [e.inner[0], level] : null });
      }
    }
    group = [];
    [lo, hi] = [Number.NEGATIVE_INFINITY, Number.POSITIVE_INFINITY];
  };
  for (const e of straight) {
    const last = group[group.length - 1];
    const [nlo, nhi] = [Math.max(lo, e.span[0]), Math.min(hi, e.span[1])];
    if (last && (e.join[1] - last.join[1] >= pitch || nlo > nhi)) flush();
    group.push(e);
    [lo, hi] = [Math.max(lo, e.span[0]), Math.min(hi, e.span[1])];
  }
  flush();
  return out;
}
