// usage: CHROME=<chrome binary> [OUT=<folder>] node qa/check.mjs
// Real mouse and wheel events over CDP at 1440x1000, tool-library data, at the default zoom and at the zoom of each level.
import { spawn } from "node:child_process";
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";
import { EDGE_AUDIT, PALETTE_AUDIT } from "./audit29d.mjs";
const here = path.dirname(fileURLToPath(import.meta.url));
const OUT = process.env.OUT || path.join(here, "../shots");
fs.mkdirSync(OUT, { recursive: true });
const CHROME = process.env.CHROME || "/nix/store/hm4rnivlsid3bqi1zdzlvfbkdvgv9v13-chromium-unwrapped-156.0.8078.47/libexec/chromium/chromium";
const port = 9500 + Math.floor(Math.random() * 400);
const prof = fs.mkdtempSync("/tmp/lab29d-prof-");
const proc = spawn(CHROME, ["--headless=new", "--no-sandbox", "--disable-gpu", "--hide-scrollbars", `--remote-debugging-port=${port}`, `--user-data-dir=${prof}`, "about:blank"], { stdio: "ignore" });
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
let tabs;
for (let i = 0; i < 50; i++) { try { tabs = await (await fetch(`http://127.0.0.1:${port}/json/list`)).json(); if (tabs.length) break; } catch {} await sleep(200); }
const ws = new WebSocket(tabs.find((t) => t.type === "page").webSocketDebuggerUrl); await new Promise((r) => (ws.onopen = r));
let id = 0; const pend = new Map(); const errs = [];
ws.onmessage = (m) => { const d = JSON.parse(m.data); if (d.id && pend.has(d.id)) { pend.get(d.id)(d.result || d); pend.delete(d.id); }
  else if (d.method === "Runtime.exceptionThrown") errs.push(d.params.exceptionDetails.exception?.description?.split("\n")[0] || d.params.exceptionDetails.text);
  else if (d.method === "Runtime.consoleAPICalled" && d.params.type === "error") errs.push("console: " + d.params.args.map((a) => a.value ?? a.description).join(" "));
  else if (d.method === "Log.entryAdded" && d.params.entry.level === "error") errs.push("log: " + d.params.entry.text); };
const send = (method, params = {}) => new Promise((r) => { pend.set(++id, r); ws.send(JSON.stringify({ id, method, params })); });
const ev = async (e) => { const r = await send("Runtime.evaluate", { expression: e, returnByValue: true, awaitPromise: true }); return r.result?.value ?? r.exceptionDetails?.exception?.description; };
const mouse = (type, x, y, o = {}) => send("Input.dispatchMouseEvent", { type, x, y, button: "left", clickCount: 1, ...o });
const shot = async (name) => { const r = await send("Page.captureScreenshot", { format: "png" }); fs.writeFileSync(`${OUT}/${name}.png`, Buffer.from(r.data, "base64")); };
const wheel = async (x, y, dy, mods = 0) => { await send("Input.dispatchMouseEvent", { type: "mouseWheel", x, y, deltaX: 0, deltaY: dy, modifiers: mods }); await sleep(120); };
await send("Page.enable"); await send("Runtime.enable"); await send("Log.enable");
await send("Emulation.setDeviceMetricsOverride", { width: 1440, height: 1000, deviceScaleFactor: 1, mobile: false });
await send("Page.navigate", { url: "file://" + path.resolve(here, "../lab29d-standalone.html") }); await sleep(1500);
const fails = []; const log = (...a) => console.log(...a); const fail = (m) => { fails.push(m); log("  FAIL", m); };

