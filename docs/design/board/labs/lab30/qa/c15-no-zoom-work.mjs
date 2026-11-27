// C15 No zoom-time work: __board.counters (wrap, geom, layout, route, label, paint) unchanged over 20 real wheel ticks from
// 0.80 to about 1.30 (inside flow) and over a real pan, while the #vp transform does change.
import * as inj from "./inject/hooks.mjs";
import { pan, wheelTicks } from "./lib/input.mjs";

const KEYS = ["wrap", "geom", "layout", "route", "label", "paint"];

export default {
  id: "C15", title: "No wrap, geometry, layout, route or paint work while zooming", stage: "30A", injector: inj.c15,
  async run(ctx) {
    await ctx.setScale(0.8);
    const c0 = await ctx.qa("counters()"); const t0 = await ctx.qa("vpTransform()");
    for (const k of KEYS) if (!Number.isInteger(c0[k])) ctx.fail("no-counter", k, `__board.counters.${k} is ${c0[k]}`);
    ctx.where.phase = "20 wheel ticks";
    await wheelTicks(ctx, 20, -12);
    const c1 = await ctx.qa("counters()"); const t1 = await ctx.qa("vpTransform()"); const cam = await ctx.camera(); const band = (await ctx.qa("band()")).hook;
    ctx.stat("wheel-ticks", 20);
    if (t1 === t0) ctx.fail("transform-unchanged", "#vp", "20 wheel ticks left the #vp transform as it was");
    if (band !== "flow") ctx.note(`C15: wheel run ended at scale ${cam.scale.toFixed(3)} in band ${band}, not flow`);
    for (const k of KEYS) if (c1[k] !== c0[k]) ctx.fail("counter-moved-on-wheel", k, `${k} ${c0[k]} -> ${c1[k]} over 20 wheel ticks`);
    ctx.where.phase = "pan";
    if (!(await pan(ctx))) { ctx.fail("no-empty-stage", "stage", "no empty stage point to start a pan"); return; }
    const c2 = await ctx.qa("counters()"); const t2 = await ctx.qa("vpTransform()");
    ctx.stat("pans");
    if (t2 === t1) ctx.fail("transform-unchanged", "#vp", "a pan left the #vp transform as it was");
    for (const k of KEYS) if (c2[k] !== c1[k]) ctx.fail("counter-moved-on-pan", k, `${k} ${c1[k]} -> ${c2[k]} over a pan`);
    ctx.need("wheel-ticks", 20, "wheel ticks");
  },
};
