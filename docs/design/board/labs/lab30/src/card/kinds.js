// ===== one builder per kind (CARD-SPEC 3): items by level. Words are ontology field words and rule sentences only. =====
const uniq=a=>[...new Set(a)];
const wfsOf=ids=>uniq(ids.map(i=>wfOf(N[i])?.id).filter(Boolean));
const qv=id=>{const x=X[id]||{};return x.is!==undefined?`${x.is}${x.unit?' '+x.unit:''}`:''};
const gapsOf=n=>{const g=[...(X[n.id]?.gaps||[])];for(const k of kidsOf(n.id,['transition','attribute','state']))for(const x of X[k.id]?.gaps||[])g.push({...x,child:k});return g};
const gapItems=(n,grey)=>gapsOf(n).map(g=>gapI((g.child?title(g.child)+': ':'')+g.text,grey));
const workI=n=>{const w=uniq(X[n.id]?.work||[]);return w.length?lineI('work  '+w.join(' · ')):null};
const proofI=n=>(X[n.id]?.proof||[]).length?monoI((X[n.id].proof).map(p=>'proof '+p).join('\n')):null;
const srcI=n=>(X[n.id]?.src||[]).length?monoI(X[n.id].src.map(s=>'src '+s.replace(/^code:/,'').replace('#',' · ')).join('\n')):null;
const effWords=id=>uniq((N[id].fx||[]).map(f=>f.do)).join(' · ');
const endsOf=wf=>{const e=kidsOf(wf,['end']);return{ok:e.filter(x=>x.result==='success').length,no:e.filter(x=>x.result==='failure').length}};
const agreedI=n=>X[n.id]?.agreed_at?lineI('agreed '+X[n.id].agreed_at):null;
const gapTop=n=>gapItems(n);
// actor ------------------------------------------------------------------
function actorFacts(n){const id=n.id,steps=rev('actor',id),told=rev('tell',id),goals=rev('for',id),dep=rev('realizes',id).filter(d=>N[d].kind==='dependency'),handlers=uniq(dep.flatMap(d=>rev('uses',d)));
 const ifaces=uniq([...steps.flatMap(s=>rev('serves',s)),...rev('allows',id)]);return{steps,wfs:wfsOf(steps),told,goals,dep,handlers,ifaces}}
const actorDerived=id=>{const f=actorFacts(N[id]);return f.steps.length+f.told.length+f.goals.length+f.ifaces.length+f.dep.length>0};
function actorLines(n,f){const L=[],act=f.steps.length?`acts in ${plural(f.steps.length,'step','steps')}${f.wfs.length>1?' of '+f.wfs.length+' workflows':''}`:'',tl=f.told.length?`told by ${plural(f.told.length,'row','rows')}`:'';
 if(n.nature==='program'){if(f.dep.length)L.push(relI('realized by',f.dep,{derived:true,after:d=>X[d]?.pin?'· '+X[d].pin:''}));if(tl)L.push(lineI(tl,{derived:true,go:f.told[0]}));if(act)L.push(lineI(act,{derived:true}))}
 else{const a=[act,tl].filter(Boolean).join(' · ');if(a)L.push(lineI(a,{derived:true,go:f.steps[0]||f.told[0]}));
  const b=[f.goals.length?plural(f.goals.length,'goal is for it','goals are for it'):'',f.ifaces.length?`uses ${plural(f.ifaces.length,'interface','interfaces')}`:''].filter(Boolean).join(' · ');if(b)L.push(lineI(b,{derived:true,go:f.ifaces[0]||f.goals[0]}))}
 return L}
