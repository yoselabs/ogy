// C1 Arrow ends on its port: head tip and path start sit on the DRAWN border of the part the port names (1 px; join 0.5 px).
import inj from "./inject/c01.mjs";
import { sideCheck } from "./lib/geom.mjs";
import { snapshot, borderOf, orderPieces, tables } from "./lib/read.mjs";

export async function measure(ctx) {
  const s = await snapshot(ctx, { edges: 1, rects: 1 }); const px = 1 / s.scale;
  const pxTol = 1, joinTol = 0.5;
  for (const e of s.edges) {
    ctx.stat("edges");
    const ps = orderPieces(e);
    if (!ps.length || !e.heads.length) { ctx.fail("no-geometry", e.id, "edge has no body piece or no head"); continue; }
    const ends = { from: ps[0].start, to: e.heads[e.heads.length - 1].tip };
    for (const end of ["from", "to"]) {
      const port = e.ports.find((p) => p.end === end);
      if (!port) { ctx.fail("no-port", e.id, `no circle.port[data-end=${end}]`); continue; }
      const b = borderOf(s, port.node, port.part, port.port);
      if (!b) { ctx.fail("no-part-rect", e.id, `${end}: no drawn rect for ${port.node} / ${port.part}`); continue; }
      const side = b.row && !["E", "W"].includes(port.port) ? null : sideCheck(ends[end], port.port === "E" || port.port === "W" ? { ...b.border, y: b.extent.y, h: b.extent.h } : b.border, port.port);
      if (!side) { ctx.fail("row-side", e.id, `${end}: row port on side ${port.port}; rows have only W and E`); continue; }
      ctx.stat("ends");
      if (side.off * s.scale > pxTol) ctx.fail("off-border", e.id, `${end} ${end === "to" ? "tip" : "start"} ${(side.off * s.scale).toFixed(2)} px from the drawn ${port.port} border of ${port.node} / ${port.part}`);
      else if (!side.within) ctx.fail("off-extent", e.id, `${end} point is outside the extent of the ${port.port} side of ${port.node} / ${port.part}`);
    }
    if (ps.length > 1) {
      const j = Math.hypot(ps[0].end[0] - ps[1].start[0], ps[0].end[1] - ps[1].start[1]) * s.scale;
      ctx.stat("joins");
      if (j > joinTol) ctx.fail("join-gap", e.id, `outer end and inner start ${j.toFixed(2)} px apart`);
      const jp = e.ports.find((p) => p.end === "join"); const jr = jp && s.rect.get(`${jp.node}|card`);
      if (!jp || !jr) ctx.fail("no-join-port", e.id, "two pieces but no circle.port[data-end=join] on a drawn card outline");
      else { const sc = sideCheck(ps[0].end, jr, jp.port); if (sc.off * s.scale > joinTol || !sc.within) ctx.fail("join-off-border", e.id, `join ${(sc.off * s.scale).toFixed(2)} px from the ${jp.port} border of ${jp.node}`); }
    }
  }
  // drawn outlines against the table (nodes() rect x,y + geom w,h): catches a card drawn short or moved while arrows keep their anchors
  const t = await tables(ctx, s.band.hook);
  for (const o of s.outlines) {
    const n = t.nodes.get(o.node), g = t.geom?.[o.node]; if (!n || !g) { ctx.fail("not-in-table", o.node, "outline without a nodes()/geom() entry"); continue; }
    ctx.stat("outlines");
    const want = { x: n.rect.x, y: n.rect.y, w: g.w, h: g.h };
    for (const k of ["x", "y", "w", "h"]) if (Math.abs(o.rect[k] - want[k]) * s.scale > pxTol) { ctx.fail("outline-vs-table", o.node, `drawn ${k}=${o.rect[k].toFixed(1)}, table ${want[k]}`); break; }
  }
}

export default {
  id: "C1", title: "Arrow ends on its port (drawn border, 1 px)", stage: "30A", injector: inj,
  measure,
  async run(ctx) { await ctx.sweep(() => measure(ctx)); ctx.need("ends", 2, "edge ends"); ctx.need("outlines", 1, "outlines"); },
};
