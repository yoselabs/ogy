import { describe, expect, it } from "vitest";
import type { Pt, Rect } from "../src/engine/model/types";
import { assignChannels, type ChannelPiece } from "../src/engine/router/channels";
import { findHops } from "../src/engine/router/hops";

// Channel routing on small fixtures: the search's corridors in, one track per run out. u = 5 (the Names band's unit).

const U = 5;
const STUB = 31 * U;
const OPTIONS = (rects: readonly Rect[]) => ({ u: U, stub: STUB, rects });
const piece = (id: string, ...pts: Pt[]): ChannelPiece => ({ id, pts });

interface Run {
  readonly id: string;
  readonly horizontal: boolean;
  readonly k: number;
  readonly lo: number;
  readonly hi: number;
  readonly interior: boolean;
}

function runsOf(id: string, pts: readonly Pt[]): Run[] {
  return pts.slice(1).map((q, i) => {
    const p = pts[i] as Pt;
    const horizontal = p[1] === q[1];
    const [a, b] = horizontal ? [p[0], q[0]] : [p[1], q[1]];
    return {
      id,
      horizontal,
      k: horizontal ? p[1] : p[0],
      lo: Math.min(a, b),
      hi: Math.max(a, b),
      interior: i > 0 && i < pts.length - 2,
    };
  });
}

/** The smallest distance between two parallel interior runs of different pieces whose extents overlap. */
function tightest(out: readonly (readonly Pt[])[], ids: readonly string[]): number {
  const runs = out.flatMap((pts, i) => runsOf(ids[i] as string, pts));
  let best = Number.POSITIVE_INFINITY;
  runs.forEach((a, i) => {
    for (const b of runs.slice(i + 1)) {
      if (a.id === b.id || a.horizontal !== b.horizontal || !(a.interior || b.interior)) continue;
      if (a.lo < b.hi && b.lo < a.hi) best = Math.min(best, Math.abs(a.k - b.k));
    }
  });
  return best;
}

const orthogonal = (pts: readonly Pt[]) =>
  pts.slice(1).every((q, i) => q[0] === (pts[i] as Pt)[0] || q[1] === (pts[i] as Pt)[1]);

describe("channels: the ends stay, the runs between them get tracks", () => {
  it("keeps every first and last run where the ports put them", () => {
    const input = [
      piece("a", [0, 0], [200, 0], [200, 400], [600, 400]),
      piece("b", [0, 40], [200, 40], [200, 440], [600, 440]),
    ];
    const out = assignChannels(input, OPTIONS([]));
    input.forEach((p, i) => {
      const got = out[i] as Pt[];
      expect(got[0]).toEqual(p.pts[0]);
      expect(got[got.length - 1]).toEqual(p.pts[p.pts.length - 1]);
      expect(orthogonal(got)).toBe(true);
    });
  });

  it("gives routes that share one corridor (a shared join) their own tracks", () => {
    // three routes run side by side in one vertical corridor from the left cards to one target card on the right
    const rects: Rect[] = [
      { x: 0, y: 0, w: 400, h: 100 },
      { x: 0, y: 300, w: 400, h: 100 },
      { x: 1400, y: 150, w: 400, h: 200 },
    ];
    const input = [
      piece("a", [400, 50], [900, 50], [900, 200], [1400, 200]),
      piece("b", [400, 350], [900, 350], [900, 240], [1400, 240]),
      piece("c", [400, 330], [900, 330], [900, 280], [1400, 280]),
    ];
    const out = assignChannels(input, OPTIONS(rects));
    expect(tightest(out, ["a", "b", "c"])).toBeGreaterThanOrEqual(12 * U - 0.01);
    expect(
      findHops(
        input.map((p, i) => ({ edge: p.id, pts: out[i] as Pt[] })),
        U,
      ).missed,
    ).toEqual([]);
  });

  it("gives a third route that crosses two routes sharing a join exactly one hop", () => {
    // a and b leave different cards and end on the same port point (a shared join); c runs across their shared stretch
    const rects: Rect[] = [
      { x: 0, y: 0, w: 100, h: 100 },
      { x: 0, y: 400, w: 100, h: 100 },
      { x: 1300, y: 150, w: 100, h: 300 },
      { x: 400, y: 600, w: 100, h: 100 },
    ];
    const input = [
      piece("a", [100, 50], [700, 50], [700, 300], [1300, 300]),
      piece("b", [100, 450], [800, 450], [800, 300], [1300, 300]),
      piece("c", [450, 600], [450, 560], [450, 200], [1000, 200], [1000, 760], [1500, 760]),
    ];
    const out = assignChannels(input, OPTIONS(rects));
    const { hops, missed } = findHops(
      input.map((p, i) => ({ edge: p.id, pts: out[i] as Pt[] })),
      U,
    );
    expect(missed).toEqual([]);
    // every spot where c crosses the shared stretch of a and b carries one hop, never one per route
    const spots = hops.flat().map((h) => h.at.map((v) => Math.round(v)).join(","));
    expect(new Set(spots).size).toBe(spots.length);
  });

  it("spreads parallel lanes to the pitch of 24u while there is room", () => {
    const rects: Rect[] = [
      { x: 0, y: 0, w: 300, h: 1200 },
      { x: 2000, y: 0, w: 300, h: 1200 },
    ];
    const lanes = [100, 104, 108].map((y, i) => piece(`l${i}`, [300, y], [1000, y], [1000, y + 600], [2000, y + 600]));
    const wide = [...lanes.slice(0, 2)].map((p, i) => ({ ...p, id: `w${i}` }));
    const out = assignChannels(wide, OPTIONS(rects));
    expect(tightest(out, ["w0", "w1"])).toBeGreaterThanOrEqual(24 * U - 0.01);
  });

  it("moves a crossing off a corner so a hop of full size fits (crossing near a corner)", () => {
    // four routes from cards on the left to two ports 40 apart on one card: the crossings sit a corner away from a turn
    const rects: Rect[] = [
      { x: 1000, y: 3000, w: 1480, h: 300 },
      { x: 1000, y: 3650, w: 1480, h: 250 },
      { x: 1000, y: 4300, w: 1474, h: 300 },
      { x: 1000, y: 1200, w: 544, h: 150 },
      { x: 3014, y: 2600, w: 1000, h: 500 },
    ];
    const input = [
      piece("e003", [2480, 3150], [2817, 3150], [2817, 2743], [3014, 2743]),
      piece("e007", [2480, 3778], [2775, 3778], [2775, 2783], [3014, 2783]),
      piece("e010", [2474, 4448], [2733, 4448], [2733, 2780], [2859, 2780], [2859, 2783], [3014, 2783]),
      piece("e019", [3014, 2783], [2859, 2783], [2859, 1274], [1544, 1274]),
    ];
    const ids = input.map((p) => p.id);
    const out = assignChannels(input, OPTIONS(rects));
    for (const pts of out) expect(orthogonal(pts)).toBe(true);
    const { missed } = findHops(
      input.map((p, i) => ({ edge: p.id, pts: out[i] as Pt[] })),
      U,
    );
    expect(missed).toEqual([]);
    expect(tightest(out, ids)).toBeGreaterThanOrEqual(12 * U - 0.01);
  });
});