function actorCard(n,lv){const f=actorFacts(n),D=actorLines(n,f),sub=n.nature,items=[];const rowsFor=ids=>ids;
 const wk=f.dep.flatMap(d=>kidsOf(d,['workaround']));
 const chain=f.told.filter(r=>n.nature==='program'&&!rev('performs',r).some(h=>to(h,'uses').some(d=>to(d,'realizes').includes(n.id))));
 if(n.nature==='program'&&chain.length)items.push(gapI('a row that tells a program actor has a handler that uses a dependency realizing it'));
 if(lv==='map'){items.push(saysI(n.says,2,true),...D);if(!D.length)items.push(lineI('nothing links to it',{warn:true}));return{sub,items}}
 if(lv==='flow'){items.push(saysI(n.says,2));
  if(n.nature==='program'){items.push(relI('realizes',f.dep,{derived:true,after:d=>X[d]?.pin?'· '+X[d].pin:''}),relI('tell',f.told),relI('uses',f.handlers,{derived:true}),wk.length?lineI(plural(wk.length,'workaround','workarounds'),{warn:true}):null)}
  else items.push(relI('for',f.goals,{edge:'for',count:D[1]?.text,derived:true}),relI('actor',f.steps,{edge:'actor',count:D[0]?.text,derived:true}),relI('tell',f.told),relI('uses',f.ifaces,{derived:true,count:D[1]?.text}));
  if(!f.steps.length&&!f.told.length&&!f.goals.length&&!f.ifaces.length&&!f.dep.length)items.push(lineI('nothing links to it',{warn:true}));
  if(n.nature==='program'&&!f.dep.length)items.push(lineI('no dependency realizes it yet',{warn:true}));
  return{sub,items}}
 items.push(saysI(n.says,6));
 const choicesOf=s=>kidsOf(s,['choice','timeout']).map(r=>r.kind==='choice'?cap(r.label||human(r.key)):(to(r.id,'after')[0]?qv(to(r.id,'after')[0]):'timeout'));
 if(n.nature==='program'){items.push(relI('tell',f.told,{sec:'is told'}),relI('when',rev('when',n.id),{sec:'read in'}),relI('realizes',f.dep,{sec:'realized',derived:true,after:d=>X[d]?.pin?'pin '+X[d].pin:''}));
  for(const w of wk)items.push(lineI(`workaround: ${w.when} -> ${w.says}`));
  items.push(relI('uses',f.handlers,{sec:'code',after:h=>'performs '+to(h,'performs').map(r=>title(N[r])).join(', ')}),relI('satisfies',uniq(f.dep.flatMap(d=>to(d,'satisfies'))),{sec:'rules'}),!f.steps.length?lineI('acts in no step: it is only told'):null)}
 else items.push(relI('for',f.goals,{sec:'goals'}),relI('actor',f.steps,{sec:'acts in',after:s=>choicesOf(s).join(' · ')}),relI('tell',f.told,{sec:'is told'}),relI('serves',f.ifaces,{sec:'reaches it',derived:true}),relI('when',rev('when',n.id),{sec:'read in'}));
 items.push(workI(n),agreedI(n));return{sub,items}}
// goal, capability -------------------------------------------------------
function goalCard(n,lv){const caps=rev('realizes',n.id).filter(c=>N[c].kind==='capability'),items=[],g=caps.length?[]:[gapI('a goal no capability realizes')];
 if(lv==='map'){items.push(...g,saysI(n.says,1,true),lineI(plural(caps.length,'capability','capabilities'),{derived:true,go:caps[0]}));return{items}}
 if(lv==='flow'){items.push(...g,saysI(n.says,3),relI('for',to(n.id,'for'),{edge:'for'}),relI('realizes',caps,{edge:'realizes',count:plural(caps.length,'capability','capabilities')}));return{items}}
 items.push(...g,saysI(n.says,5),relI('for',to(n.id,'for'),{sec:'for',edge:'for'}));
 for(const c of caps)items.push(relI('realizes',rev('realizes',c),{edge:'realizes'}));
 items.push(relI('because',to(n.id,'because')),srcI(n),workI(n));return{items:items.filter(Boolean)}}
function capCard(n,lv){const wfs=rev('realizes',n.id).filter(w=>N[w].kind==='workflow'),goals=to(n.id,'realizes'),g=wfs.length?[]:[gapI('a workflow realizes the capability',false)];
 const ends=id=>{const e=endsOf(id);return `ends ${e.ok} ok ${e.no} no`};
 if(lv==='map')return{items:[...g,saysI(n.says,2,true),lineI(plural(wfs.length,'workflow','workflows'),{derived:true,go:wfs[0]})]};
 if(lv==='flow')return{items:[...g,saysI(n.says,3),relI('realizes',goals,{edge:'realizes'}),relI('realizes',wfs,{edge:'realizes',after:ends,count:plural(wfs.length,'workflow','workflows')})]};
 const actors=uniq(wfs.flatMap(w=>kidsOf(w,['step']).flatMap(s=>to(s.id,'actor'))));
 return{items:[...g,saysI(n.says,5),relI('realizes',goals,{sec:'realizes',edge:'realizes'}),relI('realizes',wfs,{sec:'workflows',after:ends,edge:'realizes'}),relI('actor',actors,{sec:'actors'}),relI('because',to(n.id,'because'),{sec:'because'}),srcI(n),workI(n)].filter(Boolean)}}
