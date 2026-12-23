// ===== detail band: the step slots, drawn in WORLD units (k = 1). Every text goes through gen.js, so the geometry table knows it. =====
const pid=(id,card)=>id===card?'card':id.slice(card.length+1);
const pillBg=(id,x,y,px)=>`<rect class="pb" x="${x-3}" y="${y-1}" width="${mnW(id,px)+6}" height="${px+5}" rx="${(px+5)/2}" fill="#fff" stroke="#c6ccda"/>`+mnSvg(id,x,y+1,{px});
function pillRow(ids,x,y,maxX,px,label,fg='#fff'){let o='';let cx=x;if(label){T(label,cx,y+px,{px,wt:600,fill:fg,cls:'pl',role:'row'});cx+=tw(label,px,600)+6}
 for(const id of ids){const w=mnW(id,px)+12;if(cx+w>maxX&&cx>x+10)break;o+=pillBg(id,cx+3,y,px);cx+=w}return o}
function badgeSvg(bd,x,y){const op=bd.op,del=op==='delete',cr=bd.ops.includes('create');const col=del?'#c92a2a':cr?'#2f9e44':'#4a5163';
 let o=`<g class="badge op-${op}" data-op="${op}" data-target="${esc(bd.target)}"><rect class="bd" x="${x}" y="${y}" width="${bd.w}" height="${bd.h}" rx="5" fill="${del?'#fdeceb':'#fff'}" stroke="${del?'#e0736b':'#c9ced9'}"/>`;
 if(cr)o+=`<path d="M${x+5},${y}h-1a4,4 0 0 0 -4,4v${bd.h-8}a4,4 0 0 0 4,4h1z" transform="translate(4,0)" fill="#2f9e44" />`;
 if(bd.fields.length)o+=`<path d="M${x+1},${y+17.5}h${bd.w-2}" stroke="${del?'#e0736b':'#dfe3ec'}" stroke-width=".8"/>`;o+=ic(BADGE_ICON[op],x+9,y+3.5,11,col)+mnSvg(bd.target,x+24,y+4,{px:BPX,color:del?'#8f1d1d':undefined});
 if(bd.ops.length>1)o+=ic('arrow',x+bd.w-17,y+3.5,11,'#4a5163');
 for(const r of bd.rows){const f=r.f,yy=y+r.y;
  if(f.label){T(human(f.label),x+12,yy+BPX,{px:BPX,wt:500,fill:'#4a5163',role:'row'});let vx=x+r.nw+22,vy=yy;if(r.two){vx=x+12;vy=yy+11}
   for(const id of f.from||[]){o+=mnSvg(id,vx,vy,{px:BPX});vx+=mnW(id,BPX)+3;o+=ic('arrow',vx,vy,9,'#6b7285');vx+=12}o+=mnSvg(f.to,vx,vy,{px:BPX})}
  else{o+=mnSvg(f.id,x+12,yy,{px:BPX});if(f.value!==undefined&&f.value!==null)T(String(f.value),r.two?x+14:x+bd.w-8,yy+BPX+(r.two?11:0),{px:BPX,wt:500,fill:'#2b2f3a',anchor:r.two?undefined:'end',cls:'val',role:'row'})}}
 return o+'</g>'}
// one slot at Detail: the slot rectangle is S.lx,S.ly,SW,S.h; rows are S.bt (y relative to the slot)
function detailSlot(S,f){const x=S.lx,y=S.ly;setPart(pid(S.id,f.id));
 if(S.end){const bad=S.n.result==='failure';TL(S.tl,x+29,y+19,12.5,{px:10.5,wt:500,fill:bad?'#6b1f1a':'#14532d',role:'says',src:cap(S.n.says)});
  return `<g data-sid="${esc(S.id)}" class="scr ${bad?'no':'ok'}"><rect class="w" x="${x}" y="${y}" width="${SW}" height="${S.h}" rx="9"/>${ic(bad?'no':'ok',x+8,y+8,15,bad?'#c92a2a':'#2f9e44')}</g>`}
 return `<g data-sid="${esc(S.id)}" class="scr">${stepFull(S,x,y,S.compact,f)}</g>`}
