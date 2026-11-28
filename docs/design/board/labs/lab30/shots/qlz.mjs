// probe: zoom to this at 1024x700, canvas scale 2.01 on Borrow
import { launch } from "./cdp.mjs";
import path from "node:path";
import { fileURLToPath } from "node:url";
const here = path.dirname(fileURLToPath(import.meta.url));
const b = await launch({ width: 1024, height: 700 });
await b.open("file://" + path.join(here, "../lab30c-standalone.html"));
const node = "product/lending/workflow/borrow";
await b.ev(`(__board.setScale(2.012461179749811),__board.select(${JSON.stringify(node)}))`);
await b.ev("__board.settled()"); await b.sleep(300);
console.log(await b.ev("JSON.stringify([__board.getCamera(),(()=>{const q=document.getElementById('quicklook'),z=document.querySelector('.ql-zoom').getBoundingClientRect();return [q.dataset.band,q.style.left,q.style.top,q.offsetWidth,q.offsetHeight,z.left,z.top,z.width, document.elementFromPoint(z.left+z.width/2,z.top+z.height/2).className]})()])"));
await b.shot(path.join(here, "current", "qlz.png"));
console.log(await b.ev("(document.querySelector('.ql-zoom').click(),JSON.stringify(__board.getCamera()))"));
b.close();
