// ===== Joined layout (stage 30D): the Product layout with a software lane opened under each workflow row (strategy 3.3). =====
// Product cards keep their x; rows and everything below a row move down by the lane. Software that serves or performs no step
// stands in the "not tied to a step" block below, in the software area. Built once, from LT.product, and cached with its routes.
const ROUTE_IDX={};// ROUTE_IDX[layout|band] = Map(link key -> route id): which route carries which link, for the hats' nothing-lost rule
function indexRoutes(lid,band){const m=new Map(),rs=ROUTES[lid][band];
 for(const id in rs){const r=rs[id];if(r.failed)continue;for(const e of r.members)for(const f of e.facts)m.set(f.s+'>'+f.f+'>'+f.t,id)}
 ROUTE_IDX[lid+'|'+band]=m}
function buildJoined(){COUNT.layout++;const P=LT.product,rect={};for(const id in P.rect)rect[id]={...P.rect[id]};
 const soft=blocks.filter(b=>b.n.layer==='software'),isFrame=id=>B[id]&&B[id].type==='frame'&&B[id].n.layer==='product';
 // the workflow a software card serves or performs for (most links, then the leftmost)
 const tie={};for(const l of SCENE.links){if(l.f!=='serves'&&l.f!=='performs')continue;const s=topOf[l.s],t=topOf[l.t];
  if(!s||!isFrame(t)||B[s]?.n.layer!=='software')continue;((tie[s]??={})[t]=(tie[s][t]||0)+1)}
 const tied={};for(const s in tie){const f=Object.keys(tie[s]).sort((a,b)=>tie[s][b]-tie[s][a]||rect[a].x-rect[b].x)[0];(tied[f]??=[]).push(s)}
 // rows of workflows: frames that share a top edge
 const fr=blocks.filter(b=>isFrame(b.id)).map(b=>b.id).sort((a,b)=>rect[a].y-rect[b].y||rect[a].x-rect[b].x),rows=[];
 for(const f of fr){const r=rows.find(q=>Math.abs(rect[q[0]].y-rect[f].y)<6);r?r.push(f):rows.push([f])}
 const kindRank={interface:0,handler:1};let acc=0;const shifts=[];
 for(const row of rows){const bottom=Math.max(...row.map(f=>rect[f].y+rect[f].h)),mine=row.flatMap(f=>(tied[f]||[]).sort((a,b)=>(kindRank[B[a].n.kind]??2)-(kindRank[B[b].n.kind]??2)||B[a].title.localeCompare(B[b].title)));
  const x0=Math.min(...row.map(f=>rect[f].x)),span=Math.max(...row.map(f=>rect[f].x+rect[f].w))-x0;
  if(!mine.length){shifts.push({at:bottom,by:0});continue}
  const cw=Math.max(...mine.map(s=>rect[s].w)),cols=Math.max(1,Math.floor((span+G)/(cw+G)));let y=bottom+acc+VG,lane=VG;
  for(let i=0;i<mine.length;i+=cols){const chunk=mine.slice(i,i+cols),h=Math.max(...chunk.map(s=>rect[s].h));
   chunk.forEach((s,k)=>{rect[s].x=Math.round(x0+k*(cw+G));rect[s].y=Math.round(y)});y+=h+VG;lane+=h+(i?VG:0)}
  shifts.push({at:bottom,by:lane});acc+=lane}
 // everything product that starts at or below a row's bottom moves down by that row's lane
 for(const b of blocks){if(b.n.layer!=='product')continue;const r=rect[b.id],y0=P.rect[b.id].y;let d=0;for(const s of shifts)if(y0>=s.at-0.5)d+=s.by;r.y=y0+d}
 const pa=P.areas.find(a=>a.id.startsWith('product/')),tiedAll=new Set(Object.values(tied).flat()),free=soft.filter(b=>!tiedAll.has(b.id));
 const prodBlocks=blocks.filter(b=>b.n.layer==='product'||tiedAll.has(b.id));
 const pBottom=Math.max(...prodBlocks.map(b=>rect[b.id].y+rect[b.id].h))+AREAPAD;
 // software not tied to a step: rows under the product area, interfaces and handlers first
 const sy0=pBottom+AREAGAP,wmax=pa.w-2*AREAPAD,order=[...free].sort((a,b)=>(kindRank[a.n.kind]??2)-(kindRank[b.n.kind]??2)||a.title.localeCompare(b.title));
 let x=pa.x+AREAPAD,y=sy0+AREAHEAD+AREAPAD,rowH=0;
 for(const b of order){if(x>pa.x+AREAPAD&&x+rect[b.id].w>pa.x+AREAPAD+wmax){x=pa.x+AREAPAD;y+=rowH+VG;rowH=0}rect[b.id].x=Math.round(x);rect[b.id].y=Math.round(y);x+=rect[b.id].w+WFGAP;rowH=Math.max(rowH,rect[b.id].h)}
 const sBottom=(order.length?Math.max(...order.map(b=>rect[b.id].y+rect[b.id].h)):sy0+AREAHEAD)+AREAPAD;
 const areas=P.areas.map(a=>a.id.startsWith('product/')?{...a,h:pBottom-a.y}:{...a,y:sy0,h:sBottom-sy0});
 const L={rect,areas,areaTxt:{}};areaText(L);LT.joined=L;return L}
// build the Joined layout and all its routes once (about the cost of the Product routes); later calls are free
function ensureLayout(lid){if(LT[lid])return;
 if(lid!=='joined')return;const t0=performance.now();buildJoined();ROUTES.joined={};
 for(const band of BAND_IDS){ROUTES.joined[band]=computeRoutes('joined',band);placeLabels('joined',band,ROUTES.joined[band]);indexRoutes('joined',band)}
 BOOT_MS.joined=Math.round(performance.now()-t0)}