// ---- the page-side audit: returns violations for the current view ----
const AUDIT = `(()=>{
const out={overlap:[],crossed:[],entering:[],small:[],raw:[],consistency:[],badges:[],cardLines:[],iconTwice:[],actorNoDerived:[],selfMention:[],counts:{}};
const svg=document.getElementById('svg');
const R=e=>e.getBoundingClientRect();
const inter=(a,b,m=0)=>a.left+m<b.right-m&&a.right-m>b.left+m&&a.top+m<b.bottom-m&&a.bottom-m>b.top+m;
// 1. blocks: outline rects of every .blk, and inside a frame the slot rects
const bl=[...document.querySelectorAll('.blk')].map(g=>({id:g.dataset.id,r:R(g.querySelector('rect.nb,rect.f'))}));
for(let i=0;i<bl.length;i++)for(let j=i+1;j<bl.length;j++)if(inter(bl[i].r,bl[j].r,1))out.overlap.push('block '+bl[i].id.split('/').slice(-2).join('/')+' x '+bl[j].id.split('/').slice(-2).join('/'));
for(const g of document.querySelectorAll('.blk.frame')){const slots=[...g.querySelectorAll('.slot')].map(s=>({id:s.dataset.sid||s.querySelector('[data-sid]')?.dataset.sid,r:R(s.querySelector('rect'))}));
 for(let i=0;i<slots.length;i++)for(let j=i+1;j<slots.length;j++)if(inter(slots[i].r,slots[j].r,1))out.overlap.push('slot '+slots[i].id+' x '+slots[j].id)}
// text boxes
const texts=[...svg.querySelectorAll('text')].filter(t=>t.textContent.trim()&&R(t).width>0).map(t=>{const r=R(t);const cs=getComputedStyle(t);const m=t.getScreenCTM();const px=parseFloat(cs.fontSize)*Math.hypot(m.a,m.b);return{t,txt:t.textContent.trim(),r:{left:r.left,right:r.right,top:r.top+r.height*.18,bottom:r.bottom-r.height*.18},px}});
out.counts.texts=texts.length;
// text over text inside one block
for(let i=0;i<texts.length;i++)for(let j=i+1;j<texts.length;j++){const a=texts[i],b=texts[j];if(inter(a.r,b.r,1.5)&&a.t.closest('.blk')&&a.t.closest('.blk')===b.t.closest('.blk')&&!a.t.closest('[data-entry]')==!b.t.closest('[data-entry]')||inter(a.r,b.r,1.5)&&a.t.closest('[data-entry]')!==b.t.closest('[data-entry]'))out.overlap.push('text "'+a.txt.slice(0,24)+'" x "'+b.txt.slice(0,24)+'"')}
// 4. size
for(const t of texts)if(t.px<10.95)out.small.push(t.txt.slice(0,30)+' '+t.px.toFixed(1)+'px');
for(const e of document.querySelectorAll('#card *,#tip *,#top *')){if(e.children.length===0&&e.textContent.trim()&&e.offsetParent){const fs=parseFloat(getComputedStyle(e).fontSize);if(fs<10.95)out.small.push('html '+e.textContent.trim().slice(0,24)+' '+fs+'px')}}
// 2/3. edges
const blockRects=bl.map(b=>({id:b.id,r:b.r}));
function samples(p){const L=p.getTotalLength(),m=p.getScreenCTM(),o=[];for(let d=0;d<=L;d+=2){const q=p.getPointAtLength(d);o.push({x:m.a*q.x+m.c*q.y+m.e,y:m.b*q.x+m.d*q.y+m.f})}return o}
for(const p of svg.querySelectorAll('path.edge,path.iedge')){const pts=samples(p);const name=(p.closest('.edgeg')?.dataset.bd)||'in-frame';
 const own=p.closest('.edgeg')?bundles.find(b=>b.id===name):null;
 for(const t of texts){if(pts.some(q=>q.x>t.r.left&&q.x<t.r.right&&q.y>t.r.top&&q.y<t.r.bottom)){out.crossed.push(name+' crosses "'+t.txt.slice(0,30)+'"')}}
 if(p.classList.contains('edge'))for(const b of blockRects){const r=b.r;if(pts.some(q=>q.x>r.left+2&&q.x<r.right-2&&q.y>r.top+2&&q.y<r.bottom-2))out.entering.push(name+' enters '+b.id.split('/').slice(-2).join('/'))}
 else for(const s of document.querySelectorAll('.slot rect:first-child,.scr>rect.w')){const r=R(s);if(r.width&&pts.some(q=>q.x>r.left+2&&q.x<r.right-2&&q.y>r.top+2&&q.y<r.bottom-2))out.entering.push('in-frame edge enters a slot')}}
// 5. consistency of identities
const byId={};for(const e of document.querySelectorAll('[data-entry]')){const t=e.querySelector('.mt');if(!t)continue;const cs=getComputedStyle(t);const col=e.tagName==='g'?cs.fill:cs.color;(byId[e.dataset.entry]??=new Set()).add(JSON.stringify([t.textContent,[...e.classList].join(' '),col,cs.fontWeight]))}
for(const k in byId)if(byId[k].size>1)out.consistency.push(k.split('/').slice(-2).join('/')+' -> '+[...byId[k]].join(' | '));
out.counts.entries=Object.keys(byId).length;
// 6. raw keys with dashes where a title exists
const keys=Object.values(N).filter(n=>/-/.test(n.key)).map(n=>n.key);
const code=new Set(Object.values(N).filter(n=>n.invoked).map(n=>n.invoked));
const all=[...texts.map(t=>t.txt),...[...document.querySelectorAll('#card *,#tip *')].filter(e=>!e.children.length).map(e=>e.textContent.trim())];
for(const s of all){if(code.has(s)||/^library borrow/.test(s))continue;for(const k of keys)if(new RegExp('(^|[^a-z-])'+k+'($|[^a-z-])').test(s))out.raw.push(k+' in "'+s.slice(0,40)+'"')}
// 7. effect badges
for(const b of document.querySelectorAll('.badge')){const ys=[...b.querySelectorAll('.mn,text')].map(t=>R(t).top).filter((v,i,a)=>true);const rows=[...b.querySelectorAll('text.mt')].map(t=>Math.round(R(t).top));out.badges.push({op:b.dataset.op,target:b.dataset.target.split('/').pop(),names:[...b.querySelectorAll('text.mt')].map(t=>t.textContent),values:[...b.querySelectorAll('text.val')].map(t=>t.textContent),tops:rows,sorted:rows.every((v,i)=>i===0||v>=rows[i-1]-1)})}
// 8. spec section 8: cards. A full card has at least two body lines; a decorative icon (header, row prefix) is drawn once; an actor card carries a derived line; a card never names itself
for(const g of document.querySelectorAll('.blk.note')){const id=g.dataset.id,short=id.split('/').slice(-2).join('/');
 if(g.dataset.full==='1'){const nl=g.querySelectorAll('.bl').length;if(+g.dataset.nl<2||nl<1)out.cardLines.push(short+' has '+g.dataset.nl+' body lines');
  const seen={};for(const s of g.querySelectorAll('svg.ic')){const nm=s.dataset.ic;if(!nm||['warn','ok','no'].includes(nm)||s.closest('[data-entry]'))continue;seen[nm]=(seen[nm]||0)+1}
  for(const k in seen)if(seen[k]>1)out.iconTwice.push(short+': icon '+k+' x'+seen[k]);
  if(N[id].kind==='actor'&&LAB.actorDerived(id)&&!g.querySelector('.dl'))out.actorNoDerived.push(short);
  if(g.querySelector('[data-entry="'+id+'"]'))out.selfMention.push(short)}}
out.counts.cards=document.querySelectorAll('.blk.note[data-full="1"]').length;
out.counts.level=LAB.level;out.counts.scale=+LAB.scale.toFixed(3);return out})()`;
async function audit(label) {
  const o = await ev(AUDIT); const c = o.counts;
  log(`[${label}] scale ${c.scale} level ${c.level}: texts ${c.texts}, entries ${c.entries}; overlap ${o.overlap.length}, crossed ${o.crossed.length}, entering ${o.entering.length}, small ${o.small.length}, raw ${o.raw.length}, consistency ${o.consistency.length}, badges ${o.badges.length}, full cards ${c.cards}, cardLines ${o.cardLines.length}, iconTwice ${o.iconTwice.length}, actorNoDerived ${o.actorNoDerived.length}`);
  for (const k of ["overlap", "crossed", "entering", "small", "raw", "consistency", "cardLines", "iconTwice", "actorNoDerived", "selfMention"]) for (const m of [...new Set(o[k])].slice(0, 6)) fail(`${label}: ${k}: ${m}`);
  for (const b of o.badges) if (!b.sorted) fail(`${label}: badge ${b.target} lists fields out of top-to-bottom order`);
  return o;
}
const wheelTo = async (target, x = 720, y = 500) => { const s = await ev("LAB.scale"); await wheel(x, y, Math.log(target / s) / -0.0016); };
const titlePos = (sub) => ev(`(()=>{const g=document.querySelector('.blk[data-id*="'+${JSON.stringify(sub)}+'"]');const r=[...g.querySelectorAll('text')].find(t=>t.textContent.trim().length>3).getBoundingClientRect();return [r.left+r.width/2,r.top+r.height/2]})()`);
const blockPos = (sub) => ev(`(()=>{const b=LAB.blocks.find(b=>b.id.includes(${JSON.stringify(sub)}));const w=document.getElementById('stage').getBoundingClientRect();return [LAB.tx+(b.x+b.w/2)*LAB.scale,LAB.ty+(b.y+b.h/2)*LAB.scale]})()`);
const centreOn = async (sub, scale, dx = 0, dy = 0) => ev(`(()=>{const b=LAB.blocks.find(b=>b.id.includes(${JSON.stringify(sub)}));LAB.setScale(${scale},b.x+b.w/2+${dx},b.y+b.h/2+${dy});return LAB.level})()`);

