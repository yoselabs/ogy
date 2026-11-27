// ===== router: orthogonal A* on a compressed grid. Obstacles are inflated rectangles; routes start and end with a straight stub of the minimum last piece. =====
// One router per (layout, band) for the outer pieces and one per frame for the inner pieces. Used segments and nodes cost extra, so routes spread and rarely overlap.
const DIRS=[[1,0],[0,1],[-1,0],[0,-1]],DIRK={E:0,S:1,W:2,N:3};
function makeRouter(rects,bounds,m,u,extra,stubs=[]){
 const infl=rects.map(r=>({x0:r.x-m+.5,y0:r.y-m+.5,x1:r.x+r.w+m-.5,y1:r.y+r.h+m-.5}));
 const lines=(vals,lo,hi)=>{const s=[...new Set(vals.map(v=>Math.round(Math.max(lo,Math.min(hi,v))*100)/100))].sort((a,b)=>a-b),o=[];
  for(const v of s){if(!o.length||v-o[o.length-1]>.5)o.push(v)}
  const pitch=Math.max(20,6*u),out=[];for(let i=0;i<o.length;i++){out.push(o[i]);if(i<o.length-1){const g=o[i+1]-o[i];if(g>2*pitch){const k=Math.min(14,Math.floor(g/pitch));for(let t=1;t<k;t++)out.push(o[i]+g*t/k)}}}return out.sort((a,b)=>a-b)};
 const xs=lines([...rects.flatMap(r=>[r.x-m,r.x+r.w+m]),bounds.x0,bounds.x1,...extra.map(p=>p[0])],bounds.x0,bounds.x1);
 const ys=lines([...rects.flatMap(r=>[r.y-m,r.y+r.h+m]),bounds.y0,bounds.y1,...extra.map(p=>p[1])],bounds.y0,bounds.y1);
 const nx=xs.length,ny=ys.length,N_=nx*ny,idx=(i,j)=>j*nx+i;
 const find=(arr,v)=>{let lo=0,hi=arr.length-1;while(lo<hi){const mid=(lo+hi)>>1;if(arr[mid]<v-.01)lo=mid+1;else hi=mid}const k=lo>0&&Math.abs(arr[lo-1]-v)<Math.abs(arr[lo]-v)?lo-1:lo;return Math.abs(arr[k]-v)<.6?k:-1};
 const nodeBlock=new Uint8Array(N_),bH=new Uint8Array(N_),bV=new Uint8Array(N_);
 for(let j=0;j<ny;j++)for(let i=0;i<nx;i++){const x=xs[i],y=ys[j];
  for(const r of infl){if(x>r.x0&&x<r.x1&&y>r.y0&&y<r.y1){nodeBlock[idx(i,j)]=1;}
   if(y>r.y0&&y<r.y1&&i<nx-1&&xs[i+1]>r.x0&&x<r.x1)bH[idx(i,j)]=1;
   if(x>r.x0&&x<r.x1&&j<ny-1&&ys[j+1]>r.y0&&y<r.y1)bV[idx(i,j)]=1}}
 // the straight stub of every port is a thin wall for the other routes: nothing crosses a first or last piece, so no hop ever sits inside one
 const wh=Math.max(1,3*u),walls=stubs.map(([p,q])=>{const t=.7;// the free end of the stub (q) is where the route turns: keep it open, grid lines are rounded to 0.01
  return p[0]===q[0]?{p,v:1,x0:p[0]-wh,x1:p[0]+wh,y0:q[1]>p[1]?p[1]:q[1]+t,y1:q[1]>p[1]?q[1]-t:p[1]}:{p,v:0,x0:q[0]>p[0]?p[0]:q[0]+t,x1:q[0]>p[0]?q[0]-t:p[0],y0:p[1]-wh,y1:p[1]+wh}});
 for(const w of walls)for(let j=0;j<ny;j++)for(let i=0;i<nx;i++){const x=xs[i],y=ys[j],n=idx(i,j);
  if(x>w.x0&&x<w.x1&&y>w.y0&&y<w.y1&&(w.v?(y>w.y0+.5&&y<w.y1-.5):(x>w.x0+.5&&x<w.x1-.5)))nodeBlock[n]=1;
  if(i<nx-1&&y>w.y0&&y<w.y1&&xs[i+1]>w.x0&&x<w.x1&&(w.v||x<w.x1&&xs[i+1]>w.x0))bH[n]=1;
  if(j<ny-1&&x>w.x0&&x<w.x1&&ys[j+1]>w.y0&&y<w.y1)bV[n]=1}
 for(const[,q] of stubs){const i=find(xs,q[0]),j=find(ys,q[1]);if(i>=0&&j>=0)nodeBlock[idx(i,j)]=1}
 const haloH=new Uint8Array(N_),haloV=new Uint8Array(N_),nearH=new Uint8Array(N_),nearV=new Uint8Array(N_),D=14*u;
 const useH=new Uint8Array(N_),useV=new Uint8Array(N_),nodeH=new Uint8Array(N_),nodeV=new Uint8Array(N_),nodeT=new Uint8Array(N_);
 const bend=30*u,cross=60*u,touch=400*u;
 function route(p0,d0,p1,d1,commit,relax){const i0=find(xs,p0[0]),j0=find(ys,p0[1]),i1=find(xs,p1[0]),j1=find(ys,p1[1]);if(i0<0||j0<0||i1<0||j1<0)return null;
  const S=N_*4,g=new Float64Array(S).fill(1e18),prev=new Int32Array(S).fill(-1),heap=[];
  const push=(f,s)=>{heap.push([f,s]);let k=heap.length-1;while(k>0){const p=(k-1)>>1;if(heap[p][0]<=heap[k][0])break;[heap[p],heap[k]]=[heap[k],heap[p]];k=p}};
  const pop=()=>{const t=heap[0],l=heap.pop();if(heap.length){heap[0]=l;let k=0;for(;;){let a=2*k+1,b=a+1,c=k;if(a<heap.length&&heap[a][0]<heap[c][0])c=a;if(b<heap.length&&heap[b][0]<heap[c][0])c=b;if(c===k)break;[heap[c],heap[k]]=[heap[k],heap[c]];k=c}}return t};
  const h=(i,j)=>Math.abs(xs[i]-xs[i1])+Math.abs(ys[j]-ys[j1]);
  const s0=idx(i0,j0)*4+d0;g[s0]=0;push(h(i0,j0),s0);let goal=-1;
  while(heap.length){const[f,s]=pop();const dir=s&3,n=s>>2,i=n%nx,j=(n-i)/nx;if(f-h(i,j)>g[s]+1e-6)continue;
   if(i===i1&&j===j1&&dir!==d1){goal=s;break}
   for(let nd=0;nd<4;nd++){if(nd===((dir+2)&3))continue;const ni=i+DIRS[nd][0],nj=j+DIRS[nd][1];if(ni<0||nj<0||ni>=nx||nj>=ny)continue;
    const nn=idx(ni,nj);if(nodeBlock[nn]&&!(ni===i1&&nj===j1))continue;
    const horiz=nd%2===0,seg=horiz?(nd===0?n:nn):(nd===1?n:nn);if((horiz?bH:bV)[seg])continue;
    const len=Math.abs(xs[ni]-xs[i])+Math.abs(ys[nj]-ys[j]);let c=len;
    if(nd!==dir){c+=bend;if(nodeH[n]||nodeV[n]||nodeT[n])c+=touch}
    if((horiz?nearH:nearV)[seg]&&!relax)continue;
    if((horiz?haloH:haloV)[seg])c+=len*3+20*u;
    if((horiz?useH:useV)[seg]){if(!relax)continue;c+=len*8+300*u}
    if(horiz&&nodeV[nn]&&!nodeH[nn])c+=cross;if(!horiz&&nodeH[nn]&&!nodeV[nn])c+=cross;
    const ns=nn*4+nd,ng=g[s]+c;if(ng<g[ns]){g[ns]=ng;prev[ns]=s;push(ng+h(ni,nj),ns)}}}
  if(goal<0)return null;const path=[];let s=goal;while(s>=0){const n=s>>2;path.push([n%nx,(n-n%nx)/nx,s&3]);s=prev[s]}path.reverse();
  const pts=[];for(let k=0;k<path.length;k++){const[i,j,d]=path[k];const pd=k?path[k-1][2]:-1,nd=k<path.length-1?path[k+1][2]:-2;if(k===0||k===path.length-1||nd!==d)pts.push([xs[i],ys[j]])}
  if(commit){for(let k=1;k<path.length;k++){const[i,j]=path[k],[pi,pj]=path[k-1],nn=idx(i,j),pn=idx(pi,pj);
    if(pj===j){const seg=idx(Math.min(i,pi),j);useH[seg]=1;for(let jj=0;jj<ny;jj++)if(jj!==j&&Math.abs(ys[jj]-ys[j])<D){haloH[idx(Math.min(i,pi),jj)]=1;if(Math.abs(ys[jj]-ys[j])<6)nearH[idx(Math.min(i,pi),jj)]=1}nodeH[nn]=1;nodeH[pn]=1}else{const seg=idx(i,Math.min(j,pj));useV[seg]=1;for(let ii=0;ii<nx;ii++)if(ii!==i&&Math.abs(xs[ii]-xs[i])<D){haloV[idx(ii,Math.min(j,pj))]=1;if(Math.abs(xs[ii]-xs[i])<6)nearV[idx(ii,Math.min(j,pj))]=1}nodeV[nn]=1;nodeV[pn]=1}
    if(k<path.length-1&&path[k+1][2]!==path[k][2])nodeT[nn]=1}}
  return{pts,cost:g[goal]}}

 const ov=(a0,a1,b0,b1)=>a0===a1?(a0>b0&&a0<b1):Math.max(a0,b0)<Math.min(a1,b1);
 const clearW=(P0,P1,A,B)=>!walls.some(w=>!(Math.hypot(w.p[0]-P0[0],w.p[1]-P0[1])<.6||Math.hypot(w.p[0]-P1[0],w.p[1]-P1[1])<.6)&&ov(Math.min(A[0],B[0]),Math.max(A[0],B[0]),w.x0,w.x1)&&ov(Math.min(A[1],B[1]),Math.max(A[1],B[1]),w.y0,w.y1));
 const clear=(p,q)=>!infl.some(r=>ov(Math.min(p[0],q[0]),Math.max(p[0],q[0]),r.x0,r.x1)&&ov(Math.min(p[1],q[1]),Math.max(p[1],q[1]),r.y0,r.y1));
 const route2=(p0,d0,p1,d1,c)=>route(p0,d0,p1,d1,c,false)||((window.__relax=(window.__relax||0)+1),route(p0,d0,p1,d1,c,true));
 return{route:route2,rects,bounds,xs,ys,clear,clearW,dbg:{nodeBlock,bH,bV,nx,ny}}}
