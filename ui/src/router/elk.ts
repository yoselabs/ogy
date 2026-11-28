import type { ELK, ElkNode } from "elkjs/lib/elk-api";
import type { Pt, RouterBox, RouterEdge, RouterInput, RouterOutput, Side } from "../model/types";
import { pin, simplify, spread, withHops } from "./polyline";
import type { Router } from "./types";

// The ELK implementation of Router: layered, ORTHOGONAL, ports FIXED_POS with their side. ELK is a layout engine, and
// measured on the Borrow card it slides boxes vertically even in interactive mode, so its answer is used for what it is
// good at (the x of each vertical channel, spacing from the boxes) and rebuilt onto the given ports; a route that then
// runs through a box is replaced by a lane detour under the boxes. A box moved sideways is an error.

/** The slice of elkjs the router uses; the page gives it a worker-backed engine, tests give it the bundled one. */
export type ElkEngine = Pick<ELK, "layout">;

/** The distance between two vertical channels that would otherwise share a line. */
const CHANNEL_PITCH = 16;

const SIDE: Record<Side, string> = { N: "NORTH", E: "EAST", S: "SOUTH", W: "WEST" };

/** The gap between neighbouring columns of boxes (the same for all of them in a flow card). */
function layerGap(boxes: readonly RouterBox[]): number {
  const columns = boxes.map((box) => [box.x, box.x + box.w] as const).sort((a, b) => a[0] - b[0]);
  const gaps: number[] = [];
  let right = Number.NEGATIVE_INFINITY;
  for (const [left, end] of columns) {
    if (Number.isFinite(right) && left - right > 0) gaps.push(left - right);
    right = Math.max(right, end);
  }
  return gaps.length ? Math.min(...gaps) : 0;
}

function toElk(input: RouterInput): ElkNode {
  const gap = layerGap(input.boxes);
  return {
    id: "root",
    layoutOptions: {
      "elk.algorithm": "layered",
      "elk.direction": "RIGHT",
      "elk.edgeRouting": "ORTHOGONAL",
      "elk.layered.layering.strategy": "INTERACTIVE",
      "elk.layered.crossingMinimization.strategy": "INTERACTIVE",
      "elk.layered.nodePlacement.strategy": "INTERACTIVE",
      "elk.layered.spacing.nodeNodeBetweenLayers": String(gap),
      "elk.layered.spacing.edgeNodeBetweenLayers": String(input.stub),
      "elk.layered.spacing.edgeEdgeBetweenLayers": "16",
      "elk.spacing.nodeNode": "8",
      "elk.padding": "[top=0,left=0,bottom=0,right=0]",
    },
    children: input.boxes.map((box) => ({
      id: box.id,
      x: box.x,
      y: box.y,
      width: box.w,
      height: box.h,
      layoutOptions: { "elk.portConstraints": "FIXED_POS" },
      ports: box.ports.map((port) => ({
        id: port.id,
        x: port.x - box.x,
        y: port.y - box.y,
        width: 0,
        height: 0,
        layoutOptions: { "elk.port.side": SIDE[port.side] },
      })),
    })),
    edges: input.edges.map((edge: RouterEdge) => ({ id: edge.id, sources: [edge.from], targets: [edge.to] })),
  };
}

/**
 * ELK keeps the columns where they are (the layer spacing is the real gap) but may slide a box vertically to straighten
 * its edges. The x of every vertical channel is therefore ELK's; the ends are pinned back onto the given ports, which
 * moves only the first and last horizontal run. A route that then runs through a box is a failure, not a result.
 */
function fromElk(input: RouterInput, laid: ElkNode): RouterOutput {
  const moved = new Map<string, { dx: number; dy: number }>();
  for (const box of input.boxes) {
    const node = laid.children?.find((child) => child.id === box.id);
    if (!node) throw new Error(`router: ELK dropped box ${box.id}`);
    moved.set(box.id, { dx: (node.x ?? 0) - box.x, dy: (node.y ?? 0) - box.y });
  }
  const dx = moved.values().next().value?.dx ?? 0;
  for (const [id, shift] of moved) {
    if (Math.abs(shift.dx - dx) > 0.5) throw new Error(`router: ELK moved box ${id} sideways by ${shift.dx - dx}`);
  }
  // ELK puts the top of what it laid out at its own origin: the shift every box shares (the median) is not a slide
  const dys = [...moved.values()].map((shift) => shift.dy).sort((a, b) => a - b);
  const dy = dys[Math.floor(dys.length / 2)] ?? 0;
  const port = new Map(input.boxes.flatMap((box) => box.ports.map((p) => [p.id, p] as const)));
  const routes = input.edges.map((edge) => {
    const section = laid.edges?.find((item) => item.id === edge.id)?.sections?.[0];
    const from = port.get(edge.from);
    const to = port.get(edge.to);
    if (!section || !from || !to) throw new Error(`router: ELK gave no route for ${edge.id}`);
    const raw: Pt[] = [section.startPoint, ...(section.bendPoints ?? []), section.endPoint].map(
      (p): Pt => [p.x - dx, p.y - dy],
    );
    return { id: edge.id, pts: pin(simplify(raw), [from.x, from.y], [to.x, to.y]) };
  });
  return { routes: withHops(spread(detour(input, routes), CHANNEL_PITCH)) };
}

function throughBox(input: RouterInput, pts: readonly Pt[]): boolean {
  return pts.slice(1).some((q, i) => {
    const p = pts[i] as Pt;
    return input.boxes.some((box) => {
      const x0 = Math.min(p[0], q[0]);
      const x1 = Math.max(p[0], q[0]);
      const y0 = Math.min(p[1], q[1]);
      const y1 = Math.max(p[1], q[1]);
      return x1 > box.x + 0.5 && x0 < box.x + box.w - 0.5 && y1 > box.y + 0.5 && y0 < box.y + box.h - 0.5;
    });
  });
}

/**
 * A route that runs through a box (ELK placed its long runs for its own box positions, not ours) keeps ELK's first and
 * last channel and runs its middle in a lane under the lowest box, inside the card's body.
 */
function detour(
  input: RouterInput,
  routes: readonly { id: string; pts: readonly Pt[] }[],
): { id: string; pts: readonly Pt[] }[] {
  const floor = Math.max(...input.boxes.map((box) => box.y + box.h));
  let lane = 0;
  return routes.map((route) => {
    if (!throughBox(input, route.pts)) return route;
    const first = route.pts[0] as Pt;
    const last = route.pts[route.pts.length - 1] as Pt;
    const x1 = route.pts.length > 3 ? (route.pts[1] as Pt)[0] : first[0] + input.stub;
    const x2 = route.pts.length > 3 ? (route.pts[route.pts.length - 2] as Pt)[0] : last[0] - input.stub;
    const y = floor + input.lane.first + input.lane.pitch * lane;
    lane += 1;
    if (y > input.bounds.y + input.bounds.h) throw new Error(`router: no room for the detour of ${route.id}`);
    const pts = simplify([first, [x1, first[1]], [x1, y], [x2, y], [x2, last[1]], last]);
    if (throughBox(input, pts)) throw new Error(`router: the detour of ${route.id} runs through a box`);
    return { id: route.id, pts };
  });
}

export function createElkRouter(engine: ElkEngine): Router {
  return {
    async route(input) {
      if (input.edges.length === 0) return { routes: [] };
      return fromElk(input, await engine.layout(toElk(input)));
    },
  };
}
