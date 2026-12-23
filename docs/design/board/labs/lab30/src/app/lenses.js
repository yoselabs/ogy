// ===== lenses (stage 30D): recolour the board in place. Nothing moves; marks sit in their own layer over the cards, from the same tables. =====
// coverage: steps nothing carries (red dashed hole). waiting: what waits for the owner's answer (amber). workflow: one workflow's steps in order, with what carries them.
const LENS_IMPL=['coverage','waiting','workflow'],LENS_NAME={coverage:'Coverage',waiting:'Waiting',workflow:'One workflow'};
const lensBase=l=>String(l).split(':')[0];
const lensOffered=l=>l===null||(LENS_IMPL.includes(lensBase(l))&&specOf().lenses.includes(lensBase(l)));
const stepPart=(frame,id)=>pid(id,frame);
const underStep=id=>{let n=N[id];while(n&&n.kind!=='step')n=N[n.parent];return n?n.id:null};
// ---- the lens facts, computed once from the model (not from the picture) ----
const carriers=id=>{const out=new Set();for(const x of Object.keys(N))if(x===id||x.startsWith(id+'/'))for(const f of ['serves','performs'])for(const s of rev(f,x))out.add(s);return out};
const COVER=(()=>{const per={};
 for(const sid in scr){const S=scr[sid];if(S.end)continue;const frame=S.frame,car=carriers(sid);
  const rows=kidsOf(sid,['choice','case','timeout']).map(r=>({id:r.id,by:[...carriers(r.id)]}));const some=rows.some(r=>r.by.length);
  (per[frame]??=[]).push({id:sid,frame,carried:car.size>0,by:[...car],rows:some?rows.filter(r=>!r.by.length).map(r=>r.id):[]})}
 return per})();
const WAIT=(()=>{const decs=D.nodes.filter(n=>n.kind==='decision'&&!to(n.id,'chose').length).map(n=>n.id),steps=[],cards=new Set(decs.map(d=>topOf[d])),seen=new Set(),reasons={};
 for(const d of decs)for(const t of to(d,'sets')){cards.add(topOf[t]);
  const who=[...E.filter(e=>e.t===t&&!['sets','chose','because'].includes(e.f)).map(e=>e.s),...D.nodes.filter(n=>(n.reads||[]).includes(t)).map(n=>n.id)];
  for(const x of who){const s=underStep(x);if(!s||seen.has(s))continue;seen.add(s);steps.push({id:s,frame:scr[s]?.frame,dec:d,row:x!==s?x:null})}}
 return{decs,steps,cards}})();
