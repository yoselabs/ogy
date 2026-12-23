// ===== perspective stage: PerspectiveSpec (data) -> Scene (CONTRACT section 1). 30A ships only the hat `all`. =====
// 30D: one scene for every hat: a field is routed when some hat draws it as an arrow or roll-up; each hat then shows its own subset (hats.js)
const EFFECT_WORDS=['create','write','delete','tell','transition'];
const SPEC_UNION=typeof PERSP==='undefined'?null:(()=>{const links={};for(const f of PERSP.FIELDS)links[f]=Object.values(PERSP.SPECS).some(s=>{const m=s.links[f];return m==='arrow'||m==='rollup'})?'arrow':'chip';links.then='inner';links.chose='quicklook';for(const f of EFFECT_WORDS)links[f]='arrow';return{hat:'all',layout:'product',kinds:{},links,cardItems:{},colourBy:'kind',greyWhen:null,lenses:[]}})();
const SPEC_ALL=SPEC_UNION||{hat:'all',layout:'product',
 kinds:{workflow:'card',capability:'card',handler:'card',step:'row',case:'row',option:'hidden'},
 links:{realizes:'arrow',for:'arrow',actor:'arrow',calls:'arrow',covers_ends:'arrow',event:'arrow',shows:'arrow',serves:'arrow',performs:'arrow',uses:'arrow',satisfies:'arrow',constrains:'arrow',accepts:'arrow',allows:'arrow',includes:'arrow',default:'arrow',schedule:'arrow',after:'arrow',max:'arrow',sets:'arrow',
  create:'arrow',write:'arrow',delete:'arrow',tell:'arrow',transition:'arrow',then:'inner',chose:'quicklook',start:'chip',because:'chip',to:'chip',from:'chip',of:'chip',offers:'chip',reads:'chip'},
 cardItems:{capability:{map:['says','rel:realizes'],flow:['says','rel:realizes','rel:for'],detail:['says','rel:realizes','rel:for','gaps']}},
 colourBy:'kind',greyWhen:null,lenses:['coverage','waiting']};
// every true link: the data's edges plus the effects of rows (a row that creates, writes, deletes, tells or transitions something)
function trueLinks(){const L=E.map(e=>({s:e.s,t:e.t,f:e.f}));
 for(const id in N)for(const f of N[id].fx||[])if(f.onid&&N[f.onid])L.push({s:id,t:f.onid,f:f.do});
 const seen=new Set();return L.filter(l=>{const k=l.s+'>'+l.f+'>'+l.t;if(seen.has(k))return false;seen.add(k);return true})
  .sort((a,b)=>a.s<b.s?-1:a.s>b.s?1:a.f<b.f?-1:a.f>b.f?1:a.t<b.t?-1:a.t>b.t?1:0)}
function buildScene(spec){const nodes=blocks.map(b=>({id:b.id,kind:b.n.kind,parent:b.n.area})),edges=[],links=trueLinks(),skipped=[];
 links.forEach((l,i)=>{const mode=l.f===DEFECT.dropField?'chip':spec.links[l.f];const a=topOf[l.s],b=topOf[l.t];
  if(!(mode==='arrow'||mode==='rollup'||mode==='inner')){skipped.push({...l,mode:mode||'none'});return}
  if(!B[a]||!B[b]){skipped.push({...l,mode:'nocard'});return}
  edges.push({id:'e'+String(i).padStart(3,'0'),from:l.s,to:l.t,field:l.f,fromNode:a,toNode:b,facts:[{s:l.s,t:l.t,f:l.f}],mode:a===b||mode==='inner'?'inner':'arrow'})});
 return{nodes,edges,skipped,links}}
const SCENE=buildScene(SPEC_ALL);
if(DEFECT.dropField)SCENE.links=SCENE.links.filter(l=>l.f!==DEFECT.dropField);// ?defect=drop-field:<word>: the field is lost everywhere, so C14 must name it