// entity -----------------------------------------------------------------
function attrParts(a,lv){const P=[];if(a.atype)P.push({s:a.atype});if(a.of&&N[a.of])P.push({chip:a.of});if(a.optional)P.push({s:'optional'});if(to(a.id,'derived').length)P.push({s:'derived'});
 const m=to(a.id,'max')[0];if(m){P.push({s:'max'},{chip:m});if(qv(m))P.push({s:'('+qv(m)+')'})}return P}
function entityCard(n,lv){const at=kidsOf(n.id,['attribute']),st=kidsOf(n.id,['state']),tr=kidsOf(n.id,['transition']),G=gapsOf(n);
 const order=(()=>{const s=[],t0=tr.find(t=>!to(t.id,'from').length);let cur=t0?to(t0.id,'to')[0]:null;while(cur&&!s.includes(cur)){s.push(cur);const t=tr.find(t=>to(t.id,'from').includes(cur));cur=t?to(t.id,'to')[0]:null}for(const x of st)if(!s.includes(x.id))s.push(x.id);return s})();
 const col=Math.max(0,...at.map(a=>mnW(a.id,T11)))+14,arrowLine=order.length?order.map(i=>title(N[i]).toLowerCase()).join(' → '):'';
 if(lv==='map')return{items:[saysI(n.says,2,true),arrowLine?lineI('states  '+arrowLine,{derived:true}):null,at.length&&at.length<6?lineI('attributes  '+at.map(a=>title(a)).join(' · '),{derived:true}):lineI(plural(at.length,'attribute','attributes'),{derived:true}),G.length?lineI(String(G.length),{warn:true,red:true}):null]};
 const rows=at.map(a=>rowI(a.id,attrParts(a,lv),{col,says:lv==='detail'&&a.says&&a.says!==a.key?a.says:null}));
 const rules=rev('constrains',n.id).concat(at.flatMap(a=>rev('constrains',a.id)));
 if(lv==='flow')return{items:[...gapItems(n).slice(0,0),saysI(n.says,2),...rows,lifeI(n.id),...gapItems(n)]};
 const ch=op=>wfsOf(rev(op,n.id).concat(at.flatMap(a=>rev(op,a.id))).filter(Boolean));
 const chRows=op=>uniq(rev(op,n.id).concat(at.flatMap(a=>rev(op,a.id))));
 const seen=uniq([...rev('shows',n.id),...at.flatMap(a=>rev('accepts',a.id))]);
 return{items:[...gapItems(n),saysI(n.says,4),relI('',[],{}),...rows.map((r,i)=>i===0?{...r,sec:'attributes'}:r),lifeI(n.id),
  ...st.map(s=>s.says&&s.says!==s.key?lineI(title(s)+'  '+s.says):null),
  relI('create',chRows('create'),{sec:'changed by'}),relI('write',chRows('write')),relI('delete',chRows('delete')),
  relI('shows',seen,{sec:'seen in',after:i=>rev('allows',i).length?'(allows '+rev('allows',i).map(a=>title(N[a])).join(', ')+')':''}),
  relI('constrains',uniq(rules),{sec:'rules',after:r=>{const t=to(r,'constrains').filter(x=>N[x].kind==='attribute'&&N[x].parent===n.id);return t.length?'('+title(N[t[0]])+')':''}}),
  relI('derived',rev('derived',n.id),{sec:'read by'}),proofI(n),workI(n),agreedI(n)].filter(Boolean)}}
// interface --------------------------------------------------------------
function ifaceCard(n,lv){const sv=to(n.id,'serves'),sh=to(n.id,'shows'),ac=to(n.id,'accepts'),of=to(n.id,'offers'),G=[];
 if(n.form==='cli'&&!n.invoked)G.push(gapI('a command line interface says how it is invoked (invoked_as)'));if(ac.length&&!sv.length)G.push(gapI('an interface that accepts input serves a step'));
 const cnt=[sh.length&&`shows ${sh.length}`,ac.length&&`accepts ${ac.length}`,of.length&&`offers ${of.length}`].filter(Boolean).join(' · ');
 const labels=of.map(o=>cap(N[o].label||human(N[o].key)));const sub=n.form;
 if(lv==='map')return{sub,items:[...G,saysI(n.says,2,true),n.form==='cli'?monoI(n.invoked):null,lineI(cnt||'serves '+plural(sv.length,'step','steps'),{derived:true})]};
 if(lv==='flow')return{sub,items:[...G,saysI(n.says,2),n.form==='cli'?monoI(n.invoked):null,relI('serves',sv,{edge:'serves',count:'serves '+plural(sv.length,'step','steps')}),btnsI(labels),relI('shows',sh,{edge:'shows',count:cnt}),relI('accepts',ac,{edge:'accepts'})]};
 const who=uniq([...sv.flatMap(s=>to(s,'actor')),...to(n.id,'allows')]);
 return{sub,items:[...G,saysI(n.says,4),n.form==='cli'?monoI(n.invoked):null,relI('serves',sv,{sec:'serves',edge:'serves'}),btnsI(labels),relI('shows',sh,{sec:'shows',edge:'shows'}),relI('accepts',ac,{edge:'accepts'}),
  relI('includes',to(n.id,'includes'),{sec:'includes'}),relI('includes',rev('includes',n.id),{sec:'included by'}),relI('allows',who,{sec:'who may use it'}),relI('satisfies',to(n.id,'satisfies'),{sec:'satisfies'}),proofI(n),srcI(n),workI(n)].filter(Boolean)}}
