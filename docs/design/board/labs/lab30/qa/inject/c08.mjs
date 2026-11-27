// C8 DOM defect: hop arcs turned into straight lines and hop circles removed.
export default { kind: "dom", name: "hops-stripped", src: String.raw`(()=>{
let n=0;const re=/A\s*(-?[\d.]+)[ ,]+(-?[\d.]+)[ ,]+(-?[\d.]+)[ ,]+[01][ ,]*[01][ ,]*(-?[\d.]+(?:e[-+]?\d+)?)[ ,]+(-?[\d.]+(?:e[-+]?\d+)?)/g;
for(const p of document.querySelectorAll('path.edge-body')){const d=p.getAttribute('d');if(/A/.test(d)){p.setAttribute('d',d.replace(re,'L $4 $5'));n++}}
const c=document.querySelectorAll('circle.edge-hop');c.forEach(x=>x.remove());return n+c.length?n+' arcs and '+c.length+' hop circles removed':null})()` };
