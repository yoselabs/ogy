// C10 Hover: real mouse onto the midpoint of an .edge-hit: .edge.on within 50 ms, no .dim anywhere, and a MutationObserver on #vp
// sees zero added or removed nodes and only class attribute changes. At 0.33 and 1.00.
import * as inj from "./inject/hooks.mjs";
import { sleep } from "./lib/cdp.mjs";
import { centerOn, emptyPoint } from "./lib/input.mjs";

const FIND = (id, fr) => `(()=>{const q=window.__qa;const h=document.querySelector('path.edge-hit[data-edge=${JSON.stringify(id)}]');if(!h)return null;
 const len=h.getTotalLength();const g=window.__qa.stage();const out=[];
 for(const f of ${JSON.stringify(fr)}){const p=h.getPointAtLength(len*f);const m=h.getScreenCTM();const s=new DOMPoint(p.x,p.y).matrixTransform(m);
  const w=q.toW(h,p.x,p.y);const ok=s.x>g.x+4&&s.x<g.x+g.w-4&&s.y>g.y+4&&s.y<g.y+g.h-4&&document.elementFromPoint(s.x,s.y)===h;out.push({x:s.x,y:s.y,w,ok})}return out})()`;
const OBSERVE = (id) => `(()=>{window.__hov={t:null,on:null,mut:[]};const vp=document.querySelector('#vp');
 const mo=new MutationObserver(rs=>{for(const r of rs){if(r.type==='childList'){if(r.addedNodes.length||r.removedNodes.length)__hov.mut.push('childList +'+r.addedNodes.length+' -'+r.removedNodes.length)}
  else if(r.attributeName!=='class')__hov.mut.push('attribute '+r.attributeName+' on '+(r.target.dataset&&(r.target.dataset.node||r.target.dataset.edge)||r.target.tagName));
  else if(__hov.on===null&&r.target.matches('.edge')&&r.target.dataset.edge===${JSON.stringify(id)}&&r.target.classList.contains('on'))__hov.on=performance.now()}});
 mo.observe(vp,{subtree:true,childList:true,attributes:true});window.__hovMo=mo;
 addEventListener('mousemove',e=>{if(__hov.t===null)__hov.t=e.timeStamp},true);return 1})()`;

async function hoverOne(ctx, id) {
  let cand = await ctx.ev(FIND(id, [0.5, 0.4, 0.6, 0.3, 0.7, 0.2, 0.8]));
  if (!cand) return null;
  let pick = cand.find((c) => c.ok);
  if (!pick) { await centerOn(ctx, cand[0].w[0], cand[0].w[1]); cand = await ctx.ev(FIND(id, [0.5, 0.4, 0.6, 0.3, 0.7, 0.2, 0.8])); pick = cand?.find((c) => c.ok); }
  if (!pick) return null;
  const away = await emptyPoint(ctx); if (!away) return null;
  await ctx.page.move(away[0], away[1]); await sleep(90);
  if (await ctx.ev(`!!document.querySelector('.edge[data-edge=${JSON.stringify(id)}].on')`)) { ctx.fail("hover-sticks", id, "edge still .on with the mouse on empty stage"); return true; }
  await ctx.ev(OBSERVE(id));
  await ctx.page.move(pick.x, pick.y); await sleep(160);
  const r = await ctx.ev(`(()=>{const h=window.__hov;h.mut.push(...window.__hovMo.takeRecords().map(r=>'late '+r.type));window.__hovMo.disconnect();
    return {t:h.t,on:h.on,mut:h.mut,dim:document.querySelectorAll('.dim').length,isOn:!!document.querySelector('.edge[data-edge=${JSON.stringify(id)}].on')}})()`);
  ctx.stat("hovers");
  if (!r.isOn || r.on === null) ctx.fail("no-on", id, "no .edge.on after the mouse arrived on its .edge-hit");
  else if (r.t !== null && r.on - r.t > 50) ctx.fail("on-late", id, `.on after ${(r.on - r.t).toFixed(0)} ms (> 50)`);
  if (r.dim) ctx.fail("dim-on-hover", id, `${r.dim} elements are .dim on hover (hover never dims)`);
  if (r.mut.length) ctx.fail("hover-mutated-dom", id, r.mut.slice(0, 4).join("; "));
  return true;
}

export default {
  id: "C10", title: "Hover is class-only and instant", stage: "30A", injector: inj.c10,
  async run(ctx) {
    for (const s of [0.33, 1.0]) {
      ctx.where.phase = "hover@" + s; await ctx.setScale(s);
      const ids = (await ctx.qa("edges()")).filter((e) => e.hit).map((e) => e.id);
      let done = 0;
      for (const id of ids) { if (done >= 3) break; if (await hoverOne(ctx, id)) done++; }
    }
    ctx.need("hovers", 2, "hovered arrows");
  },
};