// handler, dependency ----------------------------------------------------
function handlerCard(n,lv){const rows=to(n.id,'performs'),deps=to(n.id,'uses');
 if(lv==='map')return{items:[saysI(n.says,2,true),lineI('performs '+plural(rows.length,'row','rows'),{derived:true}),relI('uses',deps)]};
 if(lv==='flow')return{items:[saysI(n.says,2),relI('performs',rows,{after:effWords,edge:'performs',count:'performs '+plural(rows.length,'row','rows')}),relI('uses',deps,{edge:'uses'})]};
 return{items:[saysI(n.says,4),relI('performs',rows,{sec:'performs',after:effWords}),relI('uses',deps,{sec:'uses',edge:'uses'}),relI('satisfies',to(n.id,'satisfies'),{sec:'satisfies',edge:'satisfies'}),srcI(n),workI(n)].filter(Boolean)}}
function depCard(n,lv){const act=to(n.id,'realizes'),wk=kidsOf(n.id,['workaround']),sub=X[n.id]?.pin,hs=rev('uses',n.id),G=(X[n.id]?.gaps||[]).map(g=>gapI(g.text));
 const wkI=wk.map(w=>lineI((w.when?cap(w.when):'')+' -> '+w.says,{warn:true}));
 if(lv==='map')return{sub,items:[...G,saysI(n.says,2,true),relI('realizes',act,{edge:'realizes'}),lineI(plural(wk.length,'workaround','workarounds'),{warn:wk.length>0})]};
 if(lv==='flow')return{sub,items:[...G,saysI(n.says,2),relI('realizes',act,{edge:'realizes'}),relI('uses',hs,{edge:'uses',count:'used by '+plural(hs.length,'handler','handlers')}),...wkI]};
 const told=uniq(act.flatMap(a=>rev('tell',a)));
 return{sub,items:[...G,saysI(n.says,4),relI('realizes',act,{sec:'realizes',edge:'realizes'}),relI('uses',hs,{sec:'used by',edge:'uses'}),...wkI,relI('satisfies',to(n.id,'satisfies'),{sec:'satisfies',edge:'satisfies'}),relI('sets',rev('sets',n.id),{sec:'decided by',edge:'sets'}),relI('tell',told,{sec:'tells its actor'}),workI(n)].filter(Boolean)}}
// rule, setting, quantity, enum -------------------------------------------
function ruleCard(n,lv){const sat=rev('satisfies',n.id),con=to(n.id,'constrains'),G=(X[n.id]?.gaps||[]).map(g=>gapI(g.text));
 const cnt=[sat.length&&`${sat.length} satisfy it`,con.length&&`constrains ${con.length}`].filter(Boolean).join(' · ');
 if(lv==='map')return{items:[...G,saysI(n.says,2,true),cnt?lineI(cnt,{derived:true}):(G.length?null:lineI('nothing satisfies it',{derived:true,warn:true}))]};
 const groups=(()=>{const by={};for(const s of sat)(by[N[s].kind]??=[]).push(s);return Object.entries(by).map(([k,ids],i)=>relI('satisfies · '+k,ids,{edge:'satisfies'}))})();
 if(lv==='flow')return{items:[...G,saysI(n.says,3),relI('constrains',con,{edge:'constrains',count:cnt}),...groups]};
 return{items:[...G,saysI(n.says,5),relI('constrains',con,{sec:'constrains',edge:'constrains'}),...groups.map((g,i)=>i===0?{...g,sec:'held by'}:g),relI('sets',rev('sets',n.id),{sec:'decided by',edge:'sets'}),proofI(n),srcI(n),workI(n)].filter(Boolean)}}
