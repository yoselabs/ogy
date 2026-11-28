// usage: node shots/snap.mjs name=scene [name=scene ...] ; scene is a __board scene name or scale@cx,cy ; writes shots/current/<name>.png
import { launch } from "./cdp.mjs";
import path from "node:path";
import fs from "node:fs";
import { fileURLToPath } from "node:url";
const here = path.dirname(fileURLToPath(import.meta.url));
const out = path.join(here, "current"); fs.mkdirSync(out, { recursive: true });
const b = await launch();
await b.open("file://" + path.join(here, (process.env.LAB || "../lab30a-standalone.html")));
for (const a of process.argv.slice(2)) {
  const [name, scene] = a.split("=");
  if (scene.includes("@")) { const [s, c] = scene.split("@"); const [cx, cy] = c.split(","); await b.ev(`__board.setCamera((()=>{const w=document.getElementById('stage').clientWidth,h=document.getElementById('stage').clientHeight,s=${s};return{scale:s,tx:w/2-${cx}*s,ty:h/2-${cy}*s}})())`); }
  else await b.ev(`__board.scene(${JSON.stringify(scene)})`);
  await b.ev("__board.settled()"); await b.sleep(200);
  await b.shot(path.join(out, name + ".png")); console.log(name, await b.ev("JSON.stringify(__board.state())"));
}
console.log("errors:", b.errs.slice(0, 5));
b.close();
