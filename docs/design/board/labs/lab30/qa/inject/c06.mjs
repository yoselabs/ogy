// C6 DOM defect: lines re-split inside a word (at letters, as the old lines() did).
export default { kind: "dom", name: "split-at-letters", src: String.raw`(()=>{
let n=0;for(const t of document.querySelectorAll('text.txt[data-src]')){
 if(n>=4)break;const c=t.closest('.content');if(c&&!c.classList.contains('live'))continue;
 const src=t.dataset.src;const m=/[A-Za-z]{6,}/.exec(src);if(!m)continue;const k=m.index+3;
 const ts=[...t.querySelectorAll('tspan')];if(!ts.length)continue;const a=ts[0].cloneNode(false),b=ts[0].cloneNode(false);
 a.textContent=src.slice(0,k);b.textContent=src.slice(k);b.setAttribute('dy',(parseFloat(t.getAttribute('font-size'))||12)*1.2);
 ts.forEach(x=>x.remove());t.append(a,b);t.setAttribute('data-lines',2);n++}
return n?n+' texts re-split at letters':null})()` };
