// ===== paint: draws what the tables say, nothing else. No measuring, no wrapping, no routing. A band change swaps content with a 150 ms cross-fade; zoom inside a band is the transform of #vp only. =====
const vp=document.getElementById('vp'),stageEl=document.getElementById('stage');
var HATS_ON=false;// stage 30D (hats.js) sets it; the hooks below are no-ops in A to C
const VIEW={camera:{scale:.3,tx:0,ty:0},band:null,hat:'all',layout:'product',lens:null,hover:null,selection:null,pinned:null};
let INFO={},FADE_MS=150,_settle=null,_waiters=[],_pending=false;
const a_=(k,v)=>` ${k}="${esc(v)}"`;
const ptsAttr=pts=>pts.map(p=>p.map(f2).join(',')).join(' ');
function partRects(node,band){const g=GEOM[band][node];let o='';
 for(const id in g.parts){if(id==='card')continue;const p=g.parts[id];o+=`<rect class="part-rect" data-node="${esc(node)}" data-part="${esc(id)}" x="${p.x}" y="${p.y}" width="${p.w}" height="${p.h}" fill="none" stroke="none" pointer-events="none"/>`}return o}
const contentHtml=(node,band)=>{const g=GEOM[band][node];return g.svg+partRects(node,band)+g.textSvg};
function edgeHtml(id,r){const first=r.members[0],ds=r.pieces.map(p=>p.d).join(''),s=`style="stroke:${r.col}"`;
 let o=`<g class="edge${r.call?' call':''}"${a_('data-edge',id)}${a_('data-from',r.fromAddr)}${a_('data-to',r.toAddr)}${a_('data-field',r.field)}${a_('data-from-node',r.fromNode)}${a_('data-to-node',r.toNode)}${r.rollup?a_('data-members',r.members.map(m=>m.from+'>'+m.field+'>'+m.to).join(',')):''}>`;
 r.pieces.forEach(pc=>{o+=`<path class="edge-body"${a_('data-edge',id)}${a_('data-piece',pc.kind)}${a_('data-pts',ptsAttr(pc.pts))} d="${pc.d}" ${s} vector-effect="non-scaling-stroke"/>`;
  for(const h of pc.hops)o+=`<circle class="edge-hop"${a_('data-edge',id)}${a_('data-over',h.over)} cx="${f2(h.at[0])}" cy="${f2(h.at[1])}" r="${f2(h.r)}" fill="none" pointer-events="none"/>`});
 o+=`<path class="edge-head"${a_('data-edge',id)} d="${r.head.d}" style="fill:${r.col}"/>`;
 const port=(e,end)=>`<circle class="port"${a_('data-node',e.node)}${a_('data-part',e.part)}${a_('data-port',e.side)}${a_('data-edge',id)}${a_('data-end',end)} cx="${f2(e.pt[0])}" cy="${f2(e.pt[1])}" r=".5" fill="none" pointer-events="none"/>`;
 o+=port(r.from,'from')+port(r.to,'to')+(r.join?port(r.join,'join'):'');
 return o+`<path class="edge-hit"${a_('data-edge',id)} d="${ds}" vector-effect="non-scaling-stroke"/></g>`}
function labelHtml(id,r,u){const l=r.label;if(!l)return'';const S=SZ(u);
 return `<g class="label"${a_('data-edge',id)}><rect class="chip" x="${l.x}" y="${l.y}" width="${l.w}" height="${l.h}" rx="${f2(S.chipH/3)}" style="stroke:${r.col}"/><text class="chip-text" x="${f2(l.x+l.w/2)}" y="${f2(l.y+l.h/2+S.chipText*.35)}" text-anchor="middle" font-size="${f2(S.chipText)}" style="font-size:${f2(S.chipText)}px;fill:${r.col}">${esc(l.text)}</text></g>`}
