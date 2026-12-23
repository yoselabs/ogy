// ===== hats (stage 30D): PerspectiveSpec tables choose which kinds and links are drawn; nothing is forbidden, nothing is lost. =====
// A hat is a filter over tables built once: the card geometry, the layouts and the routes. Switching a hat paints from them; it measures and routes nothing
// (the first switch to a hat on the Joined layout builds that layout and its routes once, then they are cached like the Product ones).
HATS_ON=true;
PERSP.SPECS.all.layout='product';// my reading (README 30D): the default board stays the Product layout the earlier stages were checked on
const SPECS=PERSP.SPECS,HAT_IDS=['all','business','design','build','operate'];
const HAT_NAME={all:'All',business:'Business',design:'Design',build:'Build',operate:'Operate'};
const specOf=()=>SPECS[VIEW.hat];
const cardMode=(spec,id)=>{const n=N[id];return n?(spec.layerKinds?.[n.layer]?.[n.kind]??spec.kinds[n.kind]):'hidden'};
const shownIn=(spec,id)=>!!id&&!!B[id]&&cardMode(spec,id)==='card';
const NO_CHIPS=new Set(['names','areas']);// card chips are not drawn at Names and Areas (too small to read): the link lands in the quick look there
const keyOf=l=>l.s+'>'+l.f+'>'+l.t;
const nameOf=id=>N[id]?title(N[id]):id;
// ---- where one link lands in the hat on screen (CONTRACT C14): an arrow or roll-up, a chip on a card, or a quick-look line ----
function landing(spec,l,band,lid){
 if(DEFECT.dropField===l.f)return{kind:'lost'};
 const a=topOf[l.s],b=topOf[l.t],va=shownIn(spec,a),vb=shownIn(spec,b),mode=EFFECT_WORDS.includes(l.f)?'arrow':spec.links[l.f],rid=(ROUTE_IDX[lid+'|'+band]||new Map()).get(keyOf(l));
 if(mode==='arrow'||mode==='rollup'||mode==='inner'){
  if(!va||!vb)return{kind:'ql'};
  if(rid)return{kind:'edge',rid};
  return mode==='inner'||NO_CHIPS.has(band)?{kind:'ql'}:{kind:'chip',host:a};// same card, or no route: a chip on the card says it
 }
 if(mode==='chip')return (va||vb)&&!NO_CHIPS.has(band)?{kind:'chip',host:va?a:b}:{kind:'ql'};
 return{kind:'ql'}}
const LCACHE={};// per hat|layout|band: link key -> landing
function landings(band){const spec=specOf(),k=VIEW.hat+'|'+VIEW.layout+'|'+band;
 if(!LCACHE[k]){const m=new Map();for(const l of SCENE.links)m.set(keyOf(l),landing(spec,l,band,VIEW.layout));LCACHE[k]=m}return LCACHE[k]}
// what the quick look reads as "drawn": arrows and chips; its lines are everything else (quicklook.js reads SCENE.edges)
let _routing=false;const FULL_EDGES=SCENE.edges;
Object.defineProperty(SCENE,'edges',{get(){if(_routing||!VIEW.band)return FULL_EDGES;const ls=landings(VIEW.band);
 return SCENE.links.filter(l=>{const x=ls.get(keyOf(l));return x&&(x.kind==='edge'||x.kind==='chip')}).map(l=>({facts:[l]}))}});
{const cr=computeRoutes;computeRoutes=function(){_routing=true;try{return cr.apply(this,arguments)}finally{_routing=false}}}
// ---- the routes the hat draws: a route is drawn when one of its links lands on it; its members are those links ----
function hatRouteIds(band){const ls=landings(band),rs=ROUTES[VIEW.layout][band],out=[];
 for(const id in rs){const r=rs[id];if(r.failed)continue;if(r.members.some(e=>e.facts.some(f=>ls.get(keyOf(f))?.rid===id)))out.push(id)}return out}
