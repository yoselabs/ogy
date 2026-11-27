// C9 DOM defect: the first arrow's body replaced by a straight line through the middle of a card that is not one of its ends.
export default { kind: "dom", name: "line-through-card", src: String.raw`(()=>{
const q=window.__qa;const g=document.querySelector('g.edge');if(!g)return null;const p=document.querySelector('path.edge-body[data-edge="'+g.dataset.edge+'"]');if(!p)return null;
const R=[...document.querySelectorAll('rect.outline')].find(o=>o.dataset.node!==g.dataset.fromNode&&o.dataset.node!==g.dataset.toNode&&q.bbW(o).w>0);if(!R)return null;
const r=q.bbW(R);const loc=(x,y)=>{const m=p.getScreenCTM().inverse().multiply(q.vp().getScreenCTM());const o=new DOMPoint(x,y).matrixTransform(m);return o.x+' '+o.y};
p.setAttribute('d','M '+loc(r.x-40,r.y+r.h/2)+' L '+loc(r.x+r.w+40,r.y+r.h/2));return 'arrow '+g.dataset.edge+' drawn straight through '+R.dataset.node})()` };
