// ===== quick look (stage 30C): the SAME card from the geometry table, one band deeper than the canvas, in a popover beside the card.
// Reads GEOM, LAYOUTS, SCENE only; never measures, wraps or routes. Hooks in by wrapping applyCamera and applyFocus (no edits elsewhere).
const QLV=['areas','names','map','flow','detail','facts'];
const QL={off:0,pin:null,hist:[],hoverNode:null,hoverTimer:null,selSeen:null,area:null,bandSeen:null};
const QL_HOVER_MS=300,QL_HIST=20;
const qlEl=(id)=>{let e=document.getElementById(id);if(!e){e=document.createElement('div');e.id=id;e.className='ql';e.style.display='none';document.body.appendChild(e)}return e};
const qlArea=id=>LAYOUTS.product.areas.find(a=>a.id===id);
const qlRect=id=>LAYOUTS.product.rect[id]||qlArea(id);
const qlOk=id=>!!(id&&(B[id]||qlArea(id)));
const qlIdx=()=>Math.max(1,Math.min(5,Math.max(1,BAND[VIEW.band].i+1)+QL.off));
const qlBand=()=>QLV[qlIdx()];
// links of this card that the arrows do not draw (the hat's spec says chip / quicklook / inner / none); at the facts level every link of the card
function qlLinks(node,all){const arrow=new Set(SCENE.edges.flatMap(e=>e.facts.map(f=>f.s+'>'+f.f+'>'+f.t)));
 return SCENE.links.filter(l=>(topOf[l.s]===node||topOf[l.t]===node)&&N[l.s]&&N[l.t]&&(all||!arrow.has(l.s+'>'+l.f+'>'+l.t)))}
function qlLinkHtml(l,node){const out=topOf[l.s]===node,other=out?l.t:l.s;
 return `<div class="ql-link" data-link="${esc(l.s+'>'+l.f+'>'+l.t)}" data-dir="${out?'out':'in'}">${out?'':'<span class="ql-dir">from</span> '}<span class="ql-f">${esc(fieldWord(l.f))}</span> ${out?'<span class="ql-dir">to</span> ':''}${mnHtml(other)}</div>`}
function qlCardSvg(node,band,s){const g=GEOM[band][node],i=INFO[node];if(!g)return'';
 return `<svg class="ql-svg" style="width:${f2(g.w*s)}px;height:${f2(g.h*s)}px;max-width:none" width="${f2(g.w*s)}" height="${f2(g.h*s)}" viewBox="0 0 ${g.w} ${g.h}"><g class="card${i.frame?' frame':''}" data-node="${esc(node)}" data-kind="${esc(i.kind)}"><rect class="outline" x="0" y="0" width="${g.w}" height="${g.h}" rx="${RAD}" style="fill:${i.fill};stroke:${i.stroke}" vector-effect="non-scaling-stroke"/><g class="content">${contentHtml(node,band)}</g></g></svg>`}
function qlAreaBody(a,band){const ms=blocks.filter(b=>b.n.area===a.id);
 return `<div class="ql-facts"><div class="ql-says">${esc(a.says||'')}</div><div class="ql-meta">${ms.length} cards in this area, at the ${band} level of detail</div></div><div class="ql-links"><div class="ql-lh">Cards in this area</div>${ms.map(b=>`<div class="ql-link" data-node="${esc(b.id)}">${mnHtml(b.id)}</div>`).join('')}</div>`}
