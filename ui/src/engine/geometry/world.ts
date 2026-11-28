import { BANDS, type BandName } from "../bands/bands";
import type { CardBuild } from "./recipes/types";
import type { AreaFrame, WorldLayout } from "./layout";
import { even, PAD } from "./blocks";
import type { CardGeom, GeomTable, NodeGeom, TextBlock } from "./types";

// The world tables: one GeomTable per band for a whole layout. Cards bring their own geometry (their recipe built it);
// an area frame is a node of kind `area` whose geometry holds its title at 11u (CONTRACT section 2). Nothing here
// measures or routes: the layout and the recipes already did.

export interface WorldCard {
  readonly id: string;
  readonly kind: string;
  readonly tone: string;
  readonly unlinked?: boolean;
  readonly build: CardBuild;
}

/** The area frame's own geometry in a band: the card part, four ports and the title. */
function frameGeom(area: AreaFrame, u: number, measure: (text: string, px: number, bold: boolean) => number): CardGeom {
  const { w, h } = area.rect;
  const px = 11 * u;
  const pad = PAD * u;
  const width = Math.min(w - 2 * pad, measure(area.title, px, true));
  const title: TextBlock = {
    part: "head",
    role: "title",
    src: area.title,
    lines: [area.title],
    x: even(pad),
    y: even(pad + px * 0.9),
    lineH: px * 1.25,
    px,
    trunc: false,
  };
  const cx = even(w / 2);
  const cy = even(h / 2);
  return {
    w,
    h,
    bodyTop: even(pad * 2 + px * 1.25),
    parts: {
      card: { x: 0, y: 0, w, h, kind: "card", box: "card" },
      head: { x: 0, y: 0, w: even(width + 2 * pad), h: even(pad * 2 + px * 1.25), kind: "head", box: "card" },
    },
    ports: { card: { N: { x: cx, y: 0 }, E: { x: w, y: cy }, S: { x: cx, y: h }, W: { x: 0, y: cy } } },
    texts: [title],
  };
}

export function buildWorldTables(
  cards: readonly WorldCard[],
  layout: WorldLayout,
  measure: (text: string, px: number, bold: boolean) => number,
): Readonly<Record<BandName, GeomTable>> {
  const entries = BANDS.map((band) => {
    const nodes: NodeGeom[] = [];
    const geoms: Record<string, CardGeom> = {};
    for (const area of layout.areas) {
      nodes.push({ id: area.id, kind: "area", rect: area.rect });
      geoms[area.id] = frameGeom(area, band.u, measure);
    }
    for (const card of cards) {
      const rect = layout.rect[card.id];
      if (!rect) continue;
      nodes.push({ id: card.id, kind: card.kind, rect, tone: card.tone, ...(card.unlinked ? { unlinked: true } : {}) });
      geoms[card.id] = card.build.geoms[band.name];
    }
    const table: GeomTable = { band: band.name, u: band.u, nodes, cards: geoms };
    return [band.name, table] as const;
  });
  return Object.fromEntries(entries) as Record<BandName, GeomTable>;
}
