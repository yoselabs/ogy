// C3 DOM defect: the last straight run of the first three arrows is 6 world units (a degenerate curve is put 6 before the end).
export default { kind: "dom", name: "last-run-6", src: String.raw`(()=>{
let n=0;const by={};
for(const p of document.querySelectorAll('path.edge-body')){(by[p.dataset.edge]=by[p.dataset.edge]||[]).push(p)}
for(const id of Object.keys(by).slice(0,3)){const ps=by[id];const p=ps.find(x=>x.dataset.piece==='inner')||ps[ps.length-1];
 if(p.__qaD===undefined)p.__qaD=p.getAttribute('d');const d=p.__qaD;const i=d.lastIndexOf('L');if(i<0)continue;
 const E=d.slice(i+1).trim().split(/[ ,]+/).map(Number);const pre=d.slice(0,i);
 const m=[...pre.matchAll(/-?\d*\.?\d+/g)].map(x=>+x[0]);const P=[m[m.length-2],m[m.length-1]];
 const L=Math.hypot(E[0]-P[0],E[1]-P[1]);if(!(L>6))continue;const u=[(E[0]-P[0])/L,(E[1]-P[1])/L];const C=[E[0]-u[0]*6,E[1]-u[1]*6];
 p.setAttribute('d',pre+' L '+C[0]+' '+C[1]+' Q '+C[0]+' '+C[1]+' '+C[0]+' '+C[1]+' L '+E[0]+' '+E[1]);n++}
return n?n+' arrows given a last run of 6':null})()` };
