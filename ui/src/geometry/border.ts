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

/** The border side of a part (a slot or a row) of a card, read from the Detail table. */
export function borderSide(detail: CardGeom, part: string): Side {
  const slot = detail.parts[slotOf(part)];
  const own = detail.parts[part];
  if (!slot || !own) return "E";
  const cx = slot.x + slot.w / 2;
  const cy = own.kind === "row" ? own.y + own.h / 2 : slot.y + slot.h / 2;
  const others = Object.entries(detail.parts).filter(([id, p]) => p.kind === "slot" && id !== slotOf(part));
  const free = (area: { x0: number; y0: number; x1: number; y1: number }): boolean =>
    !others.some(([, p]) => hits(area, p));
  const sides: { side: Side; dist: number; area: { x0: number; y0: number; x1: number; y1: number } | null }[] = [
    {
      side: "E",
      dist: detail.w - (slot.x + slot.w),
      area: { x0: slot.x + slot.w, x1: detail.w, y0: cy - CORRIDOR, y1: cy + CORRIDOR },
    },
    { side: "W", dist: slot.x, area: { x0: 0, x1: slot.x, y0: cy - CORRIDOR, y1: cy + CORRIDOR } },
    {
      side: "S",
      dist: detail.h - (slot.y + slot.h),
      area: { x0: cx - CORRIDOR, x1: cx + CORRIDOR, y0: slot.y + slot.h, y1: detail.h },
    },
    // north is the header's: it is taken only when nothing else is free
    { side: "N", dist: slot.y + 1e6, area: null },
  ];
  // a row has a port on its west or east side only (CONTRACT section 1)
  const allowed = sides.filter((s) => own.kind !== "row" || s.side === "E" || s.side === "W");
  const found = allowed.sort((a, b) => a.dist - b.dist).find((s) => s.area !== null && free(s.area));
  return found?.side ?? allowed.sort((a, b) => a.dist - b.dist)[0]?.side ?? "E";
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

/** Where a border end sits in one band: the join on the border, the part port when the band draws the part. */
export function borderEnd(band: CardGeom, detail: CardGeom, truePart: string, side: Side): BorderEnd {
  const part = resolvePart(band, truePart);
  const shown = part !== "card" ? band.parts[part] : undefined;
  const ref = shown ?? detail.parts[truePart] ?? detail.parts[slotOf(truePart)];
  const slot = shown ? band.parts[slotOf(part)] : detail.parts[slotOf(truePart)];
  if (!ref || !slot) return { side, join: [detail.w, snap(detail.h / 2)], inner: null, part };
  const vertical = side === "N" || side === "S";
  const along = vertical ? snap(ref.x + ref.w / 2) : snap(ref.y + ref.h / 2);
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
