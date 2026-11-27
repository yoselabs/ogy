// ===== labels: placed ONCE per (layout, band), on a straight stretch of the route, clear of cards, titles, other labels and other routes =====
const hitR=(a,b)=>a.x<b.x+b.w&&b.x<a.x+a.w&&a.y<b.y+b.h&&b.y<a.y+a.h;
const segRect=(s,pad)=>({x:Math.min(s.a[0],s.b[0])-pad,y:Math.min(s.a[1],s.b[1])-pad,w:Math.abs(s.a[0]-s.b[0])+2*pad,h:Math.abs(s.a[1]-s.b[1])+2*pad});
function placeLabels(lid,band,routes){COUNT.label++;if(band==='names')return;const L=LAYOUTS[lid],u=BAND[band].u,S=SZ(u),ids=Object.keys(routes).filter(i=>!routes[i].failed);
 const solid=[...blocks.map(b=>L.rect[b.id]),...areaTitleRects(L,band)],placed=[];
 const allSegs=ids.flatMap(id=>routes[id].pieces.flatMap(pc=>segs(pc.pts).map(s=>({id,s}))));
 const order=[...ids].sort((a,b)=>lenOf(routes[a].pieces.flatMap(p=>p.pts))-lenOf(routes[b].pieces.flatMap(p=>p.pts)));
 for(const pass of [0,1])for(const id of order){const r=routes[id];if(r.label)continue;const text=r.fields.join(' · ');
  const w=Math.ceil(tw(text,11,500)*u+2*S.chipPad),h=S.chipH,cand=[];
  r.pieces.forEach((pc,pi)=>segs(pc.pts).forEach((s,si)=>{const horiz=isH(s),len=Math.hypot(s.b[0]-s.a[0],s.b[1]-s.a[1]),first=pi===0&&si===0,last=pi===r.pieces.length-1&&si===pc.pts.length-2;
   const need=(horiz?w:h)+2*S.corner+(first?S.minLast:0)+(last?S.minLast:0);if(len>=need)cand.push({s,horiz,len,first,last})}));
  cand.sort((a,b)=>b.len-a.len);let got=null;
  outer:for(const c of cand){for(const t of [.5,.35,.65,.22,.78]){const cx=c.s.a[0]+(c.s.b[0]-c.s.a[0])*t,cy=c.s.a[1]+(c.s.b[1]-c.s.a[1])*t,rc={x:cx-w/2,y:cy-h/2,w,h};
    if(solid.some(q=>hitR(rc,q))||placed.some(q=>hitR(rc,q)))continue;
    if(c.horiz?(rc.x<Math.min(c.s.a[0],c.s.b[0])+S.corner+(c.first&&c.s.a[0]<c.s.b[0]?S.minLast:0)||rc.x+w>Math.max(c.s.a[0],c.s.b[0])-S.corner):(rc.y<Math.min(c.s.a[1],c.s.b[1])+S.corner||rc.y+h>Math.max(c.s.a[1],c.s.b[1])-S.corner))continue;
    if(pass===0&&allSegs.some(o=>o.id!==id&&hitR(rc,segRect(o.s,0.5))))continue;
    got=rc;break outer}}
  if(got){placed.push(got);r.label={x:f2(got.x),y:f2(got.y),w:f2(got.w),h:f2(got.h),text}}}
}