function hatRoute(r,band){const ls=landings(band),mine=r.members.filter(e=>e.facts.some(f=>ls.get(keyOf(f))?.kind==='edge'));
 const e0=mine[0];return e0&&e0!==r.members[0]?{...r,members:mine,fromAddr:e0.from,toAddr:e0.to,field:e0.field}:{...r,members:mine}}
// ---- chips: one pill per field word on the hosting card, one dot per link (hover names the other end) ----
const CHIP_CACHE={},N0=Object.fromEntries(D.nodes.map(n=>[n.id,n])),AREA_LINKS=D.edges.filter(e=>N0[e.s]?.kind==='area'&&N0[e.t]?.kind==='area'&&e.f!==DEFECT.dropField);
function chipsHtml(band){const k=VIEW.hat+'|'+VIEW.layout+'|'+band;if(CHIP_CACHE[k]!==undefined)return CHIP_CACHE[k];
 const ls=landings(band),host={},u=BAND[band].u,S=SZ(u),L=LAYOUTS.product,px=11*u;
 for(const l of SCENE.links){const x=ls.get(keyOf(l));if(x?.kind!=='chip'||!L.rect[x.host])continue;const out=topOf[l.s]===x.host,other=out?l.t:l.s;((host[x.host]??={})[l.f]??=[]).push({l,other,out})}
 let o='';for(const h in host){const r=L.rect[h];let y=r.y+r.h+6*u;
  o+=`<g class="chips-of"${a_('data-node',h)}>`;
  for(const f of Object.keys(host[h]).sort()){const items=host[h][f],w=fieldWord(f),dot=3.5*u,tx=tw(w,px,600),pw=tx+2*S.chipPad+items.length*(2*dot+3*u),col=FIELD_HUE[f]||'#777';
   o+=`<rect class="lc-pill" x="${f2(r.x+4*u)}" y="${f2(y)}" width="${f2(pw)}" height="${f2(S.chipH)}" rx="${f2(S.chipH/3)}" style="stroke:${col}"/><text class="lc-text" x="${f2(r.x+4*u+S.chipPad)}" y="${f2(y+S.chipH/2+px*.35)}" font-size="${f2(px)}" style="font-size:${f2(px)}px;fill:${col}">${esc(w)}</text>`;
   items.forEach((it,i)=>{const cx=r.x+4*u+S.chipPad+tx+dot+3*u+i*(2*dot+3*u);
    o+=`<g class="link-chip"${a_('data-link',keyOf(it.l))}${a_('data-field',f)}${a_('data-node',h)}><circle cx="${f2(cx)}" cy="${f2(y+S.chipH/2)}" r="${f2(dot)}" style="fill:${col}"/><title>${esc(w+(it.out?' to ':' from ')+nameOf(it.other))}</title></g>`});
   y+=S.chipH+3*u}
  o+='</g>'}
 // links between areas (`unlike`): a pill under the area's title, on every band
 for(const a of L.areas){const t=L.areaTxt[band].find(q=>q.id===a.id),mine=AREA_LINKS.filter(l=>N0[l.s].area===a.id);let y=t.rect.y+t.rect.h+6*u;
  for(const f of [...new Set(mine.map(l=>l.f))].sort()){const items=mine.filter(l=>l.f===f),w=fieldWord(f),dot=3.5*u,tx=tw(w,px,600),pw=tx+2*S.chipPad+items.length*(2*dot+3*u),col=FIELD_HUE[f]||'#777';
   o+=`<g class="area-chips"><rect class="lc-pill" x="${f2(t.rect.x)}" y="${f2(y)}" width="${f2(pw)}" height="${f2(S.chipH)}" rx="${f2(S.chipH/3)}" style="stroke:${col}"/><text class="lc-text" x="${f2(t.rect.x+S.chipPad)}" y="${f2(y+S.chipH/2+px*.35)}" font-size="${f2(px)}" style="font-size:${f2(px)}px;fill:${col}">${esc(w)}</text>`;
   items.forEach((l,i)=>{o+=`<g class="link-chip"${a_('data-link',keyOf(l))}${a_('data-field',f)}${a_('data-node',a.id)}><circle cx="${f2(t.rect.x+S.chipPad+tx+dot+3*u+i*(2*dot+3*u))}" cy="${f2(y+S.chipH/2)}" r="${f2(dot)}" style="fill:${col}"/><title>${esc(w+' to '+(N0[l.t].says||N0[l.t].area))}</title></g>`});o+='</g>';y+=S.chipH+3*u}}
 return CHIP_CACHE[k]=o}
