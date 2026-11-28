// usage: node shots/boot.mjs <html> : boot time and info(); gives up after 60 s and prints the page errors
import { launch } from "./cdp.mjs";
import path from "node:path";
const b = await launch();
const t = Date.now();
const done = Promise.race([b.open("file://" + path.resolve(process.argv[2])).then(() => "ready"), new Promise((r) => setTimeout(() => r("TIMEOUT"), 60000))]);
const st = await done;
console.log(st, Date.now() - t, "ms");
if (st === "ready") console.log(await b.ev("JSON.stringify(__board.info())"));
console.log("errors:", b.errs.slice(0, 6));
b.close();
process.exit(0);
