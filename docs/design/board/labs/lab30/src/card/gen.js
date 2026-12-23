// ===== gen: the one place text and shapes are emitted. A builder works in "layout px"; CX.k turns them into world units (k = u for
// band content laid out at the band's lowest zoom, k = 1 for the detail slots that are drawn in world units). Text goes to CX.texts
// (world coordinates, font-size in world units); the geometry table records every text (CardGeom.texts). Paint never measures. =====
let CX=null;
const ink='#302a20',gray='#6b7285',RED='#c92a2a';
function beginGen(node,band,k,ox=0,oy=0){CX={node,band,k,ox,oy,part:'card',texts:[],rec:[]};return CX}
const setPart=(p)=>{CX.part=p};
const f1=v=>Math.round(v*100)/100;
const wx=x=>f1(x*CX.k+CX.ox),wy=y=>f1(y*CX.k+CX.oy);
function recText(src,ls,x,y,lh,px,wmax,role,trunc){const k=CX.k,h=(ls.length-1)*lh+px*1.2;
 CX.rec.push({part:CX.part,role,src,lines:ls,x:wx(x),y:wy(y),lineH:f1(lh*k),px:f1(px*k),rect:{x:wx(x),y:wy(y-px),w:f1(wmax*k),h:f1(h*k)},trunc:!!trunc})}
// one wrapped paragraph: ONE text element, one tspan per line; data-src is the full source string
function TL(ls,x,y,lh,{px=12,wt=400,fill=ink,anchor,ls:sp,cls,mono,role='row',src,wmax}={}){
 const k=CX.k,srcS=src??ls.join(' '),wm=wmax??Math.max(...ls.map(l=>tw(l,px,wt,mono)));
 const sp2=sp?`;letter-spacing:${sp}`:'';
 CX.texts.push(`<text class="txt${cls?' '+cls:''}" data-node="${esc(CX.node)}" data-part="${esc(CX.part)}" data-role="${role}" data-src="${esc(srcS)}" data-lines="${ls.length}"${ls.trunc?' data-trunc="1"':''} x="${wx(x)}" y="${wy(y)}"${anchor?` text-anchor="${anchor}"`:''} font-size="${f1(px*k)}" style="font-size:${f1(px*k)}px;font-weight:${wt}${fill===null?'':';fill:'+fill}${mono?`;font-family:${MONO}`:''}${sp2}">`+
  ls.map((l,i)=>`<tspan x="${wx(x)}" y="${wy(y+i*lh)}">${esc(l)}</tspan>`).join('')+'</text>');
 recText(srcS,ls,anchor==='end'?x-wm:anchor==='middle'?x-wm/2:x,y,lh,px,wm,role,ls.trunc);return ''}
const T=(s,x,y,o={})=>TL([String(s)],x,y,(o.px||12)*1.25,o);
const plural=(n,a,b)=>`${n} ${n===1?a:b}`;
// shapes of one builder are wrapped in the scale group of their coordinate system
const shapeG=(inner)=>{const k=CX.k;return k===1&&!CX.ox&&!CX.oy?inner:`<g transform="translate(${CX.ox},${CX.oy}) scale(${f1(k)})">${inner}</g>`};
