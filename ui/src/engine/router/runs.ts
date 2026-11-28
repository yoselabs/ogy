import type { Rect } from "../model/types";

// Runs: the straight pieces of a route as the channel pass sees them, and how far each interior run may slide sideways
// (its neighbours keep their direction and a length that holds a corner, nothing it sweeps meets a box). Pure, no router.

export type Mut = [number, number];

export interface Frame {
  readonly u: number;
  /** The length a route keeps at its end (the last run: the arrowhead needs it) and at its start. */
  readonly stub: number;
  readonly first: number;
  readonly corner: number;
  /** The clear distance a moved run keeps from a box. */
  readonly margin: number;
  /** How far a run may slide from where the search left it, and the lattice it slides on. */
  readonly reach: number;
  readonly lat: number;
  readonly rects: readonly Rect[];
  /** The pieces, mutated in place as runs slide. */
  readonly pieces: Mut[][];
  /** First and last runs of every piece: nothing may start to cross one more of them than it did. */
  readonly stubs: readonly Bar[];
}

export interface Bar {
  readonly piece: number;
  readonly x0: number;
  readonly x1: number;
  readonly y0: number;
  readonly y1: number;
  /** The ends of the bar that are the piece's own ends (at a box): no hop sits within a last run of one. */
  readonly ports: readonly Mut[];
}

export interface Run {
  readonly piece: number;
  readonly edge: string;
  readonly i: number;
  readonly horizontal: boolean;
  /** Index of the fixed coordinate in a point (1 for a horizontal run) and of the one along the run. */
  readonly ax: 0 | 1;
  readonly t: 0 | 1;
  readonly k: number;
  readonly lo: number;
  readonly hi: number;
  movable: boolean;
  min: number;
  max: number;
  /** The coordinate it would like: where it is, or the nearest spot clear of the ends of other routes. */
  wish: number;
}

const sign = Math.sign;

export function runOf(frame: Frame, edge: string, piece: number, i: number): Run {
  const pts = frame.pieces[piece] as Mut[];
  const [a, b] = [pts[i] as Mut, pts[i + 1] as Mut];
  const horizontal = a[1] === b[1];
  const [ax, t] = horizontal ? ([1, 0] as const) : ([0, 1] as const);
  return {
    piece,
    edge,
    i,
    horizontal,
    ax,
    t,
    k: a[ax],
    lo: Math.min(a[t], b[t]),
    hi: Math.max(a[t], b[t]),
    movable: i > 0 && i < pts.length - 2,
    min: a[ax],
    max: a[ax],
    wish: a[ax],
  };
}

export function barsOf(pieces: readonly Mut[][]): Bar[] {
  return pieces.flatMap((pts, piece) => {
    const last = pts.length - 2;
    return [...new Set([0, last])].map((i) => {
      const [a, b] = [pts[i] as Mut, pts[i + 1] as Mut];
      return {
        piece,
        x0: Math.min(a[0], b[0]),
        x1: Math.max(a[0], b[0]),
        y0: Math.min(a[1], b[1]),
        y1: Math.max(a[1], b[1]),
        ports: [...(i === 0 ? [a] : []), ...(i === last ? [b] : [])],
      };
    });
  });
}

const overlaps = (a0: number, a1: number, b0: number, b1: number): boolean =>
  a0 === a1 ? a0 > b0 && a0 < b1 : Math.max(a0, b0) < Math.min(a1, b1);

function hitsRect(rects: readonly Rect[], x0: number, y0: number, x1: number, y1: number, m: number): boolean {
  return rects.some((r) => overlaps(x0, x1, r.x - m, r.x + r.w + m) && overlaps(y0, y1, r.y - m, r.y + r.h + m));
}

/** How many end runs the segment crosses, and how many of those crossings sit within `zone` of the end at a box. */
function stubHits(
  bars: readonly Bar[],
  x0: number,
  y0: number,
  x1: number,
  y1: number,
  zone: number,
): [number, number] {
  let n = 0;
  let near = 0;
  for (const s of bars) {
    let at: Mut | null = null;
    if (x0 === x1 && s.y0 === s.y1) {
      if (x0 > s.x0 + 1 && x0 < s.x1 - 1 && s.y0 > y0 + 1 && s.y0 < y1 - 1) at = [x0, s.y0];
    } else if (y0 === y1 && s.x0 === s.x1) {
      if (y0 > s.y0 + 1 && y0 < s.y1 - 1 && s.x0 > x0 + 1 && s.x0 < x1 - 1) at = [s.x0, y0];
    }
    if (!at) continue;
    n++;
    const [cx, cy] = at;
    if (s.ports.some((p) => Math.abs(p[0] - cx) + Math.abs(p[1] - cy) < zone)) near++;
  }
  return [n, near];
}

