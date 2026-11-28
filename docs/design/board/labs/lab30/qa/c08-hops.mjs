// C8 Hops: every proper crossing of two different edges' skeletons (data-pts) has exactly one .edge-hop within 1 world, owned by
// one of the two edges, whose d carries a matching arc; hop width 12u*scale >= 6 px.
import inj from "./inject/c08.mjs";
import { crossing, dist, parseD, parsePts, unit } from "./lib/geom.mjs";
import { snapshot } from "./lib/read.mjs";

export function crossings(edges) {
  const segs = [];
  for (const e of edges) for (const b of e.bodies) {
    const p = parsePts(b.pts);
    for (let i = 0; i + 1 < p.length; i++) segs.push({ e: e.id, a: p[i], b: p[i + 1], x0: Math.min(p[i][0], p[i + 1][0]), x1: Math.max(p[i][0], p[i + 1][0]), y0: Math.min(p[i][1], p[i + 1][1]), y1: Math.max(p[i][1], p[i + 1][1]) });
  }
  const out = [];
  for (let i = 0; i < segs.length; i++) for (let j = i + 1; j < segs.length; j++) {
    const A = segs[i], B = segs[j]; if (A.e === B.e) continue;
    if (A.x1 < B.x0 || B.x1 < A.x0 || A.y1 < B.y0 || B.y1 < A.y0) continue;
    const c = crossing(A.a, A.b, B.a, B.b); if (c) out.push({ at: c, a: A.e, b: B.e });
  }
  return out;
}

export async function measure(ctx) {
  const s = await snapshot(ctx, { edges: 1 }); const u = unit(s.band.hook);
  const missingPts = s.edges.filter((e) => e.bodies.some((b) => !b.pts));
  for (const e of missingPts) ctx.fail("no-skeleton", e.id, "path.edge-body without data-pts");
  const hops = s.edges.flatMap((e) => e.hops.map((h) => ({ ...h, owner: e.id })));
  const byId = new Map(s.edges.map((e) => [e.id, e]));
  for (const c of crossings(s.edges)) {
    ctx.stat("crossings"); const who = `${c.a} x ${c.b} at (${c.at.map((v) => v.toFixed(0))})`;
    const near = hops.filter((h) => dist([h.x, h.y], c.at) <= 1);
    if (near.length !== 1) { ctx.fail(near.length ? "hop-count" : "no-hop", who, `${near.length} hop circles within 1 world (need exactly 1)`); continue; }
    const h = near[0];
    if (h.owner !== c.a && h.owner !== c.b) ctx.fail("hop-owner", who, `hop belongs to ${h.owner}`);
    if (h.r * 2 * s.scale < 6) ctx.fail("hop-small", who, `hop width ${(h.r * 2 * s.scale).toFixed(2)} px < 6 px`);
    const arc = (byId.get(h.owner)?.bodies || []).flatMap((b) => parseD(b.d)).filter((g) => g.cmd === "A").some((g) => dist([(g.from[0] + g.to[0]) / 2, (g.from[1] + g.to[1]) / 2], c.at) <= 1.5);
    if (!arc) ctx.fail("no-arc", who, `d of ${h.owner} has no A command centred on the crossing`);
  }
}

export default {
  id: "C8", title: "Hops at every crossing", stage: "30A", injector: inj, measure,
  async run(ctx) { await ctx.sweep(() => measure(ctx)); if (!ctx.stats.crossings) ctx.vacuous("the data has no crossing of two skeletons at any sweep step"); },
};
