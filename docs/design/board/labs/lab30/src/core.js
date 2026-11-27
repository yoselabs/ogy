// ===== core: names, icons, one identity renderer =====
// ONE thing has ONE name and ONE style. Every mention of an entry (board, panel, card, badge) goes through mnSvg/mnHtml.
// Names: the entry's `title` when the ontology has one (every kind takes `title`), else the key humanized. Never raw keys.
const MONO='ui-monospace, SFMono-Regular, Menlo, Consolas, monospace', SANS='system-ui, sans-serif';
const cv=document.createElement('canvas').getContext('2d');
const esc=s=>String(s??'').replace(/[&<>"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));
const human=k=>{const t=String(k??'');return t.replace(/[-_]/g,' ').replace(/^./,c=>c.toUpperCase())};
const cap=s=>{s=String(s);return /^[a-z]/.test(s)?s[0].toUpperCase()+s.slice(1):s};
const PAL=['#e8590c','#2f9e44','#1c7ed6','#c2255c','#7048e8','#d9480f','#0ca678'];
// kind -> colour and icon. Attribute and state have no icon (a type word / a pill, CARD-SPEC 6). One glyph per kind, nature and form.
const KC={goal:'#806900',capability:'#a65300',workflow:'#7048b8',entity:'#1d4f7a',actor:'#9c3675',step:'#526783',end:'#2f7d4a',state:'#1d4f7a',transition:'#7048b8',attribute:'#526783',case:'#526783',choice:'#526783',timeout:'#6a4f00',
 interface:'#3b5b8c',handler:'#2f6f8f',dependency:'#6b4f9a',rule:'#a1431f',setting:'#5f6b7a',quantity:'#1f7a68',enum:'#8a5a00',decision:'#a12d4c',principle:'#4a5163',workaround:'#6a4f00',option:'#526783'};
const KI={workflow:'call',entity:'table',goal:'goal',capability:'cap',step:null,state:null,transition:'arrow',attribute:null,case:'fork',choice:'btn',timeout:'timer',interface:'web',handler:'code',quantity:'hash',enum:'bullets',dependency:'plug',setting:'sliders',end:'ok',rule:'shield',decision:'question',principle:'compass',workaround:null,option:null};
const NATUREIC={human:'person',ai:'star',program:'server'};
function kindIcon(n){if(n.kind==='actor')return NATUREIC[n.nature]||'person';if(n.kind==='end')return n.result==='failure'?'no':'ok';if(n.kind==='interface')return FORMIC[n.form]||'web';return KI[n.kind]}
const kindColor=n=>n.kind==='end'?(n.result==='failure'?'#c92a2a':'#2f7d4a'):(KC[n.kind]||'#526783');
// rows are named with their workflow, so "Otherwise" and "Sent" are never anonymous: "Borrow · Otherwise"
const rowName=n=>n.kind==='choice'?cap(n.label||human(n.key)):n.kind==='timeout'?'Timeout':human(n.key);
const title=n=>{if(n.title)return n.title;if(n.kind==='case'||n.kind==='choice'||n.kind==='timeout'||n.kind==='step'){const w=wfOf(n);return (w?title(w)+' · ':'')+rowName(n)}return human(n.key)};
// ---- text measure (screen px) ----
function tw(t,px,wt=500,mono=false){cv.font=`${wt} ${px}px ${mono?MONO:SANS}`;return cv.measureText(t).width}
// ---- wrap: break only at spaces; a word wider than the line breaks after a hyphen only; never mid-word. Pure: no DOM but the measuring canvas. ----
function wrapText(text,width,px=11,wt=400,mono=false,mw=tw){const out=[];COUNT.wrap++;
 for(const para of String(text).split('\n')){let cur='';
  for(const w of para.split(/\s+/).filter(Boolean)){
   const pieces=mw(w,px,wt,mono)>width&&/-./.test(w)?w.match(/[^-]+-?|-/g):[w];
   pieces.forEach((p,pi)=>{const glue=pi===0&&cur?' ':'';const t=cur+glue+p;
    if(cur&&mw(t,px,wt,mono)>width){out.push(cur);cur=p}else cur=t})}
  out.push(cur)}
 return out.length?out:['']}
function lines(text,width,px=11,wt=400,mono=false){return wrapText(text,width,px,wt,mono)}
// ---- the identity renderer ----
// SVG: a link-looking name with its kind icon (none for attribute and state). Width is known before drawing so callers can place or drop it; it is never truncated.
const mnW=(id,px=11)=>{const n=N[id];return n?Math.ceil(tw(title(n),px,600))+(kindIcon(n)?px+6:2):0};
function mnSvg(id,x,y,{px=11,color}={}){const n=N[id];if(!n)return'';const c=color||kindColor(n),i=kindIcon(n);
 T(title(n),x+(i?px+5:0),y+px-0.5,{px,wt:600,fill:c,role:'chip'});
 return `<g class="mn k-${n.kind}" data-entry="${esc(id)}">${ic(i,x,y,px+1,c)}</g>`}
function mnHtml(id){const n=N[id];if(!n)return'';const c=kindColor(n),i=kindIcon(n);
 return `<span class="mn k-${n.kind}" data-entry="${esc(id)}" data-goto="${esc(id)}" style="color:${c}">${i?`<svg viewBox="0 0 16 16" class="ic" data-ic="${i}" style="color:${c}">${ICON[i]}</svg>`:''}<span class="mt">${esc(title(n))}</span></span>`}
// ontology field words (the only relation words on the board). Underscores read as spaces; nothing is invented.
const FIELD={realizes:'realizes',for:'for',actor:'actor',calls:'calls',covers_ends:'covers ends',event:'event',schedule:'schedule',start:'start',serves:'serves',performs:'performs',offers:'offers',shows:'shows',accepts:'accepts',allows:'allows',includes:'includes',uses:'uses',satisfies:'satisfies',constrains:'constrains',max:'max',after:'after',default:'default',sets:'sets',because:'because',then:'then',create:'create',write:'write',delete:'delete',tell:'tell',transition:'transition',to:'to',from:'from',of:'of'};
const fieldWord=f=>FIELD[f]||String(f).replace(/_/g,' ');
