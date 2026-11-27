// C2 Arrow ends on the right part: the .port names the (node, part) the harness resolves itself from the TRUE end by the
// fallback chain on geom(band); the tip lies inside the drawn row's span; every drawn part rectangle equals the table.
import inj from "./inject/c02.mjs";
import { isRow } from "./lib/read.mjs";
import { snapshot, borderOf, resolveEnd, orderPieces, tables } from "./lib/read.mjs";

export async function measure(ctx) {
  const s = await snapshot(ctx, { edges: 1, rects: 1 }); const tol = 1 / s.scale;
  const t = await tables(ctx, s.band.hook);
  for (const e of s.edges) {
    const ps = orderPieces(e);
    for (const end of ["from", "to"]) {
      const node = end === "from" ? e.fromNode : e.toNode, trueAddr = end === "from" ? e.from : e.to;
      const want = resolveEnd(t.geom, node, trueAddr);
      const port = e.ports.find((p) => p.end === end);
      if (!want) { ctx.fail("no-geom", e.id, `${end}: geom(band) has no entry for ${node}`); continue; }
      if (!port) { ctx.fail("no-port", e.id, `${end}: no port`); continue; }
      ctx.stat("ends");
      if (port.node !== want.node || port.part !== want.part) { ctx.fail("wrong-part", e.id, `${end}: port says ${port.node} / ${port.part}, fallback chain on the table gives ${want.node} / ${want.part} (true end ${trueAddr})`); continue; }
      if (isRow(want.part)) {
        const pt = end === "from" ? ps[0].start : e.heads[e.heads.length - 1]?.tip; const b = borderOf(s, want.node, want.part, port.port);
        ctx.stat("row-ends");
        if (!b || !pt) { ctx.fail("no-row-rect", e.id, `${end}: no drawn row rect for ${want.part}`); continue; }
        if (pt[1] < b.extent.y - tol || pt[1] > b.extent.y + b.extent.h + tol) ctx.fail("tip-outside-row", e.id, `${end} y=${pt[1].toFixed(1)} outside the drawn row span ${b.extent.y.toFixed(1)}..${(b.extent.y + b.extent.h).toFixed(1)} (${want.part})`);
      }
    }
  }
  for (const p of s.partRects) {
    const n = t.nodes.get(p.node), g = t.geom?.[p.node]?.parts?.[p.part];
    if (!n || !g) { ctx.fail("part-not-in-table", `${p.node} / ${p.part}`, "drawn part rectangle with no geom entry"); continue; }
    ctx.stat("part-rects");
    const want = { x: n.rect.x + g.x, y: n.rect.y + g.y, w: g.w, h: g.h };
    for (const k of ["x", "y", "w", "h"]) if (Math.abs(p.rect[k] - want[k]) * s.scale > 1) { ctx.fail("part-vs-table", `${p.node} / ${p.part}`, `drawn ${k}=${p.rect[k].toFixed(1)}, table ${want[k].toFixed(1)}`); break; }
  }
}

export default {
  id: "C2", title: "Arrow ends on the right part (table resolution, rows)", stage: "30A", injector: inj,
  measure,
  async run(ctx) {
    await ctx.sweep(() => measure(ctx));
    // Borrow rows: stand on the Borrow frame at the three scales the contract names
    for (const s of [0.8, 1.0, 1.27]) { await ctx.setScale(s); ctx.where.phase = "rows"; await measure(ctx); }
    ctx.need("ends", 2, "edge ends"); ctx.need("row-ends", 1, "row-targeted ends (flow band, a row end like Borrow record/case/otherwise)"); ctx.need("part-rects", 1, "part rectangles");
  },
};
