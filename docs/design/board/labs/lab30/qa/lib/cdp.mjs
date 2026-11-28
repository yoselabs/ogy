// Minimal CDP driver: headless Chromium, real mouse / wheel / key input. No dependency on the lab's code.
import { spawn } from "node:child_process";
import fs from "node:fs";
import os from "node:os";
import path from "node:path";

export const CHROME = process.env.CHROME || "/nix/store/hm4rnivlsid3bqi1zdzlvfbkdvgv9v13-chromium-unwrapped-156.0.8078.47/libexec/chromium/chromium";
export const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

export async function launch(viewport = { w: 1440, h: 1000 }) {
  const port = 9300 + Math.floor(Math.random() * 600);
  const prof = fs.mkdtempSync(path.join(process.env.QA_TMP || os.tmpdir(), "lab30qa-"));
  const proc = spawn(CHROME, ["--headless=new", "--no-sandbox", "--disable-gpu", "--hide-scrollbars", `--remote-debugging-port=${port}`, `--user-data-dir=${prof}`, "about:blank"], { stdio: "ignore" });
  let tabs;
  for (let i = 0; i < 60; i++) { try { tabs = await (await fetch(`http://127.0.0.1:${port}/json/list`)).json(); if (tabs.length) break; } catch {} await sleep(200); }
  if (!tabs?.length) { proc.kill(); throw new Error("Chromium did not expose a page (CHROME=" + CHROME + ")"); }
  const ws = new WebSocket(tabs.find((t) => t.type === "page").webSocketDebuggerUrl);
  await new Promise((r) => (ws.onopen = r));
  let id = 0; const pend = new Map(); const errors = [];
  ws.onmessage = (m) => {
    const d = JSON.parse(m.data);
    if (d.id && pend.has(d.id)) { pend.get(d.id)(d.result || d); pend.delete(d.id); }
    else if (d.method === "Runtime.exceptionThrown") errors.push(d.params.exceptionDetails.exception?.description?.split("\n")[0] || d.params.exceptionDetails.text);
  };
  const send = (method, params = {}) => new Promise((r) => { pend.set(++id, r); ws.send(JSON.stringify({ id, method, params })); });
  await send("Page.enable"); await send("Runtime.enable");
  const page = {
    viewport: { ...viewport }, errors, send,
    async ev(expr) {
      const r = await send("Runtime.evaluate", { expression: expr, returnByValue: true, awaitPromise: true });
      if (r.exceptionDetails) throw new Error("page eval: " + (r.exceptionDetails.exception?.description || r.exceptionDetails.text).split("\n").slice(0, 3).join(" | "));
      return r.result?.value;
    },
    async setViewport(w, h) { page.viewport = { w, h }; await send("Emulation.setDeviceMetricsOverride", { width: w, height: h, deviceScaleFactor: 1, mobile: false }); await sleep(250); },
    async goto(url) { errors.length = 0; await send("Page.navigate", { url }); await sleep(300); },
    mouse(type, x, y, o = {}) { return send("Input.dispatchMouseEvent", { type, x, y, button: type === "mouseMoved" ? "none" : "left", clickCount: 1, ...o }); },
    async move(x, y) { await page.mouse("mouseMoved", x, y); },
    async click(x, y) { await page.mouse("mouseMoved", x, y); await page.mouse("mousePressed", x, y); await page.mouse("mouseReleased", x, y); await sleep(60); },
    async wheel(x, y, dy) { await send("Input.dispatchMouseEvent", { type: "mouseWheel", x, y, deltaX: 0, deltaY: dy }); },
    async drag(x, y, dx, dy) {
      await page.mouse("mouseMoved", x, y); await page.mouse("mousePressed", x, y);
      for (let i = 1; i <= 8; i++) await page.mouse("mouseMoved", x + (dx * i) / 8, y + (dy * i) / 8, { buttons: 1 });
      await page.mouse("mouseReleased", x + dx, y + dy);
    },
    async key(key, vk) {
      const o = { key, code: key, windowsVirtualKeyCode: vk };
      await send("Input.dispatchKeyEvent", { type: "rawKeyDown", ...o }); await send("Input.dispatchKeyEvent", { type: "keyUp", ...o });
    },
    async close() { try { ws.close(); } catch {} proc.kill(); await new Promise((r) => { proc.once("exit", r); setTimeout(r, 1500); }); fs.rmSync(prof, { recursive: true, force: true, maxRetries: 5 }); },
  };
  await page.setViewport(viewport.w, viewport.h);
  return page;
}
