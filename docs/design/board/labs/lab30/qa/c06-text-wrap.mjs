// C6 No mid-word break: joined lines equal data-src, every break at a space or after a hyphen of the source, each rendered line
// within its part's inner width (part width - 2 * 8u padding), data-trunc only when a word is wider than 480 world.
import inj from "./inject/c06.mjs";
import { BANDS, bandMid, norm, unit } from "./lib/geom.mjs";
import { snapshot } from "./lib/read.mjs";

export async function measure(ctx) {
  const s = await snapshot(ctx, { texts: 1, rects: 1 }); const u = unit(s.band.hook);
  for (const t of s.texts) {
    if (t.src === undefined || t.src === null) continue;
    ctx.stat("texts"); const who = `${t.node || t.area || "?"} / ${t.part || t.role}`;
    const lines = t.lines.map((l) => l.trim()).filter((l) => l.length);
    if (t.nlines !== undefined && +t.nlines !== t.lines.length) ctx.fail("lines-count", who, `data-lines=${t.nlines}, ${t.lines.length} tspans`);
    const src = norm(t.src);
    if (t.trunc) {
      ctx.stat("truncated");
      if (!(t.wide > 480)) ctx.fail("trunc-without-cause", who, `data-trunc=1 but the widest word is ${t.wide?.toFixed(0)} <= 480`);
    } else {
      let pos = 0;
      for (let i = 0; i < lines.length; i++) {
        while (src[pos] === " ") pos++;
        if (!src.startsWith(lines[i], pos)) { ctx.fail("text-differs", who, `line ${i + 1} "${lines[i]}" does not continue the source at ${pos} ("${src.slice(pos, pos + 20)}")`); break; }
        pos += lines[i].length;
        if (i < lines.length - 1 && src[pos] !== " " && !lines[i].endsWith("-")) { ctx.fail("mid-word-break", who, `break inside a word: "${lines[i]}" | "${lines[i + 1]}" (source: ${src})`); break; }
      }
      if (src.slice(pos).trim().length) ctx.fail("text-lost", who, `source tail "${src.slice(pos).trim().slice(0, 30)}" is not drawn`);
    }
    const r = t.node && t.part && s.rect.get(`${t.node}|${t.part}`);
    if (r) {
      const inner = r.w - 16 * u;
      t.widths.forEach((w, i) => { if (!(w <= inner + 0.5)) ctx.fail("line-too-wide", who, `line ${i + 1} "${t.lines[i]}" is ${w.toFixed(1)} wide, inner width ${inner.toFixed(1)} (rect ${r.w.toFixed(1)} - 16u)`); });
      ctx.stat("width-checked");
    }
  }
}

export default {
  id: "C6", title: "Text wrapping, no mid-word break", stage: "30B", injector: inj, measure,
  async run(ctx) {
    for (const b of BANDS) { ctx.where.phase = "band " + b.name; await ctx.setScale(bandMid(b.name)); await measure(ctx); }
    ctx.need("texts", 3, "wrapped texts with data-src"); ctx.need("width-checked", 1, "texts with a part rectangle");
  },
};
