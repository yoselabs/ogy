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
}

const snap = (n: number): number => Math.round(n / 2) * 2;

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
  if (!ref || !slot) return { side, join: [detail.w, snap(detail.h / 2)], inner: null, part };
  const vertical = side === "N" || side === "S";
  const along = vertical ? snap(ref.x + ref.w / 2) : clearRun(band, part, ref, slot, side);
  const edge = side === "E" ? band.w : side === "W" ? 0 : side === "S" ? band.h : 0;
  const join: [number, number] = vertical ? [along, edge] : [edge, along];
  if (!shown) return { side, join, inner: null, part };
  const inner: [number, number] =
    side === "E"
      ? [slot.x + slot.w, along]
      : side === "W"
        ? [slot.x, along]
        : side === "S"
          ? [along, slot.y + slot.h]
          : [along, slot.y];
  return { side, join, inner, part };
}
