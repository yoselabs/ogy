// usage: LAB=../lab30d-standalone.html node shots/hl.mjs name=hat:lens:scale@cx,cy [...] ; lens may be '-' ; writes shots/current/<name>.png
// camera 'fit' fits the whole board; otherwise scale@cx,cy centres that world point
import { launch } from "./cdp.mjs";
import path from "node:path";
import fs from "node:fs";
import { fileURLToPath } from "node:url";
const here = path.dirname(fileURLToPath(import.meta.url));
const out = path.join(here, "current"); fs.mkdirSync(out, { recursive: true });
const b = await launch(process.env.VP ? { width: +process.env.VP.split("x")[0], height: +process.env.VP.split("x")[1] } : {});
await b.open("file://" + path.join(here, (process.env.LAB || "../lab30d-standalone.html")));
for (const a of process.argv.slice(2)) {
  const [name, spec] = a.split("=");
  const [hat, lens, cam] = spec.split(":");
  const t0 = Date.now();
  console.log(name, "hat", await b.ev(`__board.hat(${JSON.stringify(hat)})`), "lens", await b.ev(`__board.lens(${lens === "-" ? "null" : JSON.stringify(lens)})`), "switch ms", Date.now() - t0);
  if (cam === "fit") await b.ev("document.getElementById('fit').click()");
  else { const [s, c] = cam.split("@"); const [cx, cy] = c.split(","); await b.ev(`__board.setCamera((()=>{const w=document.getElementById('stage').clientWidth,h=document.getElementById('stage').clientHeight,s=${s};return{scale:s,tx:w/2-${cx}*s,ty:h/2-${cy}*s}})())`); }
  await b.ev("__board.settled()"); await b.sleep(500);
  await b.shot(path.join(out, name + ".png")); console.log(" ", await b.ev("JSON.stringify(__board.state())"));
}
console.log("errors:", b.errs.slice(0, 5));
b.close(); process.exit(0);