// ===== self-test: the audit must see what it is built to see =====
async function selfTest() {
  await ev(`(()=>{const svg=document.getElementById('svg');const t=[...svg.querySelectorAll('text')].find(t=>t.closest('.blk')&&t.textContent.trim().length>4);const c=t.cloneNode(true);c.setAttribute('class','selftest');c.setAttribute('dy','2');t.parentNode.appendChild(c);
    const b=t.closest('.blk');const rb=b.querySelector('rect.nb,rect.f').getBoundingClientRect(),rt=t.getBoundingClientRect();const X=v=>(v-LAB.tx)/LAB.scale,Y=v=>(v-LAB.ty)/LAB.scale;const m=document.createElementNS('http://www.w3.org/2000/svg','path');m.setAttribute('class','edge selftest');m.setAttribute('d','M'+X(rb.left-30)+','+Y(rt.top+rt.height/2)+'L'+X(rb.right+30)+','+Y(rt.top+rt.height/2));document.getElementById('vp').appendChild(m)})()`);
  const o = await ev(AUDIT); await ev("document.querySelectorAll('.selftest').forEach(e=>e.remove())");
  log("auditor self-test (a doubled text, an edge straight through a block): overlap", o.overlap.length, "entering", o.entering.length, "crossed", o.crossed.length);
  if (!(o.overlap.length > 0 && o.entering.length > 0 && o.crossed.length > 0)) fail("the audit missed an injected defect");
}
async function selfTest2() {
  await ev("LAB.defaultView()"); await sleep(150);
  await ev(`(()=>{const gs=[...document.querySelectorAll('.blk.note[data-full="1"]')];
    gs[0].dataset.nl='1';
    const h=gs[1].querySelector('svg.ic');const c=h.cloneNode(true);c.dataset.ic='dupe';gs[1].appendChild(c);const c2=h.cloneNode(true);c2.dataset.ic='dupe';gs[1].appendChild(c2);
    const a=gs.find(g=>N[g.dataset.id].kind==='actor'&&g.querySelector('.dl'));if(a)a.querySelectorAll('.dl').forEach(e=>e.classList.remove('dl'))})()`);
  const o = await ev(AUDIT); await ev("LAB.draw()");
  log("self-test 2 (a one-line card, an icon drawn twice, an actor card without a derived line): cardLines", o.cardLines.length, "iconTwice", o.iconTwice.length, "actorNoDerived", o.actorNoDerived.length);
  if (!(o.cardLines.length && o.iconTwice.length && o.actorNoDerived.length)) fail("the audit missed an injected card defect");
  const dup = await ev("(()=>{const l=[...Object.entries(KI).filter(e=>e[1]&&e[0]!=='interface'&&e[0]!=='end').map(e=>e[0]+':'+e[1]),'end/success:ok','end/failure:no',...Object.entries(NATUREIC).map(e=>'actor/'+e[0]+':'+e[1]),...Object.entries(FORMIC).map(e=>'form/'+e[0]+':'+e[1])];return l})()");
  const dupes = (l) => { const by = {}; for (const e of l) { const [k, v] = e.split(":"); (by[v] ??= []).push(k); } return Object.entries(by).filter(([, ks]) => ks.length > 1); };
  const injected = dupes([...dup, "interface:web", "x/injected:web"]);
  log("self-test 3 (an icon shared by two kinds): detected", injected.length);
  if (!injected.length) fail("the icon-uniqueness check missed an injected duplicate");
  const real = dupes(dup); log("icon names per kind, nature and form:", dup.length, "shared by two:", real.length);
  for (const [v, ks] of real) fail("icon " + v + " is shared by " + ks.join(", "));
  const missing = await ev("(()=>{const m=[];for(const k in KI)if(KI[k]&&!ICON[KI[k]])m.push(k);for(const v of [...Object.values(NATUREIC),...Object.values(FORMIC)])if(!ICON[v])m.push(v);if(ICON.robot||ICON.ai)m.push('old glyph');return m})()");
  if (missing.length) fail("icons missing or old glyphs left: " + missing.join(","));
}
async function coverage() {
  const kinds = ["goal", "capability", "workflow", "entity", "actor", "interface", "handler", "dependency", "rule", "setting", "quantity", "enum", "decision"];
  for (const [lv, s] of [["map", 0.5], ["flow", 1.0], ["detail", 1.7]]) {
    await ev(`LAB.setScale(${s},0,0)`); await sleep(100);
    const r = await ev(`(()=>{const o={};for(const b of LAB.blocks){const k=b.n.kind;const g=document.querySelector('.blk[data-id="'+b.id+'"]');const ok=!!g&&(b.type==='frame'?g.querySelector('text')!==null:g.dataset.full==='1'&&+g.dataset.nl>=2);(o[k]??={n:0,ok:0});o[k].n++;if(ok)o[k].ok++}return o})()`);
    const bad = kinds.filter((k) => !r[k] || r[k].ok !== r[k].n);
    log(`coverage at ${lv} (${s}): ` + kinds.map((k) => `${k} ${r[k]?.ok}/${r[k]?.n}`).join(", "));
    for (const k of bad) fail(`kind ${k} has no full card at ${lv}: ${JSON.stringify(r[k])}`);
  }
}
// ===== lab 29D: arrows, colours, hops, default view, presets =====
async function edgeAudit(label, { quiet = false } = {}) {
  const o = await ev(EDGE_AUDIT); const c = o.counts;
  log(`[${label}] scale ${c.scale}: crossings ${c.crossings}, hops drawn ${c.hops}, missing hop ${o.cross.length}, junctions ${o.touch.length}, contrast ${o.contrast.length}, arrow/label colour ${o.arrowcol.length}, same hue at a card ${o.hue.length}, hues in use ${c.hues}, longest ratio ${c.maxRatio.toFixed(2)}, too long ${o.ratio.length}, clipped ${o.clipped.length}, relations panel ${o.rel.length}`);
  if (!quiet) for (const k of ["rel", "cross", "touch", "contrast", "arrowcol", "hue", "ratio", "clipped"]) for (const m of [...new Set(o[k])].slice(0, 6)) fail(`${label}: ${k}: ${m}`);
  return o;
}
async function edgeSelfTests() {
  const need = (name, o, ks) => { const hit = ks.filter((k) => o[k].length); log(`self-test ${name}: flagged ${hit.join(",") || "NOTHING"}`); if (!hit.length) fail(`the audit missed an injected defect: ${name}`); };
  await ev("LAB.defaultView();LAB.draw()"); await sleep(150);
  await ev("document.querySelectorAll('path.edge').forEach(p=>p.setAttribute('d',p.getAttribute('d').replace(/A[^LQM]*/g,'')))");
  need("hops removed from the drawn paths", await ev(EDGE_AUDIT), ["cross"]); await ev("LAB.draw()");
  await ev("(()=>{const p=document.querySelector('.edgeg path.edge');p.style.stroke=getComputedStyle(document.body).backgroundColor})()");
  need("an edge drawn in the background colour", await ev(EDGE_AUDIT), ["contrast", "arrowcol"]); await ev("LAB.draw()");
  await ev("(()=>{window.__keep=JSON.stringify(LAB.bundles.map(u=>u.pts));const u=LAB.bundles[0];const a=u.pts[0],b=u.pts.at(-1);u.pts=[a,[a[0],a[1]-4000],[b[0]+4000,a[1]-4000],[b[0]+4000,b[1]],b]})()");
  need("an edge that loops around the canvas", await ev(EDGE_AUDIT), ["ratio"]); await ev("(()=>{const k=JSON.parse(window.__keep);LAB.bundles.forEach((u,i)=>u.pts=k[i])})()");
  await ev("(()=>{window.__col=LAB.bundles.map(u=>[u.col,u.mk]);const m={};for(const u of LAB.bundles){if(u.cls==='call')continue;for(const id of [u.a,u.b]){if(m[id]&&m[id].p!==u.a+u.b){u.col=m[id].col;u.mk=m[id].mk;return}m[id]={p:u.a+u.b,col:u.col,mk:u.mk}}}})();LAB.draw()");
  need("two different pairs at one card in one colour", await ev(EDGE_AUDIT), ["hue"]); await ev("(()=>{LAB.bundles.forEach((u,i)=>{u.col=window.__col[i][0];u.mk=window.__col[i][1]})})();LAB.draw()");
  await ev("LAB.setScale(0.7,LAB.blocks[0].x+700,LAB.blocks[0].y+200)"); await sleep(150);
  need("a view that cuts a card at the screen edge", await ev(EDGE_AUDIT), ["clipped"]); await ev("LAB.defaultView();LAB.draw()");
  await ev("document.getElementById('top').insertAdjacentHTML('beforeend','<details id=\"rel\"><summary>Relations · 49</summary></details>')");
  need("a Relations drop-down put back", await ev(EDGE_AUDIT), ["rel"]); await ev("document.getElementById('rel').remove()");
}
const edgeOf = (id) => `document.querySelector('.edgeg[data-bd="${id}"] path.edge')`;
async function focusCheck(label, id) {
  await sleep(350);
  const r = await ev(`(()=>{const o={on:[],off:[],bad:[]};for(const g of document.querySelectorAll('.edgeg')){const p=g.querySelector('path.edge'),cs=getComputedStyle(g),mine=g.dataset.a===${JSON.stringify(id)}||g.dataset.b===${JSON.stringify(id)};const op=+cs.opacity,sw=parseFloat(getComputedStyle(p).strokeWidth);
    if(mine){o.on.push([op,sw]);if(op<.99||sw<3)o.bad.push('own edge '+g.dataset.bd+' opacity '+op+' width '+sw)}else{o.off.push([op,sw]);if(Math.abs(op-.25)>.03)o.bad.push('other edge '+g.dataset.bd+' opacity '+op)}}return o})()`);
  log(`[${label}] own edges ${r.on.length} (full, thick), others ${r.off.length} (25%)`);
  if (!r.on.length) fail(`${label}: no edge of the focused card`);
  for (const m of r.bad.slice(0, 5)) fail(`${label}: ${m}`);
}
// ===== run =====
await shot("1-default-fit"); const base = await audit("default fit"); await selfTest(); await selfTest2(); await coverage(); await ev("LAB.defaultView()");
log("blocks", await ev("LAB.blocks.length"), "bundles", await ev("LAB.bundles.length"));
// ===== lab 29D checks (run) =====
const pal = await ev(PALETTE_AUDIT); log("palette:", JSON.stringify(pal));
if (pal.n < 10 || pal.n > 12) fail("palette should have 10-12 hues: " + pal.n);
if (pal.min < 15) fail("two palette hues are too close in Lab (dE76 < 15): " + pal.min);
if (pal.callMin < 15) fail("the calls purple is too close to a palette hue: " + pal.callMin);
await edgeSelfTests();
const hues1 = (await ev(EDGE_AUDIT)).cols;
// reload: the same edge has the same colour
await send("Page.navigate", { url: "file://" + path.resolve(here, "../lab29d-standalone.html") }); await sleep(1500);
const dflt = await edgeAudit("default view (after reload)");
const hues2 = dflt.cols;
const diff = Object.keys(hues1).filter((k) => hues1[k] !== hues2[k]);
log("edges", Object.keys(hues2).length, "colour changed across reload:", diff.length); if (diff.length || !Object.keys(hues2).length) fail("edge colours are not stable across reloads");
if (dflt.counts.hues < 8) fail("too few distinct edge colours: " + dflt.counts.hues);
if (dflt.counts.scale < 0.5) fail("default zoom below 50%: " + dflt.counts.scale);
await shot("1-default-fit");
// core fully on screen at default zoom
const coreOut = await ev(`(()=>{const o=[];for(const b of LAB.coreBlocks()){const x=LAB.tx+b.x*LAB.scale,y=LAB.ty+b.y*LAB.scale,w=b.w*LAB.scale,h=b.h*LAB.scale;if(x<0||y<70&&false||x+w>innerWidth||y+h>innerHeight||y<0)o.push(b.id.split('/').slice(-2).join('/'))}return o})()`);
log("core cards outside the screen at default zoom:", coreOut.length); for (const m of coreOut) fail("core card cut off at default zoom: " + m);
// Map level at default zoom: every card shows its content at >= 11px (the audit's `small`) and at least two body lines
const dAud = await audit("default view 29D");
// map content of entities: attribute names and states when fewer than six
await ev("LAB.setScale(0.55,LAB.B[LAB.blocks.find(b=>b.id.includes('entity/loan')).id].x+175,LAB.B[LAB.blocks.find(b=>b.id.includes('entity/loan')).id].y+150)"); await sleep(200);
const ent = await ev(`(()=>{const o=[];for(const b of LAB.blocks.filter(b=>b.n.kind==='entity')){const at=Object.values(N).filter(n=>n.parent===b.id&&n.kind==='attribute'),st=Object.values(N).filter(n=>n.parent===b.id&&n.kind==='state');const g=document.querySelector('.blk[data-id="'+b.id+'"]');const txt=g?[...g.querySelectorAll('text')].map(t=>t.textContent).join(' | '):'';
 const need=at.length<6?[...at,...st]:st;o.push({id:b.id.split('/').pop(),level:LAB.level,n:at.length,missing:need.filter(n=>!txt.toLowerCase().includes(n.title?n.title.toLowerCase():n.key.toLowerCase())).map(n=>n.key),txt:txt.slice(0,160)})}return o})()`);
