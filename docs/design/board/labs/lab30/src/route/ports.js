// ===== ports: resolve an edge end by the fallback chain row -> step slot -> card on the BAND's table, pick sides, assign slots (CONTRACT section 4) =====
const LT={};// LT.product, LT.joined = {rect:{node:{x,y,w,h}}, areas:[...]}: the layout tables, one per layout id
const LAYOUTS={get product(){return LT[VIEW.layout]||LT.product}};// the layout on screen (30D: readers that know one layout keep working)
const OPP={E:'W',W:'E',N:'S',S:'N'},DIRV={E:[1,0],W:[-1,0],N:[0,-1],S:[0,1]};
const slotOffset=(k,pp=PITCH)=>k===0?0:(k%2?1:-1)*Math.ceil(k/2)*pp;
const slotParts=(part)=>{const m=/^(step|end)\/[^/]+/.exec(part);return m?m[0]:null};
// the part id of an address on its card, climbing to the nearest part the Detail table knows (the entry's row, then its step slot, else the card)
function truePartOf(addr){const node=topOf[addr];let p=pid(addr,node);const det=GEOM.detail[node].parts;
 while(p&&p!=='card'){if(det[p]&&det[p].kind)return{node,part:p};const i=p.lastIndexOf('/');p=i<0?'':p.slice(0,i)}return{node,part:'card'}}
// resolve for one band: chain row -> slot -> card, limited to what the band draws
function resolveEnd(addr,band){const{node,part:tp}=truePartOf(addr),g=GEOM[band][node];let part='card';
 for(const c of [tp,slotParts(tp)])if(c&&c!=='card'&&g.parts[c]&&g.parts[c].kind){part=c;break}
 return{addr,node,truePart:tp,part,hasBorder:tp!=='card'&&!!GEOM.detail[node].borderPorts[tp]}}
const worldRect=(L,node,r)=>({x:L.rect[node].x+r.x,y:L.rect[node].y+r.y,w:r.w,h:r.h});
const addPt=(L,node,p)=>[L.rect[node].x+p.x,L.rect[node].y+p.y];
// the side of a card or part facing a point (by the normalised offset from its centre)
function sideToward(r,o,allowed){const cx=r.x+r.w/2,cy=r.y+r.h/2,dx=(o[0]-cx)/(r.w/2),dy=(o[1]-cy)/(r.h/2);
 let s=Math.abs(dx)>=Math.abs(dy)?(dx>=0?'E':'W'):(dy>=0?'S':'N');if(allowed&&!allowed.includes(s))s=dx>=0?'E':'W';return s}
// Assign each end of a band its side and slot. Ends sharing (node, part, side) are numbered by the position of their other end along that side.
function assignSlots(ends,pp=PITCH){const groups={};
 for(const e of ends){const k=e.node+'|'+e.part+'|'+e.side;(groups[k]??=[]).push(e)}
 for(const k in groups){const g=groups[k],horizontal=g[0].side==='E'||g[0].side==='W',row=g[0].kind==='row';
  const keys=[...new Set(g.map(e=>e.pair))].sort((a,b)=>{const ea=g.find(e=>e.pair===a),eb=g.find(e=>e.pair===b);return horizontal?ea.other[1]-eb.other[1]:ea.other[0]-eb.other[0]});
  const n=row?1:keys.length,offs=[...Array(n).keys()].map(k=>slotOffset(k,pp)).sort((a,b)=>a-b),ks=[...Array(n).keys()].sort((a,b)=>slotOffset(a,pp)-slotOffset(b,pp));
  keys.forEach((key,i)=>{for(const e of g.filter(e=>e.pair===key)){const j=row?0:i;e.slot=row?0:ks[j];e.off=row?0:offs[j]}})}}
// move an anchor along its side by the slot offset, keeping 20 from the corners
function shiftPt(pt,side,off,rect){if(!off)return pt;const horiz=side==='E'||side==='W';
 if(horiz)return[pt[0],Math.max(rect.y+20,Math.min(rect.y+rect.h-20,pt[1]+off))];
 return[Math.max(rect.x+20,Math.min(rect.x+rect.w-20,pt[0]+off)),pt[1]]}