function qlBody(node,band,hover){if(qlArea(node))return qlAreaBody(qlArea(node),band);const n=N[node],all=band==='facts',ls=qlLinks(node,all);let o='';
 if(all)o+=`<div class="ql-facts">${n.says?`<div class="ql-says">${esc(cap(n.says))}</div>`:''}<div class="ql-meta">${esc(n.kind)}${n.status?' · '+esc(n.status):''}</div></div>`;
 else{const g=GEOM[band][node],W=stageEl.clientWidth,H=stageEl.clientHeight,mw=Math.round(.7*W)-24,mh=Math.round(.7*H)-130,lo=BAND[band].lo;
  // sized to the card: its reading scale, shrunk to fit the box (70% of the stage) but never under 70% of that scale; beyond that it scrolls
  const sc=Math.max(.7*lo,Math.min(lo,mw/g.w,mh/g.h));
  o+=`<div class="ql-scroll" style="max-width:${mw}px;max-height:${mh}px">${qlCardSvg(node,band,sc)}</div>`};
 if(ls.length&&!hover)o+=`<div class="ql-links"><div class="ql-lh">${all?'Every link of this card':'Links the canvas does not draw'}</div>${ls.map(l=>qlLinkHtml(l,node)).join('')}</div>`;
 return o}
const qlName=id=>qlArea(id)?`<span class="mn k-area"><span class="mt">${esc(qlArea(id).title||id)}</span></span>`:mnHtml(id);
function qlHead(node,band,hover){const pinned=QL.pin===node;
 if(hover)return`<div class="ql-head">${qlName(node)}<span class="ql-band">${band}</span></div>`;
 return `<div class="ql-head">${qlName(node)}<span class="ql-band">${band}</span><span class="ql-sp"></span><button class="ql-step" data-dir="-1" title="Look one band up (canvas stays)">&minus;</button><button class="ql-step" data-dir="1" title="Look one band down (canvas stays)">+</button><button class="ql-zoom" title="Zoom the canvas to this card (Enter); Backspace goes back">Zoom to this</button><button class="ql-pin${pinned?' on':''}" title="Keep this card open">${pinned?'Pinned':'Pin'}</button><button class="ql-close" title="Close (Esc)">&times;</button></div>`}
// beside the card, following the camera: right of it if there is room, else left, else the stage's bottom right
function qlPlace(el,node){const r=qlRect(node),c=VIEW.camera,W=stageEl.clientWidth,H=stageEl.clientHeight,s=c.scale;
 const l=c.tx+r.x*s,t=c.ty+r.y*s,rr=l+r.w*s,w=el.offsetWidth,h=el.offsetHeight,gap=12;let x;
 if(rr+gap+w<=W-8)x=rr+gap;else if(l-gap-w>=8)x=l-gap-w;else x=W-w-8;
 x=Math.max(8,Math.min(W-w-8,x));// a card scrolled out of view keeps its panel on screen
 const y=Math.max(54,Math.min(H-h-8,t));el.style.left=Math.round(x)+'px';el.style.top=Math.round(y)+'px'}
function qlShow(el,node,hover){if(!qlOk(node)){el.style.display='none';el.dataset.node='';el.dataset.key='';return}
 const band=qlBand(),key=node+'|'+band+'|'+QL.pin;
 if(el.dataset.key!==key){el.dataset.key=key;el.dataset.node=node;el.dataset.band=band;
  el.className='ql'+(hover?' ql-hover':'')+(el.id==='quicklook-pinned'?' ql-pinned':'');el.innerHTML=qlHead(node,band,hover)+qlBody(node,band,hover)}
 el.style.display='flex';qlPlace(el,node)}
function qlSync(){const pn=qlEl('quicklook'),pp=qlEl('quicklook-pinned'),hv=qlEl('qlhover');
 const sel=VIEW.selection;if(QL.selSeen!==sel||QL.bandSeen!==VIEW.band){QL.off=0;QL.selSeen=sel;QL.bandSeen=VIEW.band}
 qlShow(pp,QL.pin,false);qlShow(pn,sel&&sel!==QL.pin?sel:null,false);
 const h=QL.hoverNode;qlShow(hv,h&&h!==sel&&h!==QL.pin?h:null,true)}
