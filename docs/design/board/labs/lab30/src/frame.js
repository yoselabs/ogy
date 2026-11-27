// ===== frames (workflows) at each band: header, summary body (map), step slots (flow, detail). Builders work in layout px (k = u) or world (k = 1); they
// return shapes and push text through gen.js. Nothing here is called after the geometry table is built. =====
const RAD=14;// outline corner radius, world units, the same in every band
function startChip(b,x,y,maxW){const st=b.starter;
 if(st.none){T('nothing starts this yet',x+26,y+13,{px:T11,wt:500,fill:'#444',role:'chip'});return{svg:`<g class="starter">${ic('gear',x+8,y+3,12,'#555')}</g>`,w:tw('nothing starts this yet',T11,500)+34,y:y+22}}
 const ids=st.ids||[st.id];const w0=ids.reduce((s,id)=>s+mnW(id,T11)+6,0)+tw(st.lead,T11,500)+34;if(w0>maxW)return{svg:'',w:0,y};
 let cx=x+8;let o=ic(st.icon,cx,y+3,12,'#555');cx+=18;T(st.lead,cx,y+13,{px:T11,wt:500,fill:'#444',role:'chip'});cx+=tw(st.lead,T11,500)+6;for(const id of ids){o+=mnSvg(id,cx,y+4,{px:T11});cx+=mnW(id,T11)+6}
 return{svg:`<rect x="${x}" y="${y}" width="${cx-x+4}" height="19" rx="9.5" fill="#0001" stroke="#c9ced9"/>`+o,w:cx-x+4,y:y+22}}
const autoFrame=b=>b.starter.icon==='gear'||b.starter.icon==='timer';
// header band in layout px: coloured strip, icon, title (never cut), kind word, status dot. Returns the strip height.
function frameHeadPx(b,W){const col=b.col,r=RAD/CX.k;setPart('head');const t=title(b.n),kw=tw('WORKFLOW',T11,600)+8,showKw=W>=170;
 const L=lines(t,W-14-34-(showKw?kw+14:0)-14,14,700),bandH=Math.max(32,L.length*17+15);
 let o=`<path d="M0,${r}a${r},${r} 0 0 1 ${r},-${r}h${W-2*r}a${r},${r} 0 0 1 ${r},${r}v${bandH-r}h-${W}z" fill="${col}"/>`+ic('call',12,9,15,'#fff');
 TL(L,34,22,17,{px:14,wt:700,fill:'#fff',role:'title',src:t});
 if(showKw)T('WORKFLOW',W-12,21,{px:T11,wt:600,fill:'#ffffffcc',anchor:'end',ls:'.06em',cls:'kw',role:'kind'});
 const st=STATUS[X[b.id]?.status];if(st&&showKw)o+=`<circle class="sdot" cx="${W-kw-30}" cy="16" r="4.5" fill="${st[0]}" stroke="#fff" stroke-width="1.2"/>`;
 setPart('card');return{svg:o,h:bandH}}
function saysBlock(text,x,y,W,H,px=12,maxLines=3){if(!text)return{svg:'',y};const L=lines(text,W-x-12,px,500);const room=Math.floor((H-y-6)/(px+4));
 if(L.length>room||L.length>maxLines)return{svg:'',y};TL(L,x,y,px+4,{px,wt:500,fill:'#3a3328',role:'says',src:text});return{svg:'',y:y+L.length*(px+4)+4}}
function frameBodyPx(b,W,H,y0){let o='',y=y0;const sy=saysBlock(b.n.says,14,y+14,W,H);if(sy.y!==y)y=sy.y;
 const sc=startChip(b,14,y+2,W-28);if(sc.svg&&H-y>=26){o+=sc.svg;y=sc.y+4}return{svg:o,y}}
function relRowPx(word,ids,x,y,W){const r=drawItem(relI(word,ids),W+x,y-14,{});return r?{svg:r.svg,y:y-14+r.h}:{svg:'',y}}
// map: header, says, starter, counts, realizes and calls
function mapFramePx(b,W,H){const h=frameHeadPx(b,W);let o=h.svg;const w=frameBodyPx(b,W,H,h.h);o+=w.svg;let y=w.y;const c=b.counts;
 if(H-y>=26){const txt=`${plural(c.steps,'step','steps')} · ${plural(c.ends,'end','ends')}`;T(txt,14,y+16,{px:T11,wt:500,fill:gray,role:'row'});let cx=14+tw(txt,T11,500)+10;
  if(c.success){o+=ic('ok',cx,y+5,13,'#2f7d4a');T(String(c.success),cx+16,y+16,{px:T11,wt:600,fill:'#2f7d4a',role:'row'});cx+=16+tw(String(c.success),T11,600)+8}
  if(c.failure){o+=ic('no',cx,y+5,13,'#c92a2a');T(String(c.failure),cx+16,y+16,{px:T11,wt:600,fill:'#c92a2a',role:'row'})}y+=24}
 const rel=(word,ids)=>{if(!ids.length||H-y<24)return;const t0=CX.texts.length,r0=CX.rec.length,r=relRowPx(word,ids,14,y+14,W);if(r.svg&&r.y<=H-2){o+=r.svg;y=r.y+2}else{CX.texts.length=t0;CX.rec.length=r0}};
 rel('realizes',to(b.id,'realizes'));rel('calls',[...new Set(b.steps.flatMap(s=>to(s,'calls')))]);
 return{svg:o,y}}
