import type { Hop, Pt } from "../model/types";

// SVG path text for one route: rounded corners, hop arcs, and a separate closed arrowhead. Sizes come from the band unit
// `u` (CONTRACT section 2): head 10u long and 4.5u half-wide, corner radius 8u, hop radius 6u. Pure: it only formats.

export interface Shape {
  readonly shaft: string;
  readonly head: string;
  readonly tip: Pt;
  readonly base: Pt;
  readonly hopRadius: number;
}

const n = (value: number): string => String(Math.round(value * 100) / 100);
const unit = (a: Pt, b: Pt): Pt => {
  const len = Math.hypot(b[0] - a[0], b[1] - a[1]) || 1;
  return [(b[0] - a[0]) / len, (b[1] - a[1]) / len];
};
const along = (p: Pt, dir: Pt, by: number): Pt => [p[0] + dir[0] * by, p[1] + dir[1] * by];
const at = (p: Pt): string => `${n(p[0])} ${n(p[1])}`;

/** The hops of one run, horizontal or vertical: run to the foot before the crossing, arc over it, go on. */
function hopArcs(from: Pt, to: Pt, hops: readonly Hop[], radius: number): string {
  const horizontal = from[1] === to[1];
  const axis = horizontal ? 0 : 1;
  const dir = Math.sign(to[axis] - from[axis]);
  return [...hops]
    .sort((a, b) => dir * (a.at[axis] - b.at[axis]))
    .map((hop) => {
      const r = hop.r ?? radius;
      const foot = (by: number): Pt => (horizontal ? [hop.at[0] + by, hop.at[1]] : [hop.at[0], hop.at[1] + by]);
      return ` L ${at(foot(-dir * r))} A ${n(r)} ${n(r)} 0 0 ${dir > 0 ? 1 : 0} ${at(foot(dir * r))}`;
    })
    .join("");
}

export function shapeOf(pts: readonly Pt[], hops: readonly Hop[], u: number, withHead = true): Shape {
  const radius = 8 * u;
  const headLen = withHead ? 10 * u : 0;
  const halfW = 4.5 * u;
  const hopRadius = 6 * u;
  const tip = pts[pts.length - 1] as Pt;
  const prev = pts[pts.length - 2] as Pt;
  const dir = unit(prev, tip);
  const base = along(tip, dir, -headLen);
  const body: Pt[] = [...pts.slice(0, -1), base];
  let shaft = `M ${at(body[0] as Pt)}`;
  for (let i = 1; i < body.length; i++) {
    const a = body[i - 1] as Pt;
    const b = body[i] as Pt;
    const arcs = hopArcs(
      a,
      b,
      hops.filter((hop) => hop.seg === i - 1),
      hopRadius,
    );
    const next = body[i + 1];
    if (!next) {
      shaft += `${arcs} L ${at(b)}`;
      break;
    }
    const cut = Math.min(
      radius,
      Math.hypot(b[0] - a[0], b[1] - a[1]) / 2,
      Math.hypot(next[0] - b[0], next[1] - b[1]) / 2,
    );
    shaft += `${arcs} L ${at(along(b, unit(a, b), -cut))} Q ${at(b)} ${at(along(b, unit(b, next), cut))}`;
  }
  const side: Pt = [-dir[1], dir[0]];
  const wing1 = along(base, side, halfW);
  const wing2 = along(base, side, -halfW);
  return { shaft, head: withHead ? `M ${at(tip)} L ${at(wing1)} L ${at(wing2)} Z` : "", tip, base, hopRadius };
}
