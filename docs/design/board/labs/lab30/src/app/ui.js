// ===== interaction: classes and the camera only. Hover lights (no dimming), click focuses (unrelated dims), Esc clears. Never geometry, never a redraw. =====
const SELECT={card:null,edge:null};
function relatedOf(t){const cards=new Set(),edges=new Set();
 if(t.card){cards.add(t.card);for(const e of vp.querySelectorAll('.edges.live .edge'))if(e.dataset.fromNode===t.card||e.dataset.toNode===t.card){edges.add(e.dataset.edge)}}
 if(t.edge){edges.add(t.edge)}
 return{cards,edges}}
function applyFocus(){const sel=SELECT.card||SELECT.edge?{card:SELECT.card,edge:SELECT.edge}:null,hov=VIEW.hoverT;
 const els=vp.querySelectorAll('.card,.edge,.label');
 const rel=sel?relatedOf(sel):null,hrel=hov?relatedOf(hov):null;
 // neighbours of a selection: the other end of every incident edge
 const nb=new Set(rel?.cards||[]);if(sel){for(const e of vp.querySelectorAll('.edges.live .edge'))if(rel.edges.has(e.dataset.edge)){nb.add(e.dataset.fromNode);nb.add(e.dataset.toNode)}}
 for(const el of els){const isCard=el.classList.contains('card'),id=isCard?el.dataset.node:el.dataset.edge;let sc=false,on=false,dim=false;
  if(sel){const self=isCard?(sel.card===id):(sel.edge===id);sc=self;on=!self&&(isCard?nb.has(id):rel.edges.has(id));dim=!self&&!on}
  if(hrel){const hs=isCard?(hov.card===id):(hov.edge===id),hr=!isCard&&hrel.edges.has(id);if(hs||hr)on=true}
  el.classList.toggle('sel',sc);el.classList.toggle('on',on);el.classList.toggle('dim',dim)}
 VIEW.selection=SELECT.card||null;VIEW.hover=hov?(hov.card||hov.edge):null}
function setHover(t){const k=t?(t.card||t.edge):null,o=VIEW.hoverT?(VIEW.hoverT.card||VIEW.hoverT.edge):null;if(k===o)return;VIEW.hoverT=t;applyFocus();if(t&&DEFECT.hoverRedraw)defectHoverRedraw()}
function select(addr){SELECT.card=addr&&B[addr]?addr:null;SELECT.edge=null;applyFocus();return VIEW.selection}
function clearAll(){SELECT.card=null;SELECT.edge=null;VIEW.hoverT=null;applyFocus()}
const targetOf=el=>{const h=el.closest&&el.closest('.edge-hit');if(h)return{edge:h.dataset.edge};const c=el.closest&&el.closest('.card');return c?{card:c.dataset.node}:null};
function bindUi(){
 stageEl.addEventListener('wheel',e=>{e.preventDefault();const r=stageEl.getBoundingClientRect(),c=VIEW.camera,px=e.clientX-r.left,py=e.clientY-r.top;
  setScale(c.scale*Math.exp(-e.deltaY/500),(px-c.tx)/c.scale,(py-c.ty)/c.scale)},{passive:false});
 let drag=null;
 stageEl.addEventListener('mousedown',e=>{if(e.button!==0)return;const c=VIEW.camera;drag={x:e.clientX,y:e.clientY,tx:c.tx,ty:c.ty,moved:false,t:targetOf(e.target)}});
 window.addEventListener('mousemove',e=>{if(drag){const dx=e.clientX-drag.x,dy=e.clientY-drag.y;if(Math.abs(dx)+Math.abs(dy)>3)drag.moved=true;
   if(drag.moved){stageEl.classList.add('pan');setCamera({scale:VIEW.camera.scale,tx:drag.tx+dx,ty:drag.ty+dy})}}});
 window.addEventListener('mouseup',e=>{if(!drag)return;const d=drag;drag=null;stageEl.classList.remove('pan');if(d.moved)return;
  const t=targetOf(e.target);if(t&&t.edge){SELECT.card=null;SELECT.edge=t.edge}else if(t){SELECT.card=t.card;SELECT.edge=null}else{SELECT.card=null;SELECT.edge=null}applyFocus()});
 vp.addEventListener('mouseover',e=>{if(drag&&drag.moved)return;setHover(targetOf(e.target))});
 vp.addEventListener('mouseout',e=>{if(!e.relatedTarget||!vp.contains(e.relatedTarget))setHover(null)});
 window.addEventListener('keydown',e=>{if(e.key==='Escape')clearAll();else if(e.key==='f'||e.key==='F')fit()});
 document.getElementById('fit').addEventListener('click',()=>fit());
}
