import { launch } from "./cdp.mjs";
import path from "node:path";
import { fileURLToPath } from "node:url";
const here = path.dirname(fileURLToPath(import.meta.url));
const b = await launch();
await b.open("file://" + path.join(here, (process.env.LAB || "../lab30a-standalone.html")) + (process.env.Q || ""));
console.log("errors:", b.errs.slice(0, 8));
const a = process.argv[2]; console.log(a ? await b.ev(a.startsWith("@") ? (await import("node:fs")).readFileSync(a.slice(1), "utf8") : a) : "");
b.close();
