// C4 DOM defect: one card drawn at its content height (30 shorter) in the map band only (restored in the other bands).
export default { kind: "dom", name: "card-height-in-one-band", src: String.raw`(()=>{
const O=window.__qaOrig||(window.__qaOrig=new WeakMap());const band=document.querySelector('#vp').dataset.band;
const t=[...document.querySelectorAll('rect.outline')].find(e=>/lend-tools$/.test(e.dataset.node))||document.querySelector('rect.outline');
if(!t)return null;if(!O.has(t))O.set(t,+t.getAttribute('height'));
t.setAttribute('height',band==='map'?O.get(t)-30:O.get(t));return band==='map'?'card '+t.dataset.node+' hugs its content in map':null})()` };