// drop collinear points
function simplify(pts){const o=[pts[0]];for(let k=1;k<pts.length-1;k++){const a=o[o.length-1],b=pts[k],c=pts[k+1];
  if((a[0]===b[0]&&b[0]===c[0])||(a[1]===b[1]&&b[1]===c[1]))continue;o.push(b)}o.push(pts[pts.length-1]);return o}
// a route piece: start point on a border, outward direction d0; end point on a border, outward normal d1
function runRoute(router,P0,s0,P1,s1,u,commit=true,force=false){const S=SZ(u),v0=DIRV[s0],v1=DIRV[s1];
 const dx=P1[0]-P0[0],dy=P1[1]-P0[1];
 // facing ports on one line: a straight route (its one run is both the first and the last piece)
 if(((dx===0&&v0[0]===0&&Math.sign(dy)===v0[1]&&v1[1]===-v0[1])||(dy===0&&v0[1]===0&&Math.sign(dx)===v0[0]&&v1[0]===-v0[0]))&&Math.abs(dx+dy)>=S.minLast&&(force||(router.clear([P0[0]+v0[0]*S.minLast,P0[1]+v0[1]*S.minLast],[P1[0]+v1[0]*S.minLast,P1[1]+v1[1]*S.minLast])&&router.clearW(P0,P1,P0,P1))))return{pts:[P0,P1],cost:Math.abs(dx+dy)};
 const A=[P0[0]+v0[0]*S.minLast,P0[1]+v0[1]*S.minLast],Bp=[P1[0]+v1[0]*S.minLast,P1[1]+v1[1]*S.minLast];
 const r=router.route(A,DIRK[s0],Bp,DIRK[s1],commit);if(!r)return null;
 return{pts:simplify(orthogonal([P0,...r.pts,P1])),cost:r.cost}}
// grid lines are shared within 0.5, so a stub can be a fraction off its port: snap every segment to the axis it follows
function orthogonal(P){const p=P.map(q=>[...q]);
 for(let k=1;k<p.length;k++){const a=p[k-1],b=p[k];if(Math.abs(b[0]-a[0])<1)b[0]=a[0];else if(Math.abs(b[1]-a[1])<1)b[1]=a[1]}
 const n=p.length,e=p[n-1],q=p[n-2];if(n>2){if(Math.abs(q[0]-e[0])<1)q[0]=e[0];else if(Math.abs(q[1]-e[1])<1)q[1]=e[1]}
 const s=p[0],t=p[1];if(n>2){if(Math.abs(t[0]-s[0])<1)t[0]=s[0];else if(Math.abs(t[1]-s[1])<1)t[1]=s[1]}
 return p}
