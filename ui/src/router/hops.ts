import type { Hop, Pt } from "../model/types";

// Hops: where two routes of different edges cross, exactly one of the two hops over the other, wherever the room allows.
// Pure: it reads the skeletons (pieces of one band, outer and inner together) and never moves a point. Crossings at one
// spot (routes that share a lane all cross the same third route) get ONE hop, hosted by the segment all of them cross.

export interface HopPiece {
  /** The edge the piece belongs to: pieces of one edge never hop each other. */
  readonly edge: string;
  readonly pts: readonly Pt[];
}

export interface HopMiss {
  readonly at: Pt;
  readonly edges: readonly string[];
}

interface Seg {
  readonly piece: number;
  readonly edge: string;
  readonly index: number;
  readonly horizontal: boolean;
  /** The fixed coordinate (y of a horizontal run, x of a vertical one). */
  readonly coord: number;
  readonly ext: readonly [number, number];
  /** The stretch a hop arc may use: clear of the corners and of the first and last run of the piece. */
  readonly room: readonly [number, number];
}

interface Crossing {
  readonly a: Seg;
  readonly b: Seg;
  readonly at: Pt;
}

const SAME_SPOT = 1.2;
const MIN_RADIUS_UNITS = 3;
const RADIUS_UNITS = 6;
const CORNER_UNITS = 8;
const LAST_UNITS = 22;

function segmentsOf(pieces: readonly HopPiece[], u: number): Seg[] {
  const out: Seg[] = [];
  pieces.forEach((piece, p) => {
    const last = piece.pts.length - 2;
    piece.pts.slice(1).forEach((q, index) => {
      const a = piece.pts[index] as Pt;
      const horizontal = a[1] === q[1];
      const [s, t] = horizontal ? [a[0], q[0]] : [a[1], q[1]];
      const [lo, hi] = [Math.min(s, t), Math.max(s, t)];
      // the margin at the end that is the piece's own end is the last run; at a corner it is the corner radius
      const [loEnd, hiEnd] = s <= t ? [index === 0, index === last] : [index === last, index === 0];
      out.push({
        piece: p,
        edge: piece.edge,
        index,
        horizontal,
        coord: horizontal ? a[1] : a[0],
        ext: [lo, hi],
        room: [lo + (loEnd ? LAST_UNITS : CORNER_UNITS) * u, hi - (hiEnd ? LAST_UNITS : CORNER_UNITS) * u],
      });
    });
  });
  return out;
}

function crossings(segs: readonly Seg[]): Crossing[] {
  const hs = segs.filter((s) => s.horizontal);
  const vs = segs.filter((s) => !s.horizontal);
  const out: Crossing[] = [];
  for (const a of hs) {
    for (const b of vs) {
      if (a.edge === b.edge) continue;
      const [x, y] = [b.coord, a.coord];
      if (x > a.ext[0] + 1 && x < a.ext[1] - 1 && y > b.ext[0] + 1 && y < b.ext[1] - 1) out.push({ a, b, at: [x, y] });
    }
  }
  return out;
}

const along = (seg: Seg, at: Pt): number => (seg.horizontal ? at[0] : at[1]);

/**
 * Every proper crossing of two pieces of different edges, as the hop that crosses it: the hop sits on the horizontal or
 * the vertical run of one of the two, with radius 6u cut to the room left to the corners and to half the way to the next
 * crossing on the same run. `hops[i]` belongs to `pieces[i]`; a crossing with no room for a hop (radius < 3u) is returned
 * in `missed`, never dropped.
 */
export function findHops(pieces: readonly HopPiece[], u: number): { hops: Hop[][]; missed: HopMiss[] } {
  const hops: Hop[][] = pieces.map(() => []);
  const missed: HopMiss[] = [];
  const all = crossings(segmentsOf(pieces, u));
  const onSeg = new Map<Seg, number[]>();
  for (const c of all) for (const s of [c.a, c.b]) onSeg.set(s, [...(onSeg.get(s) ?? []), along(s, c.at)]);
  const roomAt = (seg: Seg, c: number): number => {
    let nearest = Number.POSITIVE_INFINITY;
    for (const v of onSeg.get(seg) ?? []) {
      const d = Math.abs(v - c);
      if (d > SAME_SPOT && d < nearest) nearest = d;
    }
    return Math.min(RADIUS_UNITS * u, c - seg.room[0], seg.room[1] - c, (nearest - 1) / 2);
  };
  const placed = new Map<Seg, { c: number; r: number }[]>();
  const clash = (seg: Seg, c: number, r: number) =>
    (placed.get(seg) ?? []).some((k) => Math.abs(k.c - c) < k.r + r + 1);
  const done = new Set<Crossing>();
  for (const first of all) {
    if (done.has(first)) continue;
    const group = all.filter(
      (q) => !done.has(q) && Math.hypot(q.at[0] - first.at[0], q.at[1] - first.at[1]) < SAME_SPOT,
    );
    for (const q of group) done.add(q);
    const common = [first.a, first.b].filter((s) => group.every((q) => q.a === s || q.b === s));
    const hosts = common.length > 0 ? common : [first.a, first.b];
    const options = hosts
      .map((seg) => ({ seg, r: roomAt(seg, along(seg, first.at)) }))
      .filter((o) => o.r >= MIN_RADIUS_UNITS * u && !clash(o.seg, along(o.seg, first.at), o.r))
      .sort((p, q) => q.r - p.r || (p.seg.horizontal ? -1 : 1));
    const pick = options[0];
    if (!pick) {
      missed.push({ at: first.at, edges: [...new Set(group.flatMap((q) => [q.a.edge, q.b.edge]))] });
      continue;
    }
    const other = pick.seg === first.a ? first.b : first.a;
    const c = along(pick.seg, first.at);
    placed.set(pick.seg, [...(placed.get(pick.seg) ?? []), { c, r: pick.r }]);
    (hops[pick.seg.piece] as Hop[]).push({ seg: pick.seg.index, at: first.at, over: other.edge, r: pick.r });
  }
  for (const list of hops) list.sort((a, b) => a.seg - b.seg || a.at[0] - b.at[0] || a.at[1] - b.at[1]);
  return { hops, missed };
}