function areaContent(L,band){return L.areaTxt[band].map(t=>`<text class="txt area-title" data-node="${esc(t.id)}" data-part="card" data-role="title" data-src="${esc(t.src)}" data-lines="${t.lines.length}" x="${f2(t.x)}" y="${f2(t.y)}" font-size="${f2(t.px)}" style="font-size:${f2(t.px)}px;font-weight:700;fill:#4a5163">`+t.lines.map((l,i)=>`<tspan x="${f2(t.x)}" y="${f2(t.y+i*t.lh)}">${esc(l)}</tspan>`).join('')+'</text>')}
// the nodes that exist for the whole session: area frames, card groups with their outlines
function areaHtml(a){return `<g class="area"${a_('data-area',a.id)}><rect class="area-outline"${a_('data-node',a.id)} data-part="card" x="${a.x}" y="${a.y}" width="${a.w}" height="${a.h}" rx="${RAD}" vector-effect="non-scaling-stroke"/><g class="area-slot"></g></g>`}
function initPaint(){const L=LAYOUTS.product;let ar='',cd='';
 for(const a of L.areas)ar+=areaHtml(a);
 for(const b of blocks)cd+=cardHtml(b,L.rect[b.id]);
 vp.innerHTML=`<g id="g-areas">${ar}</g><g id="g-cards">${cd}</g><g id="g-lens"></g><g id="g-edges"></g><g id="g-labels"></g><g id="g-chips"></g>`}
function cardHtml(b,r){const i=INFO[b.id];
 return `<g class="card${i.frame?' frame':''}"${a_('data-node',b.id)}${a_('data-kind',b.n.kind)} transform="translate(${r.x},${r.y})"><rect class="outline"${a_('data-node',b.id)} data-part="card" x="0" y="0" width="${r.w}" height="${r.h}" rx="${RAD}" style="fill:${i.fill};stroke:${i.stroke}" vector-effect="non-scaling-stroke"/></g>`}
function swap(parent,html,cls,band,first){const g=document.createElementNS('http://www.w3.org/2000/svg','g');g.setAttribute('class',cls+(first?' live still':' live'));g.setAttribute('data-band',band);g.innerHTML=html;
 for(const o of [...parent.children])if(o.classList.contains(cls.split(' ')[0])&&o.classList.contains('live')){o.classList.remove('live','still');o.classList.add('out')}
 parent.appendChild(g)}
function paintBand(band,first=false){COUNT.paint++;const L=LAYOUTS.product,u=BAND[band].u,routes=ROUTES[VIEW.layout][band];
 for(const o of vp.querySelectorAll('.out'))o.remove();
 for(const g of vp.querySelectorAll('g.card'))if(!(HATS_ON&&hasLive(g,band)))swap(g,contentHtml(g.dataset.node,band),'content',band,first);
 const AC=areaContent(L,band);L.areas.forEach((a,i)=>{const ga=vp.querySelector(`g.area[data-area="${a.id}"]`);if(ga&&!(HATS_ON&&hasLive(ga.querySelector('.area-slot'),band)))swap(ga.querySelector('.area-slot'),AC[i],'content',band,first)});
 const ids=HATS_ON?hatRouteIds(band):Object.keys(routes).filter(k=>!routes[k].failed),rt=i=>HATS_ON?hatRoute(routes[i],band):routes[i];
 swap(vp.querySelector('#g-edges'),ids.map(i=>edgeHtml(i,rt(i))).join(''),'edges',band,first);
 swap(vp.querySelector('#g-labels'),ids.map(i=>labelHtml(i,routes[i],u)).join(''),'labels',band,first);
 if(HATS_ON)hatLayers(band,first);
 vp.dataset.band=band;clearTimeout(_settle);
 _pending=true;_settle=setTimeout(()=>{for(const o of vp.querySelectorAll('.out'))o.remove();_pending=false;const w=_waiters;_waiters=[];w.forEach(f=>f())},first?0:FADE_MS+20);
 if(typeof applyFocus==='function')applyFocus()}
const settled=()=>new Promise(r=>{if(_pending)_waiters.push(r);else r()});