const firstFrame=()=>{const L=LAYOUTS.product;return Object.values(B).filter(b=>b.type==='frame'&&b.n.layer==='product').sort((a,b)=>L.rect[a.id].y-L.rect[b.id].y||L.rect[a.id].x-L.rect[b.id].x)[0].id};
function lensFrame(){const l=VIEW.lens;if(l&&l.startsWith('workflow:')&&B[l.slice(9)])return l.slice(9);const s=SELECT.card;return s&&B[s]?.type==='frame'?s:firstFrame()}
const flowSteps=f=>Object.values(scr).filter(S=>S.frame===f&&!S.end).sort((a,b)=>a.rank-b.rank||a.ly-b.ly);
// ---- marks ----
function lensHtml(band){const l=VIEW.lens;if(!l)return'';const b0=lensBase(l),L=LAYOUTS.product,u=BAND[band].u,S=SZ(u),px=11*u,want=wantCards(),parts=band==='flow'||band==='detail';
 const box=(node,part)=>{const r=L.rect[node],p=part&&GEOM[band][node].parts[part];return p?{x:r.x+p.x,y:r.y+p.y,w:p.w,h:p.h}:r};
 const mk=(cls,node,part,tip)=>{if(!want.has(node)||!L.rect[node])return'';const r=box(node,part);return`<rect class="lens-mark ${cls}"${a_('data-node',node)}${a_('data-part',part||'card')} x="${f2(r.x)}" y="${f2(r.y)}" width="${f2(r.w)}" height="${f2(r.h)}" rx="${f2(6*u)}" vector-effect="non-scaling-stroke">${tip?`<title>${esc(tip)}</title>`:''}</rect>`};
 const pill=(cls,node,text,part)=>{if(!want.has(node)||!L.rect[node])return'';const r=box(node,part),w=tw(text,px,600)+2*S.chipPad;
  return`<g class="lens-pill ${cls}"><rect x="${f2(r.x+r.w-w)}" y="${f2(r.y-S.chipH-4*u)}" width="${f2(w)}" height="${f2(S.chipH)}" rx="${f2(S.chipH/3)}"/><text x="${f2(r.x+r.w-w/2)}" y="${f2(r.y-4*u-S.chipH/2+px*.35)}" text-anchor="middle" font-size="${f2(px)}" style="font-size:${f2(px)}px">${esc(text)}</text></g>`};
 const badge=(node,part,n)=>{if(!want.has(node)||!L.rect[node])return'';const r=box(node,part),rad=8*u;
  return`<g class="lens-badge"><circle cx="${f2(r.x)}" cy="${f2(r.y)}" r="${f2(rad)}"/><text x="${f2(r.x)}" y="${f2(r.y+px*.35)}" text-anchor="middle" font-size="${f2(px)}" style="font-size:${f2(px)}px">${n}</text></g>`};
 let o='';
 if(b0==='coverage'){for(const f in COVER){if(!want.has(f))continue;const sts=COVER[f],bad=sts.filter(s=>!s.carried);
   if(parts){for(const s of sts){const p=stepPart(f,s.id);o+=mk(s.carried?'m-ok':'m-gap',f,p,s.carried?nameOf(s.id)+' is carried':nameOf(s.id)+': nothing carries this step');for(const r of s.rows)o+=mk('m-gap m-row',f,stepPart(f,r),nameOf(r)+': nothing carries this row')}}
   else if(bad.length)o+=mk('m-gap',f,null)+pill('m-gap',f,`${bad.length} of ${sts.length} steps not carried`)}}
 else if(b0==='waiting'){for(const c of WAIT.cards)o+=mk('m-wait',c,null)+pill('m-wait',c,'waits for your answer');
  for(const w of WAIT.steps){if(parts)o+=mk('m-wait',w.frame,stepPart(w.frame,w.id),nameOf(w.id)+' waits for: '+nameOf(w.dec))+(w.row?mk('m-wait m-row',w.frame,stepPart(w.frame,w.row),nameOf(w.row)):'');
   }
  if(!parts)for(const f of new Set(WAIT.steps.map(w=>w.frame)))o+=mk('m-wait',f,null)+pill('m-wait',f,`${WAIT.steps.filter(w=>w.frame===f).length} step waits for an answer`)}
 else if(b0==='workflow'){const f=lensFrame();o+=mk('m-flow',f,null);flowSteps(f).forEach((s,i)=>{if(parts)o+=mk('m-flow',f,stepPart(f,s.id))+badge(f,stepPart(f,s.id),i+1)});
  if(!parts)o+=pill('m-flow',f,`${flowSteps(f).length} steps in order`)}
 return o}
// the workflow lens lights the workflow and what carries its steps; the rest dims (class only, nothing moves)
function litSet(){const f=lensFrame(),lit=new Set([f]);for(const s of flowSteps(f))for(const c of carriers(s.id))if(topOf[c])lit.add(topOf[c]);
 for(const e of E)if(topOf[e.s]===f&&topOf[e.t])lit.add(topOf[e.t]);return lit}
function lensClasses(){const w=VIEW.lens&&lensBase(VIEW.lens)==='workflow',lit=w?litSet():null;vp.dataset.lens=VIEW.lens||'';
 for(const el of vp.querySelectorAll('.card'))el.classList.toggle('lens-dim',!!w&&!lit.has(el.dataset.node));
 const ends={};for(const el of vp.querySelectorAll('.edge'))ends[el.dataset.edge]=lit&&lit.has(el.dataset.fromNode)&&lit.has(el.dataset.toNode);
 for(const el of vp.querySelectorAll('.edge,.label'))el.classList.toggle('lens-dim',!!w&&!ends[el.dataset.edge])}
