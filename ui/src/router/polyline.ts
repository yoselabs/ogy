import type { Hop, Pt, RoutedEdge } from "../model/types";

// Pure polyline helpers shared by every router: clean up a path, then find where two edges cross.

const same = (a: Pt, b: Pt): boolean => Math.abs(a[0] - b[0]) < 1e-6 && Math.abs(a[1] - b[1]) < 1e-6;

/** Drop repeated points and the middle point of three collinear ones. */
export function simplify(points: readonly Pt[]): Pt[] {
  const out: Pt[] = [];
  for (const p of points) if (!out.length || !same(out[out.length - 1] as Pt, p)) out.push(p);
  const kept: Pt[] = [];
  for (const p of out) {
    const a = kept[kept.length - 2];
    const b = kept[kept.length - 1];
    if (a && b && ((a[0] === b[0] && b[0] === p[0]) || (a[1] === b[1] && b[1] === p[1]))) kept.pop();
    kept.push(p);
  }
  return kept;
}

/**
 * Rebuild a path on the two given ports from the channels of another path: the x of each vertical run and the y of each
 * horizontal run between them are kept; the first and last horizontal runs are the ports' own. The result is orthogonal.
 */
export function pin(points: readonly Pt[], start: Pt, end: Pt): Pt[] {
  const xs: number[] = [];
  const levels: number[] = [];
  points.slice(1).forEach((q, i) => {
    const p = points[i] as Pt;
    if (p[0] === q[0] && p[1] !== q[1]) xs.push(p[0]);
    else if (p[1] === q[1] && i > 0 && i < points.length - 2) levels.push(p[1]);
  });
  if (xs.length === 0 && start[1] !== end[1]) xs.push((start[0] + end[0]) / 2);
  const out: Pt[] = [start];
  let y = start[1];
  xs.forEach((x, k) => {
    out.push([x, y]);
    y = k < xs.length - 1 ? (levels[k] ?? y) : end[1];
    out.push([x, y]);
  });
  out.push(end);
  return simplify(out);
}

function crossing(a: readonly [Pt, Pt], b: readonly [Pt, Pt]): Pt | null {
  const aHorizontal = a[0][1] === a[1][1];
  const bHorizontal = b[0][1] === b[1][1];
  if (aHorizontal === bHorizontal) return null;
  const [h, v] = aHorizontal ? [a, b] : [b, a];
  const x = v[0][0];
  const y = h[0][1];
  const inside = (value: number, p: number, q: number) =>
    value > Math.min(p, q) + 1e-6 && value < Math.max(p, q) - 1e-6;
  return inside(x, h[0][0], h[1][0]) && inside(y, v[0][1], v[1][1]) ? [x, y] : null;
}

/** A hop sits on the horizontal segment of one of the two crossing edges (the one that comes later in the list). */
export function withHops(routes: readonly Omit<RoutedEdge, "hops">[]): RoutedEdge[] {
  const hops = new Map<string, Hop[]>();
  routes.forEach((later, j) => {
    for (const earlier of routes.slice(0, j)) {
      later.pts.slice(1).forEach((q, s) => {
        const mine: [Pt, Pt] = [later.pts[s] as Pt, q];
        earlier.pts.slice(1).forEach((r, t) => {
          const at = crossing(mine, [earlier.pts[t] as Pt, r]);
          if (!at) return;
          // The hop belongs to the horizontal one: the later edge when its segment is, else the earlier.
          const onLater = mine[0][1] === mine[1][1];
          const owner = onLater ? later.id : earlier.id;
          const other = onLater ? earlier.id : later.id;
          hops.set(owner, [...(hops.get(owner) ?? []), { seg: onLater ? s : t, at, over: other }]);
        });
      });
    }
  });
  return routes.map((route) => ({
    ...route,
    hops: (hops.get(route.id) ?? []).sort((a, b) => a.seg - b.seg || a.at[0] - b.at[0]),
  }));
}

interface Vertical {
  readonly x: number;
  readonly y0: number;
  readonly y1: number;
}

/**
 * Two routes must not share a vertical channel: a later route whose vertical run lies within `pitch` of an earlier one's
 * and overlaps it in y moves right by `pitch` until it is clear. Ends (the ports' own runs) never move.
 */
export function spread<T extends { readonly pts: readonly Pt[] }>(routes: readonly T[], pitch: number): T[] {
  const placed: Vertical[] = [];
  return routes.map((route) => {
    const pts = route.pts.map((p) => [p[0], p[1]] as [number, number]);
    for (let i = 1; i < pts.length - 2; i++) {
      const a = pts[i] as [number, number];
      const b = pts[i + 1] as [number, number];
      if (a[0] !== b[0]) continue;
      const [y0, y1] = [Math.min(a[1], b[1]), Math.max(a[1], b[1])];
      let x = a[0];
      for (let guard = 0; guard < 32; guard++) {
        const clash = placed.some((v) => Math.abs(v.x - x) < pitch - 1e-6 && v.y0 < y1 - 0.5 && v.y1 > y0 + 0.5);
        if (!clash) break;
        x += pitch;
      }
      a[0] = x;
      b[0] = x;
      placed.push({ x, y0, y1 });
    }
    return { ...route, pts };
  });
}