// ---- cards on screen: the hat's kinds, plus the selected card even when the hat hides it (a ghost, so nobody loses their place) ----
function wantCards(){const spec=specOf(),s=SELECT.card,out=new Map();
 for(const b of blocks)if(shownIn(spec,b.id))out.set(b.id,false);
 if(s&&B[s]&&!out.has(s))out.set(s,true);return out}
const cardEl=id=>vp.querySelector(`#g-cards>g.card:not(.out)[data-node="${id}"]`);
function syncCards(slide,oldRect){const L=LAYOUTS.product,want=wantCards(),band=VIEW.band;let changed=false;
 for(const el of vp.querySelectorAll('#g-cards>g.card:not(.out)'))if(!want.has(el.dataset.node)){el.classList.add('out');changed=true}
 for(const [id,ghost] of want){let el=cardEl(id);const r=L.rect[id],b=B[id];
  if(!el){const t=document.createElementNS('http://www.w3.org/2000/svg','g');t.innerHTML=cardHtml(b,r);el=t.firstElementChild;vp.querySelector('#g-cards').appendChild(el);el.classList.add('enter');changed=true;
   const c=document.createElementNS('http://www.w3.org/2000/svg','g');c.setAttribute('class','content live still');c.setAttribute('data-band',band);c.innerHTML=contentHtml(id,band);el.appendChild(c)}
  else{const t=`translate(${r.x},${r.y})`;if(el.getAttribute('transform')!==t){const o=oldRect&&oldRect[id];el.setAttribute('transform',t);if(slide&&o)el.animate([{transform:`translate(${o.x}px,${o.y}px)`},{transform:`translate(${r.x}px,${r.y}px)`}],{duration:300,easing:'ease-in-out'})}}
  if(el.classList.contains('ghost')!==ghost)el.classList.toggle('ghost',ghost)}
 return changed}
// the note: the card is hidden by this hat, but you selected it; it stays (ghost) and says so
function syncNote(){const s=SELECT.card,spec=specOf(),ghost=s&&B[s]&&!shownIn(spec,s);let n=document.querySelector('.ql-note');
 if(!ghost){if(n)n.remove();return}
 if(!n){n=document.createElement('div');n.className='ql-note';document.getElementById('stage').appendChild(n)}
 n.textContent=`${nameOf(s)} is not drawn in the ${HAT_NAME[VIEW.hat]} hat. It stays selected so you keep your place; its links are in the quick look.`}
// ---- the hat switch ----
function armSettle(ms){clearTimeout(_settle);_pending=true;_settle=setTimeout(()=>{for(const o of vp.querySelectorAll('.out'))o.remove();_pending=false;const w=_waiters;_waiters=[];w.forEach(f=>f())},ms)}
function setHat(h){if(!SPECS[h]||h===VIEW.hat)return VIEW.hat;
 const prevL=VIEW.layout,lid=SPECS[h].layout,sel=SELECT.card,oldRect=LT[prevL].rect;ensureLayout(lid);
 const c=VIEW.camera,anchor=sel&&LT[lid].rect[sel]&&oldRect[sel]?{dx:LT[lid].rect[sel].x-oldRect[sel].x,dy:LT[lid].rect[sel].y-oldRect[sel].y}:null;
 VIEW.hat=h;VIEW.layout=lid;if(VIEW.lens&&!lensOffered(VIEW.lens))VIEW.lens=null;
 if(lid!==prevL){// the layout changes: the selection stays under the same screen point; areas are redrawn
  if(anchor){VIEW.camera={scale:c.scale,tx:c.tx-anchor.dx*c.scale,ty:c.ty-anchor.dy*c.scale};applyCamera()}}
 // an area frame is drawn while one of its cards is (business has no software, so no software frame)
 const spec=specOf();vp.querySelector('#g-areas').innerHTML=LAYOUTS.product.areas.filter(a=>blocks.some(b=>b.n.area===a.id&&shownIn(spec,b.id))).map(areaHtml).join('')
 if(DEFECT.clearSelectionOnHat)clearAll();
 paintBand(VIEW.band,false);syncCards(lid!==prevL,oldRect);lensClasses();armSettle(380);syncNote();hatBar();return VIEW.hat}
