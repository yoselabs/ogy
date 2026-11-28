// ===== ?defect=<name>: behavioural defects the builder implements so the independent harness can prove its checks fail on them (CONTRACT section 6). Absent in normal use. =====
const DEFECT_NAME=(()=>{try{return new URLSearchParams(location.search).get('defect')||''}catch(e){return''}})();
const DEFECT={name:DEFECT_NAME,rerouteOnWheel:DEFECT_NAME==='reroute-on-wheel',hoverRedraw:DEFECT_NAME==='hover-redraw',rewrapOnWheel:DEFECT_NAME==='rewrap-on-wheel',
 clearSelectionOnHat:DEFECT_NAME==='clear-selection-on-hat',panelFixedDetail:DEFECT_NAME==='panel-fixed-detail',dropField:DEFECT_NAME.startsWith('drop-field:')?DEFECT_NAME.slice(11):null};
// C5: every wheel step re-routes: the arrow paths are rebuilt with a corner radius that follows the zoom, so their `d` changes inside a band
function defectReroute(){COUNT.route++;const u=BAND[VIEW.band].u,k=VIEW.camera.scale;
 for(const id in ROUTES[VIEW.layout][VIEW.band]){const r=ROUTES[VIEW.layout][VIEW.band][id];if(r.failed)continue;
  r.pieces.forEach((pc,i)=>{const d=pathD(pc,u*(0.8+0.1*k),i===r.pieces.length-1?r.head.base:null);for(const el of vp.querySelectorAll(`.edges.live .edge-body[data-edge="${id}"][data-piece="${pc.kind}"]`))el.setAttribute('d',d)})}}
// C15: every wheel step re-wraps text and re-measures geometry
function defectRewrap(){const b=blocks[0];wrapText(title(b.n),b.w-2*NAMES_PAD,NAMES_PX,700);COUNT.geom++;COUNT.layout++;COUNT.route++;COUNT.label++}
// C10: hovering an edge repaints the whole band (nodes replaced) and dims the rest
function defectHoverRedraw(){const band=VIEW.band;for(const o of vp.querySelectorAll('g.edges.live,g.labels.live'))o.innerHTML=o.innerHTML;for(const e of vp.querySelectorAll('.edge:not(.on),.label:not(.on)'))e.classList.add('dim')}
