import type { Hop, Pt, Rect, RouterBox, RouterInput, RouterOutput, RouterPort, Side } from "../model/types";
import { assignChannels } from "./channels";
import { Heap } from "./heap";
import { findHops } from "./hops";
import { simplify } from "./polyline";
import type { Router } from "./types";

// The grid Router: orthogonal A* on a grid made of the box edges (inflated by a margin), the port stubs and a few lines
// inside every wide gap. Boxes are walls; every port has a straight stub of `input.stub` that no other route may cross, so
// no hop ever sits in a first or last piece; a segment another route used is closed to later routes (the route that cannot
// find a way otherwise may share it). Routes are found shortest first. It reads only boxes, ports and edges (src/model).

const DIRS: readonly Pt[] = [
  [1, 0],
  [0, 1],
  [-1, 0],
  [0, -1],
];
const OUT: Record<Side, number> = { E: 0, S: 1, W: 2, N: 3 };
const EPS = 0.5;

interface Wall {
  readonly x0: number;
  readonly y0: number;
  readonly x1: number;
  readonly y1: number;
}

interface Grid {
  readonly xs: readonly number[];
  readonly ys: readonly number[];
  readonly nodeWall: Uint8Array;
  readonly wallH: Uint8Array;
  readonly wallV: Uint8Array;
  readonly useH: Uint8Array;
  readonly useV: Uint8Array;
}

function lines(values: readonly number[], lo: number, hi: number, pitch: number): number[] {
  const sorted = [...new Set(values.map((v) => Math.round(Math.max(lo, Math.min(hi, v)) * 100) / 100))].sort(
    (a, b) => a - b,
  );
  const kept: number[] = [];
  for (const v of sorted) if (kept.length === 0 || v - (kept[kept.length - 1] as number) > EPS) kept.push(v);
  const out: number[] = [];
  kept.forEach((v, i) => {
    out.push(v);
    const next = kept[i + 1];
    if (next === undefined) return;
    const count = Math.min(6, Math.floor((next - v) / pitch));
    for (let t = 1; t < count; t++) out.push(v + ((next - v) * t) / count);
  });
  return out;
}

const above = (a: readonly number[], v: number): number => {
  let lo = 0;
  let hi = a.length;
  while (lo < hi) {
    const mid = (lo + hi) >> 1;
    if ((a[mid] as number) <= v) lo = mid + 1;
    else hi = mid;
  }
  return lo;
};

/** Close every node and segment strictly inside the wall. */
function block(grid: Grid, wall: Wall): void {
  const { xs, ys } = grid;
  const nx = xs.length;
  const iLo = above(xs, wall.x0);
  const iHi = above(xs, wall.x1 - 1e-9) - 1;
  const jLo = above(ys, wall.y0);
  const jHi = above(ys, wall.y1 - 1e-9) - 1;
  for (let j = jLo; j <= jHi; j++) {
    for (let i = iLo; i <= iHi; i++) grid.nodeWall[j * nx + i] = 1;
    for (let i = Math.max(0, iLo - 1); i <= Math.min(nx - 2, iHi); i++) grid.wallH[j * nx + i] = 1;
  }
  for (let i = iLo; i <= iHi; i++) {
    for (let j = Math.max(0, jLo - 1); j <= Math.min(ys.length - 2, jHi); j++) grid.wallV[j * nx + i] = 1;
  }
}

const inflate = (box: Rect, m: number): Wall => ({
  x0: box.x - m + EPS,
  y0: box.y - m + EPS,
  x1: box.x + box.w + m - EPS,
  y1: box.y + box.h + m - EPS,
});

function stubEnd(port: RouterPort, stub: number): Pt {
  const d = DIRS[OUT[port.side]] as Pt;
  return [port.x + d[0] * stub, port.y + d[1] * stub];
}

