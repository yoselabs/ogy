// C4 Layout stability: world rect of every .outline constant across S inside a band and equal across the bands (0.5 world);
// band hysteresis stepping 0.01 at the four thresholds (up at lo*1.05, down below lo*0.95).
import inj from "./inject/c04.mjs";
import { BANDS, rectEq, round } from "./lib/geom.mjs";
import { snapshot } from "./lib/read.mjs";

async function hysteresis(ctx) {
  for (let i = 1; i < BANDS.length; i++) {
    const t = BANDS[i].lo, lower = BANDS[i - 1].name, upper = BANDS[i].name, up = t * 1.05, dn = t * 0.95;
    ctx.where.phase = `hysteresis@${t}`;
    await ctx.setScale(t - 0.06);
    for (let s = round(t - 0.05); s <= up + 0.045; s = round(s + 0.01)) {
      const b = await ctx.setScale(s); ctx.stat("hyst-steps");
      if (s <= up - 0.005 && b !== lower) ctx.fail("band-too-early", `${lower}->${upper}`, `stepping up: band ${b} at ${s}, must stay ${lower} below ${up.toFixed(4)}`);
      if (s >= up + 0.005 && b !== upper) ctx.fail("band-too-late", `${lower}->${upper}`, `stepping up: band ${b} at ${s}, must be ${upper} from ${up.toFixed(4)}`);
    }
    await ctx.setScale(up + 0.06);
    for (let s = round(up + 0.05); s >= dn - 0.045; s = round(s - 0.01)) {
      const b = await ctx.setScale(s); ctx.stat("hyst-steps");
      if (s >= dn + 0.005 && b !== upper) ctx.fail("band-left-early", `${upper}->${lower}`, `stepping down: band ${b} at ${s}, must stay ${upper} down to ${dn.toFixed(4)}`);
      if (s <= dn - 0.005 && b !== lower) ctx.fail("band-left-late", `${upper}->${lower}`, `stepping down: band ${b} at ${s}, must be ${lower} below ${dn.toFixed(4)}`);
    }
  }
}

export default {
  id: "C4", title: "Layout stability and band hysteresis", stage: "30A", injector: inj,
  async run(ctx) {
    const perBand = new Map(), global = new Map();
    await ctx.sweep(async ({ band }) => {
      const s = await snapshot(ctx, { outlines: 1 }); const bm = perBand.get(band) || perBand.set(band, new Map()).get(band);
      for (const o of s.outlines) {
        ctx.stat("outlines");
        const inBand = bm.get(o.node), any = global.get(o.node);
        if (inBand && !rectEq(inBand, o.rect, 0.5)) ctx.fail("moved-in-band", o.node, `band ${band}: rect changed with zoom (${JSON.stringify(inBand)} -> ${JSON.stringify(o.rect)})`);
        else if (any && !rectEq(any.rect, o.rect, 0.5)) ctx.fail("differs-across-bands", o.node, `band ${band} h=${o.rect.h.toFixed(1)} w=${o.rect.w.toFixed(1)}, band ${any.band} h=${any.rect.h.toFixed(1)} w=${any.rect.w.toFixed(1)}`);
        if (!inBand) bm.set(o.node, o.rect); if (!any) global.set(o.node, { rect: o.rect, band });
      }
    });
    ctx.stat("bands-seen", perBand.size);
    ctx.need("outlines", 1, "outlines"); ctx.need("bands-seen", 3, "bands visited by the sweep");
    await hysteresis(ctx);
    ctx.need("hyst-steps", 20, "hysteresis steps");
  },
};
