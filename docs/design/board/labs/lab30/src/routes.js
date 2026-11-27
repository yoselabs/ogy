// ===== routes per (layout, band): resolve ends, choose sides and slots, merge equal ends into roll-ups, route outer and inner pieces, hops, heads =====
const ROUTES={};// ROUTES[layout][band] = {routeId: route}
const FIELD_HUE={};{const fs=[...new Set(SCENE.edges.map(e=>e.field))].sort();fs.forEach((f,i)=>FIELD_HUE[f]=PALETTE[(i*5)%PALETTE.length]);FIELD_HUE.calls=CALLCOL;FIELD_HUE.covers_ends=CALLCOL}
const bounds0=(rects,pad)=>({x0:Math.min(...rects.map(r=>r.x))-pad,y0:Math.min(...rects.map(r=>r.y))-pad,x1:Math.max(...rects.map(r=>r.x+r.w))+pad,y1:Math.max(...rects.map(r=>r.y+r.h))+pad});
const centre=r=>[r.x+r.w/2,r.y+r.h/2];
// an end of an edge: its outer attachment (card side, or the frame's border port) and, where the band draws the part, its inner attachment
function mkAtts(L,band,res,otherRes,otherRef){const R=L.rect[res.node],g=GEOM[band][res.node],hasParts=res.hasBorder&&res.part!=='card';
 const pair=otherRes.node+'|'+otherRes.part+'|'+Math.round(otherRef[0])+','+Math.round(otherRef[1]),out={res,outer:null,inner:null};let J=null;
 if(res.hasBorder){const bp=GEOM.detail[res.node].borderPorts[res.truePart];J=[R.x+bp.x,R.y+bp.y];
  out.outer={node:res.node,part:'card',side:bp.side,kind:'card',pair,other:otherRef,base:J,rect:R,border:true,tp:res.truePart}}
 else{const side=sideToward(R,otherRef);out.outer={node:res.node,part:'card',side,kind:'card',pair,other:otherRef,base:addPt(L,res.node,g.ports.card[side]),rect:R}}
 if(hasParts){const pr=worldRect(L,res.node,g.parts[res.part]),kind=g.parts[res.part].kind,cx=pr.x+pr.w/2;
  const side=kind==='row'?(J[0]<cx?'W':'E'):sideToward(pr,J);
  out.inner={node:res.node,part:res.part,side,kind,pair:'@border',other:otherRef,base:addPt(L,res.node,g.ports[res.part][side]),rect:pr};out.outer.innerRef=out.inner;out.outer.tp=res.truePart}
 return out}
const finalPt=a=>shiftPt(a.base,a.side,a.off||0,a.rect);
function innerSides(g,aPart,bPart,L,node){const pa=worldRect(L,node,g.parts[aPart]),pb=worldRect(L,node,g.parts[bPart]),ka=g.parts[aPart].kind,kb=g.parts[bPart].kind;
 const right=pb.x>pa.x+pa.w/2+10,left=pb.x+pb.w<pa.x+pa.w/2-10;let sa,sb;
 if(right){sa='E';sb='W'}else if(left){sa='W';sb='E'}else{sa='E';sb='E'}
 if(ka==='row'&&sa!=='E'&&sa!=='W')sa='E';return[sa,sb,pa,pb]}
