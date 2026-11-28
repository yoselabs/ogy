// ===== bands (CONTRACT section 2): discrete zoom ranges; content of a band is laid out once at its lowest zoom L, 1 layout px = u world units =====
const BANDS=[{id:'areas',lo:.05,hi:.20},{id:'names',lo:.20,hi:.45},{id:'map',lo:.45,hi:.75},{id:'flow',lo:.75,hi:1.35},{id:'detail',lo:1.35,hi:3.0}]
 .map((b,i)=>({...b,i,L:b.lo,u:1/b.lo,px:11/b.lo}));
const COUNT={wrap:0,geom:0,layout:0,route:0,label:0,paint:0};
const BAND={};for(const b of BANDS)BAND[b.id]=b;
const BAND_IDS=BANDS.map(b=>b.id);
// hysteresis: go up one band at hi*1.05, down one at lo*0.95; no previous band: the nominal ranges
function bandOf(scale,prev){
 if(!prev){let i=0;for(const b of BANDS)if(scale>=b.lo)i=b.i;return BANDS[i].id}
 let i=BAND[prev].i;
 for(;;){if(i<BANDS.length-1&&scale>=BANDS[i].hi*1.05)i++;else if(i>0&&scale<BANDS[i].lo*0.95)i--;else break}
 return BANDS[i].id}
// sizes derived from u (CONTRACT section 2)
const SZ=u=>({head:10*u,halfW:4.5*u,corner:8*u,hop:6*u,minLast:30*u,chipH:17*u,chipText:11*u,chipPad:5*u,pad:8*u});
const PITCH=24,CLAMP_MIN=0.05,CLAMP_MAX=3;
const snapEven=v=>2*Math.floor(v/2);
