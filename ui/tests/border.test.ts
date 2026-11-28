import { describe, expect, it } from "vitest";
import { alignJoins, borderEnd } from "../src/engine/geometry/border";
import type { CardGeom, PartGeom } from "../src/engine/geometry/types";

// Border ends in a band whose slots stand at heights that differ from the Detail table's.

const slot = (x: number, y: number, w: number, h: number): PartGeom => ({ x, y, w, h, kind: "slot", box: "card" });
const row = (x: number, y: number, w: number, h: number, box: string): PartGeom => ({ x, y, w, h, kind: "row", box });

function card(parts: Record<string, PartGeom>): CardGeom {
  return {
    w: 600,
    h: 400,
    bodyTop: 40,
    parts: { card: { x: 0, y: 0, w: 600, h: 400, kind: "card", box: "card" }, ...parts },
    ports: {},
    texts: [],
  };
}

describe("a border end whose way to the border is blocked", () => {
  // the row of step/a sits level with end/x, which fills the column between it and the border
  const band = card({
    "step/a": slot(40, 100, 160, 80),
    "step/a/row": row(48, 120, 144, 24, "step/a"),
    "end/x": slot(400, 90, 160, 100),
    "end/y": slot(400, 250, 160, 60),
  });

  it("runs the inner piece along the gap to a free height and puts the join there", () => {
    const end = borderEnd(band, band, "step/a/row", "E");
    expect(end.inner).toEqual([200, 132]);
    expect(end.via.length).toBe(2);
    const level = (end.via[1] as readonly [number, number])[1];
    expect(end.join).toEqual([600, level]);
    // the bends sit in the gap between the slot and the next column, the way along the border side is clear of both slots
    expect((end.via[0] as readonly [number, number])[0]).toBeGreaterThan(200);
    expect((end.via[0] as readonly [number, number])[0]).toBeLessThan(400);
    expect(level <= 90 - 8 || (level > 190 + 8 && level < 250 - 8) || level > 310 + 8).toBe(true);
  });

  it("keeps a straight run when the way is free", () => {
    const free = card({ "step/a": slot(40, 100, 160, 80), "step/a/row": row(48, 120, 144, 24, "step/a") });
    const end = borderEnd(free, free, "step/a/row", "E");
    expect(end.via).toEqual([]);
    expect(end.join).toEqual([600, 132]);
  });
});

describe("joins that would stand close", () => {
  const near = (y: number, span: readonly [number, number]) => ({
    side: "W" as const,
    join: [0, y] as const,
    inner: [40, y] as const,
    part: "p",
    via: [],
    span,
  });

  it("take one height inside every one of their parts", () => {
    const [a, b, far] = [near(2783, [2775, 2795]), near(2787, [2779, 2799]), near(2900, [2890, 2910])];
    const moved = alignJoins([a, b, far], 24);
    expect(moved.get(a)?.join[1]).toBe(moved.get(b)?.join[1]);
    const level = moved.get(a)?.join[1] ?? 0;
    expect(level).toBeGreaterThanOrEqual(2779);
    expect(level).toBeLessThanOrEqual(2795);
    expect(moved.get(a)?.inner?.[1]).toBe(level);
    expect(moved.has(far)).toBe(false);
  });

  it("stay apart when no height lies in both parts", () => {
    const [a, b] = [near(100, [96, 104]), near(120, [116, 124])];
    expect(alignJoins([a, b], 24).size).toBe(0);
  });
});