// ports on one side are at least 24 apart and at least one hop apart (12u): a run that crosses a lane next to its own keeps hop room between the two
const portPitch=u=>Math.max(PITCH,Math.ceil(12*u));
// joins on one frame side: one per target part (every edge into a part shares it). A join sits where its part's port is, so the inner piece runs straight: a row's
// port may slide inside its row (5 from the edges), a slot's along its side (20 from the corners). Joins keep their order (no inversions with the ports) and at least PITCH
// apart; where the order and the slack cannot meet, the inner piece jogs.
function placeJoins(atts,PITCH){const groups={};
 for(const a of atts)if(a.border)(groups[a.node+'|'+a.side]??=[]).push(a);
 const fixedAt={};for(const a of atts)if(!a.border&&a.kind==='card'&&a.part==='card')(fixedAt[a.node+'|'+a.side]??=[]).push(a);
 for(const k in groups){const g=groups[k],h=g[0].side==='E'||g[0].side==='W',ax=h?1:0,R=g[0].rect,lo=(h?R.y:R.x)+20,hi=(h?R.y+R.h:R.x+R.w)-20,by={};
  for(const a of g)(by[a.tp]??=[]).push(a);
  const items=Object.values(by).map(l=>{const a=l[0],inn=a.innerRef,face=inn&&inn.side===a.side,d=inn?inn.base[ax]:a.base[ax];
   let sl=0;if(face){const r=inn.rect,a0=h?r.y:r.x,a1=h?r.y+r.h:r.x+r.w;sl=inn.kind==='row'?Math.max(0,(a1-a0)/2-5):Math.max(0,(a1-a0)/2-20)}
   return{l,d,face,lo:Math.max(lo,d-sl),hi:Math.min(hi,d+sl),v:d}}).concat((fixedAt[k]||[]).map(a=>({l:[],d:a.pt[ax],lo:a.pt[ax],hi:a.pt[ax],v:a.pt[ax],fixed:true}))).sort((p,q)=>p.d-q.d);
  for(let pass=0;pass<3;pass++){let last=-1e9;for(const it of items){if(it.fixed){it.v=it.d;last=it.d;continue}it.v=Math.max(it.v,lo,last+PITCH);last=it.v}
   let nxt=1e9;for(let i=items.length-1;i>=0;i--){const it=items[i];if(it.fixed){nxt=it.d;continue}it.v=Math.min(it.v,hi,nxt-PITCH);nxt=it.v}}
  for(const it of items){if(it.fixed)continue;const v=snapEven(it.v);for(const a of it.l){a.pt=h?[a.pt[0],v]:[v,a.pt[1]];const inn=a.innerRef;if(it.face&&v>=it.lo-1&&v<=it.hi+1)inn.pt=h?[inn.pt[0],v]:[v,inn.pt[1]]}}}}
