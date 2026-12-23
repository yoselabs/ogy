// ===== geometry table: CardGeom[band][node], computed ONCE (CONTRACT section 1). Paint and router both read it; nothing else measures. =====
const GEOM={};
const NAMES_PX=55,NAMES_LH=69,NAMES_PAD=40;// 11u, 1.25 line height, 8u at u = 5
const longestWordAt=(t,px)=>String(t).split(/\s+/).reduce((m,w)=>Math.max(m,tw(w,px,700)),0);
const longestWord=t=>String(t).split(/\s+/).reduce((m,w)=>Math.max(m,tw(w,NAMES_PX,700)),0);
const nodeInfo=b=>({fill:b.type==='note'?b.fill:'#ffffff',stroke:b.type==='note'?b.col:b.col,frame:b.type==='frame',kind:b.n.kind});
// ---- names band: the title only, at 11u; kind by colour ----
function genNames(b){beginGen(b.id,'names',1);setPart('head');const t=title(b.n),ls=wrapText(t,b.w-2*NAMES_PAD,NAMES_PX,700),parts={card:{x:0,y:0,w:b.w,h:b.h}};
 if(b.type==='frame'){const hs=ls.length*NAMES_LH+NAMES_PAD;const r=RAD;
  const svg=`<path d="M0,${r}a${r},${r} 0 0 1 ${r},-${r}h${b.w-2*r}a${r},${r} 0 0 1 ${r},${r}v${hs-r}h-${b.w}z" fill="${b.col}"/>`;
  TL(ls,NAMES_PAD,NAMES_PX+NAMES_PAD*0.5,NAMES_LH,{px:NAMES_PX,wt:700,fill:'#fff',role:'title',src:t});parts.head={x:0,y:0,w:b.w,h:hs};return{svg,parts,rec:CX.rec,texts:CX.texts.join('')}}
 const y0=(b.h-ls.length*NAMES_LH)/2+NAMES_PX*0.95;TL(ls,b.w/2,y0,NAMES_LH,{px:NAMES_PX,wt:700,fill:ink,anchor:'middle',role:'title',src:t});parts.head={x:0,y:0,w:b.w,h:b.h};
 return{svg:'',parts,rec:CX.rec,texts:CX.texts.join('')}}
function genNote(b,band){const B_=BAND[band],u=B_.u,L=B_.L;beginGen(b.id,band,u);const r=cardSvg(b,band,b.w*L,b.h*L);
 return{svg:shapeG(r.svg),parts:{card:{x:0,y:0,w:b.w,h:b.h},head:{x:0,y:0,w:b.w,h:Math.min(b.h,Math.round(r.headH*u))}},rec:CX.rec,texts:CX.texts.join('')}}
// ---- areas band: area frames carry the titles. A card shows its own name only where the wrapped 11u title (220 world) fits inside the card minus 8u padding; a
// 330-wide card has 10 world units of inner width at that size, so most cards show none (README: "Areas band"). Never smaller, never outside the outline. ----
function genAreas(b){const B_=BAND.areas,px=11*B_.u,pad=8*B_.u,lh=px*1.25;beginGen(b.id,'areas',1);setPart('card');const t=title(b.n),inner=b.w-2*pad,parts={card:{x:0,y:0,w:b.w,h:b.h}};
 if(inner>0&&longestWordAt(t,px)<=inner){const ls=wrapText(t,inner,px,700);
  if(!ls.trunc&&ls.length*lh+px*.75<=b.h){const y0=(b.h-ls.length*lh)/2+px*.95;TL(ls,pad,y0,lh,{px,wt:700,fill:ink,role:'title',src:t})}}
 return{svg:'',parts,rec:CX.rec,texts:CX.texts.join('')}}
const genAt=(b,band)=>band==='areas'?genAreas(b):band==='names'?genNames(b):b.type==='frame'?genFrame(b,band):genNote(b,band);
// ---- sizes: a card keeps ONE rectangle in all bands; it is what the richest band needs (strategy D2) ----
function needNote(b,band){const B_=BAND[band];beginGen(b.id,band,B_.u);const r=cardSvg(b,band,b.w*B_.L,1e6);return Math.ceil(r.h*B_.u)}
function sizeNodes(){
 for(const b of blocks){const t=title(b.n);
  if(b.type==='note'){b.w=Math.max(b.w,Math.min(480,Math.ceil(longestWord(t)+2*NAMES_PAD)));
   // a word that cannot break (an identifier, a path) widens the card, up to the cap, so no text leaves its box (D8)
   for(let it=0;it<4;it++){let need=b.w;for(const x of ['map','flow','detail']){const B_=BAND[x];beginGen(b.id,x,B_.u);cardSvg(b,x,b.w*B_.L,1e6);for(const q of CX.rec)need=Math.max(need,Math.ceil(q.rect.x+q.rect.w+8*B_.u))}
    need=Math.min(480,need);if(need<=b.w)break;b.w=need}
   const nl=wrapText(t,b.w-2*NAMES_PAD,NAMES_PX,700).length;b.h=Math.max(nl*NAMES_LH+2*NAMES_PAD,...['map','flow','detail'].map(x=>needNote(b,x)))}
  else{const B_=BAND.map;beginGen(b.id,'map',B_.u);const r=mapFramePx(b,b.w*B_.L,1e6);b.h=Math.max(b.h,Math.ceil((r.y+6)*B_.u));b.w=Math.max(b.w,Math.ceil(longestWord(t)+2*NAMES_PAD))}}}
