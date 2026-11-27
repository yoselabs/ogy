// ===== cards: one engine, one builder per kind (kinds.js), three levels. Text is screen px (>= 11), never shrunk; what does not fit is dropped whole, lowest priority first. =====
const T11=11,PADX=14;
// ---- items: what a card says, in attention order. The engine draws as many as fit. ----
const gapI=(text,grey)=>({t:'gap',text:prose(text),grey});
const saysI=(text,max=2,ell=false)=>text?{t:'says',text:prose(text),max,ell}:null;
const lineI=(text,o={})=>text?{t:'line',text:prose(text),...o}:null;
const relI=(word,ids,o={})=>{ids=[...new Set(ids)].filter(i=>N[i]);return ids.length?{t:'rel',word,ids,...o}:null};
const rowI=(id,parts,o={})=>({t:'row',id,parts,...o});
const pillsI=vals=>vals&&vals.length?{t:'pills',vals}:null;
const bigI=(v,unit)=>({t:'big',v,unit});
const monoI=text=>text?{t:'mono',text}:null;
const btnsI=labels=>labels&&labels.length?{t:'btns',labels}:null;
const optI=(text,chosen)=>({t:'opt',text,chosen});
const lifeI=ent=>({t:'life',ent});
// rule 3: a relation already drawn as an edge to a card that is on screen and open is not repeated as a chip; counts stay
function drawItem(it,W,y,ctx){const x0=PADX,mw=W-2*PADX;
 if(it.t==='gap'){const L=lines(it.text,mw-18,T11,500),c=it.grey?gray:RED;return{svg:`<g class="gap bl">${ic('warn',x0,y+2,12,c)}${TL(L,x0+17,y+12,15,{px:T11,wt:500,fill:c,role:'gap',src:it.text})}</g>`,h:L.length*15+4,n:L.length}}
 if(it.t==='says'){let L=lines(it.text,mw,12,500);
  return{svg:`<g class="says bl">${TL(L,x0,y+12,16,{px:12,wt:500,fill:'#3a3328',role:'says',src:it.text})}</g>`,h:L.length*16+4,n:L.length}}
 if(it.t==='line'){const L=lines(it.text,mw-(it.warn?17:0),T11,500),c=it.red?RED:gray;
  return{svg:`<g class="bl${it.derived?' dl':''}"${it.go?` data-goto="${esc(it.go)}"`:''}>${it.warn?ic('warn',x0,y+2,12,c):''}${TL(L,x0+(it.warn?17:0),y+12,15,{px:T11,wt:500,fill:c,role:'line',src:it.text})}</g>`,h:L.length*15+3,n:L.length}}
 if(it.t==='mono'){const L=lines(it.text,mw-12,T11,400,true);return{svg:`<g class="bl"><rect x="${x0}" y="${y}" width="${mw}" height="${L.length*14+6}" rx="4" fill="#f1f3f8"/>${TL(L,x0+6,y+14,14,{px:T11,fill:'#444',mono:true,role:'mono',src:it.text})}</g>`,h:L.length*14+10,n:L.length}}
 if(it.t==='big'){return{svg:`<g class="bl big">${T(String(it.v),x0,y+22,{px:24,wt:700,fill:KC.quantity})}${T(it.unit||'',x0+tw(String(it.v),24,700)+8,y+22,{px:13,wt:500,fill:gray})}</g>`,h:32,n:2}}
 if(it.t==='pills'||it.t==='btns'){const vals=it.t==='pills'?it.vals:it.labels;let cx=x0,cy=y,o='',rows=1;
  for(const v of vals){const w=tw(v,T11,500)+16;if(cx>x0&&cx+w>W-PADX){cx=x0;cy+=24;rows++}
   o+=`<rect x="${cx}" y="${cy}" width="${w}" height="20" rx="${it.t==='pills'?10:6}" fill="${it.t==='pills'?'#fff':'#f4f6fb'}" stroke="#b8bfce"/>`+T(v,cx+8,cy+14,{px:T11,wt:500,fill:'#2b2f3a'});cx+=w+6}
  return{svg:`<g class="bl ${it.t}">${o}</g>`,h:rows*24+2,n:rows}}
 if(it.t==='opt'){const L=lines(it.text,mw-20,12,it.chosen?700:500);return{svg:`<g class="bl opt">${it.chosen?ic('ok',x0,y+1,13,'#2f7d4a'):`<circle cx="${x0+6}" cy="${y+8}" r="2" fill="#98a0b3"/>`}${TL(L,x0+20,y+12,15,{px:12,wt:it.chosen?700:500,fill:ink,role:'opt',src:it.text})}</g>`,h:L.length*15+4,n:L.length}}
 if(it.t==='row'){let o='',cx=x0+(it.col||mnW(it.id,T11)+12),n=1,h=18;o+=mnSvg(it.id,x0,y+3,{px:T11});
  for(const p of it.parts||[]){if(p.chip){const w=mnW(p.chip,T11);if(cx+w>W-PADX)break;o+=mnSvg(p.chip,cx,y+3,{px:T11});cx+=w+8}else if(p.s){const w=tw(p.s,T11,p.wt||500);if(cx+w>W-PADX)break;o+=T(p.s,cx,y+14,{px:T11,wt:p.wt||500,fill:p.fill||gray});cx+=w+8}}
  if(it.says){const L=lines(it.says,mw-(it.col||0),T11,400);TL(L,x0+(it.col||0),y+30,14,{px:T11,fill:gray,role:'row',src:it.says});h+=L.length*14;n+=L.length}
  return{svg:`<g class="bl">${o}</g>`,h:h+4,n}}
 if(it.t==='life'){const l=lifecycle(it.ent,x0,y,mw,ctx.H-y-6);if(!l.svg)return null;return{svg:`<g class="lifecycle bl">${l.svg}</g>`,h:l.y-y,n:3}}
 if(it.t==='rel'){let ids=it.ids;if(ctx.sup&&it.edge)ids=ids.filter(i=>!edgeSeen(ctx.b,i,it.edge));
  if(!ids.length)return it.count?drawItem(lineI(it.count,{derived:it.derived}),W,y,ctx):null;
  const sec=it.sec&&W>=380?it.sec:null,secW=sec?Math.max(90,tw(it.sec.toUpperCase(),T11,600)+it.sec.length*.5+14):0,x=x0+secW,word=it.word&&!(sec&&sec.toLowerCase()===it.word)?tw(it.word,T11,500)+8:0,after=it.after||(()=>''),shown=ids.slice(0,it.max||3),more=ids.length-shown.length;
  let cx=x+word,cy=y,o='',rows=1;if(sec)o+=T(sec.toUpperCase(),x0,y+13,{px:T11,wt:600,fill:'#737b8b',ls:'.04em'});if(word)o+=T(it.word,x,y+13,{px:T11,wt:500,fill:gray});
  for(const id of shown){const a=after(id),aw=a?tw(a,T11,500)+6:0,w=mnW(id,T11)+aw;
   if(mnW(id,T11)>W-PADX-x-word&&cx===x+word)return rows===1&&cy===y&&id===shown[0]?null:{svg:o,h:rows*18,n:rows};
   if(cx>x+word&&cx+w>W-PADX){cx=x+word;cy+=18;rows++}
   o+=mnSvg(id,cx,cy+3,{px:T11});
   if(a&&cx+w<=W-PADX)T(a,cx+mnW(id,T11)+4,cy+14,{px:T11,wt:500,fill:gray,role:'row'});
   else if(a){cy+=14;rows++;const ax=Math.max(PADX,Math.min(x+word+14,W-PADX-tw(a,T11,500)));T(a,ax,cy+14,{px:T11,wt:500,fill:gray,role:'row'});cx=ax+tw(a,T11,500)}// the effect words go under the name when the two do not fit one line
   cx+=w+10}
  if(more>0){const t='+'+more;if(cx+tw(t,T11,600)>W-PADX){cy+=18;rows++;cx=x+word}o+=`<g data-goto="${esc(ids[shown.length])}">${T(t,cx,cy+14,{px:T11,wt:600,fill:gray})}</g>`}
  return{svg:`<g class="bl${it.derived?' dl':''}">${o}</g>`,h:rows*18+3,n:rows}}
 return null}