function computeRoutes(lid,band){COUNT.route++;const L=LAYOUTS[lid],u=BAND[band].u,S=SZ(u),hasParts=band==='flow'||band==='detail';
 if(band==='areas')return areaRoutes(L,u);
 const cards=blocks.map(b=>({id:b.id,...L.rect[b.id]})),items=[];
 for(const e of SCENE.edges){if(e.mode==='inner'&&!hasParts)continue;
  const a=resolveEnd(e.from,band),b=resolveEnd(e.to,band);
  if(e.mode==='inner'){if(a.part==='card'||b.part==='card'||a.part===b.part||a.node!==b.node)continue;items.push({e,a,b,inner:true});continue}
  const ra=a.hasBorder?addPt(L,a.node,GEOM.detail[a.node].borderPorts[a.truePart]):centre(L.rect[a.node]),rb=b.hasBorder?addPt(L,b.node,GEOM.detail[b.node].borderPorts[b.truePart]):centre(L.rect[b.node]);
  items.push({e,a,b,A:mkAtts(L,band,a,b,rb),B:mkAtts(L,band,b,a,ra)})}
 // inner links (same frame): both ends are parts
 for(const it of items.filter(x=>x.inner)){const g=GEOM[band][it.a.node],[sa,sb,pa,pb]=innerSides(g,it.a.part,it.b.part,L,it.a.node);
  const mk=(res,side,pr,part,other)=>({res,outer:null,inner:{node:res.node,part,side,kind:g.parts[part].kind,pair:other,other:centre(pr===pa?pb:pa),base:addPt(L,res.node,g.ports[part][side]),rect:pr}});
  it.A=mk(it.a,sa,pa,it.a.part,it.b.node+'|'+it.b.part);it.B=mk(it.b,sb,pb,it.b.part,it.a.node+'|'+it.a.part)}
 const atts=[];for(const it of items)for(const X of [it.A,it.B]){for(const k of ['outer','inner'])if(X[k])atts.push(X[k])}
 // slots: border ports use their own group, so give them a distinct part key
 for(const a of atts)if(a.border)a.part='@border';
 const pp=portPitch(u);assignSlots(atts,pp);for(const a of atts){a.pt=finalPt(a);if(a.border)a.part='card'}
 placeJoins(atts,pp)
 // facing card ports a few units apart: move the far end onto the line, so the arrow is straight, not a jog
 const cnt={};for(const a of atts)cnt[a.node+'|'+a.part+'|'+a.side]=(cnt[a.node+'|'+a.part+'|'+a.side]||0)+1;
 for(const it of items){const a=it.A.outer,b=it.B.outer;if(!a||!b||a.border||b.border||(it.A.inner||it.B.inner))continue;
  const hz=(a.side==='E'&&b.side==='W')||(a.side==='W'&&b.side==='E'),vt=(a.side==='S'&&b.side==='N')||(a.side==='N'&&b.side==='S');if(!hz&&!vt)continue;
  const k=hz?1:0,d=b.pt[k]-a.pt[k];if(d===0)continue;
  const tgt=cnt[b.node+'|'+b.part+'|'+b.side]===1?[b,a]:cnt[a.node+'|'+a.part+'|'+a.side]===1?[a,b]:null;if(!tgt)continue;
  const[mv,ref]=tgt,lo=(hz?mv.rect.y:mv.rect.x)+20,hi=(hz?mv.rect.y+mv.rect.h:mv.rect.x+mv.rect.w)-20,v=ref.pt[k];if(v>=lo&&v<=hi)mv.pt=hz?[mv.pt[0],v]:[v,mv.pt[1]]}
 // roll-ups: equal resolved ends merge
 const sig=x=>[x.outer,x.inner].map(a=>a?[a.node,a.part,a.side,a.slot].join(':'):'-').join('/'),groups=new Map();
 for(const it of items){const k=sig(it.A)+'>>'+sig(it.B);(groups.get(k)||groups.set(k,[]).get(k)).push(it)}
 // routers
 const extra=[],stubsO=[],stubsOf=(arr,p,s)=>arr.push([p,[p[0]+DIRV[s][0]*S.minLast,p[1]+DIRV[s][1]*S.minLast]]),pushTo=(arr,p,s)=>arr.push([p[0]+DIRV[s][0]*S.minLast,p[1]+DIRV[s][1]*S.minLast]),push=(p,s)=>{pushTo(extra,p,s);stubsOf(stubsO,p,s)};
 for(const a of atts)if(a.kind==='card')push(a.pt,a.side);
 const area0=bounds0(cards,12*S.minLast),outerR=makeRouter([...cards,...areaTitleRects(L,band)],area0,S.corner,u,extra,stubsO);
 const frameR={};
 const fr=node=>frameR[node]||(frameR[node]=(()=>{const R=L.rect[node],g=GEOM[band][node],rects=[],fx=[],fs=[];
  for(const id in g.parts)if(g.parts[id].kind==='slot')rects.push(worldRect(L,node,g.parts[id]));
  for(const t of g.texts)if(t.part==='head')rects.push({x:R.x+t.rect.x,y:R.y+t.rect.y,w:t.rect.w,h:t.rect.h});
  for(const a of atts){if(a.node!==node)continue;if(a.kind!=='card'){pushTo(fx,a.pt,a.side);stubsOf(fs,a.pt,a.side)}else if(a.border){pushTo(fx,a.pt,OPP[a.side]);stubsOf(fs,a.pt,OPP[a.side])}}
  return makeRouter(rects,{x0:R.x,y0:R.y,x1:R.x+R.w,y1:R.y+R.h},S.corner,u,fx,fs)})());
 const routes={},innerShape=new Map();let rn=0;
 const sorted=[...groups.values()].sort((p,q)=>dist1(p[0])-dist1(q[0]));
 function dist1(it){const a=it.A.outer||it.A.inner,b=it.B.outer||it.B.inner;return Math.abs(a.pt[0]-b.pt[0])+Math.abs(a.pt[1]-b.pt[1])}
 for(const grp of sorted){const it=grp[0],pieces=[],A=it.A,B=it.B;let ok=true,why=null;
  // two edges between the same two points of a frame share one inner piece (a bundle): the second reuses the first's shape instead of routing round it
  const run=(router,p0,s0,p1,s1,kind)=>{const key=kind==='inner'?[p0,p1].map(String).sort().join('|')+'|'+router.rects.length:null,hit=key&&innerShape.get(key);
   if(hit){const same=String(hit[0])===String(p0);pieces.push({kind,pts:(same?hit:[...hit].reverse()).map(p=>[...p]),hops:[],rects:router.rects,bounds:router.bounds,twin:hit.pc});return}
   const r=runRoute(router,p0,s0,p1,s1,u);if(!r){ok=false;why={kind,p0,s0,p1,s1};return}const pc={kind,pts:r.pts,hops:[],rects:router.rects,bounds:router.bounds};pieces.push(pc);if(key){const sh=r.pts.map(p=>[...p]);sh.pc=pc;innerShape.set(key,sh)}};
  if(it.inner){run(fr(it.a.node),A.inner.pt,A.inner.side,B.inner.pt,B.inner.side,'inner')}
  else{
   if(A.inner)run(fr(it.a.node),A.inner.pt,A.inner.side,A.outer.pt,OPP[A.outer.side],'inner');
   run(outerR,A.outer.pt,A.outer.side,B.outer.pt,B.outer.side,'outer');
   if(B.inner)run(fr(it.b.node),B.outer.pt,OPP[B.outer.side],B.inner.pt,B.inner.side,'inner')}
  if(!ok){routes['x'+(rn++)]={failed:true,edges:grp.map(g=>g.e.id),why};continue}
  const id=grp.length>1?'r'+String(rn++).padStart(3,'0'):it.e.id,last=pieces[pieces.length-1];
  const endOf=(X,role)=>{const q=X.inner||X.outer;return{node:q.node,part:q.part,side:q.side,slot:q.slot||0,pt:q.pt}};
  const fields=[...new Set(grp.map(g=>fieldWord(g.e.field)))];
  routes[id]={pieces,from:endOf(A,'from'),to:endOf(B,'to'),join:(it.inner?null:A.inner&&A.outer.border?{node:A.outer.node,part:'card',side:A.outer.side,pt:A.outer.pt}:B.inner&&B.outer.border?{node:B.outer.node,part:'card',side:B.outer.side,pt:B.outer.pt}:null),
   head:null,label:null,rollup:grp.length>1?{count:grp.length,members:grp.map(g=>g.e.id)}:null,field:it.e.field,fields,edgeIds:grp.map(g=>g.e.id),
   fromAddr:it.e.from,toAddr:it.e.to,fromNode:it.e.fromNode,toNode:it.e.toNode,mode:it.e.mode,col:FIELD_HUE[it.e.field]||'#777',call:it.e.field==='calls'||it.e.field==='covers_ends',members:grp.map(g=>g.e)}}
 finishRoutes(routes,u);return routes}
