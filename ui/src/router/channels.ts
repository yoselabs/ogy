import type { Pt, Rect } from "../model/types";
import { simplify } from "./polyline";
import { barsOf, canSlide, clearSpot, type Frame, type Mut, type Run, runOf, slideRange } from "./runs";
import { tidy } from "./tidy";
import { loosest, widest } from "./tracks";

// Channel routing. A search only chooses WHICH corridors a route uses; this pass gives every interior run its own track:
// per direction (horizontal runs, then vertical ones, a few rounds)
//  1. a run is movable when it is interior (not the first or last run of its piece) and a range of lattice positions is
//     free for it (runs.ts: neighbours keep a corner, nothing meets a box);
//  2. two parallel runs conflict when their extents overlap after each end is stretched by a corner and half a hop, so a
//     crossing run and the end leg of its host are in conflict too;
//  3. conflicting movable runs are chained into channels; end runs and runs that cannot move are walls;
//  4. a channel is ordered so the legs at the ends of its runs do not cross (the run that turns inside the other's span
//     goes to the side it turns to), and packed (tracks.ts) at the widest pitch from 24u down to 6u that holds;
//  5. a run that crosses the end run of another route within 25u of its box leaves for the nearest clear spot (a hop could
//     not sit there). A channel no pitch holds spreads as far as it can. Pure: points in, points out.

export interface ChannelPiece {
  readonly id: string;
  readonly pts: readonly Pt[];
}

export interface ChannelOptions {
  readonly u: number;
  /** The straight length every route keeps at both ends. */
  readonly stub: number;
  /** Boxes a run keeps clear of. */
  readonly rects: readonly Rect[];
}

const PITCHES = [24, 20, 18, 16, 14, 12, 10, 9, 8, 7, 6];

interface Pass {
  readonly frame: Frame;
  readonly ids: readonly string[];
  readonly pitches: readonly number[];
  readonly ext: number;
}

const conflict = (pass: Pass, s: Run, t: Run): boolean =>
  s !== t && s.horizontal === t.horizontal && s.lo - pass.ext < t.hi + pass.ext && t.lo - pass.ext < s.hi + pass.ext;

/** >0: `s` goes to the larger coordinate. Whoever turns inside the other's span goes to the side it turns to. */
function vote(pass: Pass, s: Run, t: Run): number {
  const { frame } = pass;
  const legOf = (q: Run, end: "lo" | "hi"): number => {
    if (!q.movable) return 0;
    const pts = frame.pieces[q.piece] as Mut[];
    const [a, b] = [pts[q.i] as Mut, pts[q.i + 1] as Mut];
    const lo = a[q.t] < b[q.t] ? a : b;
    const e = end === "lo" ? lo : lo === a ? b : a;
    const f = e === a ? (pts[q.i - 1] as Mut) : (pts[q.i + 2] as Mut);
    return Math.sign(f[q.ax] - e[q.ax]);
  };
  let v = 0;
  for (const side of ["lo", "hi"] as const) {
    const inside = (a: Run, b: Run) => (side === "lo" ? a.lo > b.lo + frame.u : a.hi < b.hi - frame.u);
    const [sIn, tIn] = [inside(s, t), inside(t, s)];
    if (sIn && !tIn) v += legOf(s, side);
    else if (tIn && !sIn) v -= legOf(t, side);
    else if (!sIn && !tIn) {
      const [a, b] = [legOf(s, side), legOf(t, side)];
      if (a && b && a !== b) v += a;
    }
  }
  return v;
}

/** By coordinate; then neighbours that conflict and sit within a tight pitch swap when the path-order vote says so. */
function orderRuns(pass: Pass, runs: readonly Run[]): Run[] {
  const order = [...runs].sort((p, q) => p.wish - q.wish || p.edge.localeCompare(q.edge));
  const near = 6 * (pass.pitches[0] as number) * pass.frame.u;
  for (let sweep = 0; sweep < order.length; sweep++) {
    let swapped = false;
    for (let i = 0; i + 1 < order.length; i++) {
      const [p, q] = [order[i] as Run, order[i + 1] as Run];
      if (Math.abs(p.wish - q.wish) < near && conflict(pass, p, q) && vote(pass, p, q) > 0) {
        [order[i], order[i + 1]] = [q, p];
        swapped = true;
      }
    }
    if (!swapped) break;
  }
  return order;
}

