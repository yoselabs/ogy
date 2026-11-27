// ===== nudge: a post-pass over the routed skeletons of one (layout, band). Interior segments slide sideways (the neighbours stretch) until no two routes share a lane
// (parallel segments at least 2 hop diameters apart) and every proper crossing has room for exactly one hop, on a segment that has no other crossing too near. =====
// Runs once per (layout, band) at boot, before hops are placed; never on zoom, hover or select.
function nudgeRoutes(routes,u){const S=SZ(u),minR=S.hop*.5,gap=2*S.hop+2,all=[];
 for(const id in routes){const r=routes[id];if(r.failed)continue;for(const pc of r.pieces)all.push({id,pc})}
 const geo=(pc,i)=>{const a=pc.pts[i],b=pc.pts[i+1],h=a[1]===b[1],n=pc.pts.length-1;
  const lo0=h?Math.min(a[0],b[0]):Math.min(a[1],b[1]),hi0=h?Math.max(a[0],b[0]):Math.max(a[1],b[1]),dirPos=h?b[0]>a[0]:b[1]>a[1];
  const first=i===0,last=i===n-1,cutLo=(dirPos?first:last)?S.minLast:S.corner,cutHi=(dirPos?last:first)?S.minLast:S.corner;
  return{h,k:h?a[1]:a[0],lo0,hi0,lo:lo0+cutLo,hi:hi0-cutHi}};
 const segsAll=()=>{const o=[];for(const x of all)for(let i=0;i<x.pc.pts.length-1;i++)o.push({id:x.id,pc:x.pc,i,g:geo(x.pc,i)});return o};
 // crossings of one segment with everything else (other routes)
 const cross=(s,list)=>{const o=[];for(const t of list){if(t.id===s.id||t.g.h===s.g.h)continue;const H=s.g.h?s:t,V=s.g.h?t:s;
   if(V.g.k>H.g.lo0+1&&V.g.k<H.g.hi0-1&&H.g.k>V.g.lo0+1&&H.g.k<V.g.hi0-1)o.push({t,x:V.g.k,y:H.g.k,c:s.g.h?V.g.k:H.g.k})}return o};
 const spacing=(s,list)=>{const cs=cross(s,list).map(c=>c.c).sort((a,b)=>a-b);for(let i=1;i<cs.length;i++)if(cs[i]-cs[i-1]<gap)return false;return true};
 const roomOK=(s,c)=>Math.min(c-s.g.lo,s.g.hi-c)>=minR;
 function cost(items,list){let c=0;
  for(const s of items){
   for(const t of list){if(t.id===s.id||t.g.h!==s.g.h)continue;if(Math.abs(t.g.k-s.g.k)<4&&Math.min(t.g.hi0,s.g.hi0)-Math.max(t.g.lo0,s.g.lo0)>1)c+=1000}
   for(const x of cross(s,list)){const A=s,B=x.t;
    const ok=(roomOK(A,x.c)&&spacing(A,list))||(roomOK(B,s.g.h?x.y:x.x)&&spacing(B,list));if(!ok)c+=10}}
  return c}
 const hitsObst=(pc,s)=>{const rs=pc.rects||[];const a=pc.pts[s],b=pc.pts[s+1];
  const x0=Math.min(a[0],b[0]),x1=Math.max(a[0],b[0]),y0=Math.min(a[1],b[1]),y1=Math.max(a[1],b[1]);
  return rs.some(r=>{const m=2;const ox=x0===x1?(x0>r.x-m&&x0<r.x+r.w+m):(Math.max(x0,r.x-m)<Math.min(x1,r.x+r.w+m)),oy=y0===y1?(y0>r.y-m&&y0<r.y+r.h+m):(Math.max(y0,r.y-m)<Math.min(y1,r.y+r.h+m));return ox&&oy})};
 const inBounds=(pc,p)=>{const b=pc.bounds;return !b||(p[0]>=b.x0&&p[0]<=b.x1&&p[1]>=b.y0&&p[1]<=b.y1)};
 const shifts=[];for(const m of [1,2,3,4,6,8,12,16])shifts.push(m*S.hop*.6,-m*S.hop*.6);
 let seed=7;const rnd=()=>{seed=(seed*1103515245+12345)&0x7fffffff;return seed/0x7fffffff};
 for(let pass=0;pass<14;pass++){const neutral=pass%2===1;let moved=0;const list=segsAll();
  for(const x of all){const pc=x.pc,n=pc.pts.length-1;
   for(let i=1;i<n-1;i++){// interior segments only: not the first or the last
    const find=(k)=>list.find(q=>q.pc===pc&&q.i===k);
    const base=[find(i-1),find(i),find(i+1)];const keys=new Set(base);for(const q of base)for(const c of cross(q,list))keys.add(c.t);const keyL=[...keys].map(q=>[q.pc,q.i]);const items=[...keys];let best=cost(items,list),bestD=0;
    const a=pc.pts[i],b=pc.pts[i+1],h=a[1]===b[1],ax=h?1:0;const dirs={};for(const k of [i-1,i+1])dirs[k]=[Math.sign(pc.pts[k+1][0]-pc.pts[k][0]),Math.sign(pc.pts[k+1][1]-pc.pts[k][1])];
    if(cost(items,list)===0)continue;
    for(const d of shifts){
     const save=[[...a],[...b]];a[ax]+=d;b[ax]+=d;
     // neighbours keep their direction and their minimum length (first and last pieces: the stub)
     const ok=[i-1,i+1].every(k=>{const p=pc.pts[k],q=pc.pts[k+1],v=[q[0]-p[0],q[1]-p[1]],len=Math.hypot(v[0],v[1]),req=(k===0||k===n-1)?S.minLast:S.corner,o=dirs[k];
      return len>=req-.01&&Math.sign(v[0])===o[0]&&Math.sign(v[1])===o[1]})&&[i-1,i,i+1].every(k=>k===0||k===n-1||!hitsObst(pc,k))&&inBounds(pc,a)&&inBounds(pc,b);
     if(ok){const l2=segsAll();const it2=keyL.map(([p2,k2])=>l2.find(q=>q.pc===p2&&q.i===k2));const c=cost(it2,l2);if(c<best-1e-6){best=c;bestD=d}}
     a[0]=save[0][0];a[1]=save[0][1];b[0]=save[1][0];b[1]=save[1][1]}
    if(bestD){a[ax]+=bestD;b[ax]+=bestD;moved++;list.length=0;list.push(...segsAll())}}}
  if(!moved)break}

 // repair: ask the hop placer itself. For every crossing it cannot serve, slide the segments of the two routes near it (all lane offsets) and keep the slide that leaves fewest unserved crossings.
 const live=Object.fromEntries(Object.entries(routes).filter(([k,v])=>!v.failed)),count=()=>findHops(live,u);
 const wide=[];for(let m=1;m<=36;m++)wide.push(m*S.hop*.5,-m*S.hop*.5);
 let M=count();
 for(let round=0;round<5&&M.length;round++){let improved=false;
  for(const m of M.slice(0,16)){if(!M.length)break;
   for(const id of m.ids){for(const pc of live[id].pieces){const n=pc.pts.length-1;
    for(let i=1;i<n-1;i++){const a=pc.pts[i],b=pc.pts[i+1];if(Math.hypot((a[0]+b[0])/2-m.at[0],(a[1]+b[1])/2-m.at[1])>120*u+Math.hypot(a[0]-b[0],a[1]-b[1])/2)continue;
     const ax=a[1]===b[1]?1:0,dirs={};for(const k of [i-1,i+1])dirs[k]=[Math.sign(pc.pts[k+1][0]-pc.pts[k][0]),Math.sign(pc.pts[k+1][1]-pc.pts[k][1])];
     let best=M.length,bd=0;
     for(const d of wide){const sv=[[...a],[...b]];a[ax]+=d;b[ax]+=d;
      const ok=[i-1,i+1].every(k=>{const p=pc.pts[k],q=pc.pts[k+1],v=[q[0]-p[0],q[1]-p[1]],o=dirs[k];return Math.hypot(v[0],v[1])>=((k===0||k===n-1)?S.minLast:S.corner)-.01&&Math.sign(v[0])===o[0]&&Math.sign(v[1])===o[1]})&&[i-1,i,i+1].every(k=>k===0||k===n-1||!hitsObst(pc,k))&&inBounds(pc,a)&&inBounds(pc,b);
      if(ok){const c=count().length;if(c<best){best=c;bd=d}}
      a[0]=sv[0][0];a[1]=sv[0][1];b[0]=sv[1][0];b[1]=sv[1][1]}
     if(bd){a[ax]+=bd;b[ax]+=bd;M=count();improved=true}}}}}
  if(!improved)break}
 for(const x of all){x.pc.pts=simplify(x.pc.pts.map(p=>[Math.round(p[0]*100)/100,Math.round(p[1]*100)/100]))}}
