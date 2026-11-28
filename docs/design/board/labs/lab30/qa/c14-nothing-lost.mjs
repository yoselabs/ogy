// C14 Nothing lost: per hat, every link of the model (page's own D.edges, key from>field>to) is found as an .edge, a rollup member,
// a .link-chip or (after selecting one of its nodes) a .ql-link. `then` links are inner: checked at flow and detail only.
import * as inj from "./inject/hooks.mjs";
import { sleep } from "./lib/cdp.mjs";
import { Pending } from "./lib/ctx.mjs";

const FOUND = `(()=>{const k=new Set();const add=s=>s&&k.add(s);
 for(const e of document.querySelectorAll('g.edge')){const d=e.dataset;add(d.from+'>'+d.field+'>'+d.to);(d.members||'').split(',').forEach(add)}
 document.querySelectorAll('.link-chip[data-link],.ql-link[data-link]').forEach(e=>add(e.dataset.link));return [...k]})()`;
const INNER = new Set(["then"]);

export default {
  id: "C14", title: "Every model link is an arrow, a roll-up, a chip or a quick-look line", stage: "30D", injector: inj.c14,
  async run(ctx) {
    const links = await ctx.ev("(()=>{try{return (typeof D!=='undefined'?D:window.D).edges.map(e=>({s:e.s,t:e.t,f:e.f}))}catch(e){return null}})()");
    if (!links) throw new Error("C14: the page's model (const D / window.D with edges) is not reachable; cannot list the links");
    const hasHat = await ctx.hasHook("hat"), hasSel = await ctx.hasHook("select"); const hats = [];
    if (hasHat) for (const h of ["business", "design", "build", "operate", "all"]) { await ctx.ev(`window.__board.hat(${JSON.stringify(h)})`); await sleep(500); if ((await ctx.ev("window.__board.state().hat")) === h) hats.push(h); }
    else hats.push("all");
    for (const hat of hats) {
      if (hasHat) { await ctx.ev(`window.__board.hat(${JSON.stringify(hat)})`); await sleep(500); }
      for (const scale of [1.0, 1.7, 0.6, 0.33]) {
        ctx.where.phase = `hat ${hat}`; const band = await ctx.setScale(scale); const inner = band === "flow" || band === "detail";
        const found = new Set(await ctx.ev(FOUND));
        for (const l of links) {
          if (INNER.has(l.f) && !inner) continue;
          const key = `${l.s}>${l.f}>${l.t}`; ctx.stat("links");
          if (found.has(key)) continue;
          let ok = false;
          if (hasSel) {
            for (const n of [l.s, l.t]) {
              await ctx.ev(`window.__board.select(${JSON.stringify(n)})`); await sleep(120);
              if ((await ctx.ev(FOUND)).includes(key)) { ok = true; break; }
            }
            await ctx.ev("window.__board.select(null)");
          }
          if (!ok) ctx.fail("link-lost", key, `hat ${hat}, band ${band}: no .edge, rollup member, .link-chip or .ql-link carries it`);
        }
      }
    }
    ctx.need("links", 3, "model links");
  },
};
