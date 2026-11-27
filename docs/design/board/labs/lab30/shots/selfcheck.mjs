// The builder's own quick probe (NOT the acceptance gate: bead .5's harness is). Zooms 20..170%, measures every arrow end against the drawn page.
// usage: node shots/selfcheck.mjs [file] [url-suffix]
import { launch } from "./cdp.mjs";
import path from "node:path";
import { fileURLToPath } from "node:url";
const here = path.dirname(fileURLToPath(import.meta.url));
const file = process.argv[2] || "../lab30a-standalone.html", suffix = process.argv[3] || "";
const b = await launch();
await b.open("file://" + path.join(here, file) + suffix);
const PROBE = `(async (s)=>{
 __board.setScale(s);await __board.settled();
 const vp=document.getElementById('vp'),stage=document.getElementById('stage').getBoundingClientRect();
 const ctm=vp.getScreenCTM();const P=(x,y)=>({x:ctm.a*x+ctm.e,y:ctm.d*y+ctm.f});
 const rectOf=(node,part)=>{const q=part==='card'?'rect.outline[data-node="'+node+'"][data-part="card"]':'rect.part-rect[data-node="'+node+'"][data-part="'+part+'"]';const e=document.querySelector((part==='card'?'':'.content.live ')+q);return e?e.getBoundingClientRect():null};
 const slotOf=p=>{const m=/^(step|end)\\/[^/]+/.exec(p);return m?m[0]:p};
 const res={zoom:s,band:__board.band(),edges:0,tipErr:[],startErr:[],rowSpan:[],lastRun:[],noRect:0,off:[]};
 for(const g of document.querySelectorAll('.edges.live .edge')){res.edges++;const id=g.dataset.edge;
  const bodies=[...g.querySelectorAll('.edge-body')],head=g.querySelector('.edge-head');
  const first=bodies[0],last=bodies[bodies.length-1];
  const sp=first.getPointAtLength(0),tipM=/M([-\\d.]+),([-\\d.]+)/.exec(head.getAttribute('d'));
  const check=(pt,end,isTip)=>{const port=g.querySelector('.port[data-end="'+end+'"]');if(!port)return;const node=port.dataset.node,part=port.dataset.part,side=port.dataset.port;
   const sc=P(pt.x,pt.y);const isRow=part.split('/').length>2;const r=rectOf(node,isRow?slotOf(part):part);if(!r){res.noRect++;return}
   const err=side==='E'?Math.abs(sc.x-r.right):side==='W'?Math.abs(sc.x-r.left):side==='N'?Math.abs(sc.y-r.top):Math.abs(sc.y-r.bottom);
   const along=(side==='E'||side==='W')?[r.top,r.bottom,sc.y]:[r.left,r.right,sc.x];const inside=along[2]>=along[0]-1&&along[2]<=along[1]+1;
   (isTip?res.tipErr:res.startErr).push(err);if(!inside)res.off.push(id+':'+end+':'+part);
   if(isRow){const rr=rectOf(node,part);if(rr){const y=sc.y;res.rowSpan.push(y>=rr.top-1&&y<=rr.bottom+1?0:Math.min(Math.abs(y-rr.top),Math.abs(y-rr.bottom)))}}};
  check(sp,'from',false);check({x:+tipM[1],y:+tipM[2]},'to',true);
  // last straight run: from the end of the last Q/A to the final point (to the base), plus the head
  const d=last.getAttribute('d'),segs=d.split(/(?=[MLQA])/),lastL=segs[segs.length-1],prev=segs[segs.length-2];
  const nums=t=>t.slice(1).split(/[ ,]+/).filter(Boolean).map(Number);const endPrev=nums(prev).slice(-2),endL=nums(lastL).slice(-2);
  res.lastRun.push(Math.hypot(endL[0]-endPrev[0],endL[1]-endPrev[1])+ (head?+head.getAttribute('data-len')||0:0));
 }
 const mx=a=>a.length?Math.round(Math.max(...a)*100)/100:0;
 return JSON.stringify({zoom:s,band:res.band,edges:res.edges,maxTipErrPx:mx(res.tipErr),maxStartErrPx:mx(res.startErr),maxRowSpanErrPx:mx(res.rowSpan),rowEnds:res.rowSpan.length,noRect:res.noRect,offExtent:res.off.slice(0,5),nOff:res.off.length})
})`;
for (const z of (process.env.ZOOMS || "0.2,0.33,0.48,0.8,1.0,1.27,1.7").split(",").map(Number)) console.log(await b.ev(`(${PROBE})(${z})`));
// outline stability: world rect of every outline across all five bands (2 decimals)
console.log("outline stability:", await b.ev(`(async()=>{const rect=()=>{const vp=document.getElementById('vp'),c=vp.getScreenCTM();return [...document.querySelectorAll('.card .outline')].map(o=>{const r=o.getBoundingClientRect();return [o.dataset.node,[(r.left-c.e)/c.a,(r.top-c.f)/c.d,r.width/c.a,r.height/c.d].map(v=>Math.round(v*100)/100).join(',')]})};
 const a={};for(const s of [0.12,0.33,0.6,1,1.7]){__board.setScale(s);await __board.settled();a[s]=rect()}
 const out=[];a[0.12].forEach((r,i)=>{for(const s in a)if(a[s][i][1]!==r[1])out.push([r[0],s,r[1],a[s][i][1]])});return out.length?'DIFFERENT '+JSON.stringify(out.slice(0,3)):'same in all 5 bands ('+a[0.12].length+' cards)'})()`));
console.log("errors:", b.errs.slice(0, 5));
b.close();
