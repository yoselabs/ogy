// C5 Route stability: the hash of every .edge-body / .edge-head d is equal across S inside a band, after pan, after resize,
// and after 30 real wheel ticks inside the band.
import * as inj from "./inject/hooks.mjs";
import { BANDS, bandMid } from "./lib/geom.mjs";
import { snapshot } from "./lib/read.mjs";
import { wheelTicks, pan } from "./lib/input.mjs";

const hashes = (edges) => new Map(edges.map((e) => [e.id, e.bodies.map((b) => b.piece + ":" + b.d).join("|") + "|" + e.heads.map((h) => h.d).join("|")]));

export default {
  id: "C5", title: "Route stability (d hash per band)", stage: "30A", injector: inj.c05,
  async run(ctx) {
    const base = new Map();
    const compare = (band, edges, how) => {
      const h = hashes(edges); const b = base.get(band);
      if (!b) { base.set(band, h); return; }
      for (const [id, v] of h) { ctx.stat("hashes"); if (b.has(id) && b.get(id) !== v) ctx.fail("route-changed", id, `band ${band}: d differs ${how}`); }
      for (const id of b.keys()) if (!h.has(id)) ctx.fail("route-missing", id, `band ${band}: edge vanished ${how}`);
    };
    await ctx.sweep(async ({ band, phase }) => compare(band, (await snapshot(ctx, { edges: 1 })).edges, `across the sweep (${phase}, scale ${ctx.where.scale})`));
    ctx.where.phase = "wheel-pan";
    for (const b of BANDS) {
      await ctx.setScale(bandMid(b.name) / 1.12);
      const band = ctx.where.band;
      compare(band, (await snapshot(ctx, { edges: 1 })).edges, "at start of wheel run");
      await wheelTicks(ctx, 30, -3);
      const after = await snapshot(ctx, { edges: 1 });
      if (after.band.hook !== band) { ctx.note(`C5: wheel run left band ${band} for ${after.band.hook}, compared against that band`); }
      compare(after.band.hook, after.edges, `after 30 wheel ticks (${band})`);
      if (await pan(ctx)) compare((await ctx.qa("band()")).hook, (await snapshot(ctx, { edges: 1 })).edges, `after a pan (${band})`);
    }
    ctx.need("hashes", 5, "route hashes compared");
  },
};
