import type { Rect } from "../model/types";
import {
  AREA_GAP,
  AREA_HEAD,
  AREA_PAD,
  COL_GAP,
  type Layout,
  type LayoutCard,
  type LayoutLink,
  productLayout,
  ROW_GAP,
  type WorldLayout,
} from "./layout";

// The Joined layout (strategy 3.3, lab30 `joined.js`): the Product layout with a software lane opened under each row of
// workflows. Product cards keep their x; a workflow row's lane holds the software that serves or performs a step of one of
// its workflows, and everything below the row moves down by the lane. Software that serves or performs no step stands in
// the software area below, as in Product. Built once per document, from Product, with the same interface.

const TIES: ReadonlySet<string> = new Set(["serves", "performs"]);
const KIND_RANK: Readonly<Record<string, number>> = { interface: 0, handler: 1 };
const rank = (card: LayoutCard): number => KIND_RANK[card.kind] ?? 2;
const ROW_SAME = 6;

/** For each software card, the workflow it serves or performs for most (then the leftmost); the workflows' lists. */
function tiesOf(
  cards: ReadonlyMap<string, LayoutCard>,
  links: readonly LayoutLink[],
  rect: Readonly<Record<string, Rect>>,
): Map<string, string[]> {
  const count = new Map<string, Map<string, number>>();
  for (const link of links) {
    const [from, to] = [cards.get(link.from), cards.get(link.to)];
    if (!link.field || !TIES.has(link.field) || !from || !to) continue;
    if (from.layer !== "software" || to.kind !== "workflow" || to.layer !== "product") continue;
    const row = count.get(from.id) ?? new Map<string, number>();
    row.set(to.id, (row.get(to.id) ?? 0) + 1);
    count.set(from.id, row);
  }
  const tied = new Map<string, string[]>();
  for (const [software, workflows] of count) {
    const [best] = [...workflows].sort(
      (a, b) => b[1] - a[1] || (rect[a[0]]?.x ?? 0) - (rect[b[0]]?.x ?? 0) || a[0].localeCompare(b[0]),
    );
    if (!best) continue;
    tied.set(best[0], [...(tied.get(best[0]) ?? []), software]);
  }
  return tied;
}

/** Workflows that share a top edge stand in one row. */
function rowsOf(frames: readonly string[], rect: Readonly<Record<string, Rect>>): string[][] {
  const rows: string[][] = [];
  for (const id of frames) {
    const row = rows.find((r) => Math.abs((rect[r[0] as string] as Rect).y - (rect[id] as Rect).y) < ROW_SAME);
    if (row) row.push(id);
    else rows.push([id]);
  }
  return rows;
}

export const joinedLayout: Layout = {
  id: "joined",
  build(cards, links, areaName): WorldLayout {
    const base = productLayout.build(cards, links, areaName);
    const productArea = base.areas.find((area) => area.layer === "product");
    const byId = new Map(cards.map((card) => [card.id, card]));
    const rect: Record<string, Rect> = Object.fromEntries(Object.entries(base.rect).map(([id, r]) => [id, { ...r }]));
    const tied = tiesOf(byId, links, base.rect);
    const at = (id: string): Rect => rect[id] as Rect;
    if (!productArea || tied.size === 0) return { ...base, id: "joined" };

    const frames = cards
      .filter((card) => card.kind === "workflow" && card.layer === "product")
      .map((card) => card.id)
      .sort((a, b) => at(a).y - at(b).y || at(a).x - at(b).x);
    const shifts: { at: number; by: number }[] = [];
    let acc = 0;
    for (const row of rowsOf(frames, rect)) {
      const bottom = Math.max(...row.map((f) => at(f).y + at(f).h));
      const mine = row
        .flatMap((f) => (tied.get(f) ?? []).map((id) => byId.get(id) as LayoutCard))
        .sort((a, b) => rank(a) - rank(b) || a.id.localeCompare(b.id));
      if (mine.length === 0) {
        shifts.push({ at: bottom, by: 0 });
        continue;
      }
      const x0 = Math.min(...row.map((f) => at(f).x));
      const span = Math.max(...row.map((f) => at(f).x + at(f).w)) - x0;
      const colW = Math.max(...mine.map((card) => card.w));
      const cols = Math.max(1, Math.floor((span + COL_GAP) / (colW + COL_GAP)));
      let y = bottom + acc + ROW_GAP;
      let lane = ROW_GAP;
      for (let i = 0; i < mine.length; i += cols) {
        const chunk = mine.slice(i, i + cols);
        chunk.forEach((card, k) => {
          rect[card.id] = { ...at(card.id), x: Math.round(x0 + k * (colW + COL_GAP)), y: Math.round(y) };
        });
        const h = Math.max(...chunk.map((card) => card.h));
        y += h + ROW_GAP;
        lane += h + (i ? ROW_GAP : 0);
      }
      shifts.push({ at: bottom, by: lane });
      acc += lane;
    }
    // everything product that starts at or below a row's bottom moves down by that row's lane
    for (const card of cards) {
      if (card.layer !== "product") continue;
      const y0 = (base.rect[card.id] as Rect).y;
      const moved = shifts.reduce((sum, s) => (y0 >= s.at - 0.5 ? sum + s.by : sum), 0);
      rect[card.id] = { ...at(card.id), y: y0 + moved };
    }
    const tiedIds = new Set([...tied.values()].flat());
    const free = cards.filter((card) => card.layer === "software" && !tiedIds.has(card.id));
    const above = cards.filter((card) => card.layer === "product" || tiedIds.has(card.id));
    const productBottom = Math.max(...above.map((card) => at(card.id).y + at(card.id).h)) + AREA_PAD;
    const softTop = productBottom + AREA_GAP;
    const softBottom = placeFree(free, rect, productArea.rect, softTop);
    const areas = base.areas.flatMap((area) => {
      if (area.layer === "product") return [{ ...area, rect: { ...area.rect, h: productBottom - area.rect.y } }];
      return free.length ? [{ ...area, rect: { ...area.rect, y: softTop, h: softBottom - softTop } }] : [];
    });
    return { id: "joined", rect, areas };
  },
};

/** Software tied to no step: rows under the product area, interfaces and handlers first. Returns the bottom of the frame. */
function placeFree(free: readonly LayoutCard[], rect: Record<string, Rect>, frame: Rect, top: number): number {
  const ordered = [...free].sort((a, b) => rank(a) - rank(b) || a.id.localeCompare(b.id));
  const wmax = frame.w - 2 * AREA_PAD;
  let [x, y, rowH] = [frame.x + AREA_PAD, top + AREA_HEAD + AREA_PAD, 0];
  for (const card of ordered) {
    if (x > frame.x + AREA_PAD && x + card.w > frame.x + AREA_PAD + wmax) {
      x = frame.x + AREA_PAD;
      y += rowH + ROW_GAP;
      rowH = 0;
    }
    rect[card.id] = { x: Math.round(x), y: Math.round(y), w: card.w, h: card.h };
    x += card.w + COL_GAP;
    rowH = Math.max(rowH, card.h);
  }
  const bottom = ordered.length
    ? Math.max(...ordered.map((card) => (rect[card.id] as Rect).y + card.h))
    : top + AREA_HEAD;
  return bottom + AREA_PAD;
}
