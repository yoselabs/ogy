import type { Pt, Rect, RouterInput, RouterPort, Side } from "../model/types";

// The grid of the grid Router: the box edges (inflated by a margin), the port stubs and a few lines inside every wide gap, with
// the boxes and the stubs closed as walls. Pure data and its construction; the search over it is `grid.ts`.

export const DIRS: readonly Pt[] = [
  [1, 0],
  [0, 1],
  [-1, 0],
  [0, -1],
];
export const OUT: Record<Side, number> = { E: 0, S: 1, W: 2, N: 3 };
const EPS = 0.5;

interface Wall {
  readonly x0: number;
  readonly y0: number;
  readonly x1: number;
  readonly y1: number;
}

export interface Grid {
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

export const above = (a: readonly number[], v: number): number => {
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

export function stubEnd(port: RouterPort, stub: number): Pt {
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

export function makeGrid(
  input: RouterInput,
  margin: number,
  pitch: number,
): { grid: Grid; ports: Map<string, RouterPort> } {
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

export const nearest = (a: readonly number[], v: number): number => {
  const k = above(a, v);
  const lo = Math.max(0, k - 1);
  const hi = Math.min(a.length - 1, k);
  return Math.abs((a[lo] as number) - v) <= Math.abs((a[hi] as number) - v) ? lo : hi;
};
