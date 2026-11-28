// ===== window.__board (CONTRACT section 5): the one hook the independent check harness drives =====
const SCENES={
 'fit':()=>fitCamera(),
 // 33%, centred on the three nodes; the lowered scale is only used when the three cannot be seen together at 33% on this layout (names lo = 0.2 at the least)
 'lend-borrow-33':()=>{const b=worldBox(['software/lending/handler/lend','product/lending/workflow/borrow','product/lending/capability/lend-tools']),{w,h}=stageSize(),fitS=Math.min((w-80)/(b.x1-b.x0),(h-110)/(b.y1-b.y0));return cameraAt(Math.max(BAND.names.lo,Math.min(.33,fitS)),(b.x0+b.x1)/2,(b.y0+b.y1)/2+20)},
 'borrow-100':()=>borrowAt(1.00),'borrow-127':()=>borrowAt(1.27),'borrow-143':()=>borrowAt(1.43)};
function borrowAt(s){const r=LAYOUTS.product.rect['product/lending/workflow/borrow'];return cameraAt(s,r.x+r.w/2,r.y+r.h/2)}
const areaGeom=()=>Object.fromEntries(LAYOUTS.product.areas.map(a=>[a.id,{w:a.w,h:a.h,parts:{card:{x:0,y:0,w:a.w,h:a.h}},ports:{card:Object.fromEntries(Object.entries(sidePts({x:0,y:0,w:a.w,h:a.h})))},borderPorts:{},texts:[]}]));
const PENDING={'design-coverage':'30D','loan-selected':'30C'};
const state=()=>({camera:getCamera(),band:VIEW.band,hat:VIEW.hat,lens:VIEW.lens,hover:VIEW.hover,selection:VIEW.selection,pinned:VIEW.pinned});
let _readyRes;const READY=new Promise(r=>_readyRes=r);
window.__board={version:1,stage:STAGE==='A'?'30A':'30'+STAGE,ready:READY,
 setScale,setCamera,getCamera,band:()=>VIEW.band,bands:BANDS.map(({id,lo,hi,L,u,px})=>({id,lo,hi,L,u,px})),settled,
 nodes:()=>[...LAYOUTS.product.areas.map(a=>({id:a.id,kind:'area',parent:null,rect:{x:a.x,y:a.y,w:a.w,h:a.h}})),...blocks.map(b=>({id:b.id,kind:b.n.kind,parent:b.n.area,rect:{...LAYOUTS.product.rect[b.id]}}))],
 routes:()=>ROUTES[VIEW.layout][VIEW.band],geom:band=>({...GEOM[band||VIEW.band],...areaGeom()}),
 scene(name){if(PENDING[name])return{pending:PENDING[name]};const f=SCENES[name];if(!f)return{error:'unknown scene '+name};
  clearAll();VIEW.hat='all';VIEW.lens=null;setCamera(f(),true);return state()},
 hat(h){if(h!==undefined){VIEW.hat=h;if(DEFECT.clearSelectionOnHat)clearAll()}return VIEW.hat},
 lens(l){if(l!==undefined)VIEW.lens=l;return VIEW.lens},
 select,state,counters:COUNT,defect:DEFECT.name,
 // not in the contract: what the build knows, for the self-check and the README
 info:()=>({links:SCENE.links.length,edges:SCENE.edges.length,skipped:SCENE.skipped.length,failed:Object.fromEntries(BAND_IDS.map(b=>[b,Object.values(ROUTES.product[b]).filter(r=>r.failed).length])),timing:BOOT_MS})};
