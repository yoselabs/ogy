// usage: node shots/dump.mjs <html> '<js expression>' : evaluates in the page and prints JSON
import { launch } from "./cdp.mjs";
import path from "node:path";
const b = await launch();
await b.open("file://" + path.resolve(process.argv[2]));
await b.ev("__board.ready");
console.log(await b.ev(process.argv[3]));
b.close();