// ---- ports: anchors on the sides, snapped to even integers ----
const sidePts=r=>({N:{x:snapEven(r.x+r.w/2),y:r.y},E:{x:r.x+r.w,y:snapEven(r.y+r.h/2)},S:{x:snapEven(r.x+r.w/2),y:r.y+r.h},W:{x:r.x,y:snapEven(r.y+r.h/2)}});
function portsOf(parts){const ports={};
 for(const id in parts){const p=parts[id];if(id==='head')continue;
  if(p.kind==='row'){const y=snapEven(p.y+p.h/2);ports[id]={W:{x:p.sideX.W,y},E:{x:p.sideX.E,y}}}
  else ports[id]=sidePts(p)}
 return ports}
// ---- border ports of a frame: where the part's centre projects onto the frame, on the nearest side whose straight corridor is free (CONTRACT 4) ----
const segHitsRect=(x0,y0,x1,y1,r)=>Math.max(Math.min(x0,x1),r.x)<Math.min(Math.max(x0,x1),r.x+r.w)&&Math.max(Math.min(y0,y1),r.y)<Math.min(Math.max(y0,y1),r.y+r.h);
function borderPortsOf(b,det){const parts=det.parts,out={},W=b.w,H=b.h,slots=Object.keys(parts).filter(k=>parts[k].kind==='slot');
 const headTexts=det.texts.filter(t=>t.part==='head').map(t=>t.rect);
 const free=(side,c,own)=>{const e=3;let seg;
  if(side==='E')seg=[c.x,c.y-e,W,c.y+e];else if(side==='W')seg=[0,c.y-e,c.x,c.y+e];else if(side==='N')seg=[c.x-e,0,c.x+e,c.y];else seg=[c.x-e,c.y,c.x+e,H];
  if(slots.some(s=>s!==own&&segHitsRect(...seg,parts[s])))return false;
  if(side==='N')return false;return true};
 for(const id in parts){const p=parts[id];if(!p.kind)continue;const own=p.kind==='slot'?id:p.slot,s=parts[own];
  const c={x:s.x+s.w/2,y:p.kind==='row'?p.y+p.h/2:s.y+s.h/2};
  const sc={x:s.x+s.w/2,y:s.y+s.h/2},d={W:sc.x,E:W-sc.x,N:sc.y,S:H-sc.y},order=Object.keys(d).sort((a,q)=>d[a]-d[q]);
  const side=order.find(sd=>free(sd,c,own))||order[0];
  out[id]={side,x:side==='W'?0:side==='E'?W:snapEven(c.x),y:side==='N'?0:side==='S'?H:snapEven(c.y)}}
 // spread: ports on one side keep the 24 pitch and 20 from the corners
 for(const side of ['N','E','S','W']){const ids=Object.keys(out).filter(i=>out[i].side===side),ax=side==='N'||side==='S'?'x':'y',lim=side==='N'||side==='S'?W:H;
  ids.sort((a,q)=>out[a][ax]-out[q][ax]);let last=-1e9;for(const i of ids){let v=Math.max(20,Math.min(lim-20,out[i][ax]));if(v-last<PITCH)v=last+PITCH;out[i][ax]=snapEven(v);last=out[i][ax]}}
 return out}
function buildGeom(){sizeNodes();const INFO={};
 for(const band of BAND_IDS){GEOM[band]={};for(const b of blocks){const g=genAt(b,band);COUNT.geom++;
  GEOM[band][b.id]={w:b.w,h:b.h,parts:g.parts,ports:portsOf(g.parts),borderPorts:{},texts:g.rec,svg:g.svg,textSvg:g.texts};INFO[b.id]=nodeInfo(b)}}
 for(const b of blocks){if(b.type!=='frame')continue;const bp=borderPortsOf(b,GEOM.detail[b.id]);for(const band of BAND_IDS)GEOM[band][b.id].borderPorts=bp}
 for(const band of BAND_IDS)for(const b of blocks){const g=GEOM[band][b.id];g.ports.card=sidePts(g.parts.card)}
 return INFO}