// the camera that fits the card at the band the panel shows; the one before it goes on a history of 20, exact numbers
function qlZoomTo(node){const r=qlRect(node);if(!r)return;const q=qlBand(),b=BAND[q==='facts'?'detail':q],W=stageEl.clientWidth,H=stageEl.clientHeight;
 const fitS=Math.min((W-120)/r.w,(H-140)/r.h);let s=Math.max(b.lo*1.06,Math.min(fitS,b.hi*.92));
 const cur=VIEW.camera,tx=W/2-(r.x+r.w/2)*s,ty=H/2-(r.y+r.h/2)*s;
 // the camera already shows the card exactly there: go to the band's reading scale instead, so the button always does something
 if(Math.abs(cur.scale-s)<1e-6&&Math.abs(cur.tx-tx)<1e-6&&Math.abs(cur.ty-ty)<1e-6)s=Math.abs(cur.scale-b.lo*1.06)>1e-6?b.lo*1.06:b.hi*.92;
 QL.hist.push(getCamera());if(QL.hist.length>QL_HIST)QL.hist.shift();
 setCamera({scale:s,tx:W/2-(r.x+r.w/2)*s,ty:H/2-(r.y+r.h/2)*s})}
function qlBack(){const c=QL.hist.pop();if(c)setCamera(c)}
function qlClick(e){const t=e.target,el=t.closest&&t.closest('.ql');if(!el)return;const b=t.closest('button'),mn=t.closest('[data-goto]'),node=el.dataset.node;
 if(b&&b.classList.contains('ql-zoom'))qlZoomTo(node);
 else if(b&&b.classList.contains('ql-pin')){QL.pin=QL.pin===node?null:node;qlSync()}
 else if(b&&b.classList.contains('ql-close')){if(QL.pin===node)QL.pin=null;else clearAll();qlSync()}
 else if(b&&b.classList.contains('ql-step')){const o=QL.off,n=BAND[VIEW.band].i+1+o+(+b.dataset.dir);if(n>=1&&n<=5)QL.off=o+(+b.dataset.dir);qlSync()}
 else if(mn&&B[mn.dataset.goto]){select(mn.dataset.goto)}}
// an area can be looked at too (select(area) is how a check reaches it at Areas); it highlights nothing and dims nothing
const _af=applyFocus;applyFocus=function(){if(SELECT.card||SELECT.edge)QL.area=null;_af.apply(this,arguments);if(QL.area)VIEW.selection=QL.area;qlSync()};
const _sel=select;select=function(a){if(qlArea(a)){QL.area=a;SELECT.card=null;SELECT.edge=null;applyFocus();return VIEW.selection}QL.area=null;return _sel(a)};
const _clr=clearAll;clearAll=function(){QL.area=null;_clr()};
const _ac=applyCamera;applyCamera=function(){_ac.apply(this,arguments);qlSync()};
{const cardOf=e=>{const c=e.target.closest&&e.target.closest('.card');return c?c.dataset.node:null};
 const unhover=()=>{clearTimeout(QL.hoverTimer);if(QL.hoverNode){QL.hoverNode=null;qlSync()}};
 vp.addEventListener('mouseover',e=>{const n=cardOf(e);if(n===QL.hoverNode)return;unhover();
  if(n)QL.hoverTimer=setTimeout(()=>{QL.hoverNode=n;qlSync()},QL_HOVER_MS)});
 vp.addEventListener('mouseout',e=>{if(!e.relatedTarget||!vp.contains(e.relatedTarget))unhover()});
 window.addEventListener('mousedown',unhover,true);
 document.addEventListener('click',qlClick);
 window.addEventListener('keydown',e=>{const k=e.key;
  if(k==='Escape'){QL.pin=null;unhover();qlSync()}
  else if(k==='Enter'&&VIEW.selection){e.preventDefault();qlZoomTo(VIEW.selection)}
  else if(k==='Backspace'&&QL.hist.length){e.preventDefault();qlBack()}
  // Space on the hovered (else the selected) card opens its panel at once; on a card whose panel is open it pins it
  else if(k===' '&&!e.repeat){const n=QL.hoverNode||VIEW.selection;if(qlOk(n)){e.preventDefault();if(VIEW.selection!==n)select(n);else QL.pin=QL.pin===n?null:n;unhover();qlSync()}}})}
window.__board.select=select;// board-api captured the first select; point it at the wrapped one
Object.defineProperty(window.__board,"pinned",{get:()=>QL.pin});
