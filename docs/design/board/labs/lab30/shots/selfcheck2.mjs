// Builder's own second probe (NOT the acceptance gate): hysteresis, last run, route stability, counters, hover and focus, text, titles, hops, defects.
// usage: node shots/selfcheck2.mjs [url-suffix]    e.g. "?defect=reroute-on-wheel"
import { launch } from "./cdp.mjs";
import path from "node:path";
import { fileURLToPath } from "node:url";
const here = path.dirname(fileURLToPath(import.meta.url));
const suffix = process.argv[2] || "";
const b = await launch();
await b.open("file://" + path.join(here, "../lab30a-standalone.html") + suffix);
const J = async (e) => { const r = await b.ev(e); try { return JSON.parse(r); } catch { return r; } };
const mouse = (type, x, y, o = {}) => b.send("Input.dispatchMouseEvent", { type, x, y, button: "left", clickCount: 1, ...o });
const wheel = (x, y, dy) => b.send("Input.dispatchMouseEvent", { type: "mouseWheel", x, y, deltaX: 0, deltaY: dy });
const out = {};
// hysteresis
out.hysteresis = await J(`(()=>{const r={};for(const [from,to,step,name] of [[0.40,0.52,0.005,'up'],[0.50,0.40,-0.005,'down']]){let prev=__board.setScale(from),flips=[];for(let s=from;step>0?s<=to:s>=to;s+=step){const nb=__board.setScale(s);if(nb!==prev){flips.push([Math.round(s*1e4)/1e4,prev+'>'+nb]);prev=nb}}r[name]=flips}return JSON.stringify(r)})()`);
// last run and head length, per band at its lo and mid
out.lastRun = await J(`(async()=>{const r={};for(const [bd,s] of [['names',.3],['map',.6],['flow',1],['detail',1.6]]){__board.setScale(s);await __board.settled();const u=__board.bands.find(x=>x.id===bd).u;let bad=[],n=0,minRun=1e9,headBad=[];
 for(const g of document.querySelectorAll('.edges.live .edge')){n++;const bodies=[...g.querySelectorAll('.edge-body')],last=bodies[bodies.length-1],pts=last.dataset.pts.split(' ').map(p=>p.split(',').map(Number));
  const a=pts[pts.length-2],t=pts[pts.length-1],run=Math.hypot(t[0]-a[0],t[1]-a[1]);minRun=Math.min(minRun,run/u);if(run<22*u-0.5)bad.push(g.dataset.edge+':'+Math.round(run/u*10)/10);
  const h=g.querySelector('.edge-head').getAttribute('d').match(/-?[\\d.]+/g).map(Number);const tip=[h[0],h[1]];if(Math.abs(tip[0]-t[0])>.5||Math.abs(tip[1]-t[1])>.5)headBad.push(g.dataset.edge);
  const hl=Math.hypot(h[2]-h[0],h[3]-h[1]);const bl=Math.hypot((h[2]+h[4])/2-h[0],(h[3]+h[5])/2-h[1]);if(Math.abs(bl-10*u)>.5)headBad.push(g.dataset.edge+':len'+Math.round(bl*100)/100)}
 r[bd]={edges:n,minLastPieceInU:Math.round(minRun*100)/100,tooShort:bad.slice(0,4),headBad:headBad.slice(0,4)}}return JSON.stringify(r)})()`);
// route stability: hash of every d at 5 scales inside flow, then after a pan
out.stability = await J(`(async()=>{const hash=()=>[...document.querySelectorAll('.edges.live .edge-body,.edges.live .edge-head')].map(e=>e.getAttribute('d')).join('|');const hs=[];for(const s of [0.8,0.9,1.0,1.2,1.3]){__board.setScale(s);await __board.settled();hs.push(hash().length+':'+hash().split('').reduce((a,c)=>(a*31+c.charCodeAt(0))|0,0))}
 const c=__board.getCamera();__board.setCamera({scale:c.scale,tx:c.tx-200,ty:c.ty+80});hs.push(hash().length+':'+hash().split('').reduce((a,c)=>(a*31+c.charCodeAt(0))|0,0));return JSON.stringify({allEqual:hs.every(h=>h===hs[0]),hs})})()`);
// counters over 20 real wheel ticks 0.80 -> 1.30 and a pan
await b.ev("__board.setScale(0.8)"); await b.ev("__board.settled()");
const c0 = await J("JSON.stringify(__board.counters)");
for (let i = 0; i < 20; i++) { await wheel(700, 500, -12); await b.sleep(15); }
await mouse("mouseMoved", 600, 400); await mouse("mousePressed", 600, 400); await mouse("mouseMoved", 520, 380); await mouse("mouseMoved", 450, 350); await mouse("mouseReleased", 450, 350);
out.wheel = { before: c0, after: await J("JSON.stringify(__board.counters)"), scale: await b.ev("__board.getCamera().scale"), band: await b.ev("__board.band()") };
// hover an edge: class only
await b.ev("__board.scene('borrow-100')"); await b.ev("__board.settled()");
const mid = await J(`(()=>{const hit=[...document.querySelectorAll('.edges.live .edge-hit')].find(h=>{const l=h.getTotalLength(),p=h.getPointAtLength(l/2),m=document.getElementById('vp').getScreenCTM();const x=m.a*p.x+m.e,y=m.d*p.y+m.f;return x>60&&x<1380&&y>80&&y<940});const l=hit.getTotalLength(),p=hit.getPointAtLength(l/2),m=document.getElementById('vp').getScreenCTM();
 window.__mut=[];new MutationObserver(rs=>{for(const r of rs)window.__mut.push([r.type,r.attributeName,r.addedNodes.length,r.removedNodes.length])}).observe(document.getElementById('vp'),{subtree:true,childList:true,attributes:true});
 return JSON.stringify({edge:hit.dataset.edge,x:m.a*p.x+m.e,y:m.d*p.y+m.f})})()`);
