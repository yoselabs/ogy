// In-page readers. Installed once per page load as window.__qa. Everything returned is in WORLD units, measured from the DRAWN
// elements (getBBox + getScreenCTM, getPointAtLength). Never from __board.nodes()/routes() and never from .port positions.
export const PAGE_LIB = String.raw`(()=>{
if(window.__qa)return 'already';
const vp=()=>document.querySelector('#vp');
const toW=(el,x,y)=>{const m=vp().getScreenCTM().inverse().multiply(el.getScreenCTM());const p=new DOMPoint(x,y).matrixTransform(m);return [p.x,p.y]};
const bbW=el=>{let b;try{b=el.getBBox()}catch(e){return null}const a=toW(el,b.x,b.y),c=toW(el,b.x+b.width,b.y+b.height);
  return {x:Math.min(a[0],c[0]),y:Math.min(a[1],c[1]),w:Math.abs(c[0]-a[0]),h:Math.abs(c[1]-a[1])}};
const nums=s=>(s.match(/-?\d*\.?\d+(?:e[-+]?\d+)?/gi)||[]).map(Number);
const D=el=>el.dataset||{};
const opacityChain=el=>{let o=1;for(let e=el;e&&e.nodeType===1;e=e.parentElement){const cs=getComputedStyle(e);o*=parseFloat(cs.opacity);if(cs.display==='none'||cs.visibility==='hidden')return 0}return o};
const live=el=>{const c=el.closest('.content');return !c||c.classList.contains('live')};
const api={
 vp,toW,bbW,
 cam(){return window.__board.getCamera()},
 band(){const v=vp();return {attr:v&&v.dataset.band,hook:window.__board.band(),scale:+(v&&v.dataset.scale)}},
 outlines(){return [...document.querySelectorAll('rect.outline')].map(e=>({node:D(e).node,part:D(e).part,rect:bbW(e),cardKind:(e.closest('.card')||{dataset:{}}).dataset.kind}))},
 partRects(){return [...document.querySelectorAll('rect.part-rect')].map(e=>({node:D(e).node,part:D(e).part,rect:bbW(e)}))},
 cards(){return [...document.querySelectorAll('g.card')].map(e=>({node:D(e).node,kind:D(e).kind,frame:e.classList.contains('frame'),cls:e.getAttribute('class')}))},
 areas(){return [...document.querySelectorAll('g.area')].map(g=>{const r=g.querySelector('rect');const t=g.querySelector('text.txt[data-role="title"]');
   return {area:D(g).area,rect:r?bbW(r):null,hasTitle:!!t,title:t?{src:D(t).src,fs:parseFloat(t.getAttribute('font-size'))||parseFloat(getComputedStyle(t).fontSize),bbox:bbW(t),op:opacityChain(t),text:t.textContent}:null}})},
 edges(){const idx=sel=>{const m={};for(const e of document.querySelectorAll(sel))(m[D(e).edge]=m[D(e).edge]||[]).push(e);return m};
  const IB=idx('path.edge-body'),IH=idx('path.edge-head'),IP=idx('circle.port'),IO=idx('circle.edge-hop'),IL=idx('g.label'),IT=idx('path.edge-hit');
  return [...document.querySelectorAll('g.edge')].map(g=>{const d=D(g);const bodies=(IB[d.edge]||[]).map(p=>{
    let len=0,s=null,e=null;try{len=p.getTotalLength();const a=p.getPointAtLength(0),b=p.getPointAtLength(len);s=toW(p,a.x,a.y);e=toW(p,b.x,b.y)}catch(x){}
    return {piece:D(p).piece,d:p.getAttribute('d'),pts:D(p).pts||null,start:s,end:e,len}});
   const heads=(IH[d.edge]||[]).map(p=>{const n=nums(p.getAttribute('d'));const q=i=>toW(p,n[i],n[i+1]);return {d:p.getAttribute('d'),tip:q(0),b1:n.length>=6?q(2):null,b2:n.length>=6?q(4):null}});
   const ports=(IP[d.edge]||[]).map(c=>({end:D(c).end,node:D(c).node,part:D(c).part,port:D(c).port}));
   const hops=(IO[d.edge]||[]).map(c=>{const p=toW(c,+c.getAttribute('cx'),+c.getAttribute('cy'));return {over:D(c).over,x:p[0],y:p[1],r:+c.getAttribute('r')}});
   return {id:d.edge,from:d.from,to:d.to,field:d.field,fromNode:d.fromNode,toNode:d.toNode,members:d.members||null,cls:g.getAttribute('class'),bodies,heads,ports,hops,
     hasLabel:!!(IL[d.edge]||[]).length,hit:(IT[d.edge]||[]).length}})},
 texts(){const out=[];for(const t of document.querySelectorAll('text.txt')){if(!live(t))continue;const tsp=[...t.querySelectorAll('tspan')];
   const lines=tsp.length?tsp.map(x=>x.textContent):[t.textContent];
   const widths=tsp.length?tsp.map(x=>{try{return x.getComputedTextLength()}catch(e){return NaN}}):[t.getComputedTextLength()];
   const fs=parseFloat(t.getAttribute('font-size'))||parseFloat(getComputedStyle(t).fontSize);
   const rec={node:D(t).node||null,part:D(t).part||null,role:D(t).role,src:D(t).src,lines,widths,trunc:D(t).trunc==='1',nlines:D(t).lines,fs,bbox:bbW(t),op:opacityChain(t),
     area:(t.closest('g.area')||{dataset:{}}).dataset.area||null,card:(t.closest('g.card')||{dataset:{}}).dataset.node||null,wide:null};
   if(rec.trunc){const w=(rec.src||'').split(/\s+/);const c=t.cloneNode(false);c.removeAttribute('data-lines');c.setAttribute('visibility','hidden');t.parentNode.appendChild(c);
     rec.wide=Math.max(0,...w.map(x=>{c.textContent=x;try{return c.getComputedTextLength()}catch(e){return 0}}));c.remove()}
   out.push(rec)}return out},
 sample(step){const out=[];for(const p of document.querySelectorAll('path.edge-body')){const len=p.getTotalLength();const pts=[];
   for(let l=0;l<=len;l+=step){const q=p.getPointAtLength(l);pts.push(toW(p,q.x,q.y))}const q=p.getPointAtLength(len);pts.push(toW(p,q.x,q.y));
   out.push({edge:D(p).edge,piece:D(p).piece,pts})}return out},
 counters(){return {...window.__board.counters}},
 vpTransform(){return vp().getAttribute('transform')},
 stage(){const r=(document.querySelector('#stage')||document.documentElement).getBoundingClientRect();return {x:r.left,y:r.top,w:r.width,h:r.height}},
 classes(){const q=s=>[...document.querySelectorAll(s)];const key=e=>D(e).node||D(e).edge||null;
   return {sel:q('.sel').map(e=>e.tagName+':'+key(e)),on:q('.on').map(e=>e.tagName+':'+key(e)),dim:q('.dim').map(e=>e.tagName+':'+key(e))}},
};
window.__qa=api;return 'installed';})()`;