/** The stub of a port as a thin wall; its free end (where a route turns) stays open. */
function stubWall(port: RouterPort, stub: number, half: number): Wall {
  const [ex, ey] = stubEnd(port, stub);
  const vertical = port.side === "N" || port.side === "S";
  const back = 0.7;
  if (vertical) {
    const [y0, y1] = ey > port.y ? [port.y, ey - back] : [ey + back, port.y];
    return { x0: port.x - half, x1: port.x + half, y0, y1 };
  }
  const [x0, x1] = ex > port.x ? [port.x, ex - back] : [ex + back, port.x];
  return { x0, x1, y0: port.y - half, y1: port.y + half };
}

function makeGrid(input: RouterInput, margin: number, pitch: number): { grid: Grid; ports: Map<string, RouterPort> } {
  const ports = new Map<string, RouterPort>();
  for (const box of input.boxes) for (const port of box.ports) ports.set(port.id, port);
  const ends = [...ports.values()].map((port) => stubEnd(port, input.stub));
  const b = input.bounds;
  const walls = input.boxes.map((box) => inflate(box, margin));
  const xs = lines(
    [...walls.flatMap((w) => [w.x0 - EPS, w.x1 + EPS]), b.x, b.x + b.w, ...ends.map((e) => e[0])],
    b.x,
    b.x + b.w,
    pitch,
  );
  const ys = lines(
    [...walls.flatMap((w) => [w.y0 - EPS, w.y1 + EPS]), b.y, b.y + b.h, ...ends.map((e) => e[1])],
    b.y,
    b.y + b.h,
    pitch,
  );
  const size = xs.length * ys.length;
  const grid: Grid = {
    xs,
    ys,
    nodeWall: new Uint8Array(size),
    wallH: new Uint8Array(size),
    wallV: new Uint8Array(size),
    useH: new Uint8Array(size),
    useV: new Uint8Array(size),
  };
  for (const wall of walls) block(grid, wall);
  const half = Math.min(10, Math.max(1, input.stub / 8));
  for (const port of ports.values()) block(grid, stubWall(port, input.stub, half));
  return { grid, ports };
}

const nearest = (a: readonly number[], v: number): number => {
  const k = above(a, v);
  const lo = Math.max(0, k - 1);
  const hi = Math.min(a.length - 1, k);
  return Math.abs((a[lo] as number) - v) <= Math.abs((a[hi] as number) - v) ? lo : hi;
};

/** The search's working arrays, grown to the largest window asked for and reused (a stamp in `seen` stands for "cleared"). */
interface Search {
  cost: Float64Array;
  prev: Int32Array;
  seen: Int32Array;
  run: number;
}

/** A rectangle of grid lines (indices, inclusive) the search stays in: a route between two near ports never wanders the whole board. */
interface Window {
  readonly i0: number;
  readonly i1: number;
  readonly j0: number;
  readonly j1: number;
}

function reserve(st: Search, states: number): void {
  if (st.cost.length >= states) return;
  st.cost = new Float64Array(states);
  st.prev = new Int32Array(states);
  st.seen = new Int32Array(states);
  st.run = 0;
}

/** One search gives up after this many states (a route that long is left to the fallback rather than holding the board). */
const MAX_POPS = 400_000;
/** The time a router call spends searching; the routes still open then (the longest, they come last) take the fallback. */
const BUDGET_MS = 4000;
const BEND = 30;
const CROSS = 60;

