// selection kept on a hat switch: select a software card, go to the business hat (hides it), then back; also a step address
import { launch } from "./cdp.mjs";
import path from "node:path";
import { fileURLToPath } from "node:url";
const here = path.dirname(fileURLToPath(import.meta.url));
const b = await launch();
await b.open("file://" + path.join(here, "../lab30d-standalone.html"));
const L = "software/lending/handler/lend";
await b.ev(`__board.scene('lend-borrow-33')`); await b.ev("__board.settled()");
const r = async (what) => console.log(what, await b.ev(`JSON.stringify({sel:__board.state().selection,hat:__board.state().hat,note:document.querySelector('.ql-note')?.textContent||null,ghost:[...document.querySelectorAll('.card.ghost')].map(e=>e.dataset.node),cam:__board.getCamera(),ql:document.querySelector('#quicklook')?.dataset.node||null,cards:document.querySelectorAll('#g-cards>g.card:not(.out)').length})`));
await b.ev(`__board.select(${JSON.stringify(L)})`); await b.sleep(200); await r("selected");
await b.ev(`__board.hat('business')`); await b.ev("__board.settled()"); await b.sleep(500); await r("business");
await b.shot(path.join(here, "current/ghost-business.png"));
await b.ev(`__board.hat('design')`); await b.ev("__board.settled()"); await b.sleep(500); await r("design");
await b.shot(path.join(here, "current/ghost-design.png"));
await b.ev(`__board.select('product/lending/workflow/borrow/step/ask')`); await b.sleep(200); await r("step address");
await b.ev("__board.select(null)"); await b.sleep(200); await r("cleared");
console.log("errors", b.errs); b.close(); process.exit(0);