function finishRoutes(routes,u){if(!Object.values(routes).some(r=>r.field==='areas'))assignChannels(routes,u);for(const id of Object.keys(routes)){if(routes[id].failed){continue}const r=routes[id];r.head=headOf(r.pieces[r.pieces.length-1].pts,u)}
 findHops(Object.fromEntries(Object.entries(routes).filter(([k,v])=>!v.failed)),u);
 for(const id in routes){const r=routes[id];if(r.failed)continue;const n=r.pieces.length;r.pieces.forEach((pc,i)=>{pc.d=pathD(pc,u,i===n-1?r.head.base:null)})}}
// ---- areas band: one roll-up per pair of areas, between the area frames ----
function areaRoutes(L,u){const S=SZ(u),areas=L.areas,aid=n=>N[n]?.area,groups=new Map();
 for(const e of SCENE.edges){const a=B[e.fromNode]?.n.area,b=B[e.toNode]?.n.area;if(!a||!b||a===b)continue;const k=a+'>'+b;(groups.get(k)||groups.set(k,[]).get(k)).push(e)}
 const rect=id=>areas.find(a=>a.id===id),routes={},extra=[];let n=0;const pre=[];
 for(const[k,g]of groups){const[a,b]=k.split('>'),ra=rect(a),rb=rect(b);const sa=sideToward(ra,centre(rb)),sb=sideToward(rb,centre(ra));
  const lane=(pre.length%2?1:-1)*Math.ceil((pre.length+1)/2)*12*u*(pre.length?1:0),ax=sidePts(ra)[sa],bx=sidePts(rb)[sb];
  const horiz=sa==='E'||sa==='W',shift=horiz?[0,lane]:[lane,0];
  const pa=[ax.x+shift[0],ax.y+shift[1]],pb=[horiz?bx.x:ax.x+shift[0],horiz?ax.y+shift[1]:bx.y];
  pre.push({a,b,g,sa,sb,pa,pb});extra.push([pa[0]+DIRV[sa][0]*S.minLast,pa[1]+DIRV[sa][1]*S.minLast],[pb[0]+DIRV[sb][0]*S.minLast,pb[1]+DIRV[sb][1]*S.minLast])}
 const router=makeRouter(areas.map(a=>({x:a.x,y:a.y,w:a.w,h:a.h})),bounds0(areas,6*S.minLast),S.corner,u,extra,[]);
 for(const p of pre){const r=runRoute(router,p.pa,p.sa,p.pb,p.sb,u,true,true);if(!r)continue;const id='r'+String(n++).padStart(3,'0');
  routes[id]={pieces:[{kind:'outer',pts:r.pts,hops:[]}],from:{node:p.a,part:'card',side:p.sa,slot:0,pt:p.pa},to:{node:p.b,part:'card',side:p.sb,slot:0,pt:p.pb},join:null,head:null,label:null,
   rollup:{count:p.g.length,members:p.g.map(e=>e.id)},field:'areas',fields:[plural(p.g.length,'link','links')],edgeIds:p.g.map(e=>e.id),fromAddr:p.a,toAddr:p.b,fromNode:p.a,toNode:p.b,mode:'arrow',col:'#6b7285',members:p.g}}
 finishRoutes(routes,u);return routes}