/** One A* from (i0, j0) leaving in direction d0 to (i1, j1) not leaving in d1; returns the corner points or null. */
function search(
  grid: Grid,
  st: Search,
  from: readonly [number, number, number],
  to: readonly [number, number, number],
  relax: boolean,
  u: number,
  win: Window,
  weight = 1,
): Pt[] | null {
  const { xs, ys } = grid;
  const nx = xs.length;
  const [i0, j0, d0] = from;
  const [i1, j1, d1] = to;
  const ww = win.i1 - win.i0 + 1;
  reserve(st, ww * (win.j1 - win.j0 + 1) * 4);
  st.run += 1;
  const heap = new Heap();
  const h = (i: number, j: number) =>
    weight * (Math.abs((xs[i] as number) - (xs[i1] as number)) + Math.abs((ys[j] as number) - (ys[j1] as number)));
  const start = ((j0 - win.j0) * ww + (i0 - win.i0)) * 4 + d0;
  st.seen[start] = st.run;
  st.cost[start] = 0;
  st.prev[start] = -1;
  heap.push(h(i0, j0), start);
  let pops = 0;
  while (heap.size > 0) {
    if (++pops > MAX_POPS) return null;
    const s = heap.pop();
    const f = heap.top;
    const dir = s & 3;
    const local = s >> 2;
    const li = local % ww;
    const i = win.i0 + li;
    const j = win.j0 + (local - li) / ww;
    const n = j * nx + i;
    const g = st.cost[s] as number;
    if (f - h(i, j) > g + 1e-6) continue;
    if (i === i1 && j === j1 && dir !== d1) return corners(grid, st, s, win);
    for (let nextDir = 0; nextDir < 4; nextDir++) {
      if (nextDir === ((dir + 2) & 3)) continue;
      const ni = i + (DIRS[nextDir] as Pt)[0];
      const nj = j + (DIRS[nextDir] as Pt)[1];
      if (ni < win.i0 || nj < win.j0 || ni > win.i1 || nj > win.j1) continue;
      const nn = nj * nx + ni;
      if (grid.nodeWall[nn] && !(ni === i1 && nj === j1)) continue;
      const horizontal = nextDir % 2 === 0;
      const seg = horizontal ? (nextDir === 0 ? n : nn) : nextDir === 1 ? n : nn;
      if ((horizontal ? grid.wallH : grid.wallV)[seg]) continue;
      const used = (horizontal ? grid.useH : grid.useV)[seg];
      if (used && !relax) continue;
      const len = Math.abs((xs[ni] as number) - (xs[i] as number)) + Math.abs((ys[nj] as number) - (ys[j] as number));
      const crossing = (horizontal ? grid.useV : grid.useH)[nn] ? CROSS * u : 0;
      const next = g + len + (nextDir !== dir ? BEND * u : 0) + crossing + (used ? len * 8 + 300 * u : 0);
      const ns = ((nj - win.j0) * ww + (ni - win.i0)) * 4 + nextDir;
      if (st.seen[ns] !== st.run || next < (st.cost[ns] as number)) {
        st.seen[ns] = st.run;
        st.cost[ns] = next;
        st.prev[ns] = s;
        heap.push(next + h(ni, nj), ns);
      }
    }
  }
  return null;
}

function corners(grid: Grid, st: Search, goal: number, win: Window): Pt[] {
  const { xs, ys } = grid;
  const ww = win.i1 - win.i0 + 1;
  const states: number[] = [];
  for (let s = goal; s >= 0; s = st.prev[s] as number) states.push(s);
  states.reverse();
  const pts: Pt[] = [];
  states.forEach((s, k) => {
    const local = s >> 2;
    const li = local % ww;
    const i = win.i0 + li;
    const j = win.j0 + (local - li) / ww;
    const turns = k > 0 && k < states.length - 1 && ((states[k + 1] as number) & 3) !== (s & 3);
    if (k === 0 || k === states.length - 1 || turns) pts.push([xs[i] as number, ys[j] as number]);
  });
  return pts;
}

/** Mark the segments of a found route as used (and the nodes it touches, for the crossing cost). */
function commit(grid: Grid, pts: readonly Pt[]): void {
  const nx = grid.xs.length;
  pts.slice(1).forEach((q, k) => {
    const p = pts[k] as Pt;
    if (p[1] === q[1]) {
      const j = nearest(grid.ys, p[1]);
      const [a, b] = [nearest(grid.xs, Math.min(p[0], q[0])), nearest(grid.xs, Math.max(p[0], q[0]))];
      for (let i = a; i < b; i++) grid.useH[j * nx + i] = 1;
    } else {
      const i = nearest(grid.xs, p[0]);
      const [a, b] = [nearest(grid.ys, Math.min(p[1], q[1])), nearest(grid.ys, Math.max(p[1], q[1]))];
      for (let j = a; j < b; j++) grid.useV[j * nx + i] = 1;
    }
  });
}

