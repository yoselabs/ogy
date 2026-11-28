// ---- grid router: Dijkstra over (cell, direction) with a bend cost and a reuse cost ----
class Router{
 constructor(bx,by,bw,bh,cell,rects,pad){this.c=cell;this.x0=bx;this.y0=by;this.nx=Math.ceil(bw/cell)+1;this.ny=Math.ceil(bh/cell)+1;this.pad=pad;this.blk=new Uint8Array(this.nx*this.ny);this.use=new Uint8Array(this.nx*this.ny);this.uh=new Uint8Array(this.nx*this.ny);this.uv=new Uint8Array(this.nx*this.ny);
  for(const r of rects){const i0=Math.floor((r.x-pad-bx)/cell),i1=Math.ceil((r.x+r.w+pad-bx)/cell),j0=Math.floor((r.y-pad-by)/cell),j1=Math.ceil((r.y+r.h+pad-by)/cell);
   for(let j=Math.max(0,j0);j<=Math.min(this.ny-1,j1);j++)for(let i=Math.max(0,i0);i<=Math.min(this.nx-1,i1);i++){const cx=bx+i*cell,cy=by+j*cell;if(cx>r.x-pad&&cx<r.x+r.w+pad&&cy>r.y-pad&&cy<r.y+r.h+pad)this.blk[j*this.nx+i]=1}}}
 cellAt(x,y){return{i:Math.round((x-this.x0)/this.c),j:Math.round((y-this.y0)/this.c)}}
 free(i,j){return i>=0&&j>=0&&i<this.nx&&j<this.ny&&!this.blk[j*this.nx+i]}
 // entry candidates around a rect: cells straight out of each side, with the border point they connect to
 ring(r,margin=10){const o=[],c=this.c,d=this.pad+c*0.5;
  const sides=[['R',r.x+r.w+d,null],['L',r.x-d,null],['B',null,r.y+r.h+d],['T',null,r.y-d]];
  for(const [s,fx,fy] of sides){if(s==='R'||s==='L'){for(let y=r.y+margin;y<=r.y+r.h-margin;y+=c){const k=this.cellAt(fx,y);if(this.free(k.i,k.j))o.push({i:k.i,j:k.j,bx:s==='R'?r.x+r.w:r.x,by:this.y0+k.j*c,d:s})}}
   else for(let x=r.x+margin;x<=r.x+r.w-margin;x+=c){const k=this.cellAt(x,fy);if(this.free(k.i,k.j))o.push({i:k.i,j:k.j,bx:this.x0+k.i*c,by:s==='B'?r.y+r.h:r.y,d:s})}}
  return o}
 at(p,dir,r){// one entry at a border point
  const d=this.pad+this.c*0.5,x=p.x+(dir==='R'?d:dir==='L'?-d:0),y=p.y+(dir==='B'?d:dir==='T'?-d:0);const k=this.cellAt(x,y);const side=dir==='R'||dir==='L';return free(this,k)?[{i:k.i,j:k.j,bx:side?p.x:this.x0+k.i*this.c,by:side?this.y0+k.j*this.c:p.y,d:dir}]:[]}
 path(starts,ends){const nx=this.nx,ny=this.ny,DX=[1,0,-1,0],DY=[0,1,0,-1];const N4=nx*ny*4,dist=new Float32Array(N4).fill(1e9),prev=new Int32Array(N4).fill(-1);
  const tgt=new Map();for(const e of ends)tgt.set(e.j*nx+e.i,e);
  const heap=[];const push=(k,v)=>{heap.push([v,k]);let i=heap.length-1;while(i>0){const p=(i-1)>>1;if(heap[p][0]<=heap[i][0])break;[heap[p],heap[i]]=[heap[i],heap[p]];i=p}};
  const pop=()=>{const t=heap[0],l=heap.pop();if(heap.length){heap[0]=l;let i=0;for(;;){let a=2*i+1,b=a+1,m=i;if(a<heap.length&&heap[a][0]<heap[m][0])m=a;if(b<heap.length&&heap[b][0]<heap[m][0])m=b;if(m===i)break;[heap[m],heap[i]]=[heap[i],heap[m]];i=m}}return t};
  for(const s of starts){const dirI={R:0,B:1,L:2,T:3}[s.d];const k=(s.j*nx+s.i)*4+dirI;dist[k]=0;prev[k]=-2;push(k,0)}
  let hit=-1;while(heap.length){const [v,k]=pop();if(v>dist[k])continue;const cell=k>>2,dir=k&3,i=cell%nx,j=(cell-i)/nx;
   if(tgt.has(cell)){hit=k;break}
   for(let nd=0;nd<4;nd++){if(((nd+2)&3)===dir)continue;const ni=i+DX[nd],nj=j+DY[nd];if(!this.free(ni,nj))continue;const nc=nj*nx+ni;const hz=(nd&1)===0,same=hz?this.uh[nc]:this.uv[nc],cross=hz?this.uv[nc]:this.uh[nc];const cost=1+(nd!==dir?5+(this.uh[cell]+this.uv[cell])*8:0)+same*14+cross*6;const nk=nc*4+nd;if(v+cost<dist[nk]){dist[nk]=v+cost;prev[nk]=k;push(nk,v+cost)}}}
  if(hit<0)return null;const cells=[];for(let k=hit;k>=0;k=prev[k]){cells.push(k>>2);if(prev[k]===-2)break}cells.reverse();
  const first=cells[0],last=cells[cells.length-1];const s=starts.find(s=>s.j*nx+s.i===first),e=tgt.get(last);
  for(const c of cells)this.use[c]=Math.min(250,this.use[c]+1);for(let q=1;q<cells.length;q++){const a=cells[q-1],b=cells[q],A=b-a===1||a-b===1?this.uh:this.uv;A[a]=Math.min(250,A[a]+1);A[b]=Math.min(250,A[b]+1)}
  const P=cells.map(c=>{const i=c%nx,j=(c-i)/nx;return[this.x0+i*this.c,this.y0+j*this.c]});
  const pts=[[s.bx,s.by],...P,[e.bx,e.by]];
  // the first and last legs must be straight out of the border
  if(s.d==='R'||s.d==='L')pts[1]=[pts[1][0],s.by];else pts[1]=[s.bx,pts[1][1]];
  if(e.d==='R'||e.d==='L')pts[pts.length-2]=[pts[pts.length-2][0],e.by];else pts[pts.length-2]=[e.bx,pts[pts.length-2][1]];
  return simplify(pts)}}
function free(r,k){return r.free(k.i,k.j)}
function simplify(p){const o=[p[0]];for(let i=1;i<p.length-1;i++){const a=o[o.length-1],b=p[i],c=p[i+1];if((a[0]===b[0]&&b[0]===c[0])||(a[1]===b[1]&&b[1]===c[1]))continue;if(a[0]===b[0]&&a[1]===b[1])continue;o.push(b)}o.push(p[p.length-1]);return o}
