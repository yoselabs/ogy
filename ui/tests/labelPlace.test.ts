import { describe, expect, it } from "vitest";
import type { Pt } from "../src/engine/model/types";
import { type BranchAsk, placeBranchLabels } from "../src/engine/views/area/labelPlace";

const measure = (text: string, px: number): number => Array.from(text).length * px * 0.5;
const card = { x: 0, y: 0, w: 400, h: 200 };

const run = (y: number): readonly Pt[] => [
  [20, y],
  [380, y],
];
const ask = (text: string, pts: readonly Pt[]): BranchAsk => ({
  text,
  pts,
  first: { x: 200, y: pts[0]?.[1] ?? 0, w: 60, h: 17, text },
});

type Box = { x: number; y: number; w: number; h: number };
const boxOf = (l: Box): Box => ({ x: l.x - l.w / 2, y: l.y - l.h / 2, w: l.w, h: l.h });
const overlap = (a: Box, b: Box): boolean => a.x < b.x + b.w && b.x < a.x + a.w && a.y < b.y + b.h && b.y < a.y + a.h;

describe("branch labels", () => {
  it("never overlap each other when two arrows want the same spot", () => {
    const [a, b] = placeBranchLabels([ask("Leave", run(100)), ask("Timeout", run(104))], card, [], 1, measure);
    expect(a).not.toBeNull();
    expect(b).not.toBeNull();
    expect(overlap(boxOf(a as Box), boxOf(b as Box))).toBe(false);
  });

  it("keep clear of the card edge when the arrow runs along it", () => {
    const edge: readonly Pt[] = [
      [2, 20],
      [2, 180],
    ];
    const first = { x: 2, y: 100, w: 70, h: 17, text: "Otherwise" };
    const [l] = placeBranchLabels([{ text: "Otherwise", pts: edge, first }], card, [], 1, measure);
    const box = boxOf(l as Box);
    expect(box.x).toBeGreaterThanOrEqual(card.x + 4);
    expect(box.x + box.w).toBeLessThanOrEqual(card.x + card.w - 4);
  });

  it("keep off a step box whose border the arrow starts on", () => {
    const step = { x: 0, y: 60, w: 210, h: 80 };
    const [l] = placeBranchLabels([ask("Otherwise", run(100))], card, [step], 1, measure);
    expect(overlap(boxOf(l as Box), step)).toBe(false);
  });

  it("keep the first choice when it is free", () => {
    const [l] = placeBranchLabels([ask("Leave", run(100))], card, [], 1, measure);
    expect(l).toMatchObject({ x: 200, y: 100 });
  });
});