// an item that does not fit (or draws nothing) is dropped whole, with the text it already pushed
function renderItems(items,W,H,y0,ctx){let o='',y=y0,n=0;ctx.H=H;
 for(const it of items){if(!it)continue;const t0=CX.texts.length,r0=CX.rec.length;const r=drawItem(it,W,y,ctx);
  const drop=!r||y+r.h>H-6;if(drop){CX.texts.length=t0;CX.rec.length=r0;if(r)break;continue}
  o+=r.svg;y+=r.h;n+=r.n}
 return{svg:o,y,n}}
// ---- header: icon, title, kind word, status dot. The title is never cut: its lines decide the header height. ----
const STATUS={awaiting:['#e8a100','awaiting owner'],changed:['#2b6fd9','changed since agreed'],open:['#e8a100','open'],delegated:['#2b6fd9','answered under delegation']};
function head(b,W,lv,sub){const n=b.n,col=kindColor(n),word=n.kind,kw=tw(word.toUpperCase(),T11,600)+word.length*0.6,showWord=W>=170;setPart('head');
 const st=STATUS[X[n.id]?.status];const avail=Math.max(60,W-14-22-(showWord?kw+16:6)-(st?14:0));
 const L=lines(title(n),avail,14,700);let o=ic(kindIcon(n),12,11,16,col);TL(L,34,25,17,{px:14,wt:700,fill:ink,role:'title',src:title(n)});
 if(showWord)T(word.toUpperCase(),W-12,22,{px:T11,wt:600,fill:col+'cc',anchor:'end',ls:'.06em',cls:'kw',role:'kind'});
 if(st)o+=`<circle class="sdot" cx="${W-(showWord?kw+24:14)}" cy="18" r="4.5" fill="${st[0]}"/>`;
 let y=12+L.length*17;const sw=[sub,lv==='detail'&&st?st[1]:null].filter(Boolean).join(' · ');
 if(sw&&tw(sw,T11,500)<W-48){T(sw,34,y+9,{px:T11,wt:500,fill:gray,cls:'sub',role:'sub'});y+=16}
 setPart('card');return{svg:o,y:y+8}}