// a short list for the person: what waits, what is not carried, the steps in order
function lensPanel(){let p=document.getElementById('lens-panel');const l=VIEW.lens;
 if(!l){if(p)p.remove();return}
 if(!p){p=document.createElement('div');p.id='lens-panel';document.getElementById('stage').appendChild(p);p.addEventListener('click',e=>{const g=e.target.closest('[data-goto]');if(g)select(g.dataset.goto)})}
 const b0=lensBase(l),li=(id,f,txt)=>`<div class="lp-row" data-goto="${esc(f||topOf[id])}">${mnHtml(id)}${txt?` <span class="lp-why">${esc(txt)}</span>`:''}</div>`;let o=`<div class="lp-h">${LENS_NAME[b0]}</div>`;
 if(b0==='waiting'){o+=`<div class="lp-s">Steps that wait for an answer</div>`+(WAIT.steps.length?WAIT.steps.map(w=>li(w.id,w.frame,'waits for '+nameOf(w.dec))).join(''):'<div class="lp-s">none</div>')+`<div class="lp-s">Questions open</div>`+WAIT.decs.map(d=>li(d,topOf[d])).join('')}
 else if(b0==='coverage'){const bad=Object.values(COVER).flat().filter(s=>!s.carried);o+=`<div class="lp-s">Steps nothing carries (${bad.length} of ${Object.values(COVER).flat().length})</div>`+bad.map(s=>li(s.id,s.frame)).join('')}
 else{const f=lensFrame();o+=`<div class="lp-s">${esc(nameOf(f))}, in order</div>`+flowSteps(f).map((s,i)=>li(s.id,f,`${i+1}`+(carriers(s.id).size?' carried by '+[...carriers(s.id)].map(c=>nameOf(topOf[c])).filter((v,i,a)=>a.indexOf(v)===i).join(', '):' nothing carries it'))).join('')}
 p.innerHTML=o}
function setLens(l){if(l===VIEW.lens||!lensOffered(l))return VIEW.lens;VIEW.lens=l;
 swap(vp.querySelector('#g-lens'),lensHtml(VIEW.band),'lens',VIEW.band,false);lensClasses();lensPanel();hatBar();armSettle(200);return VIEW.lens}
// ---- the bar: hats and lenses beside Fit; keys 1 to 5 switch the hat ----
function hatBar(){const top=document.getElementById('top');if(!top)return;let h=document.getElementById('hatbar');
 if(!h){h=document.createElement('span');h.id='hatbar';top.appendChild(h);
  h.innerHTML=HAT_IDS.map((x,i)=>`<button class="ib hat" data-hat="${x}" title="${HAT_NAME[x]} hat (key ${i+1})">${HAT_NAME[x]}</button>`).join('')+'<span class="sep"></span>'+LENS_IMPL.map(x=>`<button class="ib lens" data-lens="${x}" title="${LENS_NAME[x]} lens">${LENS_NAME[x]}</button>`).join('');
  h.addEventListener('click',e=>{const b=e.target.closest('button');if(!b)return;if(b.dataset.hat)window.__board.hat(b.dataset.hat);else if(b.dataset.lens)window.__board.lens(VIEW.lens&&lensBase(VIEW.lens)===b.dataset.lens?null:b.dataset.lens)})}
 for(const b of h.querySelectorAll('.hat'))b.classList.toggle('active',b.dataset.hat===VIEW.hat);
 for(const b of h.querySelectorAll('.lens')){b.classList.toggle('active',!!VIEW.lens&&lensBase(VIEW.lens)===b.dataset.lens);b.disabled=!specOf().lenses.includes(b.dataset.lens)}}
hatBar();
