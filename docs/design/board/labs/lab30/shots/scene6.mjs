// scene 5 (design-coverage) by URL hash and by __board.scene; prints the state
import { launch } from "./cdp.mjs";
import path from "node:path";
import { fileURLToPath } from "node:url";
const here = path.dirname(fileURLToPath(import.meta.url));
const b = await launch();
const t = Date.now();
await b.open("file://" + path.join(here, "../lab30d-standalone.html") + "#scene=design-coverage");
await b.sleep(6000);
console.log("by hash", Date.now() - t, "ms", await b.ev("JSON.stringify(__board.state())"));
await b.shot(path.join(here, "current/scene-design-coverage.png"));
console.log("by call", await b.ev("JSON.stringify(__board.scene('design-coverage'))"), await b.ev("JSON.stringify(__board.scene('fit'))"));
console.log("errors", b.errs); b.close(); process.exit(0);
