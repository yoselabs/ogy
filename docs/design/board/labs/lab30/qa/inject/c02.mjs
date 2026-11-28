// C2 DOM defect: every row rectangle re-laid at another pitch (row k moved down 7 world units times k).
export default { kind: "dom", name: "row-rects-shifted", src: String.raw`(()=>{
const O=window.__qaOrig||(window.__qaOrig=new WeakMap()); const k={}; let n=0;
for(const r of document.querySelectorAll('rect.part-rect')){const p=r.dataset.part||'';if(p.split('/').length<4)continue;
 if(!O.has(r))O.set(r,+r.getAttribute('y'));k[r.dataset.node]=(k[r.dataset.node]||0)+1;r.setAttribute('y',O.get(r)+7*k[r.dataset.node]);n++}
return n?n+' row rects shifted by 7 per row':null})()` };
