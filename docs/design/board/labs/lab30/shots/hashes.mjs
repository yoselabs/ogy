// prints a hash of nodes() rects and routes() per band, to prove a change did not move geometry
import { launch } from "./cdp.mjs";
import path from "node:path";
import { fileURLToPath } from "node:url";
const here = path.dirname(fileURLToPath(import.meta.url));
const b = await launch();
await b.open("file://" + path.join(here, "../lab30" + (process.env.STAGE || "b") + "-standalone.html"));
console.log(await b.ev(`(async()=>{const h=s=>{let x=5381;for(let i=0;i<s.length;i++)x=(x*33^s.charCodeAt(i))>>>0;return x};const o={n:h(JSON.stringify(__board.nodes()))};
 for(const [id,s] of [['areas',.1],['names',.3],['map',.6],['flow',1],['detail',2]]){__board.setScale(s);await __board.settled();o[id]=h(JSON.stringify(__board.routes()))}return JSON.stringify(o)})()`));
b.close();
