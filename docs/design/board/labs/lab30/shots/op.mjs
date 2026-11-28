// probe: computed opacity of the first area title right after ready (did the first paint fade in again?)
import { launch } from "./cdp.mjs";
import path from "node:path";
import { fileURLToPath } from "node:url";
const here = path.dirname(fileURLToPath(import.meta.url));
const b = await launch();
await b.open("file://" + path.join(here, "../lab30" + (process.env.STAGE || "b") + "-standalone.html"));
await b.ev("__board.ready");
for (const t of [0, 50, 50, 150]) {
  await b.sleep(t);
  console.log(t, await b.ev(`(()=>{const t=document.querySelector('text.area-title');let o=1;for(let e=t;e&&e.nodeType===1;e=e.parentElement)o*=parseFloat(getComputedStyle(e).opacity);return o})()`));
}
b.close();
