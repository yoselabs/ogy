// C7 DOM defect: the titles of Close loan, Remind and Notify deleted (first three cards when those are not in the data).
export default { kind: "dom", name: "titles-deleted", src: String.raw`(()=>{
const ts=[...document.querySelectorAll('text.txt[data-role="title"]')];
let hit=ts.filter(t=>/close-loan|remind|notify/.test(t.dataset.node||''));
if(!hit.length)hit=ts.filter(t=>t.closest('g.card')).slice(0,3);
hit.forEach(t=>t.remove());return hit.length?hit.length+' titles deleted ('+hit.map(t=>t.dataset.node).join(', ')+')':null})()` };
