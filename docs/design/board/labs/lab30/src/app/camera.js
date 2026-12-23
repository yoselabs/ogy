// ===== camera: zoom and pan are ONE transform on #vp. Crossing a band swaps content (paintBand); nothing is measured, wrapped or routed here. =====
const clampScale=s=>Math.min(CLAMP_MAX,Math.max(CLAMP_MIN,s));
const stageSize=()=>({w:stageEl.clientWidth,h:stageEl.clientHeight});
function applyCamera(){const c=VIEW.camera;vp.setAttribute('transform',`translate(${c.tx},${c.ty}) scale(${c.scale})`);vp.dataset.scale=String(c.scale);
 const z=document.getElementById('zoom'),b=document.getElementById('bandlab');if(z)z.textContent=Math.round(c.scale*100)+'%';if(b)b.textContent=VIEW.band}
function setCamera(c,fresh){const scale=clampScale(c.scale);VIEW.camera={scale,tx:c.tx,ty:c.ty};const nb=bandOf(scale,fresh?null:VIEW.band);
 if(nb!==VIEW.band){VIEW.band=nb;paintBand(nb)}else if(DEFECT.rewrapOnWheel)defectRewrap();
 applyCamera();if(DEFECT.rerouteOnWheel)defectReroute();return VIEW.band}
function setScale(s,wx,wy){const{w,h}=stageSize(),c=VIEW.camera;if(wx===undefined){wx=(w/2-c.tx)/c.scale;wy=(h/2-c.ty)/c.scale}
 const sx=c.tx+wx*c.scale,sy=c.ty+wy*c.scale,ns=clampScale(s);return setCamera({scale:ns,tx:sx-wx*ns,ty:sy-wy*ns})}
const getCamera=()=>({...VIEW.camera});
const worldBox=(ids)=>{const L=LAYOUTS.product,rs=(ids||blocks.map(b=>b.id)).map(i=>L.rect[i]),as=ids?[]:L.areas;const all=[...rs,...as];
 return{x0:Math.min(...all.map(r=>r.x)),y0:Math.min(...all.map(r=>r.y)),x1:Math.max(...all.map(r=>r.x+r.w)),y1:Math.max(...all.map(r=>r.y+r.h))}};
function cameraAt(scale,cx,cy){const{w,h}=stageSize(),s=clampScale(scale);return{scale:s,tx:w/2-cx*s,ty:h/2-cy*s}}
function fitCamera(pad=60){const{w,h}=stageSize(),b=worldBox(),s=clampScale(Math.max(BAND.names.lo,Math.min((w-2*pad)/(b.x1-b.x0),(h-2*pad)/(b.y1-b.y0))));
 // an axis that does not fit starts at the board's top-left edge (the first area title is seen), an axis that fits is centred
 const cx=(b.x1-b.x0)*s>w-2*pad?b.x0+(w/2-pad)/s:(b.x0+b.x1)/2,cy=(b.y1-b.y0)*s>h-2*pad?b.y0+(h/2-pad)/s:(b.y0+b.y1)/2;
 return cameraAt(s,cx,cy)}
// Fit never goes below the Names band's lo (names stay >= 11 px); a board wider than the stage is cut at the edges and is panned. A jump to a view picks its band from the scale alone (no hysteresis memory).
const fit=()=>setCamera(fitCamera(),true);