function settingCard(n,lv){const x=X[n.id]||{},df=to(n.id,'default')[0],G=(x.gaps||[]).map(g=>gapI(g.text));
 const name=monoI(x.name),dfl=df?lineI('default '+qv(df),{derived:true,go:df}):null;
 if(lv==='map')return{items:[name,dfl,saysI(n.says,2,true),...G]};
 if(lv==='flow')return{items:[name,saysI(n.says,2),df?relI('default',[df],{edge:'default',after:q=>qv(q)}):null,srcI(n),...G]};
 return{items:[name,saysI(n.says,3),df?relI('default',[df],{sec:'default',edge:'default',after:q=>qv(q)}):null,proofI(n),srcI(n),workI(n),...G]}}
function quantityCard(n,lv){const x=X[n.id]||{},G=(x.gaps||[]).map(g=>gapI(g.text));
 const users=[['max','max'],['after','after'],['schedule','schedule'],['default','default'],['when','when'],['constrains','constrains']].map(([f,w])=>relI(w,rev(f,n.id),{edge:f==='constrains'||f==='max'||f==='after'||f==='schedule'||f==='default'?f:null}));
 const cnt=lineI('used by '+uniq(['max','after','schedule','default','when','constrains'].flatMap(f=>rev(f,n.id))).length,{derived:true});
 if(lv==='map')return{items:[bigI(x.is,x.unit),saysI(n.says,2,true),cnt,...G]};
 if(lv==='flow')return{items:[bigI(x.is,x.unit),saysI(n.says,2),...users,...G]};
 const dec=rev('sets',n.id),ans=dec.map(d=>X[d]?.answers?.[0]?.said).filter(Boolean);
 return{items:[bigI(x.is,x.unit),saysI(n.says,3),...users,relI('sets',dec,{sec:'decided by'}),...ans.map(a=>lineI('said: '+a)),srcI(n),workI(n),...G]}}
function enumCard(n,lv){const m=n.members||[],users=attrsOf(n),G=(X[n.id]?.gaps||[]).map(g=>gapI(g.text));
 if(lv==='map')return{items:[pillsI(m),saysI(n.says,2,true),lineI('used by '+users.length,{derived:true}),...G]};
 if(lv==='flow')return{items:[pillsI(m),saysI(n.says,2),relI('of',users,{count:'used by '+users.length}),...G]};
 return{items:[pillsI(m),saysI(n.says,3),relI('of',users,{sec:'used by'}),relI('when',rev('when',n.id),{sec:'read in'}),relI('constrains',rev('constrains',n.id),{sec:'rules'}),srcI(n),workI(n),...G]}}
const attrsOf=n=>D.nodes.filter(a=>a.of===n.id).map(a=>a.id);
// decision ---------------------------------------------------------------
function decCard(n,lv){const x=X[n.id]||{},ch=to(n.id,'chose')[0],ans=x.answers||[],prop=x.proposal||null,opts=kidsOf(n.id,['option']);
 const state=ans.length?'answered':prop?'proposed':'open',label=ch?cap(N[ch].label||human(N[ch].key)):'';const targets=uniq((x.options||[]).flatMap(o=>Object.keys(o.sets||{})).concat(to(n.id,'sets'))).filter(t=>N[t]);
 const stateLine=label?lineI(label,{derived:true}):lineI('sets '+targets.length,{derived:true});
 const sub=state;
 if(lv==='map')return{sub,items:[saysI(n.says,2,true),stateLine]};
 const optRows=opts.map(o=>optI(cap(o.label||human(o.key)),o.id===ch));
 if(lv==='flow')return{sub,items:[saysI(n.says,2),...optRows,relI('sets',targets,{edge:'sets',count:'sets '+targets.length})]};
 const oldnew=(x.options||[]).filter(o=>!ch||o.key===N[ch]?.key||o.key==='proposed').flatMap(o=>Object.entries(o.sets||{}).map(([t,v])=>lineI(`${N[t]?title(N[t]):t}: ${Object.entries(v).map(([k,val])=>k+' '+val).join(', ')}`)));
 return{sub,items:[saysI(n.says,3),x.context?lineI('context  '+x.context):null,...optRows,prop?.why?lineI('proposal  '+prop.why):null,prop?.heard?lineI('you said (paraphrased)  '+prop.heard):null,
  ...ans.map(a=>lineI(`${a.said} · ${String(a.at).slice(0,10)}${a.note?' · '+a.note:''}`)),relI('sets',targets,{sec:'sets',edge:'sets'}),...oldnew,workI(n)].filter(Boolean)}}
const VIEWS={goal:goalCard,capability:capCard,actor:actorCard,entity:entityCard,interface:ifaceCard,handler:handlerCard,dependency:depCard,rule:ruleCard,setting:settingCard,quantity:quantityCard,enum:enumCard,decision:decCard};
