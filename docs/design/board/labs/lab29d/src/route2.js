// ---- rounded orthogonal path, with a hop (a small semicircle) at each crossing where this edge goes over another ----
// hops: {segmentIndex: [coordinate along the segment's axis, ...]}; a horizontal segment hops up, a vertical one hops right.
const HOP=8;
function pathD(p,r=9,hops=null,rh=HOP){let d=`M${p[0][0]},${p[0][1]}`;const n=p.length-1;
 for(let i=0;i<n;i++){const a=p[i],b=p[i+1],l=Math.hypot(b[0]-a[0],b[1]-a[1]),ux=(b[0]-a[0])/l,uy=(b[1]-a[1])/l,hz=a[1]===b[1];
  const hs=hops&&hops[i]?[...hops[i]].sort((x,y)=>(hz?(x-y)*ux:(x-y)*uy)):[];
  for(const c of hs){const sw=(hz?ux:uy)>0?1:0;
   d+=hz?`L${c-ux*rh},${a[1]}A${rh},${rh} 0 0 ${sw} ${c+ux*rh},${a[1]}`:`L${a[0]},${c-uy*rh}A${rh},${rh} 0 0 ${sw} ${a[0]},${c+uy*rh}`}
  if(i<n-1){const c=p[i+2],l2=Math.hypot(c[0]-b[0],c[1]-b[1]),k=Math.min(r,l/2,l2/2),vx=(c[0]-b[0])/l2,vy=(c[1]-b[1])/l2;
   d+=`L${b[0]-ux*k},${b[1]-uy*k}Q${b[0]},${b[1]} ${b[0]+vx*k},${b[1]+vy*k}`}
  else d+=`L${b[0]},${b[1]}`}
 return d}
// crossings between different edges: every perpendicular crossing gets a hop on the segment with room for it (horizontal first)
function computeHops(list,rh=HOP,corner=10){const S=list.map(e=>{const s=[];for(let i=0;i<e.pts.length-1;i++){const [x1,y1]=e.pts[i],[x2,y2]=e.pts[i+1];s.push({i,x1,y1,x2,y2,h:y1===y2})}return s});
 for(const e of list)e.hops={};let total=0;const bad=[];const M=rh+corner+1;
 const room=(s,c,e)=>{const lo=Math.min(s.h?s.x1:s.y1,s.h?s.x2:s.y2),hi=Math.max(s.h?s.x1:s.y1,s.h?s.x2:s.y2);if(c-lo<M||hi-c<M)return false;return !(e.hops[s.i]||[]).some(q=>Math.abs(q-c)<2*rh+2)};
 for(let a=0;a<list.length;a++)for(let b=0;b<list.length;b++){if(a===b)continue;
  for(const h of S[a].filter(s=>s.h))for(const v of S[b].filter(s=>!s.h)){const x=v.x1,y=h.y1;
   if(!(x>Math.min(h.x1,h.x2)&&x<Math.max(h.x1,h.x2)&&y>Math.min(v.y1,v.y2)&&y<Math.max(v.y1,v.y2)))continue;total++;
   if(room(h,x,list[a]))(list[a].hops[h.i]??=[]).push(x);else if(room(v,y,list[b]))(list[b].hops[v.i]??=[]).push(y);else bad.push({a,b,x,y})}}
 return{total,bad}}
// ---- one stable hue per pair of cards: a hash of the pair picks it; edges that meet at a card are kept apart ----
const hash=s=>{let h=2166136261;for(let i=0;i<s.length;i++){h^=s.charCodeAt(i);h=Math.imul(h,16777619)}return h>>>0};
function assignHues(){const used={};const n=PALETTE.length;
 for(const u of [...bundles].sort((p,q)=>(p.a+'>'+p.b).localeCompare(q.a+'>'+q.b))){
  if(u.cls==='call'){u.hue=-1;u.col=CALLCOL;u.mk='arp';continue}
  const taken=new Set([...(used[u.a]||[]),...(used[u.b]||[])]);let k=hash(u.a+'>'+u.b)%n;for(let t=0;t<n&&taken.has(k);t++)k=(k+5)%n;
  u.hue=k;u.col=PALETTE[k];u.mk='ar-'+k;for(const id of [u.a,u.b])(used[id]??=new Set()).add(k)}}