function stepFull(S,x,y,light,f){const sys=!S.actors.length;let s=`<rect class="w" x="${x}" y="${y}" width="${SW}" height="${S.h}" rx="9"${light?' style="fill:#f4f5f9;stroke:#cfd4e0"':''}/>`;
 if(!light){s+=`<rect class="bar" x="${x+.6}" y="${y+.6}" width="${SW-1.2}" height="15" rx="7"/><circle cx="${x+8}" cy="${y+8}" r="2.2" fill="#e08a8a"/><circle cx="${x+15}" cy="${y+8}" r="2.2" fill="#e8c26a"/><circle cx="${x+22}" cy="${y+8}" r="2.2" fill="#8fd19e"/>`;
  if(S.ifc[0])s+=mnSvg(S.ifc[0].id,x+30,y+3.5,{px:8.6});else T(sys?'no screen: the product works':'no screen',x+30,y+11,{px:8.6,wt:400,fill:'#6b7285',cls:'ti',role:'row'});
  if(!S.calls){if(sys)T('The product works on its own',x+9,y+31,{px:9.4,wt:400,fill:'#6b7285',role:'row'});else s+=S.actors.map((id,i)=>mnSvg(id,x+9+i*80,y+21,{px:9.4})).join('')}}
 else s+=ic('fork',x+8,y+6,12,'#6b7285');
 TL(S.tl,x+(light?26:9),y+(light?17:S.ty+4),12.5,{px:10.5,wt:500,fill:'#2b2f3a',role:'says',src:cap(prose(S.n.says))});
 if(S.inv&&S.inv.length){const iy=y+S.iy0;s+=`<rect x="${x+8}" y="${iy-6}" width="${SW-16}" height="${S.inv.length*10.5+6}" rx="4" fill="#f1f3f8"/>`;TL(S.inv,x+12,iy+4,10.5,{px:8.6,fill:'#444',mono:true,role:'mono',src:S.inv.join(' ')})}
 for(const fl of S.fields){const fy=y+fl.y;s+=`<g class="fld">`+mnSvg(fl.a.id,x+9,fy+4,{px:8.6});const cx=x+90,cw=SW-90-9;
  if(fl.mode==='out'){T(fl.ty==='flag'?'yes':fl.ty==='number'?'42':fl.ty==='date'||fl.ty==='datetime'?'2026-11-21':'· · ·',cx,fy+13,{px:9,wt:400,fill:'#98a0b3',role:'row'});s+='</g>';continue}
  s+=`<rect x="${cx}" y="${fy+1}" width="${cw}" height="16" rx="3.5" fill="#fff" stroke="#b8bfce"/>`;T(({flag:'yes / no',number:'0',money:'0.00',date:'yyyy-mm-dd',datetime:'date, time',duration:'0h 00m',enum:'Choose…',ref:'Pick one…'})[fl.ty]||'Type here…',cx+5,fy+12.5,{px:9,wt:400,fill:'#98a0b3',role:'row'});s+='</g>'}
 if(S.calls&&N[S.calls]){const cy=y+S.callY;s+=`<g class="call"><rect x="${x+8}" y="${cy}" width="${SW-16}" height="${S.callH}" rx="5"/>`;T('calls',x+13,cy+14.5,{px:9,wt:700,fill:'#4b2a7a',role:'row'});s+=mnSvg(S.calls,x+45,cy+5,{px:9.4})+ic('arrow',x+SW-28,cy+6,10,'#4b2a7a')+'</g>';T('covers ends',x+9,cy+S.callH+13,{px:8.8,wt:700,fill:'#6b7285',role:'row'})}
 for(const bt of S.bt){if(bt.hidden)continue;const r=bt.r,by=y+bt.y;setPart(pid(r.id,f.id));const cls=r.kind==='timeout'?'tmo':sys?'sys':N[S.actors[0]]?.nature==='ai'?'aib':'';const kx=x+(r.kind==='timeout'?26:14),fg=cls==='tmo'?'#6a4f00':cls==='sys'?'#444':'#fff';
  s+=`<g class="b ${cls}" data-row="${esc(r.id)}"><rect x="${x+8}" y="${by}" width="${INW}" height="${bt.h}" rx="5"/>${r.kind==='timeout'?ic('timer',x+11,by+4,11,'#6a4f00'):''}`;
  T(r.keyword||'',kx,by+13,{px:10.5,wt:700,fill:fg,cls:'case-keyword',role:'row'});
  let ty=by+13;if(bt.L.length){TL(bt.L,kx,ty+11,11,{px:9.2,wt:400,fill:fg,role:'row',src:r.label});ty+=bt.L.length*11}
  let cy2=ty+3;
  if(bt.reads.length){s+=pillRow(bt.reads,x+14,cy2,x+8+INW-6,8.6,'when',fg);cy2+=14}
  if(bt.cov.length){s+=pillRow(bt.cov,x+14,cy2,x+8+INW-6,8.6,S.calls?'':'covers ends',fg);cy2+=14}
  for(const bd of bt.badges){s+=badgeSvg(bd,x+15,cy2);cy2+=bd.h+3}
  if(bt.perf.length){s+=pillRow(bt.perf,x+14,cy2,x+8+INW-6,8.6,'performs',fg);cy2+=14}
  s+='</g>';setPart(pid(S.id,f.id))}
 return s}