// ---- flow slot: the slot rectangle of Detail, rows compact, text at the band's floor; returns what it needs in world units ----
const FLOW_ROW=19,FLOW_PITCH=22;
function flowSlotPx(S,b,hWorld){const L=BAND.flow.L,u=BAND.flow.u,W=SW*L,fin=hWorld?hWorld/u:0;let o='',y=8;const rows=[];
 const part=pid(S.id,b.id);setPart(part);
 if(S.end){const bad=S.n.result==='failure',ls=lines(cap(S.n.says),W-38,T11,500);
  o+=`<rect x="0" y="0" width="${W}" height="${fin||Math.max(30,ls.length*14+16)}" rx="9" fill="${bad?'#fdeceb':'#e8f7ee'}" stroke="${bad?'#e0736b':'#5bbb83'}"/>`+ic(bad?'no':'ok',9,9,16,bad?'#c92a2a':'#2f9e44');
  TL(ls,32,21,14,{px:T11,wt:500,fill:bad?'#6b1f1a':'#14532d',role:'says',src:cap(S.n.says)});return{svg:o,need:Math.max(30,ls.length*14+16)*u,rows}}
 const ls=lines(cap(S.n.says),W-20,T11,500);TL(ls,10,y+11,14,{px:T11,wt:500,fill:'#2b2f3a',role:'says',src:cap(S.n.says)});y+=ls.length*14+8;
 if(S.calls&&N[S.calls]){const t0=CX.texts.length;o+=`<g class="call"><rect x="6" y="${y}" width="${W-12}" height="20" rx="5" fill="#f1e6ff" stroke="#c9a6f5"/>${T('calls',11,y+14,{px:T11,wt:700,fill:'#4b2a7a',role:'chip'})}${mnSvg(S.calls,11+tw('calls',T11,700)+8,y+4,{px:T11})}</g>`;y+=26}
 else if(S.actors.length&&mnW(S.actors[0],T11)<W-16){o+=mnSvg(S.actors[0],10,y+4,{px:T11});y+=22}
 for(const bt of S.bt){if(bt.hidden)continue;const r=bt.r,rp=pid(r.id,b.id);setPart(rp);
  const bg=r.kind==='timeout'?'#fff3d6':!S.actors.length?'#eceef3':'#2b5fd9',fg=!S.actors.length||r.kind==='timeout'?'#2b2f3a':'#fff',kw=r.keyword||'';
  o+=`<g class="row-flow" data-row="${esc(r.id)}"><rect x="${8*L}" y="${y}" width="${INW*L}" height="${FLOW_ROW}" rx="5" fill="${bg}"/>`;
  T(kw,8*L+7,y+14,{px:T11,wt:700,fill:fg,role:'row'});let ex=8*L+7+tw(kw,T11,700)+8;
  for(const bd of bt.badges){if(ex+16>(8+INW)*L-4)break;o+=ic(BADGE_ICON[bd.op],ex,y+4,12,fg);ex+=16}
  o+='</g>';rows.push({id:rp,y:y*u,h:FLOW_ROW*u});y+=FLOW_PITCH}
 setPart(part);return{svg:`<rect x="0" y="0" width="${W}" height="${fin||y+2}" rx="9" fill="#fff" stroke="#c9ced9"/>`+o,need:(y+2)*u,rows}}
// sizing pass: what the Flow slot needs (called from model.js while it lays the slots out)
function flowNeed(S,b){beginGen(b.id,'flow',BAND.flow.u);const r=flowSlotPx(S,b);return Math.ceil(r.need)}
// the frame at one band: {svg, parts, rec}
function genFrame(b,band){const B_=BAND[band],u=B_.u,L=B_.L,Wp=b.w*L,Hp=b.h*L,parts={card:{x:0,y:0,w:b.w,h:b.h}};let svg='';
 beginGen(b.id,band,u);
 if(band==='map'){const r=mapFramePx(b,Wp,Hp);svg=shapeG(r.svg);parts.head={x:0,y:0,w:b.w,h:Math.round(r.y*u)};return{svg,parts,rec:CX.rec,texts:CX.texts.join('')}}
 const h=frameHeadPx(b,Wp),w=frameBodyPx(b,Wp,HEAD0*L,h.h);svg=shapeG(h.svg+w.svg);parts.head={x:0,y:0,w:b.w,h:HEAD0};
 for(const sid of b.steps){const S=scr[sid],sp=pid(sid,b.id);
  if(band==='flow'){Object.assign(CX,{k:u,ox:S.lx,oy:S.ly});const r=flowSlotPx(S,b,S.h);svg+=shapeG(r.svg);
   parts[sp]={x:S.lx,y:S.ly,w:SW,h:S.h,kind:'slot',end:S.end};for(const q of r.rows)parts[q.id]={x:S.lx+8,y:Math.round((S.ly+q.y)*100)/100,w:INW,h:Math.round(q.h*100)/100,kind:'row',slot:sp,sideX:{W:S.lx,E:S.lx+SW}}}
  else{Object.assign(CX,{k:1,ox:0,oy:0});svg+=detailSlot(S,b);parts[sp]={x:S.lx,y:S.ly,w:SW,h:S.h,kind:'slot',end:S.end};
   for(const bt of S.bt||[])if(!bt.hidden)parts[pid(bt.r.id,b.id)]={x:S.lx+8,y:S.ly+bt.y,w:INW,h:bt.h,kind:'row',slot:sp,sideX:{W:S.lx,E:S.lx+SW}}}}
 return{svg,parts,rec:CX.rec,texts:CX.texts.join('')}}
