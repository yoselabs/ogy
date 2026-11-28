import type { Pt, Rect } from "../../model/types";
import type { PaintLabel } from "../../paint/board";

// Where the branch labels of one workflow card sit: each on its own arrow, never on another label and never on the card's edge.
// An arrow offers spots along every run (the middle first, then either side); the first spot that is free wins, and an arrow
// with no free spot keeps its first choice (a label is never dropped).

export interface BranchAsk {
  readonly pts: readonly Pt[];
  readonly text: string;
  /** The first choice of the caller (the spot that read best alone), tried before any other. */
  readonly first: PaintLabel | null;
}

const FRACTIONS = [0.5, 0.3, 0.7, 0.15, 0.85] as const;

const boxOf = (x: number, y: number, w: number, h: number): Rect => ({ x: x - w / 2, y: y - h / 2, w, h });

function apart(a: Rect, b: Rect, gap: number): boolean {
  return a.x + a.w + gap <= b.x || b.x + b.w + gap <= a.x || a.y + a.h + gap <= b.y || b.y + b.h + gap <= a.y;
}

const inside = (a: Rect, card: Rect, margin: number): boolean =>
  a.x >= card.x + margin &&
  a.y >= card.y + margin &&
  a.x + a.w <= card.x + card.w - margin &&
  a.y + a.h <= card.y + card.h - margin;

/** Spots on a polyline, longest run first, the middle of a run before its sides. */
function spots(pts: readonly Pt[]): Pt[] {
  const runs = pts
    .slice(1)
    .map((q, i) => {
      const p = pts[i] as Pt;
      return { p, q, len: Math.abs(q[0] - p[0]) + Math.abs(q[1] - p[1]) };
    })
    .sort((a, b) => b.len - a.len);
  return FRACTIONS.flatMap((f) => runs.map(({ p, q }): Pt => [p[0] + (q[0] - p[0]) * f, p[1] + (q[1] - p[1]) * f]));
}

export function placeBranchLabels(
  asks: readonly BranchAsk[],
  card: Rect,
  obstacles: readonly Rect[],
  u: number,
  measure: (text: string, px: number, bold: boolean) => number,
): (PaintLabel | null)[] {
  const placed: Rect[] = [];
  const gap = 3 * u;
  const margin = 4 * u;
  return asks.map((ask) => {
    const w = ask.first?.w ?? measure(ask.text, 11 * u, false) + 10 * u;
    const h = ask.first?.h ?? 17 * u;
    const free = (at: Pt): boolean => {
      const box = boxOf(at[0], at[1], w, h);
      return (
        inside(box, card, margin) &&
        placed.every((other) => apart(box, other, gap)) &&
        obstacles.every((other) => apart(box, other, gap))
      );
    };
    const tries: Pt[] = [...(ask.first ? ([[ask.first.x, ask.first.y]] as Pt[]) : []), ...spots(ask.pts)];
    // no free spot: the first choice, pushed inside the card so it at least leaves the edge
    const clamp = (v: number, lo: number, hi: number): number => Math.min(Math.max(v, lo), Math.max(lo, hi));
    const base = tries.find(free) ?? tries[0];
    if (!base) return null;
    const at: Pt = [
      clamp(base[0], card.x + margin + w / 2, card.x + card.w - margin - w / 2),
      clamp(base[1], card.y + margin + h / 2, card.y + card.h - margin - h / 2),
    ];
    placed.push(boxOf(at[0], at[1], w, h));
    return { x: at[0], y: at[1], w, h, text: ask.text };
  });
}
