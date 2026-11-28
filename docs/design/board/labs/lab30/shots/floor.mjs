// probe: every text on the page, at each band's lo: font-size * scale must be >= 10.95 px (names floor, owner 2026-11-28). Lists the offenders per band.
import { launch } from "./cdp.mjs";
import path from "node:path";
import { fileURLToPath } from "node:url";
const here = path.dirname(fileURLToPath(import.meta.url));
const b = await launch();
await b.open("file://" + path.join(here, "../lab30" + (process.env.STAGE || "b") + "-standalone.html"));
await b.ev("__board.ready");
for (const [band, lo, mid] of [["areas", 0.05, 0.1], ["names", 0.2, 0.3], ["map", 0.45, 0.6], ["flow", 0.75, 1], ["detail", 1.35, 1.8]]) {
  await b.ev(`(async()=>{__board.setScale(${mid});await __board.settled();__board.setScale(${lo});await __board.settled()})()`);
  console.log(band, await b.ev(`(()=>{const bad={},n={};for(const t of document.querySelectorAll('#vp .content.live text, #vp text.chip-text')){const fs=parseFloat(t.getAttribute('font-size')),px=fs*${lo};n.all=(n.all||0)+1;if(px<10.95){const k=(t.dataset.role||t.getAttribute('class'))+' '+fs.toFixed(2)+'w='+px.toFixed(2)+'px';bad[k]=(bad[k]||0)+1}}return JSON.stringify({n:n.all,bad})})()`));
}
b.close();
