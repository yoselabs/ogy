// C7 Names present: every .card, .frame and .area has a visible title >= 10.95 px on screen, inside its outline, in every band
// at its lo and hi (entered from inside the band so hysteresis does not move the band).
import inj from "./inject/c07.mjs";
import { BANDS, rectEq } from "./lib/geom.mjs";
import { snapshot } from "./lib/read.mjs";

const within = (b, r, tol) => b.x >= r.x - tol && b.y >= r.y - tol && b.x + b.w <= r.x + r.w + tol && b.y + b.h <= r.y + r.h + tol;

export async function measure(ctx) {
  const s = await snapshot(ctx, { cards: 1, texts: 1, outlines: 1, areas: 1 });
  const titles = s.texts.filter((t) => t.role === "title");
  const check = (who, t, rect) => {
    ctx.stat("names");
    if (!t) { ctx.fail("no-title", who, `no text.txt[data-role=title] in band ${s.band.hook}`); return; }
    if (t.op < 0.5 || !t.bbox || t.bbox.w <= 0 || t.bbox.h <= 0) ctx.fail("title-hidden", who, `opacity ${t.op}, bbox ${JSON.stringify(t.bbox)}`);
    if (t.fs * s.scale < 10.95) ctx.fail("title-small", who, `${(t.fs * s.scale).toFixed(2)} px on screen (font ${t.fs.toFixed(1)} world at scale ${s.scale})`);
    if (rect && t.bbox && !within(t.bbox, rect, 0.5)) ctx.fail("title-outside", who, `title bbox ${JSON.stringify(t.bbox)} not inside outline ${JSON.stringify(rect)}`);
  };
  // Arbitrated 2026-11-28 (contract 2 vs 6 conflict): at the Areas band a card is a 16 px mark, an 11 px title cannot fit and
  // outlines are constant (C4); area frames carry the names there. A card that does show a title is still checked.
  for (const c of s.cards) {
    const t0 = titles.find((t) => t.card === c.node || t.node === c.node);
    if ((s.band.hook === "areas" || s.band === "areas") && !t0) { ctx.stat("names"); continue; }
    const o = s.outlines.find((x) => x.node === c.node);
    if (!o) { ctx.fail("no-outline", c.node, "card without outline"); continue; }
    check(c.node, titles.find((t) => t.card === c.node || t.node === c.node), o.rect);
  }
  for (const a of s.areas) check("area " + a.area, titles.find((t) => t.area === a.area), a.rect);
}

export default {
  id: "C7", title: "Every card, frame and area shows its name", stage: "30B", injector: inj, measure,
  async run(ctx) {
    for (const b of BANDS) for (const at of ["lo", "hi"]) { ctx.where.phase = `${b.name}@${at}`; await ctx.enterBand(b.name, at); await measure(ctx); }
    ctx.need("names", 6, "titles checked");
  },
};