function components(pass: Pass, movable: readonly Run[]): Run[][] {
  const parent = new Map(movable.map((s) => [s, s]));
  const find = (s: Run): Run => {
    let r = s;
    while (parent.get(r) !== r) r = parent.get(r) as Run;
    parent.set(s, r);
    return r;
  };
  const first = (pass.pitches[0] as number) * pass.frame.u;
  movable.forEach((s, a) => {
    for (const t of movable.slice(a + 1)) {
      if (conflict(pass, s, t) && s.min - first <= t.max && t.min - first <= s.max && Math.abs(s.k - t.k) < 2 * first)
        parent.set(find(s), find(t));
    }
  });
  const groups = new Map<Run, Run[]>();
  for (const s of movable) groups.set(find(s), [...(groups.get(find(s)) ?? []), s]);
  return [...groups.values()];
}

function slide(pass: Pass, horizontal: boolean): number {
  const { frame } = pass;
  const runs: Run[] = [];
  frame.pieces.forEach((pts, piece) => {
    for (let i = 0; i < pts.length - 1; i++) {
      const run = runOf(frame, pass.ids[piece] as string, piece, i);
      if (run.horizontal === horizontal) runs.push(run);
    }
  });
  for (const s of runs) {
    if (s.movable) [s.min, s.max] = slideRange(frame, s);
    if (s.max - s.min < frame.lat * 0.5) s.movable = false;
    if (!s.movable) s.min = s.max = s.k;
    else s.wish = clearSpot(frame, s) ?? s.k;
  }
  const first = (pass.pitches[0] as number) * frame.u;
  const fixed = runs.filter((s) => !s.movable);
  let moved = 0;
  for (const channel of components(
    pass,
    runs.filter((s) => s.movable),
  )) {
    const [lo, hi] = [Math.min(...channel.map((s) => s.min)) - first, Math.max(...channel.map((s) => s.max)) + first];
    const walls = fixed.filter((f) => f.k >= lo && f.k <= hi && channel.some((s) => conflict(pass, s, f)));
    const order = orderRuns(pass, [...channel, ...walls]);
    const clash = (a: number, b: number) =>
      ((order[a] as Run).movable || (order[b] as Run).movable) && conflict(pass, order[a] as Run, order[b] as Run);
    const pitches = pass.pitches.map((pitch) => pitch * frame.u);
    // a run that stands where it crosses the end of another route near a box must leave: its clear spot is a hard bound
    const bound = (s: Run) => ({ k: s.wish, min: s.wish > s.k ? s.wish : s.min, max: s.wish < s.k ? s.wish : s.max });
    const free = order.map((s) => ({ k: s.wish, min: s.min, max: s.max }));
    const placed =
      widest(order.map(bound), clash, pitches) ??
      widest(free, clash, pitches) ??
      loosest(free, clash, first, frame.lat);
    for (const s of channel) {
      const k = placed[order.indexOf(s)] as number;
      if (Math.abs(k - s.k) > 0.01 && canSlide(frame, s, k)) {
        const pts = frame.pieces[s.piece] as Mut[];
        (pts[s.i] as Mut)[s.ax] = k;
        (pts[s.i + 1] as Mut)[s.ax] = k;
        moved++;
      }
    }
  }
  return moved;
}

/**
 * New points for every piece, interior runs on their own tracks. First and last runs never move, so ports and stubs
 * stay where the ports put them; the order of `pieces` is kept.
 */
export function assignChannels(input: readonly ChannelPiece[], options: ChannelOptions): Pt[][] {
  const { u, stub, rects } = options;
  const pieces: Mut[][] = input.map((piece) => piece.pts.map((p): Mut => [p[0], p[1]]));
  const frame: Frame = {
    u,
    stub,
    first: 16 * u,
    corner: 8 * u,
    margin: 8 * u * 0.95,
    reach: Math.max(160 * u, 450),
    lat: Math.max(1, u * 0.8),
    rects,
    pieces,
    stubs: barsOf(pieces),
  };
  const pass: Pass = { frame, ids: input.map((p) => p.id), pitches: PITCHES, ext: 8 * u + 3 * u };
  tidy(frame, pass.ids);
  for (let round = 0; round < 4; round++) {
    if (slide(pass, true) + slide(pass, false) + tidy(frame, pass.ids) === 0) break;
  }
  return pieces.map((pts) =>
    simplify(pts.map((p): Pt => [Math.round(p[0] * 100) / 100, Math.round(p[1] * 100) / 100])),
  );
}
