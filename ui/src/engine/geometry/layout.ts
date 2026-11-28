import type { Rect } from "../model/types";

// The layouts of the board: where each card stands in the world, and the frame of each area. A layout is data computed
// once per document (never on a zoom); a second one (Joined: software under the workflow steps it serves) is another entry
// of `LAYOUTS` with the same interface. Gaps follow CONTRACT section 2: a route needs a straight stub of 22u at both ends
// of every gap, so a horizontal gap holds two Names stubs (2 x 120) with room for a lane, a vertical one half of it.

export interface LayoutCard {
  readonly id: string;
  readonly kind: string;
  readonly layer: string;
  readonly w: number;
  readonly h: number;
}

export interface LayoutLink {
  readonly from: string;
  readonly to: string;
  /** The link field word: a layout may tie cards by it (Joined ties software to the workflow it serves or performs). */
  readonly field?: string;
}

export interface AreaFrame {
  readonly id: string;
  readonly layer: string;
  readonly title: string;
  readonly rect: Rect;
}

export interface WorldLayout {
  readonly id: string;
  readonly rect: Readonly<Record<string, Rect>>;
  readonly areas: readonly AreaFrame[];
}

export interface Layout {
  readonly id: string;
  build(cards: readonly LayoutCard[], links: readonly LayoutLink[], areaName: string): WorldLayout;
}

export const COL_GAP = 520;
export const ROW_GAP = 360;
export const AREA_PAD = 140;
export const AREA_HEAD = 520;
export const AREA_GAP = 700;

/** Product columns from the why to the data, left to right: the kinds of one column stand together. */
const PRODUCT_COLUMNS: readonly (readonly string[])[] = [
  ["goal", "pain", "capability", "principle"],
  ["actor"],
  ["interface"],
  ["workflow"],
  ["entity", "enum", "quantity"],
  ["rule"],
  ["decision"],
];
const SOFTWARE_COLUMNS: readonly (readonly string[])[] = [
  ["handler"],
  ["dependency", "setting"],
  ["rule"],
  ["decision"],
];

function columnsOf(cards: readonly LayoutCard[], order: readonly (readonly string[])[]): LayoutCard[][] {
  const columns: LayoutCard[][] = order.map(() => []);
  const rest: LayoutCard[] = [];
  for (const card of cards) {
    const at = order.findIndex((kinds) => kinds.includes(card.kind));
    if (at < 0) rest.push(card);
    else (columns[at] as LayoutCard[]).push(card);
  }
  if (rest.length > 0) columns.push(rest);
  return columns.filter((column) => column.length > 0);
}

/** Cards of a column in the order of their neighbours already placed, so linked cards stand level. */
function placeColumn(
  column: readonly LayoutCard[],
  x: number,
  placed: Map<string, Rect>,
  links: readonly LayoutLink[],
  y0: number,
): number {
  const want = (card: LayoutCard): number => {
    const ys = links
      .flatMap((link) => (link.from === card.id ? [link.to] : link.to === card.id ? [link.from] : []))
      .flatMap((id) => {
        const r = placed.get(id);
        return r ? [r.y + r.h / 2] : [];
      });
    return ys.length ? ys.reduce((a, b) => a + b, 0) / ys.length : Number.POSITIVE_INFINITY;
  };
  const sorted = [...column].sort((a, b) => want(a) - want(b) || a.id.localeCompare(b.id));
  const width = Math.max(...sorted.map((card) => card.w));
  let y = y0;
  for (const card of sorted) {
    const wanted = want(card);
    const top = Number.isFinite(wanted) ? Math.max(y, wanted - card.h / 2) : y;
    placed.set(card.id, { x: Math.round(x + (width - card.w) / 2), y: Math.round(top), w: card.w, h: card.h });
    y = top + card.h + ROW_GAP;
  }
  return x + width + COL_GAP;
}

function layerBlock(
  cards: readonly LayoutCard[],
  order: readonly (readonly string[])[],
  links: readonly LayoutLink[],
  placed: Map<string, Rect>,
  top: number,
): Rect {
  let x = AREA_PAD;
  for (const column of columnsOf(cards, order)) x = placeColumn(column, x, placed, links, top + AREA_HEAD);
  const rects = cards.map((card) => placed.get(card.id) as Rect);
  const right = Math.max(...rects.map((r) => r.x + r.w)) + AREA_PAD;
  const bottom = Math.max(...rects.map((r) => r.y + r.h)) + AREA_PAD;
  return { x: 0, y: top, w: right, h: bottom - top };
}

const titleOf = (areaName: string, layer: string): string =>
  `${areaName.charAt(0).toUpperCase()}${areaName.slice(1)} · ${layer}`;

/** Product: the product layer left to right by flow, the software layer under it in its own frame. */
export const productLayout: Layout = {
  id: "product",
  build(cards, links, areaName) {
    const placed = new Map<string, Rect>();
    const areas: AreaFrame[] = [];
    let top = 0;
    for (const layer of ["product", "software"]) {
      const inLayer = cards.filter((card) => card.layer === layer);
      if (inLayer.length === 0) continue;
      const order = layer === "product" ? PRODUCT_COLUMNS : SOFTWARE_COLUMNS;
      // the frame is shifted to the origin column (0) and the cards moved down by the frame's top
      const frame = layerBlock(inLayer, order, links, placed, top);
      areas.push({ id: `${layer}/${areaName}`, layer, title: titleOf(areaName, layer), rect: frame });
      top = frame.y + frame.h + AREA_GAP;
    }
    const width = Math.max(...areas.map((area) => area.rect.w));
    return {
      id: "product",
      rect: Object.fromEntries(placed),
      areas: areas.map((area) => ({ ...area, rect: { ...area.rect, w: width } })),
    };
  },
};