function facingStraight(a: RouterPort, b: RouterPort, boxes: readonly RouterBox[], stub: number): boolean {
  const horizontal = a.side === "E" || a.side === "W";
  const opposite =
    (horizontal &&
      ((a.side === "E" && b.side === "W" && b.x > a.x) || (a.side === "W" && b.side === "E" && b.x < a.x)) &&
      a.y === b.y) ||
    (!horizontal &&
      ((a.side === "S" && b.side === "N" && b.y > a.y) || (a.side === "N" && b.side === "S" && b.y < a.y)) &&
      a.x === b.x);
  if (!opposite || Math.abs(b.x - a.x) + Math.abs(b.y - a.y) < stub) return false;
  const [x0, x1] = [Math.min(a.x, b.x), Math.max(a.x, b.x)];
  const [y0, y1] = [Math.min(a.y, b.y), Math.max(a.y, b.y)];
  return !boxes.some(
    (box) =>
      x1 > box.x + 0.5 &&
      x0 < box.x + box.w - 0.5 &&
      y1 > box.y + 0.5 &&
      y0 < box.y + box.h - 0.5 &&
      box.ports.every((p) => p.id !== a.id && p.id !== b.id),
  );
}

/** Grid lines within half a unit of each other are one line: pull every run onto the axis it follows, the ends stay. */
function orthogonal(points: readonly Pt[]): Pt[] {
  const out = points.map((p): [number, number] => [p[0], p[1]]);
  for (let k = 1; k < out.length - 1; k++) {
    const [a, b] = [out[k - 1] as [number, number], out[k] as [number, number]];
    if (Math.abs(b[0] - a[0]) < 1) b[0] = a[0];
    else if (Math.abs(b[1] - a[1]) < 1) b[1] = a[1];
  }
  const last = out.length - 1;
  const [before, end] = [out[last - 1] as [number, number], out[last] as [number, number]];
  if (last > 1) {
    if (Math.abs(before[0] - end[0]) < 1) before[0] = end[0];
    else if (Math.abs(before[1] - end[1]) < 1) before[1] = end[1];
  }
  return out;
}

/** Last resort: an orthogonal path through the middle, ignoring boxes (the route is flagged by the caller). */
function fallback(a: RouterPort, b: RouterPort, stub: number): Pt[] {
  const p0: Pt = [a.x, a.y];
  const p1: Pt = [stubEnd(a, stub)[0], stubEnd(a, stub)[1]];
  const q1: Pt = stubEnd(b, stub);
  const q0: Pt = [b.x, b.y];
  return simplify([p0, p1, [p1[0], q1[1]], q1, q0]);
}

/** A window of more than this many lines is searched greedily (the heuristic counted three times): a long route is found, not proved shortest. */
const GREEDY_CELLS = 400_000;
/** A grid of fewer lines than this is searched whole (every route is the proven shortest); a larger one in windows. */
const WINDOW_CELLS = 150_000;
const cells = (win: Window): number => (win.i1 - win.i0 + 1) * (win.j1 - win.j0 + 1);
const weightOf = (win: Window): number => (cells(win) > GREEDY_CELLS ? 3 : 1);

/**
 * The way from one stub end to another: first inside a window around the two ends (the span and eight stubs of room), then
 * inside one three times the size, then on the whole grid; at each size first without and then with the segments other routes
 * used. A board of three hundred cards is a grid of thousands of lines: a search that never leaves its window stays local.
 */
function routeIn(
  grid: Grid,
  st: Search,
  from: readonly [number, number, number],
  to: readonly [number, number, number],
  u: number,
  whole: Window,
  stub: number,
): Pt[] | null {
  const { xs, ys } = grid;
  const span = Math.max(
    Math.abs((xs[from[0]] as number) - (xs[to[0]] as number)),
    Math.abs((ys[from[1]] as number) - (ys[to[1]] as number)),
  );
  const near = (a: readonly number[], lo: number, hi: number, room: number): [number, number] => [
    Math.max(0, above(a, lo - room) - 1),
    Math.min(a.length - 1, above(a, hi + room)),
  ];
  const windows: Window[] = (cells(whole) <= WINDOW_CELLS ? [] : [1, 3]).map((factor) => {
    const room = (span * 0.5 + 8 * stub) * factor;
    const [i0, i1] = near(
      xs,
      Math.min(xs[from[0]] as number, xs[to[0]] as number),
      Math.max(xs[from[0]] as number, xs[to[0]] as number),
      room,
    );
    const [j0, j1] = near(
      ys,
      Math.min(ys[from[1]] as number, ys[to[1]] as number),
      Math.max(ys[from[1]] as number, ys[to[1]] as number),
      room,
    );
    return { i0, i1, j0, j1 };
  });
  const stages: Window[] = [...windows, whole].filter(
    (win, k, all) => k === 0 || cells(win) > cells(all[k - 1] as Window),
  );
  // no segment of an earlier route first, window by window; only then the routes that must share one
  for (const relax of [false, true]) {
    for (const win of stages) {
      const path = search(grid, st, from, to, relax, u, win, weightOf(win));
      if (path) return path;
    }
  }
  return null;
}