await mouse("mouseMoved", 5, 5); await b.sleep(50); await mouse("mouseMoved", mid.x, mid.y); await b.sleep(50);
out.hover = await J(`JSON.stringify({on:[...document.querySelectorAll('.edge.on')].map(e=>e.dataset.edge),dim:document.querySelectorAll('.dim').length,mut:window.__mut.filter(m=>!(m[0]==='attributes'&&m[1]==='class')||m[2]||m[3]).length,mutN:window.__mut.length,expect:${JSON.stringify(mid.edge)}})`);
// click a card, Esc
await mouse("mouseMoved", 5, 5);
const card = await J(`(()=>{const g=document.querySelector('.card[data-node$="/entity/loan"] .outline')||document.querySelector('.card .outline');const r=g.getBoundingClientRect();return JSON.stringify({x:r.left+r.width/2,y:r.top+r.height/2})})()`);
await b.ev("__board.scene('fit')"); await b.ev("__board.settled()");
const loan = await J(`(()=>{const g=document.querySelector('.card[data-node$="/entity/loan"] .outline');const r=g.getBoundingClientRect();return JSON.stringify({x:r.left+r.width/2,y:r.top+r.height/2})})()`);
await mouse("mouseMoved", loan.x, loan.y); await mouse("mousePressed", loan.x, loan.y); await mouse("mouseReleased", loan.x, loan.y); await b.sleep(80);
out.click = await J(`JSON.stringify({sel:[...document.querySelectorAll('.sel')].map(e=>e.dataset.node||e.dataset.edge),cards:document.querySelectorAll('.card').length,dimCards:document.querySelectorAll('.card.dim').length,dimEdges:document.querySelectorAll('.edge.dim').length,onEdges:document.querySelectorAll('.edge.on').length,edges:document.querySelectorAll('.edge').length,dimLabels:document.querySelectorAll('.label.dim').length,labels:document.querySelectorAll('.label').length,cam:__board.getCamera().scale})`);
await b.send("Input.dispatchKeyEvent", { type: "keyDown", key: "Escape", code: "Escape", windowsVirtualKeyCode: 27 }); await b.sleep(50);
out.esc = await J(`JSON.stringify({sel:document.querySelectorAll('.sel,.on,.dim').length,cam:__board.getCamera().scale})`);
// text: tspans joined == data-src, titles, per band
out.text = await J(`(async()=>{const r={};for(const [bd,s] of [['areas',.12],['names',.3],['map',.6],['flow',1],['detail',1.6]]){__board.setScale(s);await __board.settled();const bad=[];let n=0;
 for(const t of document.querySelectorAll('.content.live text.txt[data-src],.area-slot .content.live text.txt')){n++;const lines=[...t.querySelectorAll('tspan')].map(x=>x.textContent);const joined=lines.join(' ').replace(/- /g,'-').replace(/\\s+/g,' ').trim(),src=t.dataset.src.replace(/\\s+/g,' ').trim();if(joined!==src)bad.push(src.slice(0,30)+'|'+joined.slice(0,30));}
 const titles=[];for(const c of document.querySelectorAll('.card, .area')){const q=c.querySelector('text.txt[data-role="title"]');if(!q)titles.push(c.dataset.node||c.dataset.area);else{const fs=parseFloat(q.getAttribute('font-size'))*__board.getCamera().scale;if(fs<10.95)titles.push((c.dataset.node||c.dataset.area)+':'+fs.toFixed(1))}}
 r[bd]={texts:n,mismatch:bad.slice(0,3),noTitle:titles.length,sample:titles.slice(0,3)}}return JSON.stringify(r)})()`);
// hops: skeleton crossings vs edge-hop circles
out.hops = await J(`(async()=>{const r={};for(const [bd,s] of [['names',.3],['map',.6],['flow',1],['detail',1.6]]){__board.setScale(s);await __board.settled();const R=__board.routes();const segsH=[],segsV=[];
 for(const id in R){if(R[id].failed)continue;for(const pc of R[id].pieces)for(let i=0;i<pc.pts.length-1;i++){const a=pc.pts[i],b2=pc.pts[i+1];(a[1]===b2[1]?segsH:segsV).push({id,a,b:b2})}}
 let cross=0;for(const h of segsH)for(const v of segsV){if(h.id===v.id)continue;const x=v.a[0],y=h.a[1];if(x>Math.min(h.a[0],h.b[0])+1&&x<Math.max(h.a[0],h.b[0])-1&&y>Math.min(v.a[1],v.b[1])+1&&y<Math.max(v.a[1],v.b[1])-1)cross++}
 const hops=document.querySelectorAll('.edges.live .edge-hop').length,arcs=[...document.querySelectorAll('.edges.live .edge-body')].reduce((a,p)=>a+(p.getAttribute('d').match(/A/g)||[]).length,0);r[bd]={crossings:cross,hopCircles:hops,arcs}}return JSON.stringify(r)})()`);
console.log(JSON.stringify(out, null, 1).replace(/\\n/g, ""));
console.log("errors:", b.errs.slice(0, 5));
b.close();