describe("hops: one circle per crossing spot", () => {
  it("hosts one hop on the crosser when two routes share a lane", () => {
    // a and b run on one line (a shared join); c crosses it: one hop, on c, over both
    const { hops, missed } = findHops(
      [
        {
          edge: "a",
          pts: [
            [300, 0],
            [300, 400],
          ],
        },
        {
          edge: "b",
          pts: [
            [300, 0],
            [300, 400],
          ],
        },
        {
          edge: "c",
          pts: [
            [100, 150],
            [500, 150],
          ],
        },
      ],
      1,
    );
    expect(missed).toEqual([]);
    expect(hops.flat()).toHaveLength(1);
    expect(hops[2]).toHaveLength(1);
  });

  it("cuts the radius to the room, and reports a crossing that has none", () => {
    const wide = findHops(
      [
        {
          edge: "a",
          pts: [
            [0, 50],
            [400, 50],
          ],
        },
        {
          edge: "b",
          pts: [
            [200, -200],
            [200, 300],
          ],
        },
      ],
      4,
    );
    expect(wide.hops.flat()[0]?.r).toBe(24);
    // the vertical turns 10 below the crossing and the horizontal is cut by its ends: nowhere to hop
    const tight = findHops(
      [
        {
          edge: "a",
          pts: [
            [0, 50],
            [130, 50],
          ],
        },
        {
          edge: "b",
          pts: [
            [100, 0],
            [100, 60],
          ],
        },
      ],
      4,
    );
    expect(tight.hops.flat()).toEqual([]);
    expect(tight.missed).toHaveLength(1);
  });
});

describe("channels: a run keeps off the ends of other routes near a box", () => {
  it("moves a vertical run out of the last 25u of another route's first run", () => {
    // a's vertical stands 40 from the box that b leaves; the crossing would sit inside b's first 25u (125)
    const rects: Rect[] = [
      { x: 0, y: 0, w: 100, h: 100 },
      { x: 900, y: 300, w: 100, h: 100 },
    ];
    const input = [
      piece("b", [100, 50], [600, 50], [600, 350], [900, 350]),
      piece("a", [140, 400], [140, 380], [140, -200], [400, -200]),
    ];
    const out = assignChannels(input, OPTIONS(rects));
    expect(
      findHops(
        input.map((p, i) => ({ edge: p.id, pts: out[i] as Pt[] })),
        U,
      ).missed,
    ).toEqual([]);
  });
});