for (const e of ent) { log("entity at Map:", e.id, e.level, "attributes", e.n, "missing", JSON.stringify(e.missing)); if (e.level !== "map") fail("entity check not at map level"); if (e.missing.length) fail(`entity ${e.id} at Map does not show: ${e.missing.join(", ")}`); }
await shot("35-entity-map");
await ev("LAB.defaultView();LAB.draw()"); await sleep(150);
// presets by real mouse: Read centres on the selected card at flow level, Overview returns to the default
const btn = async (idn) => ev(`(()=>{const r=document.getElementById(${JSON.stringify(idn)}).getBoundingClientRect();return [r.left+r.width/2,r.top+r.height/2]})()`);
const defScale = await ev("LAB.scale");
let q = await titlePos("workflow/remind");
await mouse("mouseMoved", q[0], q[1], { button: "none" }); await mouse("mousePressed", q[0], q[1]); await mouse("mouseReleased", q[0], q[1]); await sleep(250);
log("selected for Read:", await ev("LAB.sel"));
let b0 = await btn("pv-read"); await mouse("mouseMoved", b0[0], b0[1], { button: "none" }); await mouse("mousePressed", b0[0], b0[1]); await mouse("mouseReleased", b0[0], b0[1]); await sleep(300);
const rs = await ev("[LAB.scale,LAB.level]"); log("after Read:", JSON.stringify(rs)); if (rs[1] === "map" || rs[0] < 0.75) fail("Read preset is not at flow level: " + rs);
await audit("read preset"); await shot("36-read-preset");
b0 = await btn("pv-overview"); await mouse("mouseMoved", b0[0], b0[1], { button: "none" }); await mouse("mousePressed", b0[0], b0[1]); await mouse("mouseReleased", b0[0], b0[1]); await sleep(300);
const os = await ev("LAB.scale"); log("after Overview:", os, "default was", defScale); if (Math.abs(os - defScale) > 0.005) fail("Overview did not return to the default zoom");
await ev("LAB.select(null)");
// a card of the entity at FLOW level shows attributes and lifecycle already (no Detail needed)
await centreOn("entity/loan", 0.8); await sleep(200);
const fl = await ev(`(()=>{const g=document.querySelector('.blk[data-id*="entity/loan"]');return{level:LAB.level,txt:[...g.querySelectorAll('text')].map(t=>t.textContent).join(' | '),life:!!g.querySelector('.lifecycle')}})()`);
log("entity Loan at 80%:", fl.level, "lifecycle", fl.life); if (fl.level !== "flow" || !fl.life || !/Renewals/i.test(fl.txt)) fail("entity at Flow level does not show attributes and lifecycle: " + JSON.stringify(fl));
// hover with the real mouse: its edges full and thick, all others 25%
await ev("LAB.defaultView();LAB.draw()"); await sleep(200);
let hp = await titlePos("actor/member");
await mouse("mouseMoved", hp[0], hp[1], { button: "none" }); await focusCheck("hover Member", "product/lending/actor/member"); await shot("37-hover-member");
await mouse("mouseMoved", 8, 600, { button: "none" }); await sleep(350);
const calm = await ev("[...document.querySelectorAll('.edgeg')].every(g=>+getComputedStyle(g).opacity>.99)"); if (!calm) fail("edges did not return to rest when the pointer left");
// select Member: highlight on the canvas, relations of this one entry in its card, no panel
await mouse("mousePressed", hp[0], hp[1]); await mouse("mouseReleased", hp[0], hp[1]); await sleep(250);
log("selected:", await ev("LAB.sel")); await mouse("mouseMoved", 8, 600, { button: "none" }); await focusCheck("selected Member", "product/lending/actor/member");
const cardInfo = await ev(`(()=>{const rows=[...document.querySelectorAll('#card .it[data-bdgo]')];const mine=new Set(LAB.bundles.filter(u=>u.a==='product/lending/actor/member'||u.b==='product/lending/actor/member').map(u=>u.id));return{rows:rows.length,foreign:rows.filter(r=>!mine.has(r.dataset.bdgo)).length,expected:LAB.bundles.filter(u=>mine.has(u.id)).reduce((n,u)=>n+u.items.length,0),label:document.querySelector('#card .sec label')?.textContent}})()`);
log("selection card connections:", JSON.stringify(cardInfo)); if (!cardInfo.rows || cardInfo.foreign || cardInfo.rows !== cardInfo.expected) fail("the selection card does not list exactly this entry's relations: " + JSON.stringify(cardInfo));
await edgeAudit("Member selected"); await audit("Member selected"); await shot("38-member-selected");
await send("Input.dispatchKeyEvent", { type: "keyDown", key: "Escape" }); await sleep(200);
// a crossing with its hop, zoomed in
const cx = await ev(`(()=>{const P=[];for(const a of LAB.bundles)for(const b of LAB.bundles){if(a===b)continue;for(let i=0;i<a.pts.length-1;i++)for(let j=0;j<b.pts.length-1;j++){const p=a.pts[i],q=a.pts[i+1],r=b.pts[j],s=b.pts[j+1];if(p[1]===q[1]&&r[0]===s[0]){const x=r[0],y=p[1];if(x>Math.min(p[0],q[0])&&x<Math.max(p[0],q[0])&&y>Math.min(r[1],s[1])&&y<Math.max(r[1],s[1]))P.push([x,y])}}}return P.length?P[Math.floor(P.length/2)]:null})()`);
log("crossing zoom at", JSON.stringify(cx)); if (!cx) fail("no crossing found to zoom on"); else { await ev(`LAB.setScale(1.6,${cx[0]},${cx[1]})`); await sleep(250); await shot("39-hop-crossing"); await edgeAudit("zoomed at a crossing", { quiet: true }); }
await ev("LAB.defaultView();LAB.draw()");

