// ===== channels: lane assignment by channel routing. The router (route.js) only chooses WHICH corridors a route uses; this pass gives every interior segment its own TRACK. =====
// For one (layout, band), alternately for horizontal and vertical segments:
//  1. a segment is movable when it is interior (not the first or last run of a piece); its free interval is the contiguous range of lattice positions where its
//     neighbours keep their direction and length (stubs stay >= the minimum last piece, legs >= a corner) and nothing meets a card;
//  2. two parallel segments CONFLICT when their extents overlap after each end is stretched by corner + hop room (so a crosser and the host's end leg are in conflict);
//  3. conflicting segments are chained into channels (connected components of movable segments; stubs and other fixed runs are static walls);
//  4. each channel is ordered so the legs at the ends of the segments do not cross (path order: whoever turns inside the other's span goes to the side it turns to);
//  5. tracks are assigned left-edge: forward pass at pitch >= 2 hop diameters, falling back to the tight pitch; a channel that cannot hold its tracks is left as it is.
// Result: every proper crossing keeps >= one pitch from the turns of both segments, so a hop (radius <= 6u, >= 3u) always has room. Runs once per (layout, band) at boot.
function assignChannels(routes,u){const S=SZ(u),all=[];
 const twins=[];
 for(const id in routes){const r=routes[id];if(r.failed)continue;for(const pc of r.pieces){if(pc.twin)twins.push(pc);else all.push({id,pc})}}
 const EXT=S.corner+S.hop*.5,PITCHES=[24*u,18*u,14*u,12*u],LAT=Math.max(1,u*.8),MARGIN=S.corner*.95,REACH=Math.max(160*u,450),STRIDE=4*LAT;
 const sgn=Math.sign;
 // the first and last run of every piece (the stubs): a moved run may not start crossing one more of them than it did (a crossing of a stub can only be hopped by the crosser)
 const stubs=[];for(const x of all){const p=x.pc.pts,n=p.length-1;for(const i of n>1?[0,n-1]:[0])stubs.push({pc:x.pc,x0:Math.min(p[i][0],p[i+1][0]),x1:Math.max(p[i][0],p[i+1][0]),y0:Math.min(p[i][1],p[i+1][1]),y1:Math.max(p[i][1],p[i+1][1])})}
 const stubHits=(list,a,b)=>{const x0=Math.min(a[0],b[0]),x1=Math.max(a[0],b[0]),y0=Math.min(a[1],b[1]),y1=Math.max(a[1],b[1]);let c=0;
  for(const t of list){
   if(x0===x1&&t.y0===t.y1){if(x0>t.x0+1&&x0<t.x1-1&&t.y0>y0+1&&t.y0<y1-1)c++}
   else if(y0===y1&&t.x0===t.x1){if(y0>t.y0+1&&y0<t.y1-1&&t.x0>x0+1&&t.x0<x1-1)c++}}return c};
 const segOf=(x,i)=>{const pts=x.pc.pts,a=pts[i],b=pts[i+1],h=a[1]===b[1],n=pts.length-1,ax=h?1:0,t=h?0:1;
  const lo0=Math.min(a[t],b[t]),hi0=Math.max(a[t],b[t]);
  return{x,pc:x.pc,id:x.id,i,n,h,ax,t,k:a[ax],lo0,hi0,movable:i>0&&i<n-1,rs:null,st:null}};
 // the obstacles and stubs a run could meet while it slides (its swept box)
 const prep=s=>{const m=MARGIN+1,b=s.h?{x0:s.lo0-m,x1:s.hi0+m,y0:s.k-REACH,y1:s.k+REACH}:{x0:s.k-REACH,x1:s.k+REACH,y0:s.lo0-m,y1:s.hi0+m};
  s.rs=(s.pc.rects||[]).filter(r=>r.x<b.x1&&r.x+r.w>b.x0&&r.y<b.y1&&r.y+r.h>b.y0);
  s.st=stubs.filter(t=>t.pc!==s.pc&&t.x0<=b.x1&&t.x1>=b.x0&&t.y0<=b.y1&&t.y1>=b.y0)};
 const hitsRect=(rs,x0,y0,x1,y1,m)=>{for(const r of rs){if(Math.max(x0,r.x-m)<Math.min(x1,r.x+r.w+m)||(x0===x1&&x0>r.x-m&&x0<r.x+r.w+m)){
    const okx=x0===x1?(x0>r.x-m&&x0<r.x+r.w+m):(Math.max(x0,r.x-m)<Math.min(x1,r.x+r.w+m)),oky=y0===y1?(y0>r.y-m&&y0<r.y+r.h+m):(Math.max(y0,r.y-m)<Math.min(y1,r.y+r.h+m));
    if(okx&&oky)return true}}return false};
 // can segment s sit at coordinate k? neighbours keep direction and (at least the shorter of old and required) length; its line and the extensions of its legs stay clear
 function valid(s,k,skip){const pts=s.pc.pts,n=s.n,ax=s.ax,t=s.t,k0=s.k,bd=s.pc.bounds;if(!s.rs)prep(s);const rs=s.rs;
  const pa=pts[s.i-1],pe=pts[s.i+2];
  const L1=sgn(pts[s.i][ax]-pa[ax]),L2=sgn(pe[ax]-pts[s.i+1][ax]);
  const len1=L1*(k-pa[ax]),len2=L2*(pe[ax]-k),old1=L1*(k0-pa[ax]),old2=L2*(pe[ax]-k0);
  if((skip!==1&&len1<Math.min(old1,s.i-1===0?S.minLast:2*S.corner)-.01)||(skip!==2&&len2<Math.min(old2,s.i+1===n-1?S.minLast:2*S.corner)-.01)||len1<-.01||len2<-.01)return false;
  if(bd){const lo=ax===1?bd.y0:bd.x0,hi=ax===1?bd.y1:bd.x1;if(k<lo||k>hi)return false}
  const line=s.h?[s.lo0,k,s.hi0,k]:[k,s.lo0,k,s.hi0];
  if(hitsRect(rs,line[0],line[1],line[2],line[3],MARGIN))return false;
  // extension of the legs beyond their old end (the part that is new)
  for(const[p,old,len,oldLen,L,fixedEnd]of[[pa,k0,len1,old1,L1,pa],[pe,k0,len2,old2,L2,pe]]){if(len<=oldLen)continue;const o=Math.min(k,k0),c=Math.max(k,k0),at=p[t];
   const q=ax===1?[at,o,at,c]:[o,at,c,at];if(hitsRect(rs,q[0],q[1],q[2],q[3],MARGIN))return false}
  if(stubHits(s.st,...(s.h?[[s.lo0,k],[s.hi0,k]]:[[k,s.lo0],[k,s.hi0]]))>stubHits(s.st,...(s.h?[[s.lo0,k0],[s.hi0,k0]]:[[k0,s.lo0],[k0,s.hi0]])))return false;
  return true}
 function rangeOf(s){prep(s);const go=d=>{let far=s.k,j=0;
   for(;j*STRIDE<REACH;){const k=s.k+d*(j+1)*STRIDE;if(!valid(s,k))break;far=k;j++}
   for(let q=1;q<4;q++){const k=far+d*q*LAT;if(!valid(s,k))break;far=k}return far};
  return[go(-1),go(1)]}
 // votes for the order of two overlapping parallel segments: >0 means s should have the larger coordinate
 function vote(s,t){const ps=s.pc.pts,pt=t.pc.pts;let v=0;
  const leg=(q,end)=>{if(!q.movable)return 0;const pts=q.pc.pts,a=pts[q.i],b=pts[q.i+1],lo=a[q.t]<b[q.t]?a:b,hi=lo===a?b:a,e=end==='lo'?lo:hi,f=e===a?pts[q.i-1]:pts[q.i+2];return sgn(f[q.ax]-e[q.ax])};
  const lo=Math.max(s.lo0,t.lo0),hi=Math.min(s.hi0,t.hi0),eps=u;
  for(const side of['lo','hi']){const sIn=side==='lo'?s.lo0>t.lo0+eps:s.hi0<t.hi0-eps,tIn=side==='lo'?t.lo0>s.lo0+eps:t.hi0<s.hi0-eps;
   if(sIn&&!tIn)v+=leg(s,side);else if(tIn&&!sIn)v-=leg(t,side);else if(!sIn&&!tIn){const a=leg(s,side),b=leg(t,side);if(a&&b&&a!==b)v+=a}}
  return v}
 const conflict=(s,t)=>s.h===t.h&&s!==t&&s.lo0-EXT<t.hi0+EXT&&t.lo0-EXT<s.hi0+EXT;
 function pass(h){const segs=[];for(const x of all)for(let i=0;i<x.pc.pts.length-1;i++){const s=segOf(x,i);if(s.h===h)segs.push(s)}
  for(const s of segs)if(s.movable){[s.rmin,s.rmax]=rangeOf(s);if(s.rmax-s.rmin<LAT*.5)s.movable=false}
  for(const s of segs)if(!s.movable){s.rmin=s.rmax=s.k}
  const mov=segs.filter(s=>s.movable);
  // components of movable segments that could meet (their ranges, widened by a pitch, intersect) and overlap in extent
  const par=new Map(mov.map(s=>[s,s]));const find=s=>{while(par.get(s)!==s){par.set(s,par.get(par.get(s)));s=par.get(s)}return s};
  const P0=PITCHES[0];
  for(let a=0;a<mov.length;a++)for(let b=a+1;b<mov.length;b++){const s=mov[a],t=mov[b];if(conflict(s,t)&&s.rmin-P0<=t.rmax&&t.rmin-P0<=s.rmax&&Math.abs(s.k-t.k)<2*P0)par.set(find(s),find(t))}
  const comps=new Map();for(const s of mov){const r=find(s);if(!comps.has(r))comps.set(r,[]);comps.get(r).push(s)}
  const fixed=segs.filter(s=>!s.movable);let moved=0;
  for(const c of comps.values()){if(c.length<1)continue;const walls=c.map(s=>fixed.filter(f=>conflict(s,f)&&f.k>=s.rmin-P0&&f.k<=s.rmax+P0));
   // order: by coordinate, but within a pitch the path-order votes decide
   const ord=[...c].sort((p,q)=>{if(Math.abs(p.k-q.k)>=PITCHES[3])return p.k-q.k;const v=conflict(p,q)?vote(p,q):0;return v?-v:p.k-q.k||p.id.localeCompare(q.id)});
   let placed=null;
   for(const P of PITCHES){const pos=new Map(),ok=place(ord,c,walls,P,pos,1)||place(ord,c,walls,P,pos,-1);if(ok){placed=pos;break}}
   if(!placed)continue;
   for(const s of c){const k=placed.get(s);if(Math.abs(k-s.k)>.01&&valid(s,k)){const a=s.pc.pts[s.i],b=s.pc.pts[s.i+1];a[s.ax]=k;b[s.ax]=k;moved++}}}
  return moved}
 // greedy tracks in one direction: each segment at the nearest lattice coordinate to its wish that keeps a pitch from placed conflicting neighbours and walls
 function place(ord,c,walls,P,pos,dir){const idx=new Map(c.map((s,i)=>[s,i])),order=dir>0?ord:[...ord].reverse();
  for(const s of order){const w=walls[idx.get(s)];let k=Math.min(s.rmax,Math.max(s.rmin,s.k));
   const cons=[];for(const t of order){if(t===s)break;if(pos.has(t)&&conflict(s,t))cons.push(pos.get(t))}for(const f of w)cons.push(f.k);
   const tryK=(kk)=>cons.every(v=>Math.abs(kk-v)>=P-.01)&&kk>=s.rmin-.01&&kk<=s.rmax+.01;
   // wish first, then walk outward along the preferred direction, then the other
   let found=null;for(let j=0;j*LAT<=REACH&&!found;j++){for(const kk of[k+dir*j*LAT,k-dir*j*LAT]){if(tryK(kk)){found=kk;break}}}
   if(found===null)return false;pos.set(s,found)}
  // a placed segment must also keep the pitch to every earlier-placed one it conflicts with (checked above); verify against later ones too
  for(const s of c)for(const t of c)if(s!==t&&conflict(s,t)&&Math.abs(pos.get(s)-pos.get(t))<P-.01)return false;
  return true}
 // a leg shorter than two corners cannot hold two full radii: slide the run before it onto the run after it (or the other way), which deletes the jog
 const clean=pts=>{const o=[];for(const p of pts)if(!o.length||p[0]!==o[o.length-1][0]||p[1]!==o[o.length-1][1])o.push(p);return simplify(o)};
 function dejog(){let moved=0;
  for(const x of all){for(let guard=0;guard<20;guard++){let did=false;const pts=x.pc.pts,n=pts.length-1;
   for(let j=1;j<n-1&&!did;j++){const len=Math.abs(pts[j+1][0]-pts[j][0])+Math.abs(pts[j+1][1]-pts[j][1]);if(len>=2*S.corner-.01)continue;
    for(const[m,skip]of[[j-1,2],[j+1,1]]){if(m<1||m>n-2)continue;const s=segOf(x,m),tgt=m===j-1?pts[j+1][s.ax]:pts[j][s.ax];
     if(valid(s,tgt,skip)){const keep=pts.map(p=>[...p]),a=pts[m],b=pts[m+1];a[s.ax]=tgt;b[s.ax]=tgt;const np=clean(pts),e=np.length-1;
      if(np.length>=2&&Math.hypot(np[1][0]-np[0][0],np[1][1]-np[0][1])>=S.minLast-.01&&Math.hypot(np[e][0]-np[e-1][0],np[e][1]-np[e-1][1])>=S.minLast-.01){x.pc.pts=np;did=true;moved++;break}
      pts.splice(0,pts.length,...keep)}}}
   if(!did)break}}
  return moved}

 // a U-turn spur (out one leg, a short run, back along the next leg) is a detour for nothing: slide the short run onto the line it left, which deletes one of the legs
 function despur(){let moved=0;
  for(const x of all){for(let guard=0;guard<20;guard++){let did=false;const pts=x.pc.pts,n=pts.length-1;
   for(let j=1;j+2<n&&!did;j++){const m=j+1,sg=(a,b,ax)=>Math.sign(pts[b][ax]-pts[a][ax]),h=pts[m][1]===pts[m+1][1],ax=h?1:0;
    const l1=sg(j,j+1,ax),l2=sg(m+1,m+2,ax),run=Math.abs(pts[m+1][h?0:1]-pts[m][h?0:1]);const len1=Math.abs(pts[j+1][ax]-pts[j][ax]),len2=Math.abs(pts[m+2][ax]-pts[m+1][ax]);if(l1===0||l1!==-l2||run>=12*S.corner||Math.min(len1,len2)>=12*S.corner)continue;
    for(const[tgt,skip]of(len1<=len2?[[pts[j][ax],1],[pts[m+2][ax],2]]:[[pts[m+2][ax],2],[pts[j][ax],1]])){const s=segOf(x,m);if(m<1||m>n-2||!valid(s,tgt,skip))continue;const keep=pts.map(p=>[...p]);pts[m][ax]=tgt;pts[m+1][ax]=tgt;
     const np=clean(pts),e=np.length-1;if(np.length>=2&&Math.hypot(np[1][0]-np[0][0],np[1][1]-np[0][1])>=S.minLast-.01&&Math.hypot(np[e][0]-np[e-1][0],np[e][1]-np[e-1][1])>=S.minLast-.01){x.pc.pts=np;did=true;moved++;break}
     pts.splice(0,pts.length,...keep)}}
   if(!did)break}}
  return moved}
 despur();dejog();
 for(let round=0;round<4;round++){const m=pass(true)+pass(false)+despur()+dejog();if(!m)break}
 for(const x of all)x.pc.pts=simplify(x.pc.pts.map(p=>[Math.round(p[0]*100)/100,Math.round(p[1]*100)/100]));
 // a twin piece (same two ends as an earlier one) takes the shape its twin ended with
 for(const t of twins){const o=t.twin.pts,rev=String(o[0])!==String(t.pts[0]);t.pts=(rev?[...o].reverse():o).map(p=>[...p])}}
