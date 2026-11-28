// C3 Shaft enters the head: last straight run of the final piece (head included, tip to the last curve) >= 22u, head length
// 10u +- 0.5 px, shaft end = head base centre (0.5 px).
import inj from "./inject/c03.mjs";
import { unit, lastRun, dist } from "./lib/geom.mjs";
import { snapshot, orderPieces } from "./lib/read.mjs";

export async function measure(ctx) {
  const s = await snapshot(ctx, { edges: 1 }); const u = unit(s.band.hook); const px = 0.5 / s.scale;
  for (const e of s.edges) {
    const ps = orderPieces(e); const last = ps[ps.length - 1]; const h = e.heads[e.heads.length - 1];
    if (!last || !h || !h.b1) { ctx.fail("no-geometry", e.id, "no last piece or no closed head"); continue; }
    ctx.stat("arrows");
    const base = [(h.b1[0] + h.b2[0]) / 2, (h.b1[1] + h.b2[1]) / 2];
    const headLen = dist(h.tip, base);
    if (Math.abs(headLen - 10 * u) > px) ctx.fail("head-length", e.id, `head ${(headLen * s.scale).toFixed(2)} px on screen, want ${(10 * u * s.scale).toFixed(2)} (10u, u=${u.toFixed(3)})`);
    if (dist(last.end, base) > px) ctx.fail("shaft-vs-base", e.id, `shaft end ${(dist(last.end, base) * s.scale).toFixed(2)} px from the head base centre`);
    const run = lastRun(last.d);
    const total = run.len + headLen; // 22u = head 10u + corner 8u + 4u: the run is counted up to the tip
    if (!run.endsStraight) ctx.fail("last-not-straight", e.id, "path does not end with a straight run");
    else if (total < 22 * u - px) ctx.fail("last-run-short", e.id, `last straight run ${total.toFixed(1)} world (${(total * s.scale).toFixed(1)} px) < 22u = ${(22 * u).toFixed(1)}`);
  }
}

export default {
  id: "C3", title: "Shaft enters the head, last run >= 22u", stage: "30A", injector: inj, measure,
  async run(ctx) { await ctx.sweep(() => measure(ctx)); ctx.need("arrows", 1, "arrows"); },
};