// real drag pans
const tx0 = await ev("LAB.tx"); await mouse("mouseMoved", 700, 880, { button: "none" }); await mouse("mousePressed", 700, 880);
for (let i = 1; i <= 6; i++) await mouse("mouseMoved", 700 + 20 * i, 880 - 10 * i, { buttons: 1 }); await mouse("mouseReleased", 820, 820); await sleep(200);
const dx = (await ev("LAB.tx")) - tx0; log("pan dx", dx); if (Math.abs(dx - 120) > 6) fail("drag did not pan by the drag distance: " + dx);
await ev("document.getElementById('fit').click()"); await sleep(300);
// real wheel zoom: out to the map level, then each level
await wheelTo(0.25); await audit("zoomed out 25%"); await shot("2-zoomed-out");
await ev("LAB.fit()"); await wheelTo(0.5); await audit("map 50%"); await shot("3-map");
await centreOn("workflow/borrow", 0.5); await wheelTo(1.0); await audit("flow 100% (wheel)"); await shot("4-flow");
await centreOn("workflow/borrow", 1.0, 0, 0); await shot("4b-flow-borrow");
await centreOn("workflow/borrow", 1.7); await wheelTo(1.7); await audit("detail 170% (wheel)"); await shot("5-detail-borrow");
for (const [sub, s, name, dx2, dy2] of [["actor/member", 0.5, "20-member-map", 0, 0], ["actor/member", 1.0, "21-member-flow", 0, 0], ["actor/member", 1.7, "22-member-detail", 0, 0], ["actor/mail-relay", 0.5, "23-relay-map", 0, 0], ["actor/mail-relay", 1.0, "24-relay-flow", 0, 0], ["actor/mail-relay", 1.7, "25-relay-detail", 0, 0], ["interface/borrow-page", 1.0, "26-iface-page-flow", 0, 0], ["interface/borrow-cli", 1.7, "27-iface-cli-detail", 0, 0], ["handler/lend", 1.0, "28-handler-flow", 0, 0], ["dependency/mailer", 1.7, "29-dependency-detail", 0, 0], ["rule/at-most", 1.7, "30-rule-detail", 0, 0], ["quantity/max-loans", 1.0, "31-quantity-flow", 0, 0], ["decision/late-fee", 1.7, "32-decision-detail", 0, 0], ["entity/loan", 0.5, "33-loan-map", 0, 0], ["entity/loan", 1.0, "34-loan-flow", 0, 0], ["workflow/remind", 1.6, "6-detail-remind", 0, 0], ["workflow/notify", 1.6, "6b-detail-notify", 0, 0], ["entity/loan", 1.5, "7-entity-loan-detail", 0, 0], ["actor/member", 1.2, "8-actor-card", 0, 0], ["goal/tools", 1.2, "9-goal-card", 0, 150], ["capability/lend", 1.2, "10-capability-card", 0, 0], ["workflow/notify", 1.0, "11-flow-notify", 0, 0]]) {
  await centreOn(sub, s, dx2, dy2); await sleep(200); await audit(name); await shot(name); }