const line = (run: Run, k: number): [number, number, number, number] =>
  run.horizontal ? [run.lo, k, run.hi, k] : [k, run.lo, k, run.hi];

/**
 * Can the run sit at coordinate `k`? Each neighbour keeps its direction and at least the shorter of its length now and
 * a corner pair (the end runs: the stub), the line and the new part of its legs meet no box, no more end runs are crossed.
 * `skip` leaves one neighbour's length out (1 before, 2 after), for a jog that is being removed.
 */
export function canSlide(frame: Frame, run: Run, k: number, skip = 0): boolean {
  const pts = frame.pieces[run.piece] as Mut[];
  const { i, ax, t } = run;
  const n = pts.length - 2;
  const [before, after] = [pts[i - 1] as Mut, pts[i + 2] as Mut];
  const l1 = sign((pts[i] as Mut)[ax] - before[ax]);
  const l2 = sign(after[ax] - (pts[i + 1] as Mut)[ax]);
  const len1 = l1 * (k - before[ax]);
  const len2 = l2 * (after[ax] - k);
  const old1 = l1 * (run.k - before[ax]);
  const old2 = l2 * (after[ax] - run.k);
  const need1 = Math.min(old1, i - 1 === 0 ? frame.first : 2 * frame.corner);
  const need2 = Math.min(old2, i + 1 === n ? frame.stub : 2 * frame.corner);
  if ((skip !== 1 && len1 < need1 - 0.01) || (skip !== 2 && len2 < need2 - 0.01) || len1 < -0.01 || len2 < -0.01)
    return false;
  const [x0, y0, x1, y1] = line(run, k);
  if (hitsRect(frame.rects, x0, y0, x1, y1, frame.margin)) return false;
  for (const [p, len, old] of [
    [before, len1, old1],
    [after, len2, old2],
  ] as const) {
    if (len <= old) continue;
    const [lo, hi] = [Math.min(k, run.k), Math.max(k, run.k)];
    const leg: [number, number, number, number] = ax === 1 ? [p[t], lo, p[t], hi] : [lo, p[t], hi, p[t]];
    if (hitsRect(frame.rects, ...leg, frame.margin)) return false;
  }
  const others = frame.stubs.filter((s) => s.piece !== run.piece);
  const [nx0, ny0, nx1, ny1] = line(run, k);
  const [ox0, oy0, ox1, oy1] = line(run, run.k);
  const zone = 25 * frame.u;
  const [now, nowNear] = stubHits(others, nx0, ny0, nx1, ny1, zone);
  const [was, wasNear] = stubHits(others, ox0, oy0, ox1, oy1, zone);
  return now <= was && nowNear <= wasNear;
}

/** The contiguous range of lattice coordinates a run can reach: coarse strides outward, then fine steps past the last. */
export function slideRange(frame: Frame, run: Run): [number, number] {
  const stride = 4 * frame.lat;
  const go = (d: number): number => {
    let far = run.k;
    for (let j = 0; (j + 1) * stride <= frame.reach; j++) {
      const k = run.k + d * (j + 1) * stride;
      if (!canSlide(frame, run, k)) break;
      far = k;
    }
    for (let q = 1; q < 4; q++) {
      const k = far + d * q * frame.lat;
      if (!canSlide(frame, run, k)) break;
      far = k;
    }
    return far;
  };
  return [go(-1), go(1)];
}

/** The nearest lattice position of the run, inside its range, where it crosses no end run near a box; null when it already is. */
export function clearSpot(frame: Frame, run: Run): number | null {
  const others = frame.stubs.filter((s) => s.piece !== run.piece);
  const bad = (k: number): number => {
    const [x0, y0, x1, y1] = line(run, k);
    return stubHits(others, x0, y0, x1, y1, 25 * frame.u)[1];
  };
  if (bad(run.k) === 0) return null;
  for (let j = 1; j * frame.lat <= run.max - run.min + frame.lat; j++) {
    for (const k of [run.k + j * frame.lat, run.k - j * frame.lat]) {
      if (k >= run.min - 0.01 && k <= run.max + 0.01 && bad(k) === 0) return k;
    }
  }
  return null;
}