export interface GridStats {
  routes: number;
  fallbacks: number;
  /** Edges no path was found for (drawn as a straight fallback): `<edge>` ids, for the page to report. */
  failed: string[];
}

export function createGridRouter(stats?: GridStats, budgetMs = BUDGET_MS): Router {
  return {
    async route(input) {
      if (input.edges.length === 0) return { routes: [] };
      const u = input.unit ?? input.stub / 24;
      const margin = Math.max(4, 10 * u);
      const { grid, ports } = makeGrid(input, margin, Math.max(20, 6 * u));
      const st: Search = { cost: new Float64Array(0), prev: new Int32Array(0), seen: new Int32Array(0), run: 0 };
      const whole: Window = { i0: 0, i1: grid.xs.length - 1, j0: 0, j1: grid.ys.length - 1 };
      const length = (e: { from: string; to: string }) => {
        const a = ports.get(e.from) as RouterPort;
        const b = ports.get(e.to) as RouterPort;
        return Math.abs(a.x - b.x) + Math.abs(a.y - b.y);
      };
      const order = [...input.edges].sort((p, q) => length(p) - length(q));
      const found = new Map<string, readonly Pt[]>();
      const fell = new Set<string>();
      const deadline = performance.now() + budgetMs;
      for (const edge of order) {
        const a = ports.get(edge.from) as RouterPort;
        const b = ports.get(edge.to) as RouterPort;
        let pts: Pt[] | null = null;
        if (performance.now() > deadline) pts = null;
        else if (facingStraight(a, b, input.boxes, input.stub))
          pts = [
            [a.x, a.y],
            [b.x, b.y],
          ];
        else {
          const s = stubEnd(a, input.stub);
          const t = stubEnd(b, input.stub);
          const from = [nearest(grid.xs, s[0]), nearest(grid.ys, s[1]), OUT[a.side]] as const;
          const to = [nearest(grid.xs, t[0]), nearest(grid.ys, t[1]), OUT[b.side]] as const;
          const path = routeIn(grid, st, from, to, u, whole, input.stub);
          if (path && path.length > 0) {
            path[0] = s;
            path[path.length - 1] = t;
            pts = simplify(orthogonal([[a.x, a.y], ...path, [b.x, b.y]]));
          }
        }
        if (!pts) {
          pts = fallback(a, b, input.stub);
          fell.add(edge.id);
          if (stats) {
            stats.fallbacks += 1;
            stats.failed.push(edge.id);
          }
        }
        if (stats) stats.routes += 1;
        commit(grid, pts);
        found.set(edge.id, pts);
      }
      const ids = input.edges.map((edge) => edge.id);

      const steady = ids.filter((id) => !fell.has(id));
      const tracks = assignChannels(
        steady.map((id) => ({ id, pts: found.get(id) as readonly Pt[] })),
        { u, stub: input.stub, rects: input.boxes },
      );
      for (const [i, id] of steady.entries()) found.set(id, tracks[i] as Pt[]);
      const { hops } = findHops(
        ids.map((id) => ({ edge: id, pts: found.get(id) as readonly Pt[] })),
        u,
      );
      const routes = ids.map((id, i) => ({ id, pts: found.get(id) as readonly Pt[], hops: hops[i] as Hop[] }));
      return { routes } satisfies RouterOutput;
    },
  };
}
