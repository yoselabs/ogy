// tiny CDP helper for the builder's own probe (not the acceptance harness): launch chromium, load a page, evaluate, screenshot
import { spawn } from "node:child_process";
import fs from "node:fs";
const CHROME = process.env.CHROME || "/nix/store/hm4rnivlsid3bqi1zdzlvfbkdvgv9v13-chromium-unwrapped-156.0.8078.47/libexec/chromium/chromium";
export async function launch({ width = 1440, height = 1000 } = {}) {
  const port = 9500 + Math.floor(Math.random() * 400), prof = fs.mkdtempSync("/tmp/lab30-prof-");
  const proc = spawn(CHROME, ["--headless=new", "--no-sandbox", "--disable-gpu", "--hide-scrollbars", `--remote-debugging-port=${port}`, `--user-data-dir=${prof}`, "about:blank"], { stdio: "ignore" });
  const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
  let tabs;
  for (let i = 0; i < 60; i++) { try { tabs = await (await fetch(`http://127.0.0.1:${port}/json/list`)).json(); if (tabs.length) break; } catch {} await sleep(200); }
  const ws = new WebSocket(tabs.find((t) => t.type === "page").webSocketDebuggerUrl); await new Promise((r) => (ws.onopen = r));
  let id = 0; const pend = new Map(); const errs = [];
  ws.onmessage = (m) => { const d = JSON.parse(m.data); if (d.id && pend.has(d.id)) { pend.get(d.id)(d.result || d); pend.delete(d.id); }
    else if (d.method === "Runtime.exceptionThrown") errs.push(d.params.exceptionDetails.exception?.description?.split("\n").slice(0, 3).join(" | ") || d.params.exceptionDetails.text);
    else if (d.method === "Runtime.consoleAPICalled" && ["error", "warning"].includes(d.params.type)) errs.push("console: " + d.params.args.map((a) => a.value ?? a.description).join(" ")); };
  const send = (method, params = {}) => new Promise((r) => { pend.set(++id, r); ws.send(JSON.stringify({ id, method, params })); });
  await send("Page.enable"); await send("Runtime.enable");
  const api = {
    errs, send, sleep,
    async size(w, h) { await send("Emulation.setDeviceMetricsOverride", { width: w, height: h, deviceScaleFactor: 1, mobile: false }); },
    async open(url) { await api.size(width, height); await send("Page.navigate", { url }); await sleep(300); for (let i = 0; i < 100; i++) { if (await api.ev("!!(window.__board)")) break; await sleep(200); } await api.ev("window.__board&&window.__board.ready"); },
    async ev(e) { const r = await send("Runtime.evaluate", { expression: e, returnByValue: true, awaitPromise: true }); return r.exceptionDetails ? "EXC " + (r.exceptionDetails.exception?.description || r.exceptionDetails.text) : r.result?.value; },
    async shot(file, clip) { const r = await send("Page.captureScreenshot", { format: "png", ...(clip ? { clip: { ...clip, scale: 1 } } : {}) }); fs.writeFileSync(file, Buffer.from(r.data, "base64")); },
    close() { try { ws.close(); proc.kill(); } catch {} },
  };
  return api;
}
