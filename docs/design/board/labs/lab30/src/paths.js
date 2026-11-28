// ===== paths: hops, arrowheads and the `d` strings, from the route skeletons. Computed once per (layout, band). =====
const f2=v=>Math.round(v*100)/100;
const segs=pts=>pts.slice(0,-1).map((p,i)=>({a:p,b:pts[i+1],i}));
const isH=s=>s.a[1]===s.b[1];
// the arrowhead: tip on the port, base 10u back along the last segment
function headOf(pts,u){const S=SZ(u),a=pts[pts.length-2],t=pts[pts.length-1],dx=Math.sign(t[0]-a[0]),dy=Math.sign(t[1]-a[1]);
 const base=[t[0]-dx*S.head,t[1]-dy*S.head],dir=dx>0?'E':dx<0?'W':dy>0?'S':'N';
 return{tip:t,base,len:S.head,halfW:S.halfW,dir,d:`M${f2(t[0])},${f2(t[1])}L${f2(base[0]-dy*S.halfW)},${f2(base[1]+dx*S.halfW)}L${f2(base[0]+dy*S.halfW)},${f2(base[1]-dx*S.halfW)}Z`}}
// crossings between pieces of different routes: one of the two segments hops over the other, whichever has room (never inside a corner or the first and last 22u)
function findHops(routes,u){const S=SZ(u),all=[];
 for(const id in routes)for(const [pi,pc] of routes[id].pieces.entries()){pc.hops=[];const sg=segs(pc.pts);
  for(const s of sg){const h=isH(s),a=h?s.a[0]:s.a[1],b=h?s.b[0]:s.b[1],dir=Math.sign(b-a),first=s.i===0,last=s.i===sg.length-1,
   lo=Math.min(a,b)+(dir>0?(first?S.minLast:S.corner):(last?S.minLast:S.corner)),hi=Math.max(a,b)-(dir>0?(last?S.minLast:S.corner):(first?S.minLast:S.corner));
   all.push({route:id,pc,s,h,lo,hi,coord:h?s.a[1]:s.a[0],ext:h?[Math.min(s.a[0],s.b[0]),Math.max(s.a[0],s.b[0])]:[Math.min(s.a[1],s.b[1]),Math.max(s.a[1],s.b[1])]})}}
 const H=all.filter(x=>x.h),V=all.filter(x=>!x.h);
 const X=[],missList=[];
 for(const a of H)for(const b of V){if(b.route===a.route)continue;const x=b.coord,y=a.coord;
  if(x>a.ext[0]+1&&x<a.ext[1]-1&&y>b.ext[0]+1&&y<b.ext[1]-1)X.push({a,b,x,y,done:false})}
 // a hop is as wide as the room allows: its radius is the hop size, cut to the distance from the turns and to half the distance to the nearest other crossing of the same run
 const onSeg=new Map();for(const c of X)for(const sg of [c.a,c.b]){(onSeg.get(sg)||onSeg.set(sg,[]).get(sg)).push(sg.h?c.x:c.y)}
 const fit=(seg,c)=>{let dn=1e9;for(const v of onSeg.get(seg)||[]){const d=Math.abs(v-c);if(d>1.2&&d<dn)dn=d}return Math.min(S.hop,c-seg.lo,seg.hi-c,(dn-1)/2)};
 // crossings at one spot (routes that share a lane) get ONE hop, hosted by the segment that all of them cross
 const min=S.hop*.5,clash=(sg,c,r)=>sg.pc.hops.some(k=>k.seg===sg.s.i&&Math.abs((sg.h?k.at[0]:k.at[1])-c)<k.r+r+1);
 for(const c0 of X){if(c0.done)continue;const grp=X.filter(q=>!q.done&&Math.hypot(q.x-c0.x,q.y-c0.y)<1.2);grp.forEach(q=>q.done=true);
  let hosts=[c0.a,c0.b].filter(h=>grp.every(q=>q.a===h||q.b===h));if(!hosts.length)hosts=[c0.a,c0.b];
  const cand=hosts.map(sg=>({seg:sg,r:fit(sg,sg.h?c0.x:c0.y)})).filter(c=>c.r>=min&&!clash(c.seg,c.seg.h?c0.x:c0.y,c.r)).sort((p,q)=>q.r-p.r||(p.seg.h?-1:1));
  if(!cand.length){missList.push({u,at:[c0.x,c0.y],n:grp.length,ids:[...new Set(grp.flatMap(q=>[q.a.route,q.b.route]))]});continue}
  const pick=cand[0],sg=pick.seg,over=sg===c0.a?c0.b.route:c0.a.route;sg.pc.hops.push({seg:sg.s.i,at:[c0.x,c0.y],over,r:pick.r,axis:sg.h?'h':'v'})}
 return missList}
// rounded corners (radius 8u, clamped to half a segment) and hop arcs on horizontal segments; the last point is the head's base when `base` is given
function pathD(pc,u,base){const S=SZ(u),P=pc.pts.map(p=>[...p]);if(base)P[P.length-1]=base;
 const n=P.length,len=k=>Math.hypot(P[k+1][0]-P[k][0],P[k+1][1]-P[k][1]),cut=k=>Math.min(S.corner,len(k-1)/2,len(k)/2);
 let d=`M${f2(P[0][0])},${f2(P[0][1])}`;
 for(let k=0;k<n-1;k++){const a=P[k],b=P[k+1],ux=Math.sign(b[0]-a[0]),uy=Math.sign(b[1]-a[1]);
  const startCut=k>0?cut(k):0,endCut=k<n-2?cut(k+1):0;
  if(uy===0){const hs=(pc.hops||[]).filter(h=>h.seg===k).sort((p,q)=>ux*(p.at[0]-q.at[0]));
   for(const h of hs){const x=h.at[0],r=h.r;d+=`L${f2(x-ux*r)},${f2(a[1])}A${f2(r)},${f2(r)} 0 0 ${ux>0?1:0} ${f2(x+ux*r)},${f2(a[1])}`}}
  else if(ux===0){const hs=(pc.hops||[]).filter(h=>h.seg===k).sort((p,q)=>uy*(p.at[1]-q.at[1]));
   for(const h of hs){const y=h.at[1],r=h.r;d+=`L${f2(a[0])},${f2(y-uy*r)}A${f2(r)},${f2(r)} 0 0 ${uy>0?1:0} ${f2(a[0])},${f2(y+uy*r)}`}}
  const ex=b[0]-ux*endCut,ey=b[1]-uy*endCut;d+=`L${f2(ex)},${f2(ey)}`;
  if(k<n-2){const c=P[k+2],vx=Math.sign(c[0]-b[0]),vy=Math.sign(c[1]-b[1]),cc=cut(k+1);d+=`Q${f2(b[0])},${f2(b[1])} ${f2(b[0]+vx*cc)},${f2(b[1]+vy*cc)}`}}
 return d}
// sampling for self-checks and the labels: points along a skeleton
const lenOf=pts=>segs(pts).reduce((t,s)=>t+Math.hypot(s.b[0]-s.a[0],s.b[1]-s.a[1]),0);