// hover and click with the real mouse: a mention (one tooltip), a block (selection card), an edge, the relations panel
await ev("LAB.fit()"); await sleep(200);
let p = await blockPos("goal/tools");
await ev("LAB.defaultView();LAB.draw()"); await sleep(200); p = await titlePos("goal/tools");
const mp = await ev("(()=>{for(const e of document.querySelectorAll('.blk .mn text.mt')){const r=e.getBoundingClientRect();if(r.left>20&&r.right<1000&&r.top>90&&r.bottom<950&&document.elementFromPoint(r.left+r.width/2,r.top+r.height/2)===e)return [r.left+r.width/2,r.top+r.height/2]}})()");
await mouse("mouseMoved", mp[0], mp[1], { button: "none" }); await sleep(250);
const tipInfo = await ev("[document.querySelectorAll('#tip').length,getComputedStyle(document.getElementById('tip')).display,document.querySelectorAll('svg title').length].join()");
log("tooltip on a mention (count,display,svg titles):", tipInfo); if (tipInfo !== "1,block,0") fail("hover tooltip: expected one custom tooltip and no native titles in the svg: " + tipInfo);
await shot("11b-hover-mention");
await mouse("mousePressed", p[0], p[1]); await mouse("mouseReleased", p[0], p[1]); await sleep(300); await shot("12-selected-goal");
await audit("selected goal card open");
p = await titlePos("workflow/remind"); await mouse("mouseMoved", p[0], p[1], { button: "none" }); await mouse("mousePressed", p[0], p[1]); await mouse("mouseReleased", p[0], p[1]); await sleep(300);
const sel = await ev("LAB.sel"); log("selected after click", sel); if (!/remind/.test(sel || "")) fail("click did not select the Remind workflow");
await shot("13-selected-remind"); await audit("selected remind");
await mouse("mouseMoved", 5, 600, { button: "none" }); await send("Input.dispatchKeyEvent", { type: "keyDown", key: "Escape" }); await sleep(200);
await ev("LAB.fit()"); await sleep(200); await audit("default fit again");
// Loan badge: fields top to bottom with values
await centreOn("workflow/borrow", 1.7); const bo = await audit("detail (badge check)");
const loan = bo.badges.find((b) => b.target === "loan");
log("loan badge", JSON.stringify(loan));
if (!loan || loan.names.length < 3) fail("Loan badge does not list its fields"); else if (!loan.values.length) fail("Loan badge shows no values");
if (errs.length) for (const e of [...new Set(errs)]) fail("console: " + e);
log(fails.length ? `\n${fails.length} FAILURES` : "\nALL CHECKS PASSED");
proc.kill(); fs.rmSync(prof, { recursive: true, force: true });
process.exit(fails.length ? 1 : 0);
