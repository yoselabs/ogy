// usage: node shots/ql.mjs ; quick look of Borrow at three canvas bands -> shots/current/ql-*.png
import { launch } from "./cdp.mjs";
import path from "node:path";
import { fileURLToPath } from "node:url";
const here = path.dirname(fileURLToPath(import.meta.url));
const b = await launch();
await b.open("file://" + path.join(here, "../lab30c-standalone.html"));
const node = process.env.NODE_ID || "product/lending/workflow/borrow";
for (const [name, s] of [["names", 0.3], ["map", 0.6], ["flow", 0.95]]) {
  await b.ev(`(()=>{const r=LAYOUTS.product.rect[${JSON.stringify(node)}],w=stageEl.clientWidth,h=stageEl.clientHeight,s=${s};__board.setCamera({scale:s,tx:w*0.3-(r.x+r.w/2)*s,ty:h/2-(r.y+r.h/2)*s});__board.select(${JSON.stringify(node)})})()`);
  await b.ev("__board.settled()"); await b.sleep(300);
  await b.shot(path.join(here, "current", "ql-" + name + ".png"));
  console.log(name, await b.ev("JSON.stringify([...document.querySelectorAll('.ql')].map(e=>[e.id,e.dataset.band,e.style.display,e.offsetWidth,e.offsetHeight,e.style.left,e.style.top]))"));
}
console.log("errors:", b.errs.slice(0, 5)); b.close();
