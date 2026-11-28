// ===== layout: product left to right by flow (why -> who -> workflows -> data -> rules -> decisions), software below =====
// Every card sits beside the cards it relates to: a column is ordered by the height of its neighbours already placed.
const G=1000,VG=480,AREAPAD=130,AREAHEAD=340,AREAGAP=640,WFGAP=800,SLACK=220;
const AREAS=[];
function layoutWorld(){COUNT.layout++;
 const nbrs=b=>bundles.filter(u=>u.a===b.id||u.b===b.id).map(u=>B[u.a===b.id?u.b:u.a]);
 const placed=new Set();
 const want=(b,axis)=>{const v=nbrs(b).filter(o=>placed.has(o.id)).map(o=>axis==='y'?o.y+o.h/2:o.x+o.w/2);return v.length?v.reduce((p,q)=>p+q)/v.length:null};
 const byWant=axis=>(p,q)=>(want(p,axis)??1e9)-(want(q,axis)??1e9)||p.title.localeCompare(q.title);
 // a group of cards stacked in columns, each next to its placed neighbours; wraps to a new column past hMax. Returns the next free x.
 function stackCols(list,x,y0,hMax){list=[...list].sort(byWant('y'));const cols=[[]];let y=y0;
  const at=b=>{const w=want(b,'y');return Math.max(y,w===null?y:Math.min(w-b.h/2,y+SLACK))};
  for(const b of list){let by=at(b);if(cols.at(-1).length&&by+b.h>y0+hMax){cols.push([]);y=y0;by=at(b)}b.y=Math.round(by);cols.at(-1).push(b);y=b.y+b.h+VG}
  let cx=x;for(const c of cols){if(!c.length)continue;const w=Math.max(...c.map(b=>b.w));for(const b of c)b.x=Math.round(cx+(w-b.w)/2);cx+=w+G}
  for(const b of list)placed.add(b.id);return cx}
 // a group laid in rows, each card under its placed neighbours; wraps past xmin+wmax. Returns the next free y.
 function stackRows(list,xmin,y0,wmax){list=[...list].sort(byWant('x'));const rows=[[]];let x=xmin;
  const at=b=>{const w=want(b,'x');return Math.max(x,w===null?x:Math.min(w-b.w/2,x+SLACK*2))};
  for(const b of list){let bx=at(b);if(rows.at(-1).length&&bx+b.w>xmin+wmax){rows.push([]);x=xmin;bx=at(b)}b.x=Math.round(bx);rows.at(-1).push(b);x=b.x+b.w+WFGAP}
  let cy=y0;for(const r of rows){if(!r.length)continue;for(const b of r)b.y=cy;cy+=Math.max(...r.map(b=>b.h))+VG}
  for(const b of list)placed.add(b.id);return cy}
 const shift=(list,dx,dy)=>{for(const b of list){b.x+=dx;b.y+=dy}};
 const prod=blocks.filter(b=>b.n.layer==='product'),soft=blocks.filter(b=>b.n.layer==='software');
 // ---- product core: workflows in rows (a caller shares its row with what it calls), then actors, then goal and capability ----
 const wfs=prod.filter(b=>b.type==='frame'),calls=new Set(bundles.filter(u=>u.cls==='call').map(u=>u.a+'>'+u.b));
 const calledBy=w=>wfs.filter(c=>calls.has(w.id+'>'+c.id));
 const realizing=b=>bundles.some(u=>u.a===b.id&&B[u.b].n.kind==='capability')?1:0;
 const isCallee=b=>wfs.some(w=>calls.has(w.id+'>'+b.id));
 const groups=wfs.filter(b=>!isCallee(b)).sort((p,q)=>realizing(q)-realizing(p)||p.title.localeCompare(q.title)).map(r=>[r,...calledBy(r)]);
 const c2=330+G+310+G;let wy=0,wr=0;
 for(const g of groups){let x=c2;for(const b of g){b.x=x;b.y=wy;x+=b.w+WFGAP;placed.add(b.id)}wr=Math.max(wr,x-WFGAP);wy+=Math.max(...g.map(b=>b.h))+VG}
 // actors that work in a workflow stand beside the workflows; the others (only used by software, or by nothing) go under the goal
 const actors=prod.filter(b=>b.n.kind==='actor'),gc=prod.filter(b=>['goal','capability'].includes(b.n.kind));
 const near=actors.filter(a=>nbrs(a).some(o=>o.type==='frame')),far=actors.filter(a=>!near.includes(a));
 stackCols(near,330+G,0,1e9);stackCols([...gc,...far],0,0,1e9);
 const core=[...wfs,...actors,...gc];const coreH=Math.max(...core.map(b=>b.y+b.h));
 // ---- data, rules, decisions: to the right of the core, each group next to what it relates to ----
 let x=wr+G;const hMax=Math.max(coreH*1.15,1300);
 for(const kinds of [['entity','quantity','enum'],['rule'],['decision']]){const l=prod.filter(b=>b.type==='note'&&kinds.includes(b.n.kind));if(l.length)x=stackCols(l,x,0,hMax)}
 const pb=prod.map(b=>b.y+b.h);shift(prod,AREAPAD,AREAHEAD+AREAPAD);
 const px0=Math.min(...prod.map(b=>b.x))-AREAPAD,px1=Math.max(...prod.map(b=>b.x+b.w))+AREAPAD,py1=Math.max(...pb)+AREAHEAD+AREAPAD*2;
 // ---- software below: interfaces and handlers first, then the rest, in rows under what they serve ----
 const sy0=py1+AREAGAP;let y=sy0+AREAHEAD+AREAPAD;const wmax=px1-px0-2*AREAPAD;
 y=stackRows(soft.filter(b=>['interface','handler'].includes(b.n.kind)),px0+AREAPAD,y,wmax);
 y=stackRows(soft.filter(b=>!['interface','handler'].includes(b.n.kind)),px0+AREAPAD,y,wmax);
 AREAS.length=0;
 const mk=(id,x0,x1,y0,y1)=>{const an=D.nodes.find(n=>n.kind==='area'&&n.area===id),sp=String(an?.says||'').split(' Not here: ');
  AREAS.push({id,x:x0,y:y0,w:x1-x0,h:y1-y0,title:human(id.split('/').pop())+' · '+id.split('/')[0],says:sp[0],unlike:sp[1]||''})};
 mk('product/lending',px0,px1,0,py1);
 if(soft.length){const sx0=Math.min(...soft.map(b=>b.x))-AREAPAD,sx1=Math.max(...soft.map(b=>b.x+b.w))+AREAPAD,sy1=Math.max(...soft.map(b=>b.y+b.h))+AREAPAD;mk('software/lending',Math.min(sx0,px0),Math.max(sx1,px1),sy0,sy1)}
 for(const b of blocks){b.x=Math.round(b.x);b.y=Math.round(b.y)}}
// ---- the Layout table (world): one per layout id; never depends on zoom, hover or selection ----
function buildLayouts(){layoutWorld();const L={rect:Object.fromEntries(blocks.map(b=>[b.id,{x:b.x,y:b.y,w:b.w,h:b.h}])),areas:AREAS.map(a=>({...a})),areaTxt:{}};
 areaText(L);
 LT.product=L;return L}
function areaText(L){for(const band of BAND_IDS){const u=BAND[band].u,px=11*u,pad=8*u;L.areaTxt[band]=L.areas.map(a=>{const ls=wrapText(a.title,a.w-2*pad,px,700),w=Math.max(...ls.map(l=>tw(l,px,700)));
  return{id:a.id,lines:ls,x:a.x+pad,y:a.y+pad+px,px,lh:px*1.25,src:a.title,rect:{x:a.x+pad,y:a.y+pad,w,h:ls.length*px*1.25}}})}}
const areaTitleRects=(L,band)=>L.areaTxt[band].map(t=>t.rect);