// ---- one note card at a band, laid out in layout px (W = w*L, H = h*L): header + items by priority ----
function cardSvg(b,lv,W,H){const bd=VIEWS[b.n.kind](b.n,lv,b),h=head(b,W,lv,bd.sub);setPart('card');const r=renderItems(bd.items,W,H,h.y,{b});
 return{svg:h.svg+r.svg,h:r.y+6,headH:h.y}}

// ---- entity lifecycle as a graph (states are pills, transitions are arrows, firers are links) ----
function lifecycle(ent,x,y,W,maxH){const states=kidsOf(ent,['state']),trs=kidsOf(ent,['transition']);if(!states.length&&!trs.length)return{svg:'',y};
 const order=[],seen=new Set(),q=trs.filter(t=>!to(t.id,'from').length).map(t=>to(t.id,'to')[0]);q.push(...states.filter(s=>!trs.some(t=>to(t.id,'to')[0]===s.id)).map(s=>s.id));
 const walk=()=>{while(q.length){const id=q.shift();if(!id||!N[id]||seen.has(id))continue;seen.add(id);order.push(id);for(const t of trs)if(to(t.id,'from').includes(id))q.push(to(t.id,'to')[0])}};walk();for(const s of states){q.push(s.id);walk()}
 const initial=trs.find(t=>!to(t.id,'from').length);const nodes=[];let cx=x;const rowY=y+18;
 if(initial){nodes.push({start:true,x:cx,w:14});cx+=14+44}
 const pw=id=>tw(title(N[id]),T11,600)+16;
 for(const id of order){const w=pw(id);nodes.push({id,x:cx,w});cx+=w+44}
 const total=cx-44-x;if(total>W)return{svg:'',y};
 let o='',pos={};for(const nd of nodes){if(nd.start){o+=`<circle cx="${nd.x+7}" cy="${rowY+11}" r="6" fill="#1d4f7a"/>`;pos.start=nd}else{pos[nd.id]=nd;o+=`<rect class="st-pill" x="${nd.x}" y="${rowY}" width="${nd.w}" height="22" rx="11"/>`+mnSvg(nd.id,nd.x+8,rowY+5,{px:T11})}}
 const yy=rowY+11;
 for(const t of trs){const f=to(t.id,'from'),tgt=to(t.id,'to')[0];const a=f.length?pos[f[0]]:pos.start,b=pos[tgt];if(!a||!b)continue;const ax=a.x+a.w,bx=b.x;
  if(bx>ax){o+=`<path class="st-arrow" d="M${ax+2},${yy}L${bx-3},${yy}" marker-end="url(#ar)"/>`;o+=T(title(t),(ax+bx)/2,yy-8,{px:T11,wt:600,fill:'#7048b8',anchor:'middle'})}}
 let y2=rowY+30;
 for(const t of trs){const firers=[...new Set(rev('transition',t.id).map(r=>wfOf(N[r])?.id).filter(Boolean))],evs=rev('event',t.id);
  if(y2+19>y+maxH)break;o+=T(title(t),x,y2+12,{px:T11,wt:600,fill:'#7048b8'});const tx0=x+tw(title(t),T11,600)+14;
  for(const [word,ids] of [['transition',firers],['event',evs]]){if(!ids.length)continue;const r=drawItem(relI(word,ids),(x+W)-tx0+2*PADX,y2,{});if(r){o+=`<g transform="translate(${tx0-PADX},0)">${r.svg}</g>`;y2+=r.h}}
  if(!firers.length&&!evs.length){o+=`<g class="gap">${ic('warn',tx0,y2,12,RED)}${T('a transition no effect fires',tx0+16,y2+11,{px:T11,wt:500,fill:RED})}</g>`;y2+=19}}
 return{svg:o,y:Math.max(y2,rowY+30)+4}}