function routeAll(){// inter-block edges
 const rects=blocks.map(b=>({x:b.x,y:b.y,w:b.w,h:b.h}));const x0=Math.min(...AREAS.map(a=>a.x))-100,y0=Math.min(...AREAS.map(a=>a.y))-100,x1=Math.max(...AREAS.map(a=>a.x+a.w))+100,y1=Math.max(...AREAS.map(a=>a.y+a.h))+100;
 for(const a of AREAS)rects.push({x:a.x+10,y:a.y,w:Math.min(a.w-20,640),h:AREAHEAD-10});
 const R=new Router(x0,y0,x1-x0,y1-y0,20,rects,18);
 const order=[...bundles].sort((p,q)=>(B[p.a].x-B[p.b].x)**2+(B[p.a].y-B[p.b].y)**2-((B[q.a].x-B[q.b].x)**2+(B[q.a].y-B[q.b].y)**2)||p.id.localeCompare(q.id));
 // ports on the upper part of a card (what is drawn at every level); a port cell another edge already uses is avoided when another is free
 const port=b=>b.type==='note'?{x:b.x,y:b.y,w:b.w,h:Math.min(b.h,Math.max(150,b.h*.55))}:b;
 const fresh=l=>{const f=l.filter(c=>!R.uh[c.j*R.nx+c.i]&&!R.uv[c.j*R.nx+c.i]);return f.length?f:l};
 for(const u of order){const A=B[u.a],Bb=B[u.b];const s=fresh(R.ring(port(A))),e=fresh(R.ring(port(Bb)));u.pts=R.path(s,e)||[[A.x+A.w,A.y+A.h/2],[Bb.x,Bb.y+Bb.h/2]]}
 const hp=computeHops(bundles);bundles.forEach(u=>{});LAB_HOPS=hp;
 // inside each frame: from a row to the slot it leads to
 for(const w of WF){const f=B[w.id];const slots=f.steps.map(id=>({x:f.x+scr[id].lx,y:f.y+scr[id].ly,w:SW,h:scr[id].h}));
  const hdr={x:f.x,y:f.y,w:f.w,h:HEAD0};const IR=new Router(f.x,f.y,f.w,f.h,6,[...slots,hdr],7);f.iedges=[];
  const incoming={};for(const sid of f.steps){const S=scr[sid];S.bt?.forEach((bt,i)=>{for(const t of bt.r.then)if(scr[t])(incoming[t]??=[]).push({sid,i,y:S.ly+bt.y+bt.h/2})})}
  for(const t in incoming)incoming[t].sort((p,q)=>p.y-q.y);
  for(const t in incoming){const T=scr[t];const arr=incoming[t];arr.forEach((a,k)=>{const S=scr[a.sid],bt=S.bt[a.i];const ay=f.y+S.ly+bt.y+bt.h/2,ax=f.x+S.lx+SW;
    const ty=f.y+T.ly+Math.min(T.h-10,18+k*14);const start=IR.at({x:ax,y:Math.round(ay/6)*6},'R'),end=IR.at({x:f.x+T.lx,y:Math.round(ty/6)*6},'L');
    let pts=start.length&&end.length?IR.path(start,end):null;if(!pts)pts=[[ax,ay],[f.x+T.lx,ty]];
    const ok=T.end?(T.n.result==='failure'?'no':'ok'):'step';f.iedges.push({sid:a.sid,row:bt.r.id,to:t,pts,cls:ok})})}
  f.hopInfo=computeHops(f.iedges,3,7)}
 assignHues()}
let LAB_HOPS=null;
