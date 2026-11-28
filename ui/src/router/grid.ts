import type { Pt, Rect, RouterBox, RouterInput, RouterOutput, RouterPort, Side } from "../model/types";
import { simplify, withHops } from "./polyline";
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

class Heap {
  private readonly f: number[] = [];
  private readonly s: number[] = [];
  get size(): number {
    return this.f.length;
  }
  push(f: number, s: number): void {
    let k = this.f.length;
    this.f.push(f);
    this.s.push(s);
    while (k > 0) {
      const p = (k - 1) >> 1;
      if ((this.f[p] as number) <= f) break;
      this.swap(k, p);
      k = p;
    }
  }
  pop(): [number, number] {
    const top: [number, number] = [this.f[0] as number, this.s[0] as number];
    const lastF = this.f.pop() as number;
    const lastS = this.s.pop() as number;
    if (this.f.length > 0) {
      this.f[0] = lastF;
      this.s[0] = lastS;
      let k = 0;
      for (;;) {
        const a = 2 * k + 1;
        let c = k;
        if (a < this.f.length && (this.f[a] as number) < (this.f[c] as number)) c = a;
        if (a + 1 < this.f.length && (this.f[a + 1] as number) < (this.f[c] as number)) c = a + 1;
        if (c === k) break;
        this.swap(c, k);
        k = c;
      }
    }
    return top;
  }
  private swap(a: number, b: number): void {
    [this.f[a], this.f[b]] = [this.f[b] as number, this.f[a] as number];
    [this.s[a], this.s[b]] = [this.s[b] as number, this.s[a] as number];
  }
}

interface Search {
  readonly cost: Float64Array;
  readonly prev: Int32Array;
  readonly seen: Int32Array;
  run: number;
}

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
): Pt[] | null {
  const { xs, ys } = grid;
  const nx = xs.length;
  const [i0, j0, d0] = from;
  const [i1, j1, d1] = to;
  st.run += 1;
  const heap = new Heap();
  const h = (i: number, j: number) =>
    Math.abs((xs[i] as number) - (xs[i1] as number)) + Math.abs((ys[j] as number) - (ys[j1] as number));
  const start = (j0 * nx + i0) * 4 + d0;
  st.seen[start] = st.run;
  st.cost[start] = 0;
  st.prev[start] = -1;
  heap.push(h(i0, j0), start);
  while (heap.size > 0) {
    const [f, s] = heap.pop();
    const dir = s & 3;
    const n = s >> 2;
    const i = n % nx;
    const j = (n - i) / nx;
    const g = st.cost[s] as number;
    if (f - h(i, j) > g + 1e-6) continue;
    if (i === i1 && j === j1 && dir !== d1) return corners(grid, st, s);
    for (let nextDir = 0; nextDir < 4; nextDir++) {
      if (nextDir === ((dir + 2) & 3)) continue;
      const ni = i + (DIRS[nextDir] as Pt)[0];
      const nj = j + (DIRS[nextDir] as Pt)[1];
      if (ni < 0 || nj < 0 || ni >= nx || nj >= ys.length) continue;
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
      const ns = nn * 4 + nextDir;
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

function corners(grid: Grid, st: Search, goal: number): Pt[] {
  const { xs, ys } = grid;
  const nx = xs.length;
  const states: number[] = [];
  for (let s = goal; s >= 0; s = st.prev[s] as number) states.push(s);
  states.reverse();
  const pts: Pt[] = [];
  states.forEach((s, k) => {
    const n = s >> 2;
    const i = n % nx;
    const j = (n - i) / nx;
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

export interface GridStats {
  routes: number;
  fallbacks: number;
  /** Edges no path was found for (drawn as a straight fallback): `<edge>` ids, for the page to report. */
  failed: string[];
}

export function createGridRouter(stats?: GridStats): Router {
  return {
    async route(input) {
      if (input.edges.length === 0) return { routes: [] };
      const u = input.stub / 24;
      const margin = Math.max(4, 10 * u);
      const { grid, ports } = makeGrid(input, margin, Math.max(20, 6 * u));
      const st: Search = {
        cost: new Float64Array(grid.xs.length * grid.ys.length * 4),
        prev: new Int32Array(grid.xs.length * grid.ys.length * 4),
        seen: new Int32Array(grid.xs.length * grid.ys.length * 4),
        run: 0,
      };
      const length = (e: { from: string; to: string }) => {
        const a = ports.get(e.from) as RouterPort;
        const b = ports.get(e.to) as RouterPort;
        return Math.abs(a.x - b.x) + Math.abs(a.y - b.y);
      };
      const order = [...input.edges].sort((p, q) => length(p) - length(q));
      const found = new Map<string, readonly Pt[]>();
      for (const edge of order) {
        const a = ports.get(edge.from) as RouterPort;
        const b = ports.get(edge.to) as RouterPort;
        let pts: Pt[] | null = null;
        if (facingStraight(a, b, input.boxes, input.stub))
          pts = [
            [a.x, a.y],
            [b.x, b.y],
          ];
        else {
          const s = stubEnd(a, input.stub);
          const t = stubEnd(b, input.stub);
          const from = [nearest(grid.xs, s[0]), nearest(grid.ys, s[1]), OUT[a.side]] as const;
          const to = [nearest(grid.xs, t[0]), nearest(grid.ys, t[1]), OUT[b.side]] as const;
          const path = search(grid, st, from, to, false, u) ?? search(grid, st, from, to, true, u);
          if (path && path.length > 0) {
            path[0] = s;
            path[path.length - 1] = t;
            pts = simplify(orthogonal([[a.x, a.y], ...path, [b.x, b.y]]));
          }
        }
        if (!pts) {
          pts = fallback(a, b, input.stub);
          if (stats) {
            stats.fallbacks += 1;
            stats.failed.push(edge.id);
          }
        }
        if (stats) stats.routes += 1;
        commit(grid, pts);
        found.set(edge.id, pts);
      }
      const routes = input.edges.map((edge) => ({ id: edge.id, pts: found.get(edge.id) as readonly Pt[] }));
      return { routes: withHops(routes) } satisfies RouterOutput;
    },
  };
}
