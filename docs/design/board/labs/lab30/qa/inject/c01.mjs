// C1 DOM defect: the Lend tools outline drawn 20 world units shorter (arrows keep the old anchors).
export default { kind: "dom", name: "outline-height-minus-20", src: String.raw`(()=>{
const O=window.__qaOrig||(window.__qaOrig=new WeakMap());
const all=[...document.querySelectorAll('rect.outline')];
const t=all.find(e=>/lend-tools$/.test(e.dataset.node))||all.find(e=>/lend/.test(e.dataset.node))||all[1]||all[0];
if(!t)return null; if(!O.has(t))O.set(t,+t.getAttribute('height'));
t.setAttribute('height',O.get(t)-20);return 'outline of '+t.dataset.node+' drawn 20 shorter'})()` };
