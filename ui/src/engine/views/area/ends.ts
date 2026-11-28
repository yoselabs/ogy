import type { BandName } from "../../bands/bands";
import { alignJoins, type BorderEnd, borderEnd, borderSide, truePartOf } from "../../geometry/border";
import type { AreaFrame } from "../../geometry/layout";
import type { EndSpec, WorldLink } from "../../geometry/worldPorts";
import type { GeomTable } from "../../geometry/types";
import type { Pt, Rect, Side } from "../../model/types";

// Where a link ends on a band: the card, or for a step or a row of a workflow the card's border and the part's port.

/** Ends side by side on a card keep their arrowheads (9u wide) apart where the card has the room; 24 at the least. */
export const slotPitchOf = (u: number): number => Math.max(24, Math.ceil(9 * u));

export const within = (r: Rect, x: number, y: number): boolean =>
  x >= r.x && x <= r.x + r.w && y >= r.y && y <= r.y + r.h;
export const frameRects = (areas: readonly AreaFrame[]): Record<string, Rect> =>
  Object.fromEntries(areas.map((area) => [area.id, area.rect]));
export const plain = (node: string): EndSpec => ({ node, truePart: "card", part: "card", border: null });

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
export function specOf(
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
