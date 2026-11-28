// Page-side audits for lab 29D: arrows (hops, junctions, colours, length), the default view, the palette. Strings run in the page.
export const EDGE_AUDIT = String.raw`(()=>{
const out={rel:[],cross:[],touch:[],contrast:[],arrowcol:[],hue:[],ratio:[],clipped:[],counts:{}};
// no Relations panel anywhere
if(document.getElementById('rel')||document.querySelector('details,summary')||[...document.querySelectorAll('body *')].some(e=>e.children.length===0&&/^Relations\s*·/.test(e.textContent.trim())))out.rel.push('a Relations panel exists');
// crossings by geometry; hops by reading the drawn path data (an arc whose centre is the crossing)
const parse=d=>{const arcs=[];let cur=[0,0];for(const m of d.matchAll(/([MLQA])([^MLQA]*)/g)){const n=m[2].trim().split(/[ ,]+/).map(Number);const end=[n[n.length-2],n[n.length-1]];if(m[1]==='A')arcs.push([(cur[0]+end[0])/2,(cur[1]+end[1])/2]);cur=end}return arcs};
const lists=[];
for(const u of LAB.bundles){const p=document.querySelector('.edgeg[data-bd="'+u.id+'"] path.edge');lists.push({name:u.id,pts:u.pts,arcs:p?parse(p.getAttribute('d')):[],g:'b'})}
for(const b of LAB.blocks)if(b.type==='frame'&&b.iedges){const g=document.querySelector('.blk[data-id="'+b.id+'"]');const ps=g?[...g.querySelectorAll('path.iedge')]:[];if(ps.length===b.iedges.length)b.iedges.forEach((e,i)=>lists.push({name:'in '+b.id.split('/').pop()+'#'+i,pts:e.pts,arcs:parse(ps[i].getAttribute('d')),g:b.id}))}
const segs=l=>{const s=[];for(let i=0;i<l.pts.length-1;i++){const [x1,y1]=l.pts[i],[x2,y2]=l.pts[i+1];s.push({x1,y1,x2,y2,h:y1===y2})}return s};
let total=0;
for(let a=0;a<lists.length;a++)for(let b=0;b<lists.length;b++){if(a===b||lists[a].g!==lists[b].g)continue;
 for(const h of segs(lists[a]).filter(s=>s.h))for(const v of segs(lists[b]).filter(s=>!s.h)){const x=v.x1,y=h.y1;
  if(x>Math.min(h.x1,h.x2)&&x<Math.max(h.x1,h.x2)&&y>Math.min(v.y1,v.y2)&&y<Math.max(v.y1,v.y2)){total++;
   if(![...lists[a].arcs,...lists[b].arcs].some(c=>Math.hypot(c[0]-x,c[1]-y)<1.5))out.cross.push(lists[a].name+' x '+lists[b].name+' at '+Math.round(x)+','+Math.round(y)+' has no hop')}}}
out.counts.crossings=total;out.counts.hops=lists.reduce((n,l)=>n+l.arcs.length,0);
// a corner or an end of one edge on the middle of another, or two edges running along each other: no hop could say which is which
for(let a=0;a<lists.length;a++)for(let b=0;b<lists.length;b++){if(a===b||lists[a].g!==lists[b].g)continue;
 for(const P of lists[a].pts)for(const s of segs(lists[b])){const on=s.h?Math.abs(P[1]-s.y1)<.5&&P[0]>Math.min(s.x1,s.x2)+.5&&P[0]<Math.max(s.x1,s.x2)-.5:Math.abs(P[0]-s.x1)<.5&&P[1]>Math.min(s.y1,s.y2)+.5&&P[1]<Math.max(s.y1,s.y2)-.5;if(on)out.touch.push(lists[a].name+' meets '+lists[b].name+' at '+Math.round(P[0])+','+Math.round(P[1]))}
 if(b>a)for(const s of segs(lists[a]))for(const t of segs(lists[b])){if(s.h&&t.h&&Math.abs(s.y1-t.y1)<.5&&Math.min(Math.max(s.x1,s.x2),Math.max(t.x1,t.x2))-Math.max(Math.min(s.x1,s.x2),Math.min(t.x1,t.x2))>1)out.touch.push(lists[a].name+' runs along '+lists[b].name);
  if(!s.h&&!t.h&&Math.abs(s.x1-t.x1)<.5&&Math.min(Math.max(s.y1,s.y2),Math.max(t.y1,t.y2))-Math.max(Math.min(s.y1,s.y2),Math.min(t.y1,t.y2))>1)out.touch.push(lists[a].name+' runs along '+lists[b].name)}}
// colours: contrast on the board background, arrowhead and label in the edge colour, different hues where edges meet
const rgb=c=>c.match(/\d+(\.\d+)?/g).slice(0,3).map(Number),lum=([r,g,b])=>{const f=c=>{c/=255;return c<=.03928?c/12.92:((c+.055)/1.055)**2.4};return .2126*f(r)+.7152*f(g)+.0722*f(b)};
const bg=rgb(getComputedStyle(document.body).backgroundColor),cr=c=>{const a=lum(rgb(c)),b=lum(bg);return (Math.max(a,b)+.05)/(Math.min(a,b)+.05)};
const hexOf=c=>'#'+rgb(c).map(v=>Math.round(v).toString(16).padStart(2,'0')).join('');
const cols={};
for(const u of LAB.bundles){const g=document.querySelector('.edgeg[data-bd="'+u.id+'"]');if(!g)continue;const st=getComputedStyle(g.querySelector('path.edge')).stroke;cols[u.id]=hexOf(st);
 if(cr(st)<4.5)out.contrast.push(u.id+' '+hexOf(st)+' contrast '+cr(st).toFixed(2));
 const mk=g.querySelector('path.edge').getAttribute('marker-end').match(/#(.+)\)/)[1];const mf=document.getElementById(mk)?.querySelector('path').getAttribute('fill');if(mf!==hexOf(st))out.arrowcol.push(u.id+' arrowhead '+mf+' vs '+hexOf(st));
 const lb=document.querySelector('.elab[data-bd="'+u.id+'"] text');if(lb&&hexOf(getComputedStyle(lb).fill)!==hexOf(st))out.arrowcol.push(u.id+' label '+hexOf(getComputedStyle(lb).fill)+' vs '+hexOf(st))}
const byBlock={};for(const u of LAB.bundles)for(const id of [u.a,u.b])(byBlock[id]??=[]).push(u);
for(const id in byBlock){const L=byBlock[id].filter(u=>u.cls!=='call');for(let i=0;i<L.length;i++)for(let j=i+1;j<L.length;j++)if(cols[L[i].id]&&cols[L[i].id]===cols[L[j].id])out.hue.push(L[i].id+' and '+L[j].id+' meet at '+id.split('/').slice(-2).join('/')+' in '+cols[L[i].id])}
out.counts.hues=new Set(Object.values(cols)).size;out.cols=cols;
// no edge longer than 2.5x the straight distance between its ends
const ratio=u=>{let L=0;for(let i=0;i<u.pts.length-1;i++)L+=Math.hypot(u.pts[i+1][0]-u.pts[i][0],u.pts[i+1][1]-u.pts[i][1]);const a=u.pts[0],b=u.pts.at(-1);return L/Math.max(1,Math.hypot(a[0]-b[0],a[1]-b[1]))};
for(const u of LAB.bundles)if(ratio(u)>2.5)out.ratio.push(u.id+' '+u.label+' ratio '+ratio(u).toFixed(2));
out.counts.maxRatio=Math.max(...LAB.bundles.map(ratio));
// a card cut by the screen edge
const W=innerWidth,H=innerHeight;
for(const g of document.querySelectorAll('.blk')){const r=g.querySelector('rect.nb,rect.f').getBoundingClientRect();const seen=r.right>0&&r.left<W&&r.bottom>0&&r.top<H;if(seen&&(r.left<-.5||r.top<-.5||r.right>W+.5||r.bottom>H+.5))out.clipped.push(g.dataset.id.split('/').slice(-2).join('/')+' cut at '+[Math.round(r.left),Math.round(r.top),Math.round(r.right),Math.round(r.bottom)])}
out.counts.scale=+LAB.scale.toFixed(3);return out})()`;
export const PALETTE_AUDIT = String.raw`(()=>{const rgb=h=>[1,3,5].map(i=>parseInt(h.slice(i,i+2),16)),lab=([r,g,b])=>{const f=c=>{c/=255;return c<=.04045?c/12.92:((c+.055)/1.055)**2.4};const R=f(r),G=f(g),B=f(b);const X=(.4124*R+.3576*G+.1805*B)/.95047,Y=.2126*R+.7152*G+.0722*B,Z=(.0193*R+.1192*G+.9505*B)/1.089;const t=v=>v>.008856?Math.cbrt(v):7.787*v+16/116;return[116*t(Y)-16,500*(t(X)-t(Y)),200*(t(Y)-t(Z))]};
const L=LAB.PALETTE.map(h=>lab(rgb(h))),de=(a,b)=>Math.hypot(a[0]-b[0],a[1]-b[1],a[2]-b[2]);let min=1e9,minAdj=1e9;for(let i=0;i<L.length;i++){minAdj=Math.min(minAdj,de(L[i],L[(i+1)%L.length]));for(let j=i+1;j<L.length;j++)min=Math.min(min,de(L[i],L[j]))}
const call=lab(rgb(LAB.CALLCOL));const callMin=Math.min(...L.map(l=>de(l,call)));return{n:LAB.PALETTE.length,minAdj:+minAdj.toFixed(1),min:+min.toFixed(1),callMin:+callMin.toFixed(1)}})()`;
