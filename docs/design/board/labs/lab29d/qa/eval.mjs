// usage: node qa/eval.mjs '<js expression>'  -- evaluates in the built page (debug helper)
import { spawn } from "node:child_process";
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";
const here = path.dirname(fileURLToPath(import.meta.url));
const CHROME = "/nix/store/hm4rnivlsid3bqi1zdzlvfbkdvgv9v13-chromium-unwrapped-156.0.8078.47/libexec/chromium/chromium";
const port = 9000 + Math.floor(Math.random() * 400), prof = fs.mkdtempSync("/tmp/l29d-");
const proc = spawn(CHROME, ["--headless=new", "--no-sandbox", "--disable-gpu", `--remote-debugging-port=${port}`, `--user-data-dir=${prof}`, "about:blank"], { stdio: "ignore" });
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
let tabs; for (let i = 0; i < 50; i++) { try { tabs = await (await fetch(`http://127.0.0.1:${port}/json/list`)).json(); if (tabs.length) break; } catch {} await sleep(200); }
const ws = new WebSocket(tabs.find((t) => t.type === "page").webSocketDebuggerUrl); await new Promise((r) => (ws.onopen = r));
let id = 0; const pend = new Map(); ws.onmessage = (m) => { const d = JSON.parse(m.data); if (d.id && pend.has(d.id)) { pend.get(d.id)(d.result || d); pend.delete(d.id); } };
const send = (method, params = {}) => new Promise((r) => { pend.set(++id, r); ws.send(JSON.stringify({ id, method, params })); });
await send("Emulation.setDeviceMetricsOverride", { width: 1440, height: 1000, deviceScaleFactor: 1, mobile: false });
await send("Page.navigate", { url: "file://" + path.resolve(here, "../lab29d-standalone.html") }); await sleep(1200);
const r = await send("Runtime.evaluate", { expression: process.argv[2], returnByValue: true });
if(process.argv[3]){await sleep(300);const sh=await send('Page.captureScreenshot',{format:'png'});fs.writeFileSync(process.argv[3],Buffer.from(sh.data,'base64'))}
console.log(typeof (r.result?.value) === "string" ? r.result.value : JSON.stringify(r.result?.value ?? r.exceptionDetails?.exception?.description, null, 1));
proc.kill(); fs.rmSync(prof, { recursive: true, force: true }); process.exit(0);
