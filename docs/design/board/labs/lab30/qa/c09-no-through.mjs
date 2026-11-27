// C9 No arrow through text or cards: the DRAWN path (getPointAtLength every 2 world) and the skeleton (data-pts) are sampled
// against every .outline, part rectangle and .txt bbox, except the edge's own node, own target part (and its ancestors) and
// its own border (2 inward). Frame headers are protected through their text, not through the head rectangle.
import inj from "./inject/c09.mjs";
import { Grid } from "./lib/grid.mjs";
import { inside, parsePts, sideCheck } from "./lib/geom.mjs";
import { parentOf, snapshot } from "./lib/read.mjs";

const chain = (part) => { const o = new Set(); while (part && part !== "card") { o.add(part); part = parentOf(part); } o.add("card"); return o; };

export async function measure(ctx) {
  const s = await snapshot(ctx, { edges: 1, rects: 1, texts: 1 });
  const samples = await ctx.qa("sample(2)");
  const gO = new Grid(), gP = new Grid(), gT = new Grid();
  for (const o of s.outlines) if (!o.inArea) gO.add(o.rect, o.node);
  for (const p of s.partRects) if (p.part !== "head") gP.add(p.rect, p);
  for (const t of s.texts) if (t.bbox && t.op >= 0.5) gT.add(t.bbox, t);
  const E = new Map(s.edges.map((e) => [e.id, e]));
  const skel = s.edges.flatMap((e) => e.bodies.map((b) => ({ edge: e.id, piece: b.piece, pts: densify(parsePts(b.pts)) })));
  for (const src of [{ k: "drawn", list: samples }, { k: "skeleton", list: skel }]) for (const sm of src.list) {
    const e = E.get(sm.edge); if (!e) continue; ctx.stat("paths");
    const own = new Map(); // node -> {part chain}
    for (const end of ["from", "to"]) { const p = e.ports.find((x) => x.end === end); const node = end === "from" ? e.fromNode : e.toNode; own.set(node, (own.get(node) || new Set()).add(p?.part || "card")); }
    const ownParts = new Set(); for (const set of own.values()) for (const p of set) chain(p).forEach((x) => ownParts.add(x));
    let reported = false;
    const bad = (code, detail, p) => { if (!reported) { reported = true; ctx.fail(code, `${sm.edge} (${sm.piece}, ${src.k})`, `${detail} at (${p[0].toFixed(0)},${p[1].toFixed(0)})`); } };
    for (const p of sm.pts) {
      ctx.stat("samples");
      for (const { r, tag } of gO.at(p)) {
        if (!inside(p, r, 0.5)) continue;
        const isEnd = own.has(tag), nearBorder = !inside(p, r, 2);
        const partEnd = isEnd && [...own.get(tag)].some((x) => x !== "card");
        if (isEnd && (nearBorder || partEnd)) continue;
        bad("through-card", `inside the outline of ${tag}`, p);
      }
      for (const { r, tag } of gP.at(p)) {
        if (!inside(p, r, 0.5)) continue;
        if (own.has(tag.node) && (ownParts.has(tag.part) || !inside(p, r, 2))) continue;
        bad("through-part", `inside part ${tag.node} / ${tag.part}`, p);
      }
      for (const { r, tag } of gT.at(p)) {
        if (!inside(p, r, 0.5)) continue;
        if (tag.node && own.has(tag.node) && ownParts.has(tag.part)) continue;
        bad("through-text", `inside text "${(tag.src || "").slice(0, 24)}" of ${tag.node || tag.area}`, p);
      }
    }
  }
}

function densify(pts, step = 2) {
  const out = [];
  for (let i = 0; i + 1 < pts.length; i++) {
    const [a, b] = [pts[i], pts[i + 1]], n = Math.max(1, Math.ceil(Math.hypot(b[0] - a[0], b[1] - a[1]) / step));
    for (let k = 0; k < n; k++) out.push([a[0] + ((b[0] - a[0]) * k) / n, a[1] + ((b[1] - a[1]) * k) / n]);
  }
  if (pts.length) out.push(pts[pts.length - 1]);
  return out;
}

export default {
  id: "C9", title: "No arrow through a card, a part or text", stage: "30A", injector: inj, measure,
  async run(ctx) { await ctx.sweep(() => measure(ctx)); ctx.need("samples", 50, "path samples"); },
};
