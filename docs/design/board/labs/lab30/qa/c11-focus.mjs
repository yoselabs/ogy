// C11 Click focus: click a card with the real mouse: .sel on it, .dim exactly on every .card, .edge, .label that is not it, not
// incident and not a neighbour (dim opacity <= 0.3); focus changes classes only; Esc clears sel/on/dim and keeps the camera.
import { sleep } from "./lib/cdp.mjs";
import { centerOn, screenOf } from "./lib/input.mjs";

const READ = `(()=>{const op=e=>{let o=1;for(;e&&e.nodeType===1;e=e.parentElement)o*=parseFloat(getComputedStyle(e).opacity);return o};
 return [...document.querySelectorAll('.card,.edge,.label')].map(e=>({t:e.classList.contains('card')?'card':e.classList.contains('edge')?'edge':'label',key:e.dataset.node||e.dataset.edge,
 dim:e.classList.contains('dim'),sel:e.classList.contains('sel'),on:e.classList.contains('on'),op:op(e)}))})()`;
const OBS = `(()=>{window.__fm=[];const mo=new MutationObserver(rs=>{for(const r of rs){if(r.type==='childList'){if(r.addedNodes.length||r.removedNodes.length)__fm.push('childList +'+r.addedNodes.length+' -'+r.removedNodes.length)}else if(r.attributeName!=='class')__fm.push('attribute '+r.attributeName)}});
 mo.observe(document.querySelector('#vp'),{subtree:true,childList:true,attributes:true});window.__fmo=mo;return 1})()`;
const CLICKABLE = (node, r) => `(()=>{const g=window.__qa.stage();const c=window.__board.getCamera();const out=[];
 for(let fy=0.5;fy<0.95;fy+=0.12)for(let fx=0.15;fx<0.9;fx+=0.12){const x=g.x+c.tx+(${r.x}+${r.w}*fx)*c.scale,y=g.y+c.ty+(${r.y}+${r.h}*fy)*c.scale;
 if(x<g.x||y<g.y||x>g.x+g.w||y>g.y+g.h)continue;const e=document.elementFromPoint(x,y);const k=e&&e.closest('.card');if(k&&k.dataset.node===${JSON.stringify(node)}&&!e.closest('.edge,.label'))out.push([x,y])}return out[0]||null})()`;

function pickTargets(outlines, edges) {
  const want = [/(^|\/)borrow$/, /lend-tools$/, /\/loan$/]; const out = [];
  for (const re of want) { const o = outlines.find((x) => re.test(x.node)); if (o) out.push(o); }
  const deg = (n) => edges.filter((e) => e.fromNode === n || e.toNode === n).length;
  for (const o of [...outlines].sort((a, b) => deg(b.node) - deg(a.node))) { if (out.length >= 3) break; if (!out.includes(o)) out.push(o); }
  return out;
}

export default {
  id: "C11", title: "Click focus dims the rest, Esc restores", stage: "30A", injector: null,
  async run(ctx) {
    await ctx.setScale(0.6);
    const edges = await ctx.qa("edges()"); const outlines = await ctx.qa("outlines()");
    for (const o of pickTargets(outlines, edges)) {
      const node = o.node; ctx.where.phase = "click " + node;
      await ctx.setScale(0.6); await centerOn(ctx, o.rect.x + o.rect.w / 2, o.rect.y + o.rect.h / 2);
      const before = await ctx.camera();
      const pt = await ctx.ev(CLICKABLE(node, o.rect));
      if (!pt) { ctx.fail("not-clickable", node, "no point of the card reaches it by elementFromPoint"); continue; }
      await ctx.ev(OBS); await ctx.page.click(pt[0], pt[1]); await sleep(420);
      const els = await ctx.ev(READ); const mut = await ctx.ev("(()=>{__fm.push(...__fmo.takeRecords().map(r=>'late '+r.type));__fmo.disconnect();return __fm})()");
      ctx.stat("clicks");
      const inc = edges.filter((e) => e.fromNode === node || e.toNode === node);
      const incIds = new Set(inc.map((e) => e.id)); const related = new Set(inc.flatMap((e) => [e.fromNode, e.toNode]));
      const cards = els.filter((e) => e.t === "card");
      if (!cards.find((c) => c.key === node)?.sel) ctx.fail("not-selected", node, "clicked card has no .sel");
      for (const c of cards) if (c.sel && c.key !== node) ctx.fail("extra-sel", c.key, "another card carries .sel");
      for (const e of els) {
        const keep = e.t === "card" ? related.has(e.key) || e.key === node : incIds.has(e.key);
        if (keep && e.dim) ctx.fail("dimmed-related", `${e.t} ${e.key}`, `clicked ${node}: related or incident element is .dim`);
        if (!keep && !e.dim) ctx.fail("not-dimmed", `${e.t} ${e.key}`, `clicked ${node}: unrelated element is not .dim`);
        if (e.dim && e.op > 0.3 + 1e-6) ctx.fail("dim-too-bright", `${e.t} ${e.key}`, `dim opacity ${e.op.toFixed(2)} > 0.3`);
      }
      if (mut.length) ctx.fail("focus-mutated-dom", node, mut.slice(0, 4).join("; "));
      await ctx.page.key("Escape", 27); await sleep(420);
      const left = await ctx.ev("document.querySelectorAll('.sel,.on,.dim').length"); const after = await ctx.camera();
      if (left) ctx.fail("esc-leaves-classes", node, `${left} elements still .sel/.on/.dim after Esc`);
      if (["scale", "tx", "ty"].some((k) => Math.abs(after[k] - before[k]) > 1e-6)) ctx.fail("esc-moves-camera", node, `${JSON.stringify(before)} -> ${JSON.stringify(after)}`);
    }
    ctx.need("clicks", 1, "cards clicked");
  },
};