// at a band change or a hat change: chips and the lens marks go with the band's content
function hatLayers(band,first){// the area frame is the drawn border of an area's arrows at the Areas band only (C1 reads `.outline`); behind the cards it is a backdrop (C12 would count a card inside it as overlap)
 for(const r of vp.querySelectorAll('rect.area-outline'))r.classList.toggle('outline',band==='areas');
 swap(vp.querySelector('#g-chips'),chipsHtml(band),'chips',band,first);swap(vp.querySelector('#g-lens'),lensHtml(band),'lens',band,first);lensClasses();lensPanel()}
function hasLive(g,band){return !!g.querySelector(':scope>.content.live[data-band="'+band+'"]')}
// quick look and focus: an address of a step or row selects its card; a hidden card selected stays drawn as a ghost
{const _s=select;select=function(a){const c=a&&!B[a]&&topOf[a]&&B[topOf[a]]?topOf[a]:a;return _s(c)};window.__board.select=select;
 let seen=null;const _af=applyFocus;applyFocus=function(){_af.apply(this,arguments);if(seen!==SELECT.card){seen=SELECT.card;syncCards(false,null);syncNote()}}}
// ---- window.__board: the hat, the lens, what is on screen, the sixth scene ----
{const _scene=window.__board.scene;delete PENDING['design-coverage'];
 for(const f of PERSP.FIELDS)if(!FIELD_HUE[f])FIELD_HUE[f]=PALETTE[(PERSP.FIELDS.indexOf(f)*5)%PALETTE.length];
 Object.assign(window.__board,{
  hat(h){if(h!==undefined)setHat(h);return VIEW.hat},
  lens(l){if(l!==undefined)setLens(l);return VIEW.lens},
  nodes:()=>[...LAYOUTS.product.areas.map(a=>({id:a.id,kind:'area',parent:null,rect:{x:a.x,y:a.y,w:a.w,h:a.h}})),
   ...[...vp.querySelectorAll('#g-cards>g.card:not(.out)')].map(el=>{const id=el.dataset.node;return{id,kind:B[id].n.kind,parent:B[id].n.area,rect:{...LAYOUTS.product.rect[id]}}})],
  scene(name){if(name==='design-coverage'){clearAll();setHat('design');setLens('coverage');setCamera(cameraAt(.5,2000,1150),true);return state()}
   setLens(null);setHat('all');return _scene.call(this,name)},
  hats:HAT_IDS,warm:()=>ensureLayout('joined')});
 SCENES['design-coverage']=()=>cameraAt(.5,2000,1150);if((location.hash.match(/scene=([\w-]+)/)||[])[1]==='design-coverage')READY.then(()=>window.__board.scene('design-coverage'));
 window.addEventListener('keydown',e=>{const i='12345'.indexOf(e.key);if(i>=0&&!e.ctrlKey&&!e.metaKey&&!e.altKey)setHat(HAT_IDS[i])});}
// ?defect=panel-fixed-detail (C13): the panel claims the Detail level whatever the canvas shows. Done from outside quicklook.js, which this stage does not edit.
if(DEFECT.panelFixedDetail&&typeof qlSync==='function'){const _q=qlSync;qlSync=function(){_q.apply(this,arguments);for(const p of document.querySelectorAll('#quicklook,#quicklook-pinned'))if(p.dataset.band)p.dataset.band='detail'}}
