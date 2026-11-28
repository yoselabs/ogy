// C13 Quick look follows the canvas: #quicklook[data-band] = canvas band + 1 at each band (names to map, map to flow, flow to
// detail, detail to facts); .ql-zoom or Enter then Backspace restores the camera (1e-6).
import * as inj from "./inject/hooks.mjs";
import { sleep } from "./lib/cdp.mjs";
import { Pending } from "./lib/ctx.mjs";

const NEXT = { areas: "names", names: "map", map: "flow", flow: "detail", detail: "facts" };

export default {
  id: "C13", title: "Quick look band = canvas band + 1, zoom-to-this and back", stage: "30C", injector: inj.c13,
  async run(ctx) {
    if (!(await ctx.hasHook("select"))) throw new Pending("__board.select is not exposed yet");
    const outlines = await ctx.qa("outlines()"); const edges = await ctx.qa("edges()");
    const deg = (n) => edges.filter((e) => e.fromNode === n || e.toNode === n).length;
    const node = [...outlines].sort((a, b) => deg(b.node) - deg(a.node))[0]?.node;
    if (!node) { ctx.fail("no-card", "-", "no card to select"); return; }
    for (const band of ["names", "map", "flow", "detail"]) {
      ctx.where.phase = "quicklook@" + band; await ctx.enterBand(band);
      await ctx.ev(`window.__board.select(${JSON.stringify(node)})`); await ctx.ev("window.__board.settled()"); await sleep(250);
      const ql = await ctx.ev("(()=>{const q=document.querySelector('#quicklook');return q?{band:q.dataset.band,node:q.dataset.node}:null})()");
      if (!ql) { ctx.fail("no-quicklook", node, `no #quicklook after select() in band ${band}`); continue; }
      ctx.stat("panels");
      if (ql.band !== NEXT[band]) ctx.fail("panel-band", node, `canvas ${band}: #quicklook[data-band]=${ql.band}, want ${NEXT[band]}`);
      const c0 = await ctx.camera();
      const btn = await ctx.ev("(()=>{const b=document.querySelector('.ql-zoom');if(!b)return null;const r=b.getBoundingClientRect();return [r.left+r.width/2,r.top+r.height/2]})()");
      if (btn) await ctx.page.click(btn[0], btn[1]); else { ctx.note("C13: no .ql-zoom; used Enter"); await ctx.page.key("Enter", 13); }
      await ctx.ev("window.__board.settled()"); await sleep(250);
      const c1 = await ctx.camera();
      if (["scale", "tx", "ty"].every((k) => Math.abs(c1[k] - c0[k]) <= 1e-6)) ctx.fail("zoom-no-effect", node, "zoom to this left the camera as it was");
      await ctx.page.key("Backspace", 8); await ctx.ev("window.__board.settled()"); await sleep(250);
      const c2 = await ctx.camera();
      if (["scale", "tx", "ty"].some((k) => Math.abs(c2[k] - c0[k]) > 1e-6)) ctx.fail("back-not-exact", node, `before ${JSON.stringify(c0)}, after Backspace ${JSON.stringify(c2)}`);
      await ctx.page.key("Escape", 27); await sleep(100);
    }
    ctx.need("panels", 3, "quick look panels read");
  },
};
